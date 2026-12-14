from datetime import timedelta
from fractions import Fraction

from monitor.models import (
    Alert,
    ErrorBudgetBurnRule,
    Observation,
    P95VolatilityRule,
    PctSpikeRule,
    Rule,
    SlaBreachRule,
)


def _window(series: list[Observation], end: int, size: int) -> list[Observation] | None:
    start = end - size + 1
    if start < 0 or (series[end].date - series[start].date).days != size - 1:
        return None
    return series[start : end + 1]


def _sla_breach(rule: SlaBreachRule, series: list[Observation], index: int) -> bool:
    window = _window(series, index, rule.consecutive_days)
    return window is not None and all(o.p95_ms > rule.max_ms for o in window)


def _pct_spike(rule: PctSpikeRule, series: list[Observation], index: int) -> bool:
    window = _window(series, index, rule.window_days + 1)
    if window is None:
        return False
    total = sum(Fraction(o.p95_ms) for o in window[:-1])
    if total == 0 or total < Fraction(rule.min_baseline_ms) * rule.window_days:
        return False
    growth = Fraction(window[-1].p95_ms) * rule.window_days - total
    return growth > 0 and growth * 100 >= Fraction(rule.increase_pct) * total


def _error_budget_burn(rule: ErrorBudgetBurnRule, series: list[Observation], index: int) -> bool:
    window = _window(series, index, rule.window_days)
    if window is None:
        return False
    total = sum(Fraction(o.error_rate) for o in window)
    return total > Fraction(rule.max_avg_error_rate) * rule.window_days


def _p95_volatility(rule: P95VolatilityRule, series: list[Observation], index: int) -> bool:
    window = _window(series, index, rule.window_days)
    if window is None:
        return False
    latencies = [o.p95_ms for o in window]
    return Fraction(max(latencies)) - Fraction(min(latencies)) > Fraction(rule.max_range_ms)


CONDITIONS = {
    SlaBreachRule: _sla_breach,
    PctSpikeRule: _pct_spike,
    ErrorBudgetBurnRule: _error_budget_burn,
    P95VolatilityRule: _p95_volatility,
}


def evaluate_rule(rule: Rule, series: list[Observation]) -> list[Alert]:
    condition = CONDITIONS[type(rule)]
    cooldown = rule.cooldown_days if isinstance(rule, SlaBreachRule) else 0
    alerts = []
    last_true = None
    last_fired = None
    for index, observation in enumerate(series):
        if not condition(rule, series, index):
            continue
        today = observation.date
        entered = last_true is None or today - last_true > timedelta(days=1)
        last_true = today
        if entered and (last_fired is None or (today - last_fired).days >= cooldown):
            alerts.append(Alert.from_rule(today, rule))
            last_fired = today
    return alerts


def evaluate(observations: list[Observation], rules: list[Rule]) -> list[Alert]:
    by_endpoint = {}
    for observation in sorted(observations, key=lambda o: o.date):
        by_endpoint.setdefault(observation.endpoint, []).append(observation)
    alerts = []
    for rule in rules:
        alerts.extend(evaluate_rule(rule, by_endpoint.get(rule.endpoint, [])))
    return sorted(alerts, key=lambda a: a.sort_key)


def format_alerts(alerts: list[Alert]) -> list[str]:
    id_width = max((len(a.rule_id) for a in alerts), default=0)
    endpoint_width = max((len(a.endpoint) for a in alerts), default=0)
    return [
        f"{a.date.isoformat()}  {a.rule_id:<{id_width}}  "
        f"{a.endpoint:<{endpoint_width}}  {a.description}"
        for a in alerts
    ]
