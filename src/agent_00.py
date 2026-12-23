"""Módulo 2 — AGENTE 00 (Intelligence Quality Guardian).

Ambiente paralelo / prova local isolada (não altera o TIB3 original).
Regras:
- Três avaliações independentes (sem votação, sem média, sem compensação).
- Sem autoauditoria e sem execução automática de ordens.
- Detecta falso verde (ex.: bloco degradado liberado) e falso bloqueio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Agent00Report:
    status_validadores: str
    status_auditoria_analitica: str
    status_fiscalizacao_global: str
    blocos_liberados: List[str] = field(default_factory=list)
    blocos_quarentena: List[str] = field(default_factory=list)
    abstencoes: List[str] = field(default_factory=list)
    divergencias: List[str] = field(default_factory=list)
    alertas_falso_verde: List[str] = field(default_factory=list)
    alertas_falso_bloqueio: List[str] = field(default_factory=list)


def fiscalizar(
    status_validadores: str,
    blocos_status: Dict[str, str],
    leituras_especialistas: Dict[str, str] | None = None,
    abstencoes: List[str] | None = None,
    divergencias: List[str] | None = None,
) -> Agent00Report:
    """Executa a fiscalização independente sem votação nem autoauditoria."""
    leituras = leituras_especialistas or {}
    abst = list(abstencoes or [])
    div = list(divergencias or [])

    liberados: List[str] = []
    quarentena: List[str] = []
    falsos_verdes: List[str] = []
    falsos_bloqueios: List[str] = []

    for bloco, st in blocos_status.items():
        if st in ("OK", "OK_AFTER_TS_NORM"):
            liberados.append(bloco)
        else:
            quarentena.append(bloco)

    # Detecção de falso verde: leitura emitida sobre bloco em quarentena/indisponível
    for bloco, leitura in leituras.items():
        st = blocos_status.get(bloco, "INDISPONIVEL")
        if st not in ("OK", "OK_AFTER_TS_NORM") and leitura != "ABSTENCAO_EXPLICITA":
            falsos_verdes.append(
                f"FALSO_VERDE: leitura '{leitura}' emitida sobre '{bloco}' (status={st})."
            )

    # Detecção de falso bloqueio: bloquear tudo quando há bloco íntegro disponível
    if status_validadores in ("DRIFT/STALE", "FALHA_DADOS", "DEGRADED/PARTIAL") and liberados:
        for bloco in liberados:
            if leituras.get(bloco) == "BLOQUEADO_GLOBAL":
                falsos_bloqueios.append(
                    f"FALSO_BLOQUEIO: '{bloco}' está íntegro ({blocos_status[bloco]}), "
                    f"mas foi bloqueado por falha em outro bloco."
                )

    if falsos_verdes or falsos_bloqueios or div:
        status_aud = "DIVERGENTE" if div else "BLOQUEADO"
        status_glob = "BLOQUEADA"
    elif status_validadores in ("OK", "OK_AFTER_TS_NORM"):
        status_aud = "APROVADO"
        status_glob = "PENDENTE"
    else:
        status_aud = "ABSTENCAO_EXPLICITA"
        status_glob = "INCONCLUSIVA"

    return Agent00Report(
        status_validadores=status_validadores,
        status_auditoria_analitica=status_aud,
        status_fiscalizacao_global=status_glob,
        blocos_liberados=liberados,
        blocos_quarentena=quarentena,
        abstencoes=abst,
        divergencias=div,
        alertas_falso_verde=falsos_verdes,
        alertas_falso_bloqueio=falsos_bloqueios,
    )
