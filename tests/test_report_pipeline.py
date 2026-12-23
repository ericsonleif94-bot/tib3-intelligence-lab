import tempfile
import unittest
from pathlib import Path

from src.report_pipeline import build_audit_payload, write_audit_reports


class TestReportPipeline(unittest.TestCase):
    def test_pipeline_gera_json_e_txt_com_quarentena_de_ofertas(self):
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            neg_csv = tpath / "negocios.csv"
            bar_csv = tpath / "barras.csv"
            raw_csv = tpath / "raw.csv"

            neg_csv.write_text(
                "Data_Hora_Captura;Col_A\n08/12/2026 12:10;10:02,2\n",
                encoding="utf-8",
            )
            bar_csv.write_text(
                "minuto,negocios,compra,venda,agressao_liquida\n2026-12-08 12:10,1,1,0,1\n",
                encoding="utf-8",
            )
            raw_csv.write_text(
                "Bloco;Linha_Origem;Col_A;Col_H\n"
                "Ofertas;18;10;RTD Pausado - Selecione uma das abas linkadas\n",
                encoding="utf-8",
            )

            payload = build_audit_payload(
                str(neg_csv),
                str(bar_csv),
                str(raw_csv),
                leituras_especialistas={"Ofertas_Celular": "ABSTENCAO_EXPLICITA"},
            )
            paths = write_audit_reports(payload, str(tpath / "out"))

            self.assertFalse(payload["tib3_alterado"])
            self.assertEqual(payload["status_independentes"]["STATUS_VALIDADORES"], "OK_AFTER_TS_NORM")
            self.assertEqual(payload["blocos_status"]["Ofertas_Celular"], "DEGRADED/PARTIAL")
            self.assertTrue(Path(paths["json"]).exists())
            self.assertTrue(Path(paths["txt"]).exists())


if __name__ == "__main__":
    unittest.main()
