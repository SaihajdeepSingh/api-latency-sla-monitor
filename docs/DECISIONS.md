# Decisions

## Architecture
- `alerts.py`: CLI only (argparse, two positional paths).
- `monitor/models.py`: frozen dataclasses: `Observation`, one class per rule
  type, `Alert`. One class per rule type avoids a model full of unused optional
  fields. `Rule` types carry a class-level `type` name and `describe()`, so the
  alert text always comes from the real configuration.
- `monitor/validation.py`: all input validation (models do not validate).
- `monitor/loaders.py`: read CSV/JSON into models; numbers parsed from text
  straight into `Decimal`.
- `monitor/engine.py`: evaluate rules, return sorted alerts. Each rule keeps its
  own state.
- Standard library only (argparse, csv, json, datetime, decimal, dataclasses,
  unittest): nothing to install, runs on Windows/Linux/macOS, and every line is
  explainable in an interview. `Decimal` avoids float rounding at thresholds.
- Phase 1 adds `tests/test_cli.py` (not in the original tree) because the CLI
  foundation is implemented and deserves tests.

## Proposed interpretations (NOT official requirements; unconfirmed)
| ID | Decision |
|----|----------|
| P-1 | Dates are calendar dates, not strings or row positions. |
| P-2 | "Consecutive days" means adjacent calendar dates. |
| P-3 | Missing dates break consecutive runs and invalidate windows containing a gap. |
| P-4 | Never invent missing observations or treat them as zero. |
| P-5 | The first complete qualifying window may trigger an alert. |
| P-6 | A qualifying window after an undefined period starts a new episode. |
| P-7 | Rule state is independent per rule ID, even on the same endpoint. |
| P-8 | A continuous qualifying episode alerts once, not every day. |
| P-9 | An SLA breach that starts during cooldown is suppressed. |
| P-10 | Cooldown expiring during an ongoing breach does not create a new entry event. |
| P-11 | Cooldown counts elapsed calendar days from the last actual alert. |
| P-12 | The first alert has no cooldown. |
| P-13 | Duplicate endpoint/date rows are rejected, not overwritten. |
| P-14 | Duplicate rule IDs are rejected. |
| P-15 | Unknown rule types are rejected. |
| P-16 | Empty rules array and header-only CSV are valid (no output, exit 0). |
| P-17 | Rules for endpoints with no telemetry produce no alerts. |
| P-18 | Telemetry endpoints with no rules produce no alerts. |
| P-19 | Rule IDs are non-empty strings, sorted lexicographically. |
| P-20 | Numeric values must be finite. |
| P-21 | Latency cannot be negative. |
| P-22 | Error rate must be within [0, 1]. |
| P-23 | Window sizes and consecutive-day counts are positive integers. |
| P-24 | Cooldown is a non-negative integer. |
| P-25 | Booleans are not accepted as numeric configuration. |
| P-26 | Zero baseline makes relative percentage growth undefined. |
| P-27 | Parse numbers into `Decimal` from input text, never via float. |
| P-28 | Later: avoid rounding-sensitive comparisons (exact arithmetic, cross-multiplication). |
| P-29 | Malformed input fails clearly with no partial alert output. |
| P-30 | Errors go to stderr with a non-zero exit code. |
| P-31 | Valid input with no alerts: empty stdout, exit 0. |

Working definition of "first day" for the edge-triggered rules (pct_spike,
error_budget_burn, p95_volatility): the condition is true today and was not true
(or was undefined) on the previous calendar day. Comparisons are strict (`>`)
except pct_spike, which is `>=` per the PDF.

## Review of the proposals against the PDF
No proposal directly contradicts the PDF. The points below are ambiguity risks
that Phase 2/3 should settle deliberately; behaviour has NOT been silently changed.

- **C-1 Output spacing (resolved for the example, partly open).** The PDF renders
  columns separated by two spaces with the endpoint padded to a common width
  (`/v1/orders` padded to `/v1/payments`). The task text pasted into the chat had
  different spacing, so `expected_output.txt` follows the rendered PDF. Still
  open: whether padding width is the longest endpoint among printed alerts or
  among all rules/telemetry, and how multi-width rule IDs align. A
  whitespace-tolerant checker is likely but unconfirmed.
- **C-2 Calendar vs observation windows.** "Full window of days" supports P-3
  (calendar days) but does not state it. If the hidden file has gaps, this is the
  highest-impact choice.
- **C-3 Re-firing after a gap (P-6).** If a condition was true before a gap and is
  true again after it, P-6 fires again. Treating it as one episode is an
  alternative reading.
- **C-4 sla_breach "not already in breach the prior day".** With
  `consecutive_days >= 2` this must mean the prior day already satisfied the full
  condition (run length >= N); if it only meant "prior p95 > max", the rule could
  never fire. P-9/P-10 follow from this; a breach suppressed by cooldown is not
  reported later while it continues.
- **C-5 Strict validation vs unseen data.** The PDF does not say how to treat
  duplicate rows (P-13), negative latency (P-21) or error rates above 1 (P-22).
  Rejecting aborts the whole run; the hidden file "contains conditions you have
  not seen". These are the most likely strictness mismatches.
- **C-6 Lexicographic IDs (P-19).** `"10"` sorts before `"2"`. Numeric ordering for
  all-numeric IDs is the alternative.

## Open items for later phases
- Exit code for invalid input (Phase 1 uses 1 for "not implemented"; argparse uses 2 for usage errors).
- Final output column-padding rule (C-1).
