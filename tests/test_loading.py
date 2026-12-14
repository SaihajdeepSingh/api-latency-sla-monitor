import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from monitor.loaders import load_rules, load_telemetry
from monitor.validation import InputError

HEADER = "date,endpoint,p95_ms,error_rate\n"
ROW = "2026-01-01,/a,100,0.01\n"
SLA = {"id": "1", "endpoint": "/a", "type": "sla_breach",
       "max_ms": 300, "consecutive_days": 2, "cooldown_days": 3}
SPIKE = {"id": "2", "endpoint": "/a", "type": "pct_spike",
         "window_days": 5, "increase_pct": 25, "min_baseline_ms": 200}
BURN = {"id": "3", "endpoint": "/a", "type": "error_budget_burn",
        "window_days": 7, "max_avg_error_rate": 0.015}


def load(loader, content):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "input"
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        return loader(path)


class TelemetryTests(unittest.TestCase):
    def test_tolerated_variations(self):
        text = (
            "\ufeff region , error_rate,p95_ms,endpoint,date\r\n"
            "\r\n"
            "eu, 1 , 0 , /a ,2024-02-29\r\n"
            "eu,1E-30,0.00000000000000000000000000001,/b,2024-02-29\r\n"
            "   \r\n"
        )
        first, second = load(load_telemetry, text)
        self.assertEqual((first.date, first.endpoint), (date(2024, 2, 29), "/a"))
        self.assertEqual((first.p95_ms, first.error_rate), (0, 1))
        self.assertEqual(second.error_rate, Decimal("1E-30"))

    def test_header_only_is_valid(self):
        self.assertEqual(load(load_telemetry, HEADER), [])

    def test_invalid_files_are_rejected(self):
        cases = {
            "empty file": "",
            "missing column": "date,endpoint,p95_ms\n",
            "duplicate column": "date,date,endpoint,p95_ms,error_rate\n",
            "short row": HEADER + "2026-01-01,/a,100\n",
            "long row": HEADER + "2026-01-01,/a,100,0,9\n",
            "empty value": HEADER + "2026-01-01,/a,,0\n",
            "all empty": HEADER + ",,,\n",
            "blank endpoint": HEADER + "2026-01-01,  ,1,0\n",
            "multiline endpoint": HEADER + '2026-01-01,"/a\nb",1,0\n',
            "open quote": HEADER + '2026-01-01,"/a,1,0\n',
            "duplicate row": HEADER + ROW + ROW,
            "not utf-8": HEADER.encode() + b"2026-01-01,/\xff,1,0\n",
        }
        for bad in ("2026-02-29", "2026-13-01", "2026-1-01", "20260101", "01-01-2026"):
            cases[f"date {bad}"] = HEADER + f"{bad},/a,1,0\n"
        for bad in ("-1", "NaN", "Infinity", "1_000", "abc", "1e999999999"):
            cases[f"latency {bad}"] = HEADER + f"2026-01-01,/a,{bad},0\n"
        for bad in ("-0.1", "1.0000000000000000000000000000001", "inf"):
            cases[f"rate {bad}"] = HEADER + f"2026-01-01,/a,1,{bad}\n"
        for name, content in cases.items():
            with self.subTest(name), self.assertRaises(InputError):
                load(load_telemetry, content)

    def test_error_names_the_physical_line(self):
        with self.assertRaisesRegex(InputError, "line 4"):
            load(load_telemetry, HEADER + ROW + "\n2026-01-02,/a,x,0\n")


class RuleLoadingTests(unittest.TestCase):
    def test_decimals_are_exact_and_extra_fields_ignored(self):
        text = json.dumps([dict(BURN, note="x")]).replace("0.015", "0.015000000000000000000000000001")
        (rule,) = load(load_rules, text)
        self.assertEqual(rule.max_avg_error_rate, Decimal("0.015000000000000000000000000001"))

    def test_empty_array_is_valid(self):
        self.assertEqual(load(load_rules, "[]"), [])

    def test_invalid_rules_are_rejected(self):
        cases = {
            "root object": "{}",
            "not an object": "[1]",
            "malformed": "[{]",
            "duplicate key": '[{"id":"1","id":"2"}]',
            "duplicate id": json.dumps([SLA, SLA]),
            "unknown type": json.dumps([dict(SLA, type="x")]),
            "list as type": json.dumps([dict(SLA, type=[])]),
            "deep nesting": "[" * 100000,
        }
        changes = [
            (SLA, "id", ""), (SLA, "id", 1), (SLA, "endpoint", " "),
            (SLA, "max_ms", True), (SLA, "max_ms", "300"), (SLA, "max_ms", -1),
            (SLA, "max_ms", float("nan")), (SLA, "max_ms", float("inf")),
            (SLA, "consecutive_days", 0), (SLA, "consecutive_days", 2.0),
            (SLA, "consecutive_days", True), (SLA, "cooldown_days", -1),
            (SPIKE, "window_days", 0), (SPIKE, "increase_pct", -1),
            (SPIKE, "min_baseline_ms", -1), (BURN, "max_avg_error_rate", 1.1),
            (BURN, "max_avg_error_rate", -0.1),
        ]
        for number, (base, field, value) in enumerate(changes):
            cases[f"{number} {field}={value!r}"] = json.dumps([dict(base, **{field: value})])
        for field in SPIKE:
            cases[f"missing {field}"] = json.dumps(
                [{k: v for k, v in SPIKE.items() if k != field}]
            )
        for name, content in cases.items():
            with self.subTest(name), self.assertRaises(InputError):
                load(load_rules, content)


if __name__ == "__main__":
    unittest.main()
