import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import alerts

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "alerts.py"), *args],
        capture_output=True,
        encoding="utf-8",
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

    def assert_output(self, telemetry, expected):
        result = run_cli(str(EXAMPLES / telemetry), str(EXAMPLES / "rules.json"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout, (EXAMPLES / expected).read_text(encoding="utf-8"))

    def test_abbreviated_example(self):
        self.assert_output("telemetry.csv", "expected_output.txt")

    def test_demo_example_produces_the_four_pdf_lines(self):
        self.assert_output("demo_telemetry.csv", "demo_expected_output.txt")


HEADER = "date,endpoint,p95_ms,error_rate\n"
GOOD_CSV = HEADER + "2026-01-01,/a,500,0\n"
GOOD_RULES = (
    '[{"id":"1","endpoint":"/a","type":"sla_breach",'
    '"max_ms":1,"consecutive_days":1,"cooldown_days":0}]'
)


class CliFileTests(unittest.TestCase):
    def run_with(self, csv_text, rules_text):
        with tempfile.TemporaryDirectory(prefix="with space ") as folder:
            telemetry = Path(folder) / "my telemetry.csv"
            rules = Path(folder) / "my rules.json"
            if csv_text is not None:
                telemetry.write_bytes(csv_text.encode("utf-8"))
            if rules_text is not None:
                rules.write_bytes(rules_text.encode("utf-8"))
            return run_cli(str(telemetry), str(rules))

    def test_bom_crlf_and_spaces_in_paths(self):
        result = self.run_with("\ufeff" + GOOD_CSV.replace("\n", "\r\n"), "\ufeff" + GOOD_RULES)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "2026-01-01  1  /a  sla_breach > 1ms (1d)\n")

    def test_non_ascii_endpoint_is_printed(self):
        result = self.run_with(GOOD_CSV.replace("/a", "/\u0905"), GOOD_RULES.replace("/a", "/\u0905"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("/\u0905", result.stdout)

    def test_no_alerts_is_silent_success(self):
        for csv_text, rules_text in ((GOOD_CSV, "[]"), (HEADER, GOOD_RULES)):
            result = self.run_with(csv_text, rules_text)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_invalid_input_gives_error_and_no_partial_output(self):
        cases = {
            "late bad row": (GOOD_CSV + "2026-01-02,/a,abc,0\n", GOOD_RULES),
            "bad last rule": (GOOD_CSV, GOOD_RULES[:-1] + ',{"type":"nope"}]'),
            "bad json": (GOOD_CSV, "[{"),
            "missing csv": (None, GOOD_RULES),
            "missing rules": (GOOD_CSV, None),
        }
        for name, (csv_text, rules_text) in cases.items():
            with self.subTest(name):
                result = self.run_with(csv_text, rules_text)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("error: "), result.stderr)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
