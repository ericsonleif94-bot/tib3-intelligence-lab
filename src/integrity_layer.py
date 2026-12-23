"""Módulo 1 — Camada de Integridade (FASE 4 / PEP, somente leitura)."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

PAUSE_TOKEN = "RTD Pausado"
COL_A_PATTERN = re.compile(r"^(\d{2}):(\d{2}),(\d)$")


@dataclass
class IntegrityReport:
    status_validadores: str
    status_auditoria_analitica: str
    status_fiscalizacao_global: str
    total_trades_negocios: int = 0
    total_trades_barras: int = 0
    divergencias_por_minuto: Dict[str, int] = field(default_factory=dict)
    drift_alerts: List[str] = field(default_factory=list)
    blocos_status: Dict[str, str] = field(default_factory=dict)
    abstencoes: List[str] = field(default_factory=list)
    divergencias: List[str] = field(default_factory=list)
    evidencias: List[str] = field(default_factory=list)


def reconstruct_ts_evento(data_hora_captura: str, col_a: str) -> datetime:
    """Reconstrói o timestamp do negócio (Col_A) pela proximidade com a captura."""
    cap = datetime.strptime(data_hora_captura.strip(), "%d/%m/%Y %H:%M")
    match = COL_A_PATTERN.match(col_a.strip())
    if not match:
        raise ValueError(f"Col_A inválido: {col_a!r}")

    mm, ss, dec = int(match.group(1)), int(match.group(2)), int(match.group(3))
    cand = cap.replace(minute=mm, second=ss, microsecond=dec * 100_000)

    diff_sec = (cand - cap).total_seconds()
    if diff_sec > 1800:
        cand -= timedelta(hours=1)
    elif diff_sec < -1800:
        cand += timedelta(hours=1)
    return cand


def validate_negocios_vs_barras(
    negocios_csv_path: str, barras_csv_path: str
) -> IntegrityReport:
    """Valida Negocios × barras-1min após normalização por Col_A."""
    ev_counts: Dict[str, int] = {}
    drift_alerts: List[str] = []
    total_neg = 0

    with open(negocios_csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for line_no, row in enumerate(reader, start=2):
            total_neg += 1
            cap_str = row["Data_Hora_Captura"]
            col_a = row["Col_A"]
            cap_dt = datetime.strptime(cap_str.strip(), "%d/%m/%Y %H:%M")
            ev_dt = reconstruct_ts_evento(cap_str, col_a)

            delta_min = (cap_dt - ev_dt.replace(second=0, microsecond=0)).total_seconds() / 60.0
            if delta_min < 0 or delta_min > 1:
                drift_alerts.append(
                    f"Linha {line_no}: captura={cap_str} evento={ev_dt.strftime('%d/%m/%Y %H:%M:%S')} delta_min={delta_min}"
                )

            bucket = ev_dt.strftime("%Y-%m-%d %H:%M")
            ev_counts[bucket] = ev_counts.get(bucket, 0) + 1

    bar_counts: Dict[str, int] = {}
    agg_errors: List[str] = []
    total_bar = 0

    with open(barras_csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            minuto = row["minuto"].strip()
            neg_bar = int(row["negocios"])
            compra = int(row["compra"])
            venda = int(row["venda"])
            agr_liq = int(row["agressao_liquida"])

            if (compra - venda) != agr_liq:
                agg_errors.append(
                    f"{minuto}: compra({compra})-venda({venda}) != agressao_liquida({agr_liq})"
                )

            bar_counts[minuto] = neg_bar
            total_bar += neg_bar

    all_mins = sorted(set(ev_counts.keys()) | set(bar_counts.keys()))
    div_map = {
        m: ev_counts.get(m, 0) - bar_counts.get(m, 0)
        for m in all_mins
        if (ev_counts.get(m, 0) - bar_counts.get(m, 0)) != 0
    }

    divergencias = list(agg_errors)
    if div_map:
        divergencias.append(f"Divergência por minuto após Col_A: {div_map}")

    if drift_alerts:
        status_val, status_aud, status_glob = "DRIFT/STALE", "BLOQUEADO", "NAO_VALIDADO"
    elif divergencias:
        status_val, status_aud, status_glob = "FALHA_DADOS", "DIVERGENTE", "NAO_VALIDADO"
    else:
        status_val, status_aud, status_glob = "OK_AFTER_TS_NORM", "APROVADO", "VALIDADO"

    return IntegrityReport(
        status_validadores=status_val,
        status_auditoria_analitica=status_aud,
        status_fiscalizacao_global=status_glob,
        total_trades_negocios=total_neg,
        total_trades_barras=total_bar,
        divergencias_por_minuto=div_map,
        drift_alerts=drift_alerts,
        blocos_status={
            "Negocios": status_val,
            "barras-1min": "OK" if not agg_errors else "FALHA_DADOS",
        },
        divergencias=divergencias,
        evidencias=[f"Negocios={total_neg}", f"barras={total_bar}", f"minutos={len(all_mins)}"],
    )


def inspect_raw_block_health(raw_csv_path: str) -> Tuple[Dict[str, str], List[str]]:
    """Inspeciona pausa RTD e payload útil por bloco sem bloquear blocos saudáveis."""
    pause_counts: Dict[str, int] = {}
    total_counts: Dict[str, int] = {}
    non_empty_payload: Dict[str, int] = {}

    with open(raw_csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            bloco = (row.get("Bloco") or "").strip()
            if not bloco:
                continue
            total_counts[bloco] = total_counts.get(bloco, 0) + 1
            if any(PAUSE_TOKEN.lower() in (v or "").lower() for v in row.values()):
                pause_counts[bloco] = pause_counts.get(bloco, 0) + 1
            if any((row.get(f"Col_{c}") or "").strip() != "" for c in ("A", "B", "C", "D", "E")):
                non_empty_payload[bloco] = non_empty_payload.get(bloco, 0) + 1

    blocos_status: Dict[str, str] = {}
    abstencoes: List[str] = []

    for bloco, total in total_counts.items():
        pauses = pause_counts.get(bloco, 0)
        payload = non_empty_payload.get(bloco, 0)
        if pauses > 0:
            blocos_status[bloco] = "DEGRADED/PARTIAL"
            abstencoes.append(f"{bloco}: em quarentena ({pauses}/{total} linhas com '{PAUSE_TOKEN}')")
        elif payload == 0:
            blocos_status[bloco] = "INDISPONIVEL"
            abstencoes.append(f"{bloco}: sem payload útil em Col_A..Col_E")
        else:
            blocos_status[bloco] = "OK"

    return blocos_status, abstencoes
