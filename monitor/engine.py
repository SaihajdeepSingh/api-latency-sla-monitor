from collections import deque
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


def _adjacent(previous, today):
    return previous is not None and (today - previous).days == 1


def _sla_breach(rule: SlaBreachRule, series: list[Observation]):
    """A gap or a healthy day breaks the consecutive-day run."""
    run = 0
    previous = None
    for observation in series:
        if not _adjacent(previous, observation.date):
            run = 0
        run = run + 1 if observation.p95_ms > rule.max_ms else 0
        previous = observation.date
        yield run >= rule.consecutive_days


def _rolling_totals(series, size, attribute):
    """Yield exact inclusive sums only for full, gap-free calendar windows.

    Store only observed values; an enormous configured window allocates no
    memory upfront. Each value enters and leaves the queue at most once.
    """
    values = deque()
    total = Fraction(0)
    previous = None
    for observation in series:
        if not _adjacent(previous, observation.date):
            values.clear()
            total = Fraction(0)
        previous = observation.date
        value = Fraction(getattr(observation, attribute))
        values.append(value)
        total += value
        if len(values) > size:
            total -= values.popleft()
        yield total if len(values) == size else None


def _pct_spike(rule: PctSpikeRule, series: list[Observation]):
    n = rule.window_days
    minimum = Fraction(rule.min_baseline_ms) * n
    increase = Fraction(rule.increase_pct)
    for observation, inclusive in zip(series, _rolling_totals(series, n + 1, "p95_ms")):
        if inclusive is None:
            yield False
            continue
        today = Fraction(observation.p95_ms)
        total = inclusive - today  # today's value is not part of its baseline
        growth = today * n - total
        # Cross-multiply rather than rounding a potentially repeating mean.
        yield total > 0 and total >= minimum and growth > 0 and growth * 100 >= increase * total


def _error_budget_burn(rule: ErrorBudgetBurnRule, series: list[Observation]):
    limit = Fraction(rule.max_avg_error_rate) * rule.window_days
    for total in _rolling_totals(series, rule.window_days, "error_rate"):
        yield total is not None and total > limit


def _p95_volatility(rule: P95VolatilityRule, series: list[Observation]):
    """Monotonic queues retain only candidates for the rolling min and max.

    Each index is appended and removed at most once per queue. Expire by
    index within a contiguous run; clear both queues at a calendar gap.
    """
    lows, highs = deque(), deque()
    n = rule.window_days
    limit = Fraction(rule.max_range_ms)
    run = 0
    previous = None
    for index, observation in enumerate(series):
        if not _adjacent(previous, observation.date):
            lows.clear()
            highs.clear()
            run = 0
        previous = observation.date
        run += 1
        value = observation.p95_ms
        for queue in (lows, highs):
            while queue and queue[0][0] <= index - n:
                queue.popleft()
        while lows and lows[-1][1] >= value:
            lows.pop()
        while highs and highs[-1][1] <= value:
            highs.pop()
        lows.append((index, value))
        highs.append((index, value))
        yield run >= n and Fraction(highs[0][1]) - Fraction(lows[0][1]) > limit


CONDITIONS = {
    SlaBreachRule: _sla_breach,
    PctSpikeRule: _pct_spike,
    ErrorBudgetBurnRule: _error_budget_burn,
    P95VolatilityRule: _p95_volatility,
}


def evaluate_rule(rule: Rule, series: list[Observation]) -> list[Alert]:
    """Track entry and last actual alert independently for each rule."""
    conditions = CONDITIONS[type(rule)](rule, series)
    cooldown = rule.cooldown_days if isinstance(rule, SlaBreachRule) else 0
    alerts = []
    last_true = None
    last_fired = None
    for observation, qualifies in zip(series, conditions):
        if not qualifies:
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
