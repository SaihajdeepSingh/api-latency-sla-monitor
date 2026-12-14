import dataclasses
import unittest
from datetime import date
from decimal import Decimal

from monitor.models import (
    RULE_CLASSES,
    Alert,
    ErrorBudgetBurnRule,
    Observation,
    P95VolatilityRule,
    PctSpikeRule,
    SlaBreachRule,
    format_decimal,
)

D = Decimal

SLA = SlaBreachRule("1", "/v1/payments", D("300"), 2, 3)
SPIKE = PctSpikeRule("2", "/v1/orders", 5, D("25"), D("200"))
BURN = ErrorBudgetBurnRule("3", "/v1/payments", 7, D("0.015"))
VOLATILITY = P95VolatilityRule("4", "/v1/orders", 4, D("120"))


class FormatDecimalTests(unittest.TestCase):
    def test_integers_have_no_decimal_point(self):
        self.assertEqual(format_decimal(D("300")), "300")

    def test_trailing_zeros_are_dropped(self):
        self.assertEqual(format_decimal(D("300.0")), "300")
        self.assertEqual(format_decimal(D("0.0150")), "0.015")

    def test_never_uses_exponent_notation(self):
        self.assertEqual(format_decimal(D("1E+2")), "100")
        self.assertEqual(format_decimal(D("0.00001")), "0.00001")

    def test_fraction_is_exact(self):
        self.assertEqual(format_decimal(D("0.015")), "0.015")


    def test_high_precision_is_not_rounded(self):
        for text in (
            "0.015000000000000000000000000001",
            "300.00000000000000000000000000000001",
            "1234567890123456789012345678901",
        ):
            with self.subTest(text=text):
                self.assertEqual(format_decimal(D(text)), text)

    def test_zero_forms_render_as_zero(self):
        for text in ("0", "-0", "0.000", "0E+5"):
            with self.subTest(text=text):
                self.assertEqual(format_decimal(D(text)), "0")


class RuleDescriptionTests(unittest.TestCase):
    def test_descriptions_match_the_problem_statement_examples(self):
        self.assertEqual(SLA.describe(), "sla_breach > 300ms (2d)")
        self.assertEqual(SPIKE.describe(), "pct_spike >= 25% (5d)")
        self.assertEqual(BURN.describe(), "error_budget_burn > 0.015 (7d)")
        self.assertEqual(VOLATILITY.describe(), "p95_volatility > 120ms (4d)")

    def test_descriptions_come_from_configuration_not_constants(self):
        self.assertEqual(
            SlaBreachRule("9", "/x", D("450.5"), 4, 0).describe(),
            "sla_breach > 450.5ms (4d)",
        )
        self.assertEqual(
            PctSpikeRule("9", "/x", 3, D("12.5"), D("0")).describe(),
            "pct_spike >= 12.5% (3d)",
        )
        self.assertEqual(
            ErrorBudgetBurnRule("9", "/x", 10, D("0.2")).describe(),
            "error_budget_burn > 0.2 (10d)",
        )
        self.assertEqual(
            P95VolatilityRule("9", "/x", 2, D("5")).describe(),
            "p95_volatility > 5ms (2d)",
        )

    def test_description_does_not_depend_on_endpoint_or_id(self):
        other = SlaBreachRule("zzz", "/other", D("300"), 2, 3)
        self.assertEqual(other.describe(), SLA.describe())


class RuleRegistryTests(unittest.TestCase):
    def test_registry_has_exactly_the_four_supported_types(self):
        self.assertEqual(
            set(RULE_CLASSES),
            {"sla_breach", "pct_spike", "error_budget_burn", "p95_volatility"},
        )

    def test_registry_key_matches_each_class_type_name(self):
        for name, cls in RULE_CLASSES.items():
            self.assertEqual(cls.type, name)

    def test_type_is_class_level_not_a_constructor_field(self):
        for cls in RULE_CLASSES.values():
            self.assertNotIn("type", [f.name for f in dataclasses.fields(cls)])


class ObservationTests(unittest.TestCase):
    def test_decimal_text_is_preserved_exactly(self):
        obs = Observation(date(2026, 9, 1), "/v1/payments", D("180"), D("0.004"))
        self.assertEqual(obs.error_rate, D("0.004"))
        self.assertEqual(str(obs.error_rate), "0.004")

    def test_models_are_immutable(self):
        obs = Observation(date(2026, 9, 1), "/v1/payments", D("180"), D("0.004"))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            obs.p95_ms = D("1")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            SLA.max_ms = D("1")

    def test_dates_compare_as_calendar_dates_not_strings(self):
        self.assertLess(date(2026, 9, 9), date(2026, 9, 10))


class AlertTests(unittest.TestCase):
    def test_from_rule_copies_rule_fields(self):
        alert = Alert.from_rule(date(2026, 9, 3), SLA)
        self.assertEqual(alert.date, date(2026, 9, 3))
        self.assertEqual(alert.rule_id, "1")
        self.assertEqual(alert.endpoint, "/v1/payments")
        self.assertEqual(alert.rule_type, "sla_breach")
        self.assertEqual(alert.description, "sla_breach > 300ms (2d)")

    def test_sort_by_date_then_rule_id(self):
        a = Alert.from_rule(date(2026, 9, 7), BURN)
        b = Alert.from_rule(date(2026, 9, 3), SLA)
        c = Alert.from_rule(date(2026, 9, 3), VOLATILITY)
        self.assertEqual(sorted([a, c, b], key=lambda x: x.sort_key), [b, c, a])

    def test_same_date_orders_by_rule_id_not_endpoint(self):
        early_id = Alert.from_rule(date(2026, 9, 3), SPIKE)
        late_id = Alert.from_rule(date(2026, 9, 3), BURN)
        self.assertLess(early_id.sort_key, late_id.sort_key)

    def test_rule_ids_sort_as_strings(self):
        ten = Alert.from_rule(date(2026, 9, 3), SlaBreachRule("10", "/x", D("1"), 1, 0))
        two = Alert.from_rule(date(2026, 9, 3), SlaBreachRule("2", "/x", D("1"), 1, 0))
        self.assertLess(ten.sort_key, two.sort_key)


if __name__ == "__main__":
    unittest.main()
