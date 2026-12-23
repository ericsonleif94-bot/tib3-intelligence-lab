"""Verifica integridade do último audit_report.json contra o CHECKPOINT."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

EXPECTED_HASH_RE = re.compile(r"\*\*SHA-256:\*\*\s*`([0-9a-f]{64})`")


def main() -> int:
    root = Path(__file__).resolve().parent
    checkpoint_path = root / "docs" / "CHECKPOINT_2026-12-22.md"
    report_path = root / "out_audit" / "audit_report.json"

    if not checkpoint_path.exists() or not report_path.exists():
        print("ERRO: checkpoint ou audit_report.json ausente.")
        return 1

    match = EXPECTED_HASH_RE.search(checkpoint_path.read_text(encoding="utf-8"))
    if not match:
        print("ERRO: SHA-256 não encontrado no checkpoint.")
        return 1

    expected_hash = match.group(1)
    actual_hash = hashlib.sha256(report_path.read_bytes()).hexdigest()
    payload = json.loads(report_path.read_text(encoding="utf-8"))

    if actual_hash != expected_hash:
        print(f"FALHA HASH: esperado={expected_hash} atual={actual_hash}")
        return 1

    if payload.get("tib3_alterado") is not False or payload.get("execucao_automatica_ordens") is not False:
        print("FALHA TRAVA: flags de segurança violadas.")
        return 1

    print(f"OK: SHA-256 verificado ({actual_hash}) | travas intactas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
