# AI log

Historical results are recorded as reported; Phase 3 results were executed in the current assistant environment. Candidate verification is identified separately.

## Prompts (brief)
1. **Phase 1 brief.** Asked the assistant to act as a senior Python engineer and
   build only the Phase 1 foundation: structure, dataclass models, argparse CLI
   skeleton, sample files, initial unittest tests, docs, `.gitignore`, and a ZIP.
   No rule evaluation, no Git operations. The task text was pasted into the chat
   first; the PDF itself was supplied afterwards.

## Genuine issues and corrections
- **PDF missing at first.** The first message said a PDF was attached but only the
  task text arrived. The assistant started from that transcription and rechecked
  against the PDF once it was supplied. Requirements matched.
- **Output spacing correction.** `examples/expected_output.txt` was first written
  with the column spacing from the pasted text (7/3/6 spaces). The rendered PDF
  shows two-space separated, endpoint-padded columns, so the file was corrected.
  Logged as C-1 in `DECISIONS.md`.
- No other mistakes encountered in Phase 1.

2. **Phase 2 brief** (fresh conversation, ZIP and PDF attached). Complete loading,
   validation, four rules, alerts, cooldown, CLI, tests and docs; fix the Decimal
   formatting defect test-first; no Git operations; Phase 3 not authorised.

## Phase 2: real defects
- **Decimal rounding (Phase 1 AI code).** `format_decimal` used
  `value.normalize()`, which rounds to the 28-digit context. Found by the
  candidate's independent review. Reproduced with
  `test_high_precision_is_not_rounded` before the fix:
  `1234567890123456789012345678901` printed as `1234567890123456789012345679000`.
  Fixed by formatting with `"f"` and stripping zeros from the string.
- **Negative zero.** The same function printed `-0`; a new test caught it, fixed
  with the zero check.
- **Test gap (Phase 2 AI tests).** A deliberately broken engine that measured
  cooldown from the first alert instead of the latest still passed. Added
  "cooldown restarts at each alert".

## Verification performed by the assistant (Linux, Python 3.12.3)
Unit and CLI tests; example outputs compared with hand-written files; 11
deliberate engine mutations; 5000 random datasets compared with a throwaway
brute-force oracle (not shipped; written by the same assistant, so it shares its
interpretations).

## Human review
Phase 1: reported by the candidate (Windows, Python 3.12.10, 22/22, pushed).
Phase 2: candidate reports Windows Python 3.12.10, 46/46, compilation and both examples passed, commit a7952e0 pushed. Not independently observed by Phase 3. The historical Phase 2 log reports 5000 oracle datasets while the supplied Phase 3 brief reports 3000 from an earlier review; neither run is treated as current evidence.


## Phase 3 prompt and findings
The candidate requested an independent audit of the existing ZIP against the
PDF, targeted fixes, exact arithmetic, adversarial tests, reproducible oracle,
mutation checks, benchmark, documentation and clean ZIP delivery; no Git.

- Reproduced Phase 2 silently accepting `2026-01-01,"/a\n",1,0` (actual newline
  inside quotes) and JSON `id: "1\t"` / endpoint `"/a\n"`. The loaded values
  became `/a` and `1`. Cause: CSV stripped cells before check_text; check_text
  stripped strings before isprintable. Fixed both locations; tested raw controls,
  spaces, Unicode, quoted commas and quotes, and CLI atomic rejection.
- Reproduced strict CSV reader accepting `/a"b` in an unquoted field. Retained
  the library dialect rather than adding a duplicate parser; added a test of
  accepted bare quote and rejected malformed quoted field. Known limitation.
- Corrected a misleading test label: decimal 1.666...667 is above 5/3, not equal.
  Retained above/below cases and added real equality at 50% of baseline 4/3
  (threshold 2), plus a just-below value.
- Performance weakness: old rule conditions rescanned each complete window.
  Replaced with rolling counters, exact sums and min/max queues. Same alerts
  as the original on all 3000 generated datasets and benchmark.
- Phase 1 formatting fix retained; high-precision and negative-zero tests pass.

## Phase 3 verification (Linux, Python 3.13.5)
46/46 original methods (11.673 s); final working tree 59/59 (14.678 s).
Both original and final examples reproduce exact expected text. Compilation and
help succeed. Reference uses date membership, direct exact means/ranges and
set-difference episode entries. `python -m tests.reference --count 3000` with
seed 734812: 0 mismatches, 8134 alerts (1555 SLA, 2003 spike, 2614 burn, 1962
volatility). Also compared against the unchanged original engine: 0 mismatches.
Routine suite uses first 300 datasets; extended run includes those 300, not 3300
unique datasets. Metamorphic suite uses 80 cases with another seed. It tests
shuffling, unrelated data/rules, independent combined evaluation, provenance
and sorting. Reference shares the documented interpretations, not the engine's
algorithm; this is not evidence of Wissen's hidden-test expectations.

Mutation checks: all 17 temporary engine mutations produced assertion failures
with a passing clean control (`python -m tests.mutations`). These were deliberate
faults, not original AI bugs. No mutation entered the production tree.
SLA inclusive threshold: detected FAIL: test_thresholds_and_consecutive_days (tests.test_engine.SlaBreachTests.test_thresholds_and_consecutive_days) [equal is not a breach]
Spike strict percentage: detected FAIL: test_boundaries (tests.test_engine.PctSpikeTests.test_boundaries) [first complete window]
Spike includes today: detected FAIL: test_boundaries (tests.test_engine.PctSpikeTests.test_boundaries) [first complete window]
Spike strict baseline minimum: detected FAIL: test_boundaries (tests.test_engine.PctSpikeTests.test_boundaries) [today excluded from baseline]
Incomplete rolling window: detected FAIL: test_behaviour (tests.test_engine.ErrorBudgetTests.test_behaviour) [incomplete window]
Ignore calendar gaps: detected FAIL: test_episodes (tests.test_engine.PctSpikeTests.test_episodes) [gap invalidates]
Ignore cooldown: detected FAIL: test_cooldown (tests.test_engine.SlaBreachTests.test_cooldown) [one day short]
Cooldown from first alert: detected FAIL: test_cooldown (tests.test_engine.SlaBreachTests.test_cooldown) [cooldown restarts at each alert]
Repeated episode alerts: detected FAIL: test_order_and_independence_from_input_order (tests.test_engine.CombinedTests.test_order_and_independence_from_input_order)
No recovery re-entry: detected FAIL: test_order_and_independence_from_input_order (tests.test_engine.CombinedTests.test_order_and_independence_from_input_order)
Expired sum not removed: detected FAIL: test_behaviour (tests.test_engine.ErrorBudgetTests.test_behaviour) [oldest leaves window]
Expired extrema retained: detected FAIL: test_behaviour (tests.test_engine.VolatilityTests.test_behaviour) [window of one is zero]
Burn inclusive threshold: detected FAIL: test_behaviour (tests.test_engine.ErrorBudgetTests.test_behaviour) [equal is not crossing]
Volatility inclusive threshold: detected FAIL: test_behaviour (tests.test_engine.VolatilityTests.test_behaviour) [equal range]
Reverse ordering: detected FAIL: test_columns_are_padded (tests.test_engine.CombinedTests.test_columns_are_padded)
Numeric IDs first: detected FAIL: test_columns_are_padded (tests.test_engine.CombinedTests.test_columns_are_padded)
Floating point arithmetic: detected FAIL: test_behaviour (tests.test_engine.ErrorBudgetTests.test_behaviour) [marginally above]
17/17 mutations detected
