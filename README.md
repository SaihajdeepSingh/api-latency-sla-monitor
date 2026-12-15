# API Latency SLA Monitor

Reads daily API latency/error telemetry (CSV) and rules (JSON). Prints the first
alert of each qualifying episode, ordered by date then rule ID.
Python 3.11+; standard library only, nothing to install.

## Run from the project directory
```sh
python alerts.py telemetry.csv rules.json
python alerts.py examples/demo_telemetry.csv examples/rules.json
```
The demo reproduces all four PDF alerts. The PDF's four-row CSV
(`examples/telemetry.csv`) produces only the September 3 SLA alert.
Exit 0: success (no alerts means empty stdout); 1: invalid input; 2: usage error.

### Use your own files (no copying required)

The CLI accepts two file paths: the telemetry CSV followed by the rules JSON.
Both relative and absolute paths are supported. Files can remain in Downloads,
Documents or any other accessible folder; the `examples/` folder is optional.

Windows PowerShell (both input files in Downloads):

```powershell
python alerts.py "$env:USERPROFILE\Downloads\telemetry.csv" "$env:USERPROFILE\Downloads\rules.json"
```

Use an external CSV with the bundled rules:

```powershell
python alerts.py "$env:USERPROFILE\Downloads\random_telemetry.csv" examples/rules.json
```

Linux/macOS (example):

```sh
python alerts.py "$HOME/Downloads/telemetry.csv" "$HOME/Downloads/rules.json"
```

Quote paths containing spaces. Run these commands from the project directory;
from elsewhere, provide the absolute path to `alerts.py` as well. No GUI or
file upload service is needed: the CLI reads the files directly from disk.

The CSV must include `date,endpoint,p95_ms,error_rate` (dates in `YYYY-MM-DD`,
latency in milliseconds and error rates as fractions, e.g. `0.015` for 1.5%).
The JSON must contain an array of rule objects; see `examples/rules.json` for
valid configurations and `docs/REQUIREMENTS.md` for details.

## Testing and verification

```sh
python -m unittest discover -v
python -m tests.reference --count 3000
python -m tests.mutations
python -m tests.benchmark
```

The first command runs the automated suite. The extended reference check
compares alerts with a separate algorithm; mutation testing checks whether the
tests catch deliberately introduced defects. The benchmark measures engine
performance on a synthetic workload.

## Implementation and assumptions
- Full windows use consecutive calendar days. Gaps invalidate windows; no data
  is invented. First complete qualifying windows and re-entry after a gap may alert.
- State is independent per rule and per run. SLA cooldown counts from the last
  actual alert; expiry alone does not trigger a suppressed episode.
- Percentage baseline excludes today; zero baseline is undefined, and 0% still
  requires growth. Error and volatility windows include today.
- `Decimal` parses/prints numbers; `Fraction` provides exact arithmetic. Strict
  thresholds except inclusive percentage increase and minimum baseline.
- Invalid/duplicate data aborts before output. Extra fields ignored. IDs are
  strings sorted lexicographically. CSV uses Python's strict reader dialect.

## Prompts Given to AI

I used Claude and ChatGPT in a three-phase development workflow, with separate
implementation and independent review steps. The prompts below are brief
paraphrases of the recorded instructions, not verbatim conversation transcripts.

### Phase 1 — Foundation

Act as a senior Python engineer. Study the assessment requirements and build
only the project foundation: a modular folder structure, dataclass models,
`argparse` CLI skeleton, sample CSV/JSON fixtures, initial `unittest` tests,
README, development documentation and `.gitignore`. Use Python's standard
library only. Do not implement the rule engine yet or perform Git operations.
Deliver a reviewable ZIP and explain the design decisions.

### Phase 2 — Functional CLI and rule engine

Review the Phase 1 ZIP against the original assessment before changing code.
Implement CSV/JSON loading, validation, all four monitoring rules, episode-entry
and SLA cooldown logic, chronological output and CLI error handling. Preserve
exact numeric precision, reproduce and fix the decimal-formatting issue with
regression tests, and test missing dates, threshold equality, incomplete
windows, duplicate data and multiple independent rules. Retain the existing
architecture and tests, update documentation and deliver the working Phase 2
ZIP. Do not perform Git operations or start Phase 3.

### Phase 3 — Independent audit and quality assurance

Independently audit the Phase 2 ZIP against the assessment rather than assuming
AI-generated code is correct. Look for hidden edge cases, invalid inputs,
precision errors, state and cooldown bugs, ordering problems and performance
weaknesses. Reproduce defects before fixing them and add regression tests.
Create a separate reference algorithm, randomized and metamorphic tests, and
isolated mutation checks. Optimize repeated window scanning only if alert
results remain unchanged. Benchmark the engine, preserve existing tests,
record assumptions and limitations, update the README and development logs,
and provide a clean submission ZIP. Do not perform Git operations.

### Review and version-control workflow

After each phase, I used a separate AI review to challenge the implementation,
ran the code and tests locally, reviewed the findings, and manually committed
and pushed the verified phase to GitHub. The progression was 22, 46 and 59
passing test methods. The AI was not responsible for committing directly to my
repository. The phase records are in `docs/AI_LOG.md` and `docs/PROGRESS.md`.

## What AI got wrong and what changed

Phase 1 AI used `Decimal.normalize()` to format numbers. It could silently round
`0.015000000000000000000000000001` to `0.015`. Phase 2 fixed it with fixed-point
string formatting and trailing-zero removal, verified by regression tests.
Phase 3 reproduced another bug: trimming identifiers before validation accepted
trailing tabs/newlines. Checking printability first prevents silent alteration.
Rolling counters/sums/min-max queues replace repeated full-window scanning.

Verification results: 59 test methods, 3,000 reference datasets with no
mismatches, 17/17 deliberate mutations detected. Reproduce extended checks with
`python -m tests.reference` and `python -m tests.mutations`. See `docs/` for
assumptions, verification details and limitations. Candidate verification completed on Windows with Python 3.12.10. A fresh GitHub clone passed all 59 tests and reproduced all four expected demo alerts. Final post-cleanup verification also passed all 59 tests. Hidden evaluator tests are not available; the reported checks verify the documented interpretations, not every possible hidden-test expectation.
