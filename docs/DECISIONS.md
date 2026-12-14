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

## Established interpretations (NOT official requirements; unconfirmed)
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
| P-28 | Avoid rounding-sensitive comparisons (exact arithmetic, cross-multiplication). |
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

## Phase 2 decisions (our assumptions unless marked official)
**Architecture.** `validation.py` checks single values; `loaders.py` checks file
structure and duplicates; `engine.py` evaluates and formats. Both files load fully
before evaluation, so invalid input never yields partial output.

**Alert state (per rule).** `last_true` (last day the condition held) and
`last_fired`. A rule fires when the condition holds, did not hold on the previous
calendar day, and (SLA only) `today - last_fired >= cooldown_days`.
`last_true` updates even when cooldown suppresses, so an ongoing episode never
fires midway. SLA "condition" = the last N calendar days all exist and all exceed
`max_ms`.

**pct_spike with 0%.** The PDF says latency "exceeds" the mean, so an unchanged
value does not fire: require `today > mean` and `growth >= increase_pct`.

**Precision.** `Decimal` is used only to parse and print. All arithmetic uses
`Fraction` (exact) and cross-multiplication; no epsilon.

**Number limits.** Plain ASCII decimal or exponent notation. For nonzero values, absolute adjusted exponent or stored exponent
above 1000 is rejected, so input like `1e999999999` cannot hang
exact arithmetic. `-0` is treated as 0.

**CSV.** UTF-8 (BOM allowed), any newline style. Extra columns ignored; column
order free; header names case-sensitive. Header, date and numeric fields are trimmed. Identifiers are checked for printability before trimming ordinary ASCII spaces. Blank or
whitespace-only lines skipped. Field count must equal the header's. Endpoints are
case-sensitive and must be printable (no newlines, tabs, non-breaking spaces).

**JSON.** Unknown extra fields ignored (all known fields are required, so a
misspelt name is still reported as missing). Integer fields must be JSON integers
(`2.0` rejected). Numbers as strings and booleans rejected. Id and endpoint are checked for printability before trimming ASCII spaces. Duplicate keys, NaN, Infinity rejected.

**Errors.** Exit 1 for invalid input, 2 for argparse usage errors.

**Output (resolves C-1 by choice).** Two spaces between columns; id and endpoint
padded to the widest among printed alerts. UTF-8 stdout.

**Phase 2 complexity (historical).** Recomputed windows: O(m*w) per rule.
See Phase 3 below for the final engine.

## Remaining ambiguities
C-2 (calendar vs row windows), C-3 (re-firing after a gap; note that with a gap,
an ongoing problem can alert twice), C-5 (strict rejection could abort on a
hidden file), C-6 (`"10"` sorts before `"2"`), padding width (C-1), and whether
cooldown-suppressed breaches should ever be reported.


## Phase 3 decisions and complexity
No established valid-input rule semantics changed. Each rule scans its sorted
endpoint series once. SLA uses a running high-day counter; percentage and error
rules use a queue and exact running sum; volatility uses two monotonic queues
of candidate min/max indices. Expired values leave the queues. Gaps reset
window state; the entry/cooldown logic is still separate. For percentage, a
full N+1 inclusive sum minus today's value gives the N-day prior sum exactly.
The first qualifying day is determined from the last true date, even if an
alert was suppressed. Last-fired date changes only on an actual alert.

Let n be rows, r rules, m_i the row count for rule i's endpoint, w_i its window,
and a emitted alerts. Loading is O(input bytes + n + r) expected hash-table
operations; duplicate tracking O(n+r). Sorting telemetry O(n log n), grouping
O(n). Each rule O(m_i) arithmetic/comparison operations, including amortized
queue updates; total engine O(n log n + r + sum(m_i) + a log a), with alert
construction O(a) apart from description length. Rule working memory is O(1)
for SLA and O(min(w_i+1,m_i)) for windowed rules; no preallocation by window
size. Only one rule is processed at a time. Whole application memory O(n+r+a)
records plus raw JSON, strings and output size. Formatting costs total rendered
characters. These counts do not treat arbitrary-size rational arithmetic as
constant time in a bit-complexity sense. Large exact values cost more.

**Validation policy:** check ID/endpoint printability before stripping ASCII
spaces, so tabs, newlines, NUL, nonbreaking spaces and lone surrogates cannot
silently change identity. Printable Unicode remains accepted. Python's
`csv.reader(strict=True)` accepts a bare quote in an unquoted field (e.g.
`/a"b`); that is treated as literal text. Malformed quoted fields still fail.
No second custom CSV grammar was added. LF/CRLF and escaped quotes work.
The pre-existing numeric limit is retained; zero is canonicalized before that
limit. The standard library also imposes CSV field-size and JSON integer-digit
limits. Entire inputs are loaded in memory; not intended for unlimited hostile
files. Extra ignored fields are not independently semantically validated.

**Unconfirmed interpretations:** calendar windows vs row windows, undefined
period re-entry, zero baseline and zero percent, strict rejection of duplicates
and invalid data, lexical IDs, padding based on printed alerts, cooldown
suppression, and CSV dialect. The official PDF does not resolve these cases
explicitly. No claim is made about the unseen evaluator's preferences.
