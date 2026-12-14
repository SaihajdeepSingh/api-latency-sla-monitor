import random
import unittest
from datetime import date
from decimal import Decimal

from monitor.engine import evaluate, format_alerts
from monitor.models import Observation, SlaBreachRule
from tests.reference import datasets, verify


class ReferenceTests(unittest.TestCase):
    def test_randomized_reference(self):
        counts = verify(300)
        self.assertEqual(set(counts), {'sla_breach','pct_spike','error_budget_burn','p95_volatility'})
        self.assertTrue(all(n > 0 for n in counts.values()))

    def test_metamorphic_invariants(self):
        rng = random.Random(428)
        for case, observations, rules in datasets(80, seed=1337):
            with self.subTest(case=case):
                expected = evaluate(observations, rules)
                rng.shuffle(observations)
                rng.shuffle(rules)
                self.assertEqual(format_alerts(evaluate(observations, rules)), format_alerts(expected))
                unrelated = Observation(date(2024,1,1), '/unrelated', Decimal(500), Decimal(1))
                unmatched = SlaBreachRule('unmatched', '/missing', Decimal(0), 1, 0)
                self.assertEqual(evaluate(observations+[unrelated], rules+[unmatched]), expected)
                individually = [a for r in rules for a in evaluate(observations, [r])]
                self.assertEqual(sorted(individually, key=lambda a: (a.date, a.rule_id)), expected)
                actual_dates = {(o.date,o.endpoint) for o in observations}
                configured = {(r.id,r.endpoint,r.type) for r in rules}
                for a in expected:
                    self.assertIn((a.date,a.endpoint), actual_dates)
                    self.assertIn((a.rule_id,a.endpoint,a.rule_type), configured)
                self.assertEqual(expected, sorted(expected, key=lambda a: (a.date,a.rule_id)))
