import argparse
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("error: Python 3.11 or newer is required.")

from monitor.engine import evaluate, format_alerts
from monitor.loaders import load_rules, load_telemetry
from monitor.validation import InputError

EXIT_ERROR = 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="alerts.py",
        description=(
            "Read daily API telemetry (CSV) and SLA rules (JSON), then print "
            "one line for every alert that fired, ordered by date and rule id."
        ),
        epilog=(
            "Exit status: 0 on success (even with no alerts); "
            "non-zero with a message on stderr for invalid input."
        ),
    )
    parser.add_argument(
        "telemetry",
        type=Path,
        metavar="telemetry.csv",
        help="CSV with columns date,endpoint,p95_ms,error_rate "
        "(one row per endpoint per day)",
    )
    parser.add_argument(
        "rules",
        type=Path,
        metavar="rules.json",
        help="JSON array of rules (sla_breach, pct_spike, "
        "error_budget_burn, p95_volatility)",
    )
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        observations = load_telemetry(args.telemetry)
        rules = load_rules(args.rules)
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_ERROR
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    for line in format_alerts(evaluate(observations, rules)):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
