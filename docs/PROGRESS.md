# Progress — Phase 3

## Status
Implementation, audit and automated checks completed by the assistant. Candidate
review, local Windows execution and Phase 3 Git push are complete. Official submission remains pending.
No Git operations or network access were used in Phase 3.

## Changes relative to Phase 2
- Modified `monitor/engine.py`, `monitor/loaders.py`, `monitor/validation.py`,
  `tests/test_engine.py`, `README.md`, and all four existing docs.
- Added `.gitattributes`, `tests/reference.py`, `tests/test_reference.py`,
  `tests/test_phase3.py`, `tests/mutations.py`, `tests/benchmark.py`.
- No deleted or renamed project files. Original fixtures and 46 methods retained.

## Evidence (Linux, Python 3.13.5)
| Check | Result |
|---|---|
| Phase 2 baseline | 46/46, 11.673 s; both examples exact |
| Phase 3 working tree | 59/59, 14.678 s; 13 new methods, additional subtests |
| Compile and help | Passed |
| Independent reference | 3000 datasets, 0 mismatches, 8134 alerts |
| Comparison with original engine | Same 3000 datasets, 0 mismatches |
| Metamorphic tests | 80 cases, passed |
| Isolated mutations | 17/17 detected by assertion failures |
| CLI invalid/no-alert/determinism | Passed via automated tests |

### Engine-only performance (one measured run per version)
Same Python, synthetic dataset, machine and algorithm inputs: 4000 rows over
2 endpoints, 24 rules (7/90/365 day windows), a 1000-day gap per endpoint.
Phase 2: 3.205320709 s; Phase 3: 0.193069035 s (~16.6x faster on this workload).
Both emitted 2332 alerts; SHA-256 of repr(alerts) identical:
`f1f723262fd0432b2572e1586dc4784b77947d3c87265af2357d06cf562e8175`.
These are single-run timings, not a throughput guarantee. No memory profiler
was used. `python -m tests.benchmark` reproduces the workload; run against an
unmodified Phase 2 tree by copying only the benchmark script into its tests.
Complexity and limitations are in DECISIONS.md.

## Final local checklist (candidate)
- [x] Extract ZIP; run `python --version` and `python alerts.py --help`.
- [x] `python -m compileall -q alerts.py monitor tests`.
- [x] `python -m unittest discover -v`.
- [x] Run both examples and compare against their expected text files.
- [x] Optional: `python -m tests.reference`, `python -m tests.mutations`.
- [ ] Review the changes, understand each rule and the independent checks.
- [x] Copy project files into existing repository; commit/push if desired.
- [ ] Submit before the coordinator's deadline.

## Remaining limitations
Windows/macOS/Python 3.11 were not executed by this Phase 3 assistant; no external
libraries or platform-specific runtime requirements introduced. The standard
CSV reader accepts literal bare quotes in unquoted fields. All data is held in
memory; numeric resource limits and other assumptions are documented. Hidden
assessment data and interpretation preferences are unknown.

## Archive verification protocol
Package only project source, tests, fixtures and documentation under one root.
Exclude caches, bytecode, Git metadata, virtual environments and nested archives.
Extract to a fresh directory; run compilation, all 59 test methods, help, exact
fixture comparisons and the extended oracle. The delivery report records the
actual clean-extraction result; candidate local verification is complete: all 59 tests passed from a fresh GitHub clone.
