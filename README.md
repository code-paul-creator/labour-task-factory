# Harbor Task Factory — Coding Task Factory (pallets/click)

An automated pipeline that **generates, verifies and evaluates** containerized
[Harbor](https://www.harborframework.com/) tasks from `pallets/click`.

Each task asks a model to implement a `click` CLI from a seeded specification (integer ranges, env-var
precedence, `Choice`, repeatable options, boolean flag pairs, usage-error exit codes). Hidden tests check
exact `(exit code, stdout)` on ~28 generated vectors.

## Why this is a good benchmark design
- **Parametric**: every seed gives a different spec and different hidden vectors, so answers cannot be memorised (leakage-resistant) and tasks are unlimited and regenerable.
- **Independent answer key**: expected outputs come from `taskfactory/spec.py::model`, a pure-Python
  re-statement of the spec that never imports click. It is separate from the reference solution and from any model under test.
- **Tests are themselves tested** (`taskfactory/validate.py`):
  1. Harbor layout present and scripts executable
  2. Oracle (`solution/solve.sh`) -> reward 1 (the model's answer key agrees with real click)
  3. Empty solution -> reward 0
  4. 7 injected bugs ("mutants": off-by-one range, env var ignored, wrong default, reversed tags, case-insensitive choice, partial upper-casing, separator ignored) -> all must score 0
- **Diagnostic**: results are broken down by skill category (`env_precedence`, `choice_case`, `flag_order`, `out_of_range`, ...), not just pass/fail.

## Task layout (Harbor standard)
```
tasks/click-cli-spec-0001/
├── instruction.md
├── task.toml
├── environment/Dockerfile      # pins pallets/click at --click-ref
├── solution/solve.sh           # reference click implementation (oracle)
└── tests/test.sh, test_outputs.py, vectors.json, spec.json   # hidden verifier -> /logs/verifier/reward.txt
```

## Quick start
```bash
pip install -r requirements.txt
python -m taskfactory.generate --n 5 --click-ref <verified-baseline-commit>
python -m taskfactory.validate                       # no Docker needed
python -m taskfactory.evaluate --solvers oracle,empty,mutant:env_ignored

# Gemini (one-shot)
export GEMINI_API_KEY=...
python -m taskfactory.evaluate --solvers gemini:gemini-2.5-flash

# Harbor (Docker): oracle check and agent runs
uv tool install harbor
harbor run -p tasks/click-cli-spec-0001 -a oracle
harbor run -p tasks/click-cli-spec-0001 -a claude-code -m anthropic/claude-haiku-4-5
```

## Status / limitations (honest notes)
- Validated locally against click 8.5.0 on 5 committed tasks plus 28 extra seeds. The Harbor/Docker
  oracle run (`harbor run -a oracle`) is **not yet executed** — run it before submitting.
- `--click-ref` defaults to the tag `8.2.1`; replace it with the baseline commit required by the hackathon report.
- The Gemini solver is implemented against the public REST API but has not been run with a live key.
- Pure-Python verification checks behaviour of the CLI, not the click source diff; the next family of tasks
  should modify click itself (bug-fix / feature tasks with `git apply` reference patches).
