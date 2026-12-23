import unittest
from src.layout_guard import check_stale_drift, detect_layout_fingerprint, resolve_layout_neutral


class TestLayoutGuard(unittest.TestCase):
    def test_detecta_layout_0812_ibov(self):
        fp = detect_layout_fingerprint(168000.0, ("C", "D", "E", "F", "I", "J", "K", "L"))
        self.assertEqual(fp.layout_id, "0812_IBOV")
        self.assertEqual(fp.ativo, "IBOV")

    def test_bloqueia_escala_desconhecida(self):
        with self.assertRaises(ValueError):
            detect_layout_fingerprint(5671.0, ("C", "D", "E", "F"))

    def test_resolucao_neutra_sem_preco_retorna_indeterminado(self):
        res = resolve_layout_neutral(preco_referencia=None, colunas_presentes=None)
        self.assertEqual(res.estado, "INDETERMINADO")
        self.assertIsNone(res.fingerprint)

    def test_stale_drift_acima_de_1_min(self):
        stale, motivo = check_stale_drift(2.5)
        self.assertTrue(stale)
        self.assertIn("STALE-DRIFT", motivo)


if __name__ == "__main__":
    unittest.main()
