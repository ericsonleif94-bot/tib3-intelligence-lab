"""Impressão digital neutra de layout/ativo e guarda STALE-DRIFT (DATA_CONTRACT_v2.md)."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from typing import Dict, Iterable, Optional, Tuple


@dataclass(frozen=True)
class LayoutFingerprint:
    layout_id: str
    ativo: str
    escala_esperada: Tuple[float, float]
    ofertas_cols: Tuple[str, ...]
    profundidade_cols: Tuple[str, ...]


@dataclass(frozen=True)
class LayoutResolution:
    estado: str  # "IDENTIFICADO" | "INDETERMINADO" | "INCOMPATIVEL"
    motivo: str
    fingerprint: Optional[LayoutFingerprint] = None


LAYOUTS: Dict[str, LayoutFingerprint] = {
    "0712_DOL": LayoutFingerprint(
        layout_id="0712_DOL",
        ativo="DOLAR",
        escala_esperada=(4000.0, 7500.0),
        ofertas_cols=("A", "B", "C", "D", "E", "F", "G", "H"),
        profundidade_cols=("I", "J", "K", "L", "M", "N"),
    ),
    "0812_IBOV": LayoutFingerprint(
        layout_id="0812_IBOV",
        ativo="IBOV",
        escala_esperada=(100000.0, 250000.0),
        ofertas_cols=("C", "D", "E", "F"),
        profundidade_cols=("I", "J", "K", "L"),
    ),
}


def resolve_layout_neutral(
    preco_referencia: Optional[float] = None,
    colunas_presentes: Optional[Iterable[str]] = None,
) -> LayoutResolution:
    """Resolve layout sem assumir ativo padrão; retorna INDETERMINADO se faltar evidência."""
    if preco_referencia is None:
        return LayoutResolution(
            estado="INDETERMINADO",
            motivo="Lacuna declarada: sem preço de referência para identificar escala/ativo.",
            fingerprint=None,
        )

    col_set = {c.strip().upper() for c in (colunas_presentes or ()) if c and c.strip()}
    for layout in LAYOUTS.values():
        low, high = layout.escala_esperada
        if low <= preco_referencia <= high:
            if col_set and not set(layout.ofertas_cols).issubset(col_set):
                return LayoutResolution(
                    estado="INCOMPATIVEL",
                    motivo=(
                        f"Escala compatível com {layout.layout_id} ({layout.ativo}), "
                        f"mas colunas de Ofertas incompatíveis: {sorted(col_set)}."
                    ),
                    fingerprint=None,
                )
            return LayoutResolution(
                estado="IDENTIFICADO",
                motivo=f"Layout {layout.layout_id} reconhecido por evidência do arquivo.",
                fingerprint=layout,
            )

    return LayoutResolution(
        estado="INDETERMINADO",
        motivo=f"Lacuna declarada: escala {preco_referencia} fora dos perfis catalogados.",
        fingerprint=None,
    )


def detect_layout_fingerprint(preco_referencia: float, colunas_presentes: Tuple[str, ...]) -> LayoutFingerprint:
    """Compatibilidade estrita: lança erro quando a resolução não é IDENTIFICADO."""
    res = resolve_layout_neutral(preco_referencia, colunas_presentes)
    if res.estado != "IDENTIFICADO" or res.fingerprint is None:
        raise ValueError(res.motivo)
    return res.fingerprint


def inspect_csv_layout_neutral(csv_path: str, delimiter: str = ";") -> LayoutResolution:
    """Lê apenas cabeçalho e primeira amostra numérica de preço sem presumir ativo."""
    with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        fieldnames = reader.fieldnames or []
        cols = tuple(
            name.replace("Col_", "").strip().upper()
            for name in fieldnames
            if name and name.strip().upper().startswith("COL_")
        )
        preco: Optional[float] = None
        for row in reader:
            for key in ("Preco", "Col_E", "Col_F", "Col_C"):
                raw = (row.get(key) or "").strip().replace(",", ".")
                if not raw:
                    continue
                try:
                    val = float(raw)
                    if val > 0:
                        preco = val
                        break
                except ValueError:
                    continue
            if preco is not None:
                break

    return resolve_layout_neutral(preco_referencia=preco, colunas_presentes=cols or None)


def check_stale_drift(delta_minutos: float, max_janela_min: float = 1.0) -> Tuple[bool, str]:
    """Retorna (is_stale, motivo) sem reconstruir no chute fora da janela."""
    if delta_minutos < 0 or delta_minutos > max_janela_min:
        return True, f"STALE-DRIFT: delta_min={delta_minutos:.2f} fora de [0, {max_janela_min}]"
    return False, "OK"
