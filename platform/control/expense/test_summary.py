from datetime import date
import unittest
from summary import monthly

class SummaryTests(unittest.TestCase):
    def test_rollup(self):
        rows=[dict(day=date(2026,1,1),cents=125),dict(day=date(2026,1,19),cents=375),dict(day=date(2025,1,31),cents=15)]
        self.assertEqual(monthly(rows),{'2026-01':500,'2025-01':15})
