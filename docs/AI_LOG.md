# AI log

Only real events are recorded. Human verification is NOT claimed anywhere here.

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
Phase 2: pending.
