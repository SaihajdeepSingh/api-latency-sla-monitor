# Progress

## Status
Phase 2 (working CLI) complete in the assistant's environment. Human review pending.
Phase 3 not started and not authorised.

## Implemented
CSV/JSON loading and validation, four rules, cooldown, sorted padded output,
error handling, demo fixture, Decimal formatting fix.

## Files
| File | Responsibility |
|---|---|
| `alerts.py` | CLI, errors, exit codes |
| `monitor/models.py` | dataclasses, descriptions, `format_decimal` |
| `monitor/validation.py` | value checks, `InputError` |
| `monitor/loaders.py` | CSV/JSON loading |
| `monitor/engine.py` | rule conditions, alert state, output lines |
| `tests/` | models, loading, engine, CLI |
| `examples/` | abbreviated and demo fixtures |

## Test results (Linux, Python 3.12.3)
46 test methods (many with subtests), all passing; compileall clean; both example
outputs match. 100 rules over 100,000 rows ran in about 4 s.

## Known limitations
Both files are held in memory. Windows are recomputed daily (O(rows*window) per
rule). Not run on Windows, macOS or Python 3.11 in Phase 2. Ambiguities are listed
in `DECISIONS.md`.

## Pending / Phase 3 priorities
1. Candidate review on Windows and Python 3.11 if available.
2. Independent audit of the interpretations (gaps, strict rejection, id order).
3. Hidden-case preparation, final README check against the one-page limit.
