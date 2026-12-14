# API Latency SLA Monitor

Reads daily API telemetry (CSV) and SLA rules (JSON) and prints the alerts that fired.
Requires Python 3.11+. Standard library only, nothing to install.

## Run
```
python alerts.py telemetry.csv rules.json
python alerts.py examples/demo_telemetry.csv examples/rules.json
python -m unittest discover -v
```
The demo prints the four PDF alerts (`examples/demo_expected_output.txt`).
`examples/telemetry.csv` (the PDF's four rows) can only produce the 09-03 SLA breach.
Exit codes: 0 success (no alerts prints nothing), 1 invalid input, 2 wrong arguments.

## Assumptions
- Windows are calendar days; a missing date makes a window undefined. No data is invented.
- A continuing condition alerts once. After a gap it can alert again.
- SLA cooldown counts days since the last alert; a suppressed episode stays silent.
- A zero baseline never spikes, and 0% still requires an actual increase.
- Arithmetic is exact (`Fraction`); thresholds are strict except `pct_spike` (`>=`).
- Bad or duplicate data rejects the whole run with a line number. Extra CSV columns
  and JSON fields are ignored.
- Rule ids sort as text. Details are in `docs/DECISIONS.md`.

## AI usage
AI wrote the code in two briefs: (1) structure, models, CLI skeleton, first tests;
(2) validation, the four rules, CLI, edge-case tests, and a test-first Decimal fix.

## What the assistant got wrong, and the change
- Output formatting used `Decimal.normalize()`, which silently rounds beyond 28
  digits (`0.015000000000000000000000000001` became `0.015`). Independent review
  caught it; it now formats without rounding, with a regression test.
- Its own tests missed a cooldown bug: measuring from the first alert still passed.
  Deliberately breaking the code exposed this, and a test was added.
