import random
import unittest
from datetime import date, timedelta
from decimal import Decimal

from monitor.engine import evaluate, format_alerts
from monitor.models import (
    ErrorBudgetBurnRule,
    Observation,
    P95VolatilityRule,
    PctSpikeRule,
    SlaBreachRule,
)

D = Decimal
START = date(2026, 1, 1)


def series(values, endpoint="/a", start=START):
    result = []
    for offset, value in enumerate(values):
        if value is not None:
            day = start + timedelta(days=offset)
            result.append(Observation(day, endpoint, D(str(value)), D("0")))
    return result


def rates(values):
    return [
        Observation(o.date, o.endpoint, D("0"), o.p95_ms) for o in series(values)
    ]


def days(rule, observations):
    return [(a.date - START).days + 1 for a in evaluate(observations, [rule])]


def sla(consecutive=1, cooldown=0, limit="300", rule_id="1"):
    return SlaBreachRule(rule_id, "/a", D(limit), consecutive, cooldown)


def spike(window=3, pct="25", minimum="0"):
    return PctSpikeRule("2", "/a", window, D(pct), D(minimum))


def burn(window=3, limit="0.02"):
    return ErrorBudgetBurnRule("3", "/a", window, D(limit))


def volatility(window=3, limit="100"):
    return P95VolatilityRule("4", "/a", window, D(limit))


class Table(unittest.TestCase):
    def check(self, data, cases):
        for name, rule, values, expected in cases:
            with self.subTest(name):
                self.assertEqual(days(rule, data(values)), expected)


class SlaBreachTests(Table):
    def test_thresholds_and_consecutive_days(self):
        self.check(series, [
            ("equal is not a breach", sla(), [300, 300], []),
            ("just above and below", sla(), ["299.99999999999999999999999999999", "300.00000000000000000000000000001"], [2]),
            ("fires on nth day only", sla(3), [301, 301, 301, 301, 301], [3]),
            ("too few days", sla(3), [301, 301], []),
            ("interrupted by recovery", sla(2), [301, 300, 301, 301], [4]),
            ("interrupted by missing date", sla(2), [301, None, 301, 301], [4]),
            ("recovery and re-entry", sla(2), [301, 301, 100, 301, 301], [2, 5]),
        ])

    def test_cooldown(self):
        pattern = [301, 100, 100, 301]
        self.check(series, [
            ("one day short", sla(cooldown=4), pattern, [1]),
            ("exactly elapsed", sla(cooldown=3), pattern, [1, 4]),
            ("exceeded", sla(cooldown=2), pattern, [1, 4]),
            ("zero", sla(cooldown=0), [301, 100, 301], [1, 3]),
            ("suppressed episode never fires midway", sla(cooldown=4), [301, 100, 301, 301, 301, 301, 301], [1]),
            ("measured from last actual alert", sla(cooldown=4), [301, 100, 301, 100, 301], [1, 5]),
            ("cooldown restarts at each alert", sla(cooldown=4), [301, 100, 100, 100, 301, 100, 301], [1, 5]),
            ("calendar days across a gap", sla(cooldown=10), [301] + [None] * 9 + [301], [1, 11]),
        ])

    def test_rules_keep_independent_state(self):
        rules = [sla(cooldown=30, rule_id="a"), sla(cooldown=0, rule_id="b")]
        alerts = evaluate(series([301, 100, 301]), rules)
        self.assertEqual(
            [(a.date.day, a.rule_id) for a in alerts], [(1, "a"), (1, "b"), (3, "b")]
        )


class PctSpikeTests(Table):
    def test_boundaries(self):
        self.check(series, [
            ("needs n+1 days", spike(), [100, 100, 500], []),
            ("first complete window", spike(), [100, 100, 100, 125], [4]),
            ("just below", spike(), [100, 100, 100, "124.99999999999999999999999999999"], []),
            ("today excluded from baseline", spike(minimum="100"), [100, 100, 100, 130], [4]),
            ("baseline equals minimum", spike(minimum="100"), [100, 100, 100, 200], [4]),
            ("baseline below minimum", spike(minimum="100.0000000000000000000000000001"), [100, 100, 100, 200], []),
            ("zero baseline", spike(), [0, 0, 0, 500], []),
            ("zero pct unchanged", spike(pct="0"), [100, 100, 100, 100], []),
            ("zero pct increased", spike(pct="0"), [100, 100, 100, "100.01"], [4]),
            ("repeating mean just above", spike(), [1, 1, 2, "1.6666666666666666666666666666666666666667"], [4]),
            ("repeating mean just below", spike(), [1, 1, 2, "1.6666666666666666666666666666666666666666"], []),
            ("repeating mean exact equality at 50%", spike(pct="50"), [1, 1, 2, 2], [4]),
            ("repeating mean just below at 50%", spike(pct="50"), [1, 1, 2, "1.99999999999999999999999999999999999999"], []),
            ("window of one", spike(1), [100, 125, 126], [2]),
        ])

    def test_episodes(self):
        self.check(series, [
            ("continuous alerts once", spike(1), [100, 200, 400, 800], [2]),
            ("re-entry", spike(1), [100, 200, 200, 400], [2, 4]),
            ("moving baseline", spike(2), [100, 100, 200, 200], [3]),
            ("gap invalidates", spike(2), [100, 100, None, 200, 200, 400], [6]),
        ])


class ErrorBudgetTests(Table):
    def test_behaviour(self):
        self.check(rates, [
            ("equal is not crossing", burn(), ["0.01", "0.02", "0.03"], []),
            ("marginally above", burn(), ["0.01", "0.02", "0.0300000000000000000000000000001"], [3]),
            ("incomplete window", burn(), ["1", "1"], []),
            ("oldest leaves window", burn(), ["0.07", 0, 0, 0, 0, "0.07"], [3, 6]),
            ("continuous", burn(), ["0.5"] * 6, [3]),
            ("gap starts a new episode", burn(1), ["0.5", None, "0.5"], [1, 3]),
            ("repeating mean", burn(3, "0.3333333333333333333333333333333333"), [0, 0, 1], [3]),
            ("very small", burn(1, "0"), [0, "1E-40"], [2]),
        ])


class VolatilityTests(Table):
    def test_behaviour(self):
        self.check(series, [
            ("equal range", volatility(), [100, 200, 150], []),
            ("just above", volatility(), [100, "200.00000000000000000000000000001", 150], [3]),
            ("incomplete", volatility(), [0, 500], []),
            ("today included", volatility(), [100, 100, 300], [3]),
            ("oldest leaves and re-entry", volatility(), [500, 100, 100, 100, 100, 500], [3, 6]),
            ("continuous", volatility(2), [0, 500, 0, 500], [2]),
            ("window of one is zero", volatility(1, "0"), [0, 500], []),
            ("gap", volatility(2), [0, None, 500, 500], []),
            ("huge window", volatility(10 ** 12), [0, 500], []),
        ])


class CombinedTests(unittest.TestCase):
    def setUp(self):
        self.data = series([301, 100, 301], "/a") + series([301, 301, 301], "/b")
        self.rules = [
            sla(rule_id="2"),
            sla(rule_id="10"),
            SlaBreachRule("b", "/b", D("300"), 1, 0),
            SlaBreachRule("none", "/unmatched", D("1"), 1, 0),
        ]

    def test_order_and_independence_from_input_order(self):
        expected = [(1, "10"), (1, "2"), (1, "b"), (3, "10"), (3, "2")]
        shuffler = random.Random(1)
        for _ in range(5):
            shuffler.shuffle(self.data)
            shuffler.shuffle(self.rules)
            alerts = evaluate(self.data, self.rules)
            self.assertEqual([(a.date.day, a.rule_id) for a in alerts], expected)

    def test_columns_are_padded(self):
        lines = format_alerts(evaluate(self.data, self.rules))
        self.assertEqual(lines[1], "2026-01-01  2   /a  sla_breach > 300ms (1d)")

    def test_calendar_boundaries(self):
        for start in (date(2026, 1, 31), date(2026, 12, 31), date(2028, 2, 28), date(2028, 2, 29)):
            with self.subTest(start=start):
                alerts = evaluate(series([301, 301], start=start), [sla(2)])
                self.assertEqual([a.date for a in alerts], [start + timedelta(days=1)])


if __name__ == "__main__":
    unittest.main()
