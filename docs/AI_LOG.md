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

## Human review
Pending. Nothing has been reviewed, run, committed or pushed by the candidate yet.
