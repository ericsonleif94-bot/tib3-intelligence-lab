import unittest
from src.agent_00 import fiscalizar


class TestAgent00(unittest.TestCase):
    def test_detecta_falso_verde_em_bloco_degradado(self):
        rep = fiscalizar(
            status_validadores="DEGRADED/PARTIAL",
            blocos_status={"Negocios": "OK_AFTER_TS_NORM", "Ofertas": "DEGRADED/PARTIAL"},
            leituras_especialistas={"Ofertas": "ABSORCAO_COMPRADORA"},
        )
        self.assertEqual(len(rep.alertas_falso_verde), 1)
        self.assertEqual(rep.status_fiscalizacao_global, "BLOQUEADA")

    def test_detecta_falso_bloqueio_em_bloco_integro(self):
        rep = fiscalizar(
            status_validadores="DEGRADED/PARTIAL",
            blocos_status={"Negocios": "OK_AFTER_TS_NORM", "Ofertas": "DEGRADED/PARTIAL"},
            leituras_especialistas={"Negocios": "BLOQUEADO_GLOBAL"},
        )
        self.assertEqual(len(rep.alertas_falso_bloqueio), 1)
        self.assertEqual(rep.status_fiscalizacao_global, "BLOQUEADA")

    def test_preserva_tres_status_independentes(self):
        rep = fiscalizar(
            status_validadores="OK_AFTER_TS_NORM",
            blocos_status={"Negocios": "OK_AFTER_TS_NORM", "Ofertas": "DEGRADED/PARTIAL"},
            leituras_especialistas={"Ofertas": "ABSTENCAO_EXPLICITA"},
            abstencoes=["Ofertas em quarentena por RTD Pausado"],
        )
        self.assertEqual(rep.status_validadores, "OK_AFTER_TS_NORM")
        self.assertEqual(rep.status_auditoria_analitica, "APROVADO")
        self.assertEqual(rep.status_fiscalizacao_global, "PENDENTE")
        self.assertIn("Negocios", rep.blocos_liberados)
        self.assertIn("Ofertas", rep.blocos_quarentena)


if __name__ == "__main__":
    unittest.main()
