"""Módulo 3 — Pipeline de Relatório Auditável (somente leitura, sem execução)."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.agent_00 import fiscalizar
from src.dedup_negocios import deduplicate_negocios
from src.integrity_layer import (
    inspect_raw_block_health,
    reconstruct_ts_evento,
    validate_negocios_vs_barras,
)
from src.layout_guard import (
    LayoutResolution,
    inspect_csv_layout_neutral,
    resolve_layout_neutral,
)
from src.ofertas_cell_audit import audit_ofertas_rows, load_ofertas_csv


def _resumo_dedup_negocios(negocios_csv: str) -> Dict[str, Any]:
    rows_with_ts: List[Tuple[Dict[str, str], str]] = []
    with open(negocios_csv, mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            cap_str = (row.get("Data_Hora_Captura") or "").strip()
            col_a = (row.get("Col_A") or "").strip()
            if cap_str and col_a:
                ev_dt: datetime = reconstruct_ts_evento(cap_str, col_a)
                rows_with_ts.append((row, ev_dt.isoformat()))
            else:
                rows_with_ts.append((row, ""))

    res = deduplicate_negocios(rows_with_ts)
    return {
        "total_entrada": res.total_entrada,
        "total_unicos": res.total_unicos,
        "duplicatas_removidas": res.duplicatas_removidas,
    }


def _serializar_layout(res: LayoutResolution) -> Dict[str, Any]:
    fp = res.fingerprint
    return {
        "estado": res.estado,
        "motivo": res.motivo,
        "layout_id": fp.layout_id if fp else "INDETERMINADO",
        "ativo": fp.ativo if fp else "INDETERMINADO",
        "ofertas_cols": list(fp.ofertas_cols) if fp else [],
        "profundidade_cols": list(fp.profundidade_cols) if fp else [],
    }


def build_audit_payload(
    negocios_csv: str,
    barras_csv: str,
    raw_csv: Optional[str] = None,
    leituras_especialistas: Optional[Dict[str, str]] = None,
    preco_referencia: Optional[float] = None,
    colunas_presentes: Optional[Tuple[str, ...]] = None,
) -> Dict[str, Any]:
    """Consolida integridade, deduplicação, layout neutro, Ofertas e AGENTE 00."""
    neg_report = validate_negocios_vs_barras(negocios_csv, barras_csv)
    dedup_resumo = _resumo_dedup_negocios(negocios_csv)
    blocos_status: Dict[str, str] = dict(neg_report.blocos_status)
    abstencoes: List[str] = list(neg_report.abstencoes)
    ofertas_linhas: Dict[str, Any] = {}

    if preco_referencia is not None or colunas_presentes is not None:
        layout_res = resolve_layout_neutral(preco_referencia, colunas_presentes)
    elif raw_csv:
        layout_res = inspect_csv_layout_neutral(raw_csv)
    else:
        layout_res = resolve_layout_neutral(preco_referencia=None, colunas_presentes=None)

    layout_info = _serializar_layout(layout_res)
    if layout_res.estado != "IDENTIFICADO":
        abstencoes.append(f"Layout: {layout_res.estado} — {layout_res.motivo}")

    if raw_csv:
        raw_status, raw_abst = inspect_raw_block_health(raw_csv)
        blocos_status.update(raw_status)
        abstencoes.extend(raw_abst)

        ofertas_rows = load_ofertas_csv(raw_csv)
        ofertas_audit = audit_ofertas_rows(ofertas_rows)
        if ofertas_audit:
            blocos_status["Ofertas_Celular"] = (
                "DEGRADED/PARTIAL"
                if any(a.estado != "OK" for a in ofertas_audit.values())
                else "OK"
            )
            ofertas_linhas = {str(k): asdict(v) for k, v in ofertas_audit.items()}

    ag00 = fiscalizar(
        status_validadores=neg_report.status_validadores,
        blocos_status=blocos_status,
        leituras_especialistas=leituras_especialistas,
        abstencoes=abstencoes,
        divergencias=neg_report.divergencias,
    )

    return {
        "governanca": "UPEP",
        "tib3_alterado": False,
        "execucao_automatica_ordens": False,
        "layout_fingerprint": layout_info,
        "status_independentes": {
            "STATUS_VALIDADORES": ag00.status_validadores,
            "STATUS_AUDITORIA_ANALITICA": ag00.status_auditoria_analitica,
            "STATUS_FISCALIZACAO_GLOBAL": ag00.status_fiscalizacao_global,
        },
        "dedup_negocios": dedup_resumo,
        "integridade_negocios": asdict(neg_report),
        "blocos_status": blocos_status,
        "ofertas_auditoria_celular": ofertas_linhas,
        "agente_00": asdict(ag00),
    }


def write_audit_reports(payload: Dict[str, Any], out_dir: str) -> Dict[str, str]:
    """Salva relatórios JSON e TXT em diretório isolado do laboratório."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    json_path = target / "audit_report.json"
    txt_path = target / "audit_report.txt"

    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    st = payload["status_independentes"]
    ag00 = payload["agente_00"]
    dd = payload["dedup_negocios"]
    lp = payload.get("layout_fingerprint") or {}
    linhas = [
        "=== MARKET INTELLIGENCE — RELATÓRIO DE AUDITORIA (SOMENTE LEITURA) ===",
        f"Layout/Ativo:                {lp.get('estado', 'INDETERMINADO')} | {lp.get('layout_id', 'INDETERMINADO')} ({lp.get('ativo', 'INDETERMINADO')})",
        f"STATUS_VALIDADORES:          {st['STATUS_VALIDADORES']}",
        f"STATUS_AUDITORIA_ANALITICA:  {st['STATUS_AUDITORIA_ANALITICA']}",
        f"STATUS_FISCALIZACAO_GLOBAL:  {st['STATUS_FISCALIZACAO_GLOBAL']}",
        f"Negocios (in/unicos/dup):    {dd['total_entrada']}/{dd['total_unicos']}/{dd['duplicatas_removidas']}",
        f"Blocos liberados:            {', '.join(ag00['blocos_liberados']) or 'nenhum'}",
        f"Blocos em quarentena:        {', '.join(ag00['blocos_quarentena']) or 'nenhum'}",
        f"Falsos verdes:               {len(ag00['alertas_falso_verde'])}",
        f"Falsos bloqueios:            {len(ag00['alertas_falso_bloqueio'])}",
        f"Abstenções:                  {len(ag00['abstencoes'])}",
        f"Divergências:                {len(ag00['divergencias'])}",
    ]
    txt_path.write_text("\n".join(linhas) + "\n", encoding="utf-8")

    return {"json": str(json_path), "txt": str(txt_path)}
