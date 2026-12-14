"""Optional mutation checks. Each runs in a disposable copy, never edits source."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MUTATIONS = [
    ('SLA inclusive threshold', 'observation.p95_ms > rule.max_ms', 'observation.p95_ms >= rule.max_ms'),
    ('Spike strict percentage', 'growth * 100 >= increase * total', 'growth * 100 > increase * total'),
    ('Spike includes today', 'total = inclusive - today', 'total = inclusive'),
    ('Spike strict baseline minimum', 'total >= minimum', 'total > minimum'),
    ('Incomplete rolling window', 'len(values) == size else None', 'len(values) >= size - 1 else None'),
    ('Ignore calendar gaps', 'return previous is not None and (today - previous).days == 1', 'return previous is not None'),
    ('Ignore cooldown', '(today - last_fired).days >= cooldown', '(today - last_fired).days >= 0'),
    ('Cooldown from first alert', 'last_fired = today', 'last_fired = last_fired or today'),
    ('Repeated episode alerts', 'if entered and (last_fired', 'if (last_fired'),
    ('No recovery re-entry', 'entered = last_true is None or today - last_true > timedelta(days=1)', 'entered = last_true is None'),
    ('Expired sum not removed', 'total -= values.popleft()', 'values.popleft()'),
    ('Expired extrema retained', 'queue[0][0] <= index - n', 'queue[0][0] < index - n'),
    ('Burn inclusive threshold', 'total > limit', 'total >= limit'),
    ('Volatility inclusive threshold', 'Fraction(lows[0][1]) > limit', 'Fraction(lows[0][1]) >= limit'),
    ('Reverse ordering', 'sorted(alerts, key=lambda a: a.sort_key)', 'sorted(alerts, key=lambda a: a.sort_key, reverse=True)'),
    ('Numeric IDs first', 'sorted(alerts, key=lambda a: a.sort_key)', 'sorted(alerts, key=lambda a: (a.date, (0, int(a.rule_id)) if a.rule_id.isdecimal() else (1, a.rule_id)))'),
    ('Floating point arithmetic', 'from fractions import Fraction', 'Fraction = float'),
]


def main():
    selected = ['tests.test_engine', 'tests.test_phase3.TemporalAndNumericRegressions']
    control = subprocess.run([sys.executable, '-m', 'unittest', *selected], cwd=ROOT,
                             capture_output=True, text=True)
    if control.returncode:
        raise RuntimeError(f'Clean control failed:\n{control.stderr}')
    killed = 0
    for name, before, after in MUTATIONS:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / 'project'
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.git', '.venv', '*.zip'))
            engine = copy / 'monitor' / 'engine.py'
            source = engine.read_text(encoding='utf-8')
            if source.count(before) != 1:
                raise RuntimeError(f'{name}: mutation target not unique')
            engine.write_text(source.replace(before, after), encoding='utf-8')
            run = subprocess.run([sys.executable, '-m', 'unittest', *selected], cwd=copy,
                                 capture_output=True, text=True)
            # Assertion failure (not a mere import/compilation error) is evidence.
            detected = run.returncode != 0 and 'AssertionError:' in run.stderr
            killed += detected
            first = next((line.strip() for line in run.stderr.splitlines() if line.startswith('FAIL:')), '')
            print(f'{name}: {"detected" if detected else "NOT DETECTED"} {first}', flush=True)
    print(f'{killed}/{len(MUTATIONS)} mutations detected')
    return 0 if killed == len(MUTATIONS) else 1


if __name__ == '__main__':
    sys.exit(main())
