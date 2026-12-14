"""Plain data models shared by the loaders, validation and alert engine.

The models do not validate anything. Validation happens in
``monitor/validation.py`` (called from the loaders) so that every invalid
input is rejected before any rule is evaluated.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import ClassVar, Union


def format_decimal(value: Decimal) -> str:
    """Render a Decimal without exponent or trailing zeros: 300.0 -> '300'."""
    return format(value.normalize(), "f")


@dataclass(frozen=True)
class Observation:
    """One telemetry row: one endpoint on one calendar day."""

    date: date
    endpoint: str
    p95_ms: Decimal
    error_rate: Decimal


@dataclass(frozen=True)
class SlaBreachRule:
    id: str
    endpoint: str
    max_ms: Decimal
    consecutive_days: int
    cooldown_days: int
    type: ClassVar[str] = "sla_breach"

    def describe(self) -> str:
        return (
            f"{self.type} > {format_decimal(self.max_ms)}ms "
            f"({self.consecutive_days}d)"
        )


@dataclass(frozen=True)
class PctSpikeRule:
    id: str
    endpoint: str
    window_days: int
    increase_pct: Decimal
    min_baseline_ms: Decimal
    type: ClassVar[str] = "pct_spike"

    def describe(self) -> str:
        return (
            f"{self.type} >= {format_decimal(self.increase_pct)}% "
            f"({self.window_days}d)"
        )


@dataclass(frozen=True)
class ErrorBudgetBurnRule:
    id: str
    endpoint: str
    window_days: int
    max_avg_error_rate: Decimal
    type: ClassVar[str] = "error_budget_burn"

    def describe(self) -> str:
        return (
            f"{self.type} > {format_decimal(self.max_avg_error_rate)} "
            f"({self.window_days}d)"
        )


@dataclass(frozen=True)
class P95VolatilityRule:
    id: str
    endpoint: str
    window_days: int
    max_range_ms: Decimal
    type: ClassVar[str] = "p95_volatility"

    def describe(self) -> str:
        return (
            f"{self.type} > {format_decimal(self.max_range_ms)}ms "
            f"({self.window_days}d)"
        )


Rule = Union[SlaBreachRule, PctSpikeRule, ErrorBudgetBurnRule, P95VolatilityRule]

# Maps the "type" string in rules.json to its model class (used by the loader).
RULE_CLASSES = {
    cls.type: cls
    for cls in (
        SlaBreachRule,
        PctSpikeRule,
        ErrorBudgetBurnRule,
        P95VolatilityRule,
    )
}


@dataclass(frozen=True)
class Alert:
    """An alert that fired for one rule on one day."""

    date: date
    rule_id: str
    endpoint: str
    rule_type: str
    description: str

    @classmethod
    def from_rule(cls, day: date, rule: Rule) -> "Alert":
        return cls(day, rule.id, rule.endpoint, rule.type, rule.describe())

    @property
    def sort_key(self) -> tuple:
        """Output order: by date, then by rule id (lexicographic string)."""
        return (self.date, self.rule_id)
