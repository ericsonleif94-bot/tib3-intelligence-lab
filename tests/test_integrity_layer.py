import unittest
from datetime import datetime
from src.integrity_layer import reconstruct_ts_evento


class TestIntegrityLayer(unittest.TestCase):
    def test_same_minute(self):
        dt = reconstruct_ts_evento("08/12/2026 12:10", "10:02,2")
        self.assertEqual(dt, datetime(2026, 12, 8, 12, 10, 2, 200_000))

    def test_previous_minute_crossover(self):
        dt = reconstruct_ts_evento("08/12/2026 12:10", "09:59,1")
        self.assertEqual(dt, datetime(2026, 12, 8, 12, 9, 59, 100_000))

    def test_hour_boundary_crossover(self):
        dt = reconstruct_ts_evento("08/12/2026 13:00", "59:59,7")
        self.assertEqual(dt, datetime(2026, 12, 8, 12, 59, 59, 700_000))

    def test_invalid_col_a_raises(self):
        with self.assertRaises(ValueError):
            reconstruct_ts_evento("08/12/2026 12:10", "invalid")


if __name__ == "__main__":
    unittest.main()
