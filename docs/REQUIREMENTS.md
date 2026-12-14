# Requirements (source: official problem statement PDF)

Only explicit requirements are listed here. Interpretations of ambiguous
points are in `DECISIONS.md` and are NOT official requirements.

## Task
Command-line tool that reads daily latency/error telemetry for several API
endpoints, applies SLA degradation rules from a config file, and prints which
alerts fired on which day. Any language / AI assistant allowed.

## Execution
`python alerts.py telemetry.csv rules.json` (one command from a clean download;
the README must say what to install, if anything).

## Telemetry CSV
One row per endpoint per day; dates may be out of order.
```
date,endpoint,p95_ms,error_rate
2026-09-01,/v1/payments,180,0.004
2026-09-01,/v1/orders,240,0.012
2026-09-02,/v1/payments,310,0.006
2026-09-03,/v1/payments,325,0.008
```

## Rules JSON
Array with any number of rules (sample in `examples/rules.json`):
`sla_breach` (max_ms, consecutive_days, cooldown_days), `pct_spike`
(window_days, increase_pct, min_baseline_ms), `error_budget_burn`
(window_days, max_avg_error_rate), `p95_volatility` (window_days, max_range_ms).
Every rule has `id` (string in the sample) and `endpoint`.

## Rule semantics (verbatim intent from the PDF)
- **sla_breach**: fires when `p95_ms > max_ms` for `consecutive_days` (not
  already in breach the prior day) and at least `cooldown_days` have elapsed
  since this rule last fired.
- **pct_spike**: fires on the first day `p95_ms` exceeds its trailing
  `window_days` mean (excluding today) by >= `increase_pct`%, only if that
  baseline mean >= `min_baseline_ms`.
- **error_budget_burn**: fires on the first day the trailing `window_days` mean
  of `error_rate` (inclusive of today) crosses above `max_avg_error_rate`.
- **p95_volatility**: fires on the first day `max(p95_ms) - min(p95_ms)` across
  the trailing `window_days` (inclusive of today) exceeds `max_range_ms`.
- All windowed rules require a full window of days before they are defined.

## Output
One line per alert, ordered by date then rule id. Print nothing for days on
which no rule fires. Example lines (rendered PDF: date, id, endpoint, description
in aligned columns separated by two spaces):
```
2026-09-03  1  /v1/payments  sla_breach > 300ms (2d)
2026-09-06  2  /v1/orders    pct_spike >= 25% (5d)
2026-09-07  3  /v1/payments  error_budget_burn > 0.015 (7d)
2026-09-09  4  /v1/orders    p95_volatility > 120ms (4d)
```
The four-row sample CSV can only produce the first line; the other three need
more telemetry.

## Deliverables and rules of the exercise
- Tests (read before the code); think about what could go wrong with real data.
- README of at most one page: how to run, how the assistant was used (prompts in
  brief), what the assistant got wrong, what was changed and why.
- Submit by 14:00 the next day as a zip or repository link; late is not evaluated.
- Work must be the candidate's own; AI help is allowed, help from people is not.

## Evaluation
- Tests written and the cases they cover.
- Correct run on an unseen telemetry file containing unseen conditions.
- Honesty and precision of the README.
- 6-minute presentation (what it does, how verified, one thing the assistant got
  wrong) plus 6 minutes of questions where the tool is run live.
- A tool the candidate fully understands beats a polished one they cannot
  explain; code volume earns nothing.

## Phase 3 requirement-to-verification traceability
Official rules above are the source of truth. Input validation and gap/cooldown
interpretations are additional decisions in DECISIONS.md, not hidden requirements.

| Requirement | Implementation | Automated evidence |
|---|---|---|
| CSV schema and one row per endpoint/day | loaders.load_telemetry | test_loading.TelemetryTests; test_phase3.InputRegressions |
| JSON array of arbitrary rules | loaders.load_rules, RULE_CLASSES | test_loading.RuleLoadingTests; reference datasets |
| Unsorted dates, multiple endpoints | engine.evaluate | test_engine.CombinedTests; test_reference |
| SLA consecutive days, strict threshold, cooldown | _sla_breach, evaluate_rule | SlaBreachTests; temporal regression; reference |
| Percentage prior full window, inclusive increase/minimum | _pct_spike | PctSpikeTests; exact 4/3 equality; reference |
| Error mean including today, strict crossing | _error_budget_burn | ErrorBudgetTests; precision regression; reference |
| Volatility min/max including today, strict range | _p95_volatility | VolatilityTests; expiry regression; reference |
| Full calendar windows and first day only | rolling functions, evaluate_rule | gap, boundary, episode and mutation tests |
| Independent rule state | evaluate_rule | independent state and combined vs separate metamorphic tests |
| One line per alert, date/id ordering, configured descriptions | format_alerts, models | CombinedTests, RuleDescriptionTests, CLI example tests |
| No alerts means empty stdout | alerts.main | CliFileTests.test_no_alerts_is_silent_success |
| One-command execution, no installations | alerts.py | subprocess CLI tests, clean archive checks |
| Meaningful automated tests | tests/ | 59 methods, extended reference, mutations |
| At most one-page README, honest AI prompts and corrections | README.md, AI_LOG.md | manual content review (concise Markdown; pagination depends on viewer) |

Candidate presentation and submission are human tasks, not automated checks.
