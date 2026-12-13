"""Accounting regressions for P148 export diagnostics."""
import importlib.util
from decimal import Decimal
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location('p148_audit', Path(__file__).resolve().parents[1] / 'scripts/audit_p148_exports.py')
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


def fixture():
    return [('1', {'A': 'Deals'}),
            ('2', {'A': '2026.01.01 00:00:00', 'B': '1', 'D': 'balance', 'K': '10000', 'L': '10000'}),
            ('3', {'A': '2026.01.01 01:00:00', 'B': '2', 'C': 'BTCUSD', 'D': 'buy', 'E': 'in', 'F': '1', 'G': '100', 'H': '10', 'I': '-2', 'J': '0', 'K': '0', 'L': '9998', 'M': 'entry'}),
            ('4', {'A': '2026.01.01 02:00:00', 'B': '3', 'C': 'BTCUSD', 'D': 'sell', 'E': 'out', 'F': '0.5', 'G': '110', 'H': '11', 'I': '-1', 'J': '-0.5', 'K': '5', 'L': '10001.5'}),
            ('5', {'A': '2026.01.01 03:00:00', 'B': '4', 'C': 'BTCUSD', 'D': 'sell', 'E': 'out', 'F': '0.5', 'G': '120', 'H': '12', 'I': '-1', 'J': '-0.5', 'K': '10', 'L': '10010'})]


class AccountingTests(unittest.TestCase):
    def test_signed_costs_partial_volume_and_cashflow(self):
        ps, fills = AUDIT.reconstruct(fixture())
        self.assertEqual(fills, 3)
        self.assertEqual(len(ps), 1)
        self.assertEqual(ps[0]['net'], Decimal('10'))
        self.assertEqual(ps[0]['exit_legs'], 2)
        self.assertEqual(AUDIT.metrics(ps)['commission_usd'], -4)

    def test_open_position_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Open position'):
            AUDIT.reconstruct(fixture()[:-1])

    def test_wrong_side_exit_rejected(self):
        rows = fixture()
        rows[3][1]['D'] = 'buy'
        with self.assertRaisesRegex(ValueError, 'Unmatched'):
            AUDIT.reconstruct(rows)

    def test_duplicate_deal_rejected(self):
        rows = fixture()
        rows[-1][1]['B'] = '3'
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            AUDIT.reconstruct(rows)

    def test_inconsistent_balance_rejected(self):
        rows = fixture()
        rows[-1][1]['L'] = '10011'
        with self.assertRaisesRegex(ValueError, 'Balance mismatch'):
            AUDIT.reconstruct(rows)

    def test_excess_exit_volume_rejected(self):
        rows = fixture()
        rows[-1][1]['F'] = '0.6'
        with self.assertRaisesRegex(ValueError, 'excess exit'):
            AUDIT.reconstruct(rows)

    def test_raw_deal_formula_rejected(self):
        rows = fixture()
        rows[-1][1]['__formula_columns'] = ['K']
        with self.assertRaisesRegex(ValueError, 'Formula'):
            AUDIT.reconstruct(rows)

    def test_nonchronological_deals_rejected(self):
        rows = fixture()
        rows[-1][1]['A'] = '2026.01.01 00:00:00'
        with self.assertRaisesRegex(ValueError, 'Nonchronological'):
            AUDIT.reconstruct(rows)


if __name__ == '__main__':
    unittest.main()
