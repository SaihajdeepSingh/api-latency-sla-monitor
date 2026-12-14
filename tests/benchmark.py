"""Optional deterministic engine-only benchmark: python -m tests.benchmark."""
import hashlib
import time
from datetime import date, timedelta
from decimal import Decimal as D

from monitor.engine import evaluate
from monitor.models import (Observation, SlaBreachRule, PctSpikeRule,
                            ErrorBudgetBurnRule, P95VolatilityRule)


def main():
    observations = [Observation(date(2000, 1, 1) + timedelta(days=i + (1000 if i >= 1000 else 0)),
                                f'/e{e}', D(100 + (i*17) % 101), D((i*7) % 100)/100)
                    for e in range(2) for i in range(2000)]
    rules = []
    for e in range(2):
        for w in (7, 90, 365):
            ep, rid = f'/e{e}', f'{e}-{w}'
            rules.extend([SlaBreachRule(rid+'s', ep, D(150), w, 3),
                          PctSpikeRule(rid+'p', ep, w, D(20), D(100)),
                          ErrorBudgetBurnRule(rid+'b', ep, w, D('.5')),
                          P95VolatilityRule(rid+'v', ep, w, D(90))])
    start = time.perf_counter()
    alerts = evaluate(observations, rules)
    elapsed = time.perf_counter() - start
    print(len(observations), len(rules), len(alerts), elapsed,
          hashlib.sha256(repr(alerts).encode()).hexdigest())


if __name__ == '__main__':
    main()
