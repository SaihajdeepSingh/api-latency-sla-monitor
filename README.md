# API Latency SLA Monitor

Reads daily API latency/error telemetry (CSV) and rules (JSON). Prints the first
alert of each qualifying episode, ordered by date then rule ID.
Python 3.11+; standard library only, nothing to install.

## Run from the project directory
```sh
python alerts.py telemetry.csv rules.json
python alerts.py examples/demo_telemetry.csv examples/rules.json
python -m unittest discover -v
```
The demo reproduces all four PDF alerts. The PDF's four-row CSV
(`examples/telemetry.csv`) produces only the September 3 SLA alert.
Exit 0: success (no alerts means empty stdout); 1: invalid input; 2: usage error.

## Assumptions
- Full windows use consecutive calendar days. Gaps invalidate windows; no data
  is invented. First complete qualifying windows and re-entry after a gap may alert.
- State is independent per rule and per run. SLA cooldown counts from the last
  actual alert; expiry alone does not trigger a suppressed episode.
- Percentage baseline excludes today; zero baseline is undefined, and 0% still
  requires growth. Error and volatility windows include today.
- `Decimal` parses/prints numbers; `Fraction` provides exact arithmetic. Strict
  thresholds except inclusive percentage increase and minimum baseline.
- Invalid/duplicate data aborts before output. Extra fields ignored. IDs are
  strings sorted lexicographically. CSV uses Python's strict reader dialect.

## AI assistance and corrections
Prompts requested (1) project structure, models, CLI and initial tests;
(2) loaders, four rule implementations, cooldown and edge cases;
(3) independent audit, regression/reference tests, performance and clean packaging.

Phase 1 AI used `Decimal.normalize()` to format numbers. It could silently round
`0.015000000000000000000000000001` to `0.015`. Phase 2 fixed it with fixed-point
string formatting and trailing-zero removal, verified by regression tests.
Phase 3 reproduced another bug: trimming identifiers before validation accepted
trailing tabs/newlines. Checking printability first prevents silent alteration.
Rolling counters/sums/min-max queues replace repeated full-window scanning.

Assistant verification: 59 test methods, 3,000 reference datasets with no
mismatches, 17/17 deliberate mutations detected. Reproduce extended checks with
`python -m tests.reference` and `python -m tests.mutations`. See `docs/` for
assumptions, verification details and limitations. Candidate verification completed on Windows with Python 3.12.10. A fresh GitHub clone passed all 59 tests and reproduced all four expected demo alerts.
