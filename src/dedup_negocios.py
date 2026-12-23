"""Deduplicação explícita de Negocios antes do cruzamento com barras-1min."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple


@dataclass
class DedupResult:
    total_entrada: int
    total_unicos: int
    duplicatas_removidas: int
    registros_unicos: List[Dict[str, str]]
    chaves_vistas: List[str]


def build_trade_key(row: Dict[str, str], ts_evento_iso: str) -> str:
    """Gera chave canônica sem depender de Linha_Origem (janela rolante)."""
    campos = (
        ts_evento_iso.strip(),
        (row.get("Preco") or row.get("Col_B") or "").strip(),
        (row.get("Qtde") or row.get("Quantidade") or row.get("Col_C") or "").strip(),
        (row.get("Agressor") or row.get("Lado") or row.get("Col_D") or "").strip(),
    )
    payload = "|".join(campos).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def deduplicate_negocios(
    rows_with_ts: Iterable[Tuple[Dict[str, str], str]],
) -> DedupResult:
    """Remove duplicatas exatas pela chave canônica preservando a primeira ocorrência."""
    vistos = set()
    unicos: List[Dict[str, str]] = []
    chaves: List[str] = []
    total = 0
    duplicatas = 0

    for row, ts_iso in rows_with_ts:
        total += 1
        chave = build_trade_key(row, ts_iso)
        if chave in vistos:
            duplicatas += 1
            continue
        vistos.add(chave)
        chaves.append(chave)
        unicos.append(row)

    return DedupResult(
        total_entrada=total,
        total_unicos=len(unicos),
        duplicatas_removidas=duplicatas,
        registros_unicos=unicos,
        chaves_vistas=chaves,
    )
