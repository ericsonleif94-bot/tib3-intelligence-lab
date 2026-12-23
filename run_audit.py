import hashlib
import json
from pathlib import Path
from src.report_pipeline import build_audit_payload, write_audit_reports

data_dir = Path("data_readonly")
neg_files = sorted(data_dir.glob("*negocios*.csv"))
bar_files = sorted(data_dir.glob("*barras*.csv"))
raw_files = sorted(list(data_dir.glob("*raw*.csv")) + list(data_dir.glob("*ofertas*.csv")))

if not neg_files or not bar_files:
    raise SystemExit(
        f"Arquivos não encontrados em {data_dir.resolve()} "
        f"(negocios={len(neg_files)}, barras={len(bar_files)})"
    )

payload = build_audit_payload(
    str(neg_files[0]),
    str(bar_files[0]),
    str(raw_files[0]) if raw_files else None,
    leituras_especialistas={"Ofertas_Celular": "ABSTENCAO_EXPLICITA"},
    preco_referencia=None,
    colunas_presentes=None,
)
paths = write_audit_reports(payload, "out_audit")
sha256 = hashlib.sha256(Path(paths["json"]).read_bytes()).hexdigest()

data = json.loads(Path(paths["json"]).read_text(encoding="utf-8"))
print("JSON:", paths["json"])
print("SHA256_JSON:", sha256)
print("tib3_alterado:", data["tib3_alterado"], "| exec_auto:", data["execucao_automatica_ordens"])
print("layout_fingerprint:", data["layout_fingerprint"])
print(Path(paths["txt"]).read_text(encoding="utf-8"))
