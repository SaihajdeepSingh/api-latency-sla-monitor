from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import ClassVar, Union


def format_decimal(value: Decimal) -> str:
    if value.is_zero():
        return "0"
    result = format(value, "f")
    if "." in result:
        result = result.rstrip("0").rstrip(".")
    return result


@dataclass(frozen=True)
class Observation:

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
        return (self.date, self.rule_id)
