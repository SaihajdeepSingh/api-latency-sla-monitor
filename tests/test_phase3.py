"""Regression tests for the final audit; no external dependencies."""
import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D, localcontext
from pathlib import Path

from monitor.engine import evaluate
from monitor.loaders import load_rules, load_telemetry
from monitor.models import (Observation, SlaBreachRule, PctSpikeRule,
                            ErrorBudgetBurnRule, P95VolatilityRule)
from monitor.validation import InputError
from tests.test_loading import HEADER, SLA, load
from tests import test_cli
from tests.test_cli import run_cli, GOOD_CSV, GOOD_RULES


class InputRegressions(unittest.TestCase):
    def test_csv_endpoint_controls_rejected_before_trim(self):
        for value in ('/a\n', '\t/a', '/a\r', '/a\t', '/a\x00b', '/a\x7f', '/a\u00a0'):
            with self.subTest(value=repr(value)), self.assertRaises(InputError):
                load(load_telemetry, HEADER + f'2026-01-01,"{value}",1,0\n')

    def test_json_identifier_controls_rejected_before_trim(self):
        for field in ('id', 'endpoint'):
            for value in ('\t/a', '/a\n', '/a\x00b', '/a\r', '/a\u00a0', '/a\ud800'):
                with self.subTest(field=field, value=repr(value)), self.assertRaises(InputError):
                    load(load_rules, json.dumps([dict(SLA, **{field: value})]))

    def test_quoted_endpoints_and_spaces(self):
        for newline in ('\r\n', '\n'):
            with self.subTest(newline=repr(newline)):
                text = HEADER + '2026-01-01," /सेवा,""a"" ",1,0\n'
                (row,) = load(load_telemetry, text.replace('\n', newline))
                self.assertEqual(row.endpoint, '/सेवा,"a"')
                (rule,) = load(load_rules, json.dumps([dict(SLA, id=' x ', endpoint=' /सेवा,"a" ')]))
                self.assertEqual((rule.id, rule.endpoint), ('x', row.endpoint))

    def test_csv_dialect_boundary(self):
        # Python's strict reader accepts bare quotes inside unquoted fields.
        # Retain this documented dialect behavior, reject malformed quoted fields.
        (row,) = load(load_telemetry, HEADER + '2026-01-01,/a"b,1,0\n')
        self.assertEqual(row.endpoint, '/a"b')
        with self.assertRaises(InputError):
            load(load_telemetry, HEADER + '2026-01-01,"/a"b,1,0\n')

    def test_numeric_size_and_zero(self):
        for number in ('1e1000', '1e-1000', '-0e9999999'):
            with self.subTest(number=number):
                (row,) = load(load_telemetry, HEADER + f'2026-01-01,/a,{number},-0\n')
                self.assertEqual(row.p95_ms, D(number))
                self.assertEqual(row.error_rate, 0)
        for number in ('1e1001', '1e-1001', '-Infinity'):
            with self.subTest(number=number), self.assertRaises(InputError):
                load(load_telemetry, HEADER + f'2026-01-01,/a,{number},0\n')
            with self.subTest(json_number=number), self.assertRaises(InputError):
                load(load_rules, json.dumps([SLA]).replace('300', number))

    def test_invalid_utf8_rules_and_directory(self):
        with self.assertRaises(InputError):
            load(load_rules, b'\xff')
        with tempfile.TemporaryDirectory() as folder:
            for loader in (load_rules, load_telemetry):
                with self.subTest(loader=loader.__name__), self.assertRaises(InputError):
                    loader(Path(folder))

    def test_cli_control_failure_has_no_partial_stdout(self):
        result = test_cli.CliFileTests().run_with(GOOD_CSV + '2026-01-02,"/a\n",500,0\n', GOOD_RULES)
        self.assertEqual((result.returncode, result.stdout), (1, ''))
        self.assertIn('control', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_cli_relative_repeated_and_directory(self):
        args = ('examples/demo_telemetry.csv', 'examples/rules.json')
        first, second = run_cli(*args), run_cli(*args)
        self.assertEqual((first.returncode, first.stderr), (0, ''))
        self.assertEqual(first.stdout, second.stdout)
        result = run_cli('examples', args[1])
        self.assertEqual((result.returncode, result.stdout), (1, ''))
        self.assertTrue(result.stderr.startswith('error: '))


class TemporalAndNumericRegressions(unittest.TestCase):
    def test_calendar_extremes_and_huge_windows(self):
        observations = [Observation(d, '/a', D(v), D('.9')) for d, v in (
            (date.max, '5'), (date.min, '1'), (date(9999, 12, 30), '2'), (date(1, 1, 2), '5'))]
        for n in (2, 10**100):
            rules = [SlaBreachRule('s', '/a', D(0), n, 0),
                     PctSpikeRule('p', '/a', n-1, D(50), D(0)),
                     ErrorBudgetBurnRule('b', '/a', n, D('.5')),
                     P95VolatilityRule('v', '/a', n, D(1))]
            result = [(a.date, a.rule_id) for a in evaluate(observations, rules)]
            expected = [(d, rid) for d in (date(1,1,2), date.max) for rid in ('b','p','s','v')] if n == 2 else []
            self.assertEqual(result, expected)

    def test_precision_independent_of_decimal_context(self):
        from tests.test_engine import series, spike, days, burn, rates, volatility
        with localcontext() as ctx:
            ctx.prec = 2
            self.assertEqual(days(spike(pct='50'), series([1, 1, 2, 2])), [4])
            self.assertEqual(days(spike(pct='50'), series([1, 1, 2, '1.999999999999999999999999999999999999'])), [])
            self.assertEqual(days(burn(2, '0.015'), rates(['0.01', '0.02000000000000000000000000000001'])), [2])
            self.assertEqual(days(volatility(2, '100'), series(['1e-1000', '100'])), [])
            self.assertEqual(days(volatility(2, '0'), series(['1e1000', '2e1000'])), [2])

    def test_rolling_extrema_expire_in_both_directions(self):
        from tests.test_engine import series, volatility, days
        for values in ([0, 10, 10, 10, 0], [10, 0, 0, 0, 10]):
            self.assertEqual(days(volatility(3, '5'), series(values)), [3, 5])
