import unittest
from src.dedup_negocios import deduplicate_negocios


class TestDedupNegocios(unittest.TestCase):
    def test_remove_duplicata_mesmo_com_linha_origem_diferente(self):
        rows = [
            ({"Linha_Origem": "17", "Preco": "168000", "Qtde": "5", "Agressor": "C"}, "2026-12-08T12:09:58.500000"),
            ({"Linha_Origem": "24", "Preco": "168000", "Qtde": "5", "Agressor": "C"}, "2026-12-08T12:09:58.500000"),
            ({"Linha_Origem": "25", "Preco": "168005", "Qtde": "5", "Agressor": "V"}, "2026-12-08T12:09:59.100000"),
        ]
        res = deduplicate_negocios([(r, ts) for r, ts in rows])
        self.assertEqual(res.total_entrada, 3)
        self.assertEqual(res.total_unicos, 2)
        self.assertEqual(res.duplicatas_removidas, 1)


if __name__ == "__main__":
    unittest.main()
