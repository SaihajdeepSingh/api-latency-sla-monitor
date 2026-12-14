# API Latency SLA Monitor

Reads daily API telemetry (CSV) and SLA rules (JSON) and prints the alerts that
fired. **Status: Phase 1 of 3. Only the foundation exists; the tool does not
evaluate alerts yet and exits non-zero if run on real input.**

- Requires Python 3.11+. No external dependencies, nothing to install.
- Target usage: `python alerts.py telemetry.csv rules.json`

```
python alerts.py --help
python -m unittest discover -v
```

Sample inputs are in `examples/` (the four-row sample can only produce the
2026-09-03 `sla_breach` alert; the other three PDF alerts need more telemetry).
Requirements, decisions, AI log and progress notes are in `docs/`.

The AI-usage section required by the final README will be written after Phase 3.
