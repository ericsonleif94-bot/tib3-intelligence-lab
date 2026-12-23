"""Auditoria de Ofertas por (Bloco, Linha_Origem, Coluna) — DATA_CONTRACT_v2.md."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

PAUSE_TOKEN = "RTD Pausado"
EXPECTED_PAUSED_COLS_0812: Dict[int, Tuple[str, ...]] = {
    17: (),
    18: ("Col_H",),
    19: ("Col_B",),
    20: ("Col_G", "Col_H"),
    21: ("Col_A", "Col_B", "Col_G", "Col_H"),
    22: ("Col_G", "Col_H"),
    23: ("Col_A", "Col_B", "Col_G", "Col_H"),
    24: ("Col_A", "Col_B", "Col_G", "Col_H"),
    25: ("Col_A", "Col_B", "Col_G", "Col_H"),
    26: ("Col_A", "Col_B", "Col_G", "Col_H"),
}
REQUIRED_EMPTY_CHECK_LINE_17 = ("Col_A", "Col_B", "Col_C", "Col_D", "Col_G", "Col_H")


@dataclass
class OfertasLineAudit:
    linha_origem: int
    total_linhas: int = 0
    colunas_pausadas: List[str] = field(default_factory=list)
    colunas_vazias_100pct: List[str] = field(default_factory=list)
    estado: str = "OK"
    motivo: str = ""


def audit_ofertas_rows(rows: List[Dict[str, str]]) -> Dict[int, OfertasLineAudit]:
    """Audita linhas de Ofertas por (Bloco, Linha_Origem, Coluna), sem binário na linha."""
    grouped: Dict[int, List[Dict[str, str]]] = {}
    for row in rows:
        bloco = (row.get("Bloco") or "").strip()
        if bloco != "Ofertas":
            continue
        linha = int(row["Linha_Origem"])
        grouped.setdefault(linha, []).append(row)

    results: Dict[int, OfertasLineAudit] = {}
    for linha, lrows in sorted(grouped.items()):
        total = len(lrows)
        cols = [k for k in lrows[0].keys() if k.startswith("Col_")]
        paused_cols: List[str] = []
        empty_100_cols: List[str] = []

        for col in cols:
            vals = [(r.get(col) or "").strip() for r in lrows]
            if any(PAUSE_TOKEN.lower() in v.lower() for v in vals):
                paused_cols.append(col)
            if total > 0 and all(v == "" for v in vals):
                empty_100_cols.append(col)

        audit = OfertasLineAudit(
            linha_origem=linha,
            total_linhas=total,
            colunas_pausadas=sorted(paused_cols),
            colunas_vazias_100pct=sorted(empty_100_cols),
        )

        # FAL-003: Linha 17 sem string de pausa, mas com colunas-chave 100% vazias
        if linha == 17 and not paused_cols and any(
            c in empty_100_cols for c in REQUIRED_EMPTY_CHECK_LINE_17
        ):
            audit.estado = "DEGRADED/PARTIAL"
            audit.motivo = "FAL-003: sem 'RTD Pausado', mas colunas-chave vazias em 100%."
        elif paused_cols:
            audit.estado = "DEGRADED/PARTIAL"
            audit.motivo = f"FAL-002: pausa em {', '.join(audit.colunas_pausadas)}."
        else:
            audit.estado = "OK"
            audit.motivo = "Sem pausa ou vazio estrutural detectado."

        results[linha] = audit

    return results


def load_ofertas_csv(csv_path: str) -> List[Dict[str, str]]:
    with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))
