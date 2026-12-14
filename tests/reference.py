"""Slow, independent test oracle: look up explicit calendar dates, not queues."""
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction as F
import random

from monitor.models import (Observation, SlaBreachRule, PctSpikeRule,
                            ErrorBudgetBurnRule, P95VolatilityRule)


def decimal_text(value):
    # Format independently from the production model, without Decimal arithmetic.
    text = f'{value:f}'
    return '0' if value == 0 else text.rstrip('0').rstrip('.') if '.' in text else text


def reference(observations, rules):
    table = {(o.endpoint, o.date.toordinal()): (F(o.p95_ms), F(o.error_rate))
             for o in observations}
    result = []
    for rule in rules:
        dates = sorted(d for ep, d in table if ep == rule.endpoint)
        # Directly test membership of every calendar day. Avoid enormous range
        # iterations when even the available observation count is insufficient.
        def window(day, count):
            if count > len(dates) or day - count + 1 < 1:
                return None
            keys = [(rule.endpoint, d) for d in range(day-count+1, day+1)]
            return [table[k] for k in keys] if all(k in table for k in keys) else None

        qualifying = set()
        for day in dates:
            if isinstance(rule, SlaBreachRule):
                rows = window(day, rule.consecutive_days)
                condition = rows is not None and min(x[0] for x in rows) > F(rule.max_ms)
                description = f'sla_breach > {decimal_text(rule.max_ms)}ms ({rule.consecutive_days}d)'
            elif isinstance(rule, PctSpikeRule):
                rows = window(day-1, rule.window_days)
                condition = False
                if rows:
                    mean = sum(x[0] for x in rows) / len(rows)
                    today = table[rule.endpoint, day][0]
                    condition = (mean > 0 and mean >= F(rule.min_baseline_ms) and
                                 today > mean and (today / mean - 1)*100 >= F(rule.increase_pct))
                description = f'pct_spike >= {decimal_text(rule.increase_pct)}% ({rule.window_days}d)'
            elif isinstance(rule, ErrorBudgetBurnRule):
                rows = window(day, rule.window_days)
                condition = rows is not None and sum(x[1] for x in rows)/len(rows) > F(rule.max_avg_error_rate)
                description = f'error_budget_burn > {decimal_text(rule.max_avg_error_rate)} ({rule.window_days}d)'
            else:
                assert isinstance(rule, P95VolatilityRule)
                rows = window(day, rule.window_days)
                condition = rows is not None and max(x[0] for x in rows)-min(x[0] for x in rows) > F(rule.max_range_ms)
                description = f'p95_volatility > {decimal_text(rule.max_range_ms)}ms ({rule.window_days}d)'
            if condition:
                qualifying.add(day)
        # Compute episode entries as a set difference first, then filter cooldown.
        entries = sorted(qualifying - {d+1 for d in qualifying})
        accepted = []
        for day in entries:
            if isinstance(rule, SlaBreachRule) and accepted and day-accepted[-1] < rule.cooldown_days:
                continue
            accepted.append(day)
            result.append((date.fromordinal(day), rule.id, rule.endpoint, rule.type, description))
    return sorted(result, key=lambda a: (a[0], a[1]))


def signature(alerts):
    return [(a.date, a.rule_id, a.endpoint, a.rule_type, a.description) for a in alerts]


def datasets(count, seed=734812):
    rng = random.Random(seed)
    D = Decimal
    latencies = list(map(D, ['0','1','1.000000000000000000000000000001','2','50','100','125','150','200','300','1e-40']))
    rates = list(map(D, ['0','.01','.015','.015000000000000000000000000001','.02','.5','1','1e-40']))
    for case in range(count):
        observations, rules = [], []
        endpoints = ['/a', '/β', '/c'][:rng.randint(1,3)]
        for ep in endpoints:
            start = date(2024, 2, 20) + timedelta(days=rng.randint(0,20))
            for i in range(rng.randint(3,27)):
                if rng.random() < .17:
                    continue
                observations.append(Observation(start+timedelta(days=i), ep, rng.choice(latencies), rng.choice(rates)))
        for k in range(rng.randint(1,10)):
            ep = rng.choice(endpoints + ['/absent'])
            rid = f'{k+1}' if k%2 else f'α{k+10}'
            n = rng.choice([1,2,3,5,8,100,10**12])
            kind = rng.randrange(4)
            if kind == 0:
                rule = SlaBreachRule(rid, ep, rng.choice(latencies), n, rng.randint(0,8))
            elif kind == 1:
                rule = PctSpikeRule(rid, ep, n, D(rng.choice(['0','25','50','100','25.00000000000000000001'])), rng.choice(latencies[:6]))
            elif kind == 2:
                rule = ErrorBudgetBurnRule(rid, ep, n, rng.choice(rates))
            else:
                rule = P95VolatilityRule(rid, ep, n, rng.choice(latencies))
            rules.append(rule)
        rng.shuffle(observations)
        rng.shuffle(rules)
        yield case, observations, rules


def verify(count=3000, seed=734812):
    from monitor.engine import evaluate
    counts = Counter()
    for case, observations, rules in datasets(count, seed):
        expected = reference(observations, rules)
        actual = signature(evaluate(observations, rules))
        if actual != expected:
            raise AssertionError(f'seed={seed}, case={case}\nexpected={expected!r}\nactual={actual!r}')
        counts.update(a[3] for a in actual)
    return counts


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, default=3000)
    parser.add_argument('--seed', type=int, default=734812)
    args = parser.parse_args()
    counts = verify(args.count, args.seed)
    print(f'{args.count} datasets, 0 mismatches, alert counts: {dict(counts)}')
