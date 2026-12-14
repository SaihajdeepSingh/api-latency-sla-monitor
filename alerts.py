"""Command-line entry point for the API Latency SLA Monitor.

Usage: python alerts.py telemetry.csv rules.json

PHASE 1 STATUS: only argument parsing exists. Loading, validation and rule
evaluation arrive in Phase 2, so a normal run reports that and exits non-zero.
"""
import argparse
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("error: Python 3.11 or newer is required.")

EXIT_ERROR = 1
NOT_IMPLEMENTED_MESSAGE = (
    "error: alert evaluation is not implemented yet "
    "(Phase 1 foundation only); no telemetry was processed."
)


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
    build_parser().parse_args(argv)
    print(NOT_IMPLEMENTED_MESSAGE, file=sys.stderr)
    return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
