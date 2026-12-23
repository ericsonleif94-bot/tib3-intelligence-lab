# CHECKPOINT — 22/12/2026

**Ambiente:** `tib3_intelligence_lab` (paralelo, somente leitura)
**Governança:** UPEP (preservação integral do TIB3)

## Travas de Segurança
- `tib3_alterado`: `False`
- `execucao_automatica_ordens`: `False`

## Suíte e Módulos
- **Testes:** 13/13 OK
- `src/integrity_layer.py`
- `src/agent_00.py`
- `src/ofertas_cell_audit.py`
- `src/layout_guard.py` (resolução neutra por evidência + `INDETERMINADO` explícito)
- `src/dedup_negocios.py` (chave SHA-256 sem `Linha_Origem`)
- `src/report_pipeline.py`

## Último Relatório (`out_audit/audit_report.json`)
- **SHA-256:** `e9ab446f73977bad7eb5559abb781781e60437508aca98f25b148f465b2a648f`
- **Layout/Ativo:** `IDENTIFICADO | 0812_IBOV (IBOV)` (via `inspect_csv_layout_neutral`)
- `STATUS_VALIDADORES`: `OK_AFTER_TS_NORM`
- `STATUS_AUDITORIA_ANALITICA`: `APROVADO`
- `STATUS_FISCALIZACAO_GLOBAL`: `PENDENTE`
- **Negocios (in/unicos/dup):** `1/1/0`
- **Blocos liberados:** `Negocios`, `barras-1min`
- **Blocos em quarentena:** `Ofertas`, `Ofertas_Celular` (`DEGRADED/PARTIAL`)
- **Falsos verdes:** `0` | **Falsos bloqueios:** `0` | **Abstenções:** `1` | **Divergências:** `0`
