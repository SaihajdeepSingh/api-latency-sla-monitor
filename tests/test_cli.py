import subprocess
import sys
import unittest
from pathlib import Path

import alerts

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "alerts.py"), *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )


class ParserTests(unittest.TestCase):
    def test_two_positional_paths_are_parsed(self):
        args = alerts.build_parser().parse_args(["t.csv", "r.json"])
        self.assertEqual(args.telemetry, Path("t.csv"))
        self.assertEqual(args.rules, Path("r.json"))


class CliTests(unittest.TestCase):
    def test_help_exits_zero_and_describes_both_arguments(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("telemetry.csv", result.stdout)
        self.assertIn("rules.json", result.stdout)
        self.assertIn("date,endpoint,p95_ms,error_rate", result.stdout)

    def test_missing_arguments_is_a_usage_error(self):
        result = run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("usage", result.stderr.lower())

    def test_too_many_arguments_is_a_usage_error(self):
        result = run_cli("a.csv", "b.json", "c")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_incomplete_implementation_is_reported_honestly(self):
        result = run_cli(
            str(EXAMPLES / "telemetry.csv"), str(EXAMPLES / "rules.json")
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")  # no fake alerts on stdout
        self.assertIn("not implemented", result.stderr)


if __name__ == "__main__":
    unittest.main()
