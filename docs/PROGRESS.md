# Progress

## Status
- **Phase:** 1 of 3 (foundation) complete in the assistant's environment.
- **Human review:** pending. Phase 2 has NOT been started and needs explicit approval.

## Completed
- Project structure, dataclass models (`Observation`, four rule types, `Alert`),
  `format_decimal`, rule registry `RULE_CLASSES`.
- `alerts.py` CLI skeleton: `--help` works; a normal run prints an
  "not implemented" message to stderr, prints nothing to stdout, exits 1.
- Example files (the four PDF rows, the four PDF rules, expected output with only
  the 2026-09-03 sla_breach alert; the other three PDF alerts need more telemetry).
- Requirements, decisions, AI log docs; preliminary README; `.gitignore`.

## Pending (Phase 2)
CSV/JSON loading, validation, the four rule evaluators, sorted/formatted output,
error handling, core tests, a fuller demonstration fixture.

## Commands actually executed (assistant sandbox: Python 3.12.3, Linux)
| Command | Result |
|---|---|
| `python3 alerts.py --help` | exit 0, usage text shown |
| `python3 alerts.py examples/telemetry.csv examples/rules.json` | exit 1, empty stdout, "not implemented" on stderr |
| `python3 -m unittest discover -v` | Ran 22 tests, OK |
| `python3 -m compileall -q alerts.py monitor tests` | exit 0, no output |

Not executed: any run on Windows or macOS (the candidate's primary environment is
Windows + VS Code, so re-run the commands above there, using `python`).

## Known limitations
- No rule evaluation; no input validation; `loaders.py`, `validation.py`,
  `engine.py` hold only module docstrings.
- Output column padding rule not final (DECISIONS C-1).
- Proposed interpretations P-1..P-31 are unconfirmed.

## Files and responsibilities
| File | Responsibility |
|---|---|
| `alerts.py` | CLI entry point |
| `monitor/models.py` | dataclasses, `describe()`, `format_decimal` |
| `monitor/loaders.py` | (Phase 2) read CSV/JSON |
| `monitor/validation.py` | (Phase 2) input validation |
| `monitor/engine.py` | (Phase 2) rule evaluation |
| `tests/test_models.py` | models and formatting tests |
| `tests/test_cli.py` | CLI foundation tests |
| `examples/*` | sample telemetry, rules, expected output |
| `docs/*` | requirements, decisions, AI log, progress |

## Phase 2 plan
1. Validation + loaders (reject bad input before evaluating anything).
2. Engine: per-rule state, calendar-day windows, edge-triggering per DECISIONS.
3. Output formatting and exit codes; wire into `alerts.py`.
4. Tests first for each rule incl. gaps, cooldown, boundaries, out-of-order dates.
5. Fuller fixture producing all four PDF alert lines.
