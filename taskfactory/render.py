"""Render a spec into a Harbor task directory (instruction, task.toml, environment, solution, tests)."""
import json
import stat
from pathlib import Path

from .spec import make_spec, make_vectors, model

MUTATIONS = ["range_off_by_one", "env_ignored", "wrong_default", "tag_order_reversed",
             "mode_case_insensitive", "loud_partial", "sep_ignored"]


def render_cli(spec: dict, mutation: str = None) -> str:
    """Reference click implementation; `mutation` injects a known bug (used to test the tests)."""
    hi = spec["hi"] - 1 if mutation == "range_off_by_one" else spec["hi"]
    d = spec["default"]
    if mutation == "wrong_default":
        d = d + 1 if d < spec["hi"] else d - 1
    envvar = "None" if mutation == "env_ignored" else repr(spec["env_var"])
    cs = ", case_sensitive=False" if mutation == "mode_case_insensitive" else ""
    tags = "reversed(tags)" if mutation == "tag_order_reversed" else "tags"
    sep = repr(",") if mutation == "sep_ignored" else "sep"
    loud = ("line.split('|', 1)[0].upper() + '|' + line.split('|', 1)[1]"
            if mutation == "loud_partial" else "line.upper()")
    return f'''import click


@click.command()
@click.argument("name")
@click.option("-c", "--count", type=click.IntRange({spec["lo"]}, {hi}), default={d}, envvar={envvar})
@click.option("--mode", type=click.Choice({spec["modes"]!r}{cs}), default={spec["default_mode"]!r})
@click.option("-t", "--tag", "tags", multiple=True)
@click.option("--sep", default={spec["sep"]!r})
@click.option("--loud/--quiet", default=False)
def main(name, count, mode, tags, sep, loud):
    joined = {sep}.join({tags}) if tags else "-"
    line = f"{{name}}|count={{count}}|mode={{mode}}|tags={{joined}}"
    click.echo({loud} if loud else line)


if __name__ == "__main__":
    main()
'''


def render_instruction(spec: dict) -> str:
    ex_argv = [spec["names"][1], "--count", str(spec["hi"]), "-t", spec["tags"][0], "--loud"]
    _, ex_out = model(spec, ex_argv, {})
    return f"""# Implement a CLI with `click`

The `click` library is installed in this environment. Write a command-line program in
`/app/cli.py` built with `click` (a single `@click.command()`; no subcommands). It is
run as `python /app/cli.py [OPTIONS] NAME`.

## Interface

- Argument `NAME`: exactly one required positional argument.
- `-c` / `--count INTEGER`: an integer in the inclusive range **{spec["lo"]} to {spec["hi"]}**.
  Default **{spec["default"]}**. If the option is not given on the command line, the value of the
  environment variable `{spec["env_var"]}` is used when it is set. A command-line value always wins
  over the environment variable, and the environment variable wins over the default.
- `--mode TEXT`: one of {", ".join(f"`{m}`" for m in spec["modes"])} (case-sensitive).
  Default `{spec["default_mode"]}`.
- `-t` / `--tag TEXT`: may be repeated; tags are kept in the order given.
- `--sep TEXT`: separator used to join tags. Default `{spec["sep"]}`.
- `--loud` / `--quiet`: boolean flag pair, default `--quiet`. If both are given, the last one wins.

## Output

On success, print exactly one line to stdout and exit with code 0:

```
NAME|count=COUNT|mode=MODE|tags=TAGS
```

`TAGS` is the tags joined with the separator, or a single `-` if no tags were given. With `--loud`,
the **entire** line is upper-cased.

Example (illustrative): `python /app/cli.py {" ".join(ex_argv)}` prints
`{ex_out.strip()}`.

## Errors

Any invalid usage (out-of-range or non-integer count, whether given on the command line or via the
environment variable; invalid mode; missing or extra `NAME`; unknown option; option missing its
value) must exit with code **2** and print nothing to stdout.
"""


TASK_TOML = """version = "1.0"

[metadata]
author_name = "{author}"
author_email = "{email}"
difficulty_explanation = "Requires exact click semantics: IntRange bounds, envvar precedence, Choice case-sensitivity, multiple options, boolean flag pairs and usage-error exit codes."
category = "software-engineering"
tags = ["python", "click", "cli", "generated", "seed-{seed}"]

[verifier]
timeout_sec = 300.0

[agent]
timeout_sec = 600.0

[environment]
build_timeout_sec = 600.0
"""

DOCKERFILE = """FROM python:3.12-slim

# Baseline of pallets/click used by this task (set with --click-ref when generating).
RUN apt-get update && apt-get install -y --no-install-recommends git \\
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "git+https://github.com/pallets/click.git@{ref}"

WORKDIR /app
"""

SOLVE_SH = """#!/bin/bash
set -e
APP_DIR="${{APP_DIR:-/app}}"
mkdir -p "$APP_DIR"
cat > "$APP_DIR/cli.py" << 'PYEOF'
{code}PYEOF
"""

TEST_SH = """#!/bin/bash
TESTS_DIR="${TESTS_DIR:-/tests}"
LOG_DIR="${LOG_DIR:-/logs/verifier}"
mkdir -p "$LOG_DIR"
if python3 "$TESTS_DIR/test_outputs.py"; then
  echo 1 > "$LOG_DIR/reward.txt"
else
  echo 0 > "$LOG_DIR/reward.txt"
fi
"""

TEST_PY = '''"""Hidden verifier: runs /app/cli.py on every vector and compares (exit code, stdout) exactly."""
import json
import os
import subprocess
import sys
from pathlib import Path

data = json.loads((Path(__file__).parent / "vectors.json").read_text())
app = Path(os.environ.get("APP_DIR", "/app")) / "cli.py"
cats, fails, passed = {}, [], 0
total = len(data["vectors"])
for v in data["vectors"]:
    c = cats.setdefault(v["category"], [0, 0])
    c[1] += 1
    if not app.exists():
        got = ("missing", "")
    else:
        env = dict(os.environ)
        env.pop(data["env_var"], None)
        env.update(v["env"])
        try:
            p = subprocess.run([sys.executable, str(app), *v["argv"]], capture_output=True,
                               text=True, env=env, timeout=15)
            got = (p.returncode, p.stdout)
        except Exception as e:  # timeout etc.
            got = ("error", str(e))
    if got == (v["exit_code"], v["stdout"]):
        passed += 1
        c[0] += 1
    else:
        fails.append(f"FAIL [{v['category']}] argv={v['argv']} env={v['env']} "
                     f"expected={(v['exit_code'], v['stdout'])!r} got={got!r}")
print("\\n".join(fails))
print(f"PASSED {passed}/{total}")
print("RESULT " + json.dumps({"passed": passed, "total": total, "categories": cats}))
sys.exit(0 if passed == total else 1)
'''


def write_task(out_root: Path, seed: int, click_ref: str, author: str, email: str) -> Path:
    spec = make_spec(seed)
    task = out_root / f"click-cli-spec-{seed:04d}"
    for d in ("environment", "solution", "tests"):
        (task / d).mkdir(parents=True, exist_ok=True)
    (task / "instruction.md").write_text(render_instruction(spec))
    (task / "task.toml").write_text(TASK_TOML.format(author=author, email=email, seed=seed))
    (task / "environment" / "Dockerfile").write_text(DOCKERFILE.format(ref=click_ref))
    solve = task / "solution" / "solve.sh"
    solve.write_text(SOLVE_SH.format(code=render_cli(spec)))
    test_sh = task / "tests" / "test.sh"
    test_sh.write_text(TEST_SH)
    (task / "tests" / "test_outputs.py").write_text(TEST_PY)
    (task / "tests" / "vectors.json").write_text(json.dumps(
        {"env_var": spec["env_var"], "vectors": make_vectors(spec)}, indent=1) + "\n")
    (task / "tests" / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
    for f in (solve, test_sh):
        f.chmod(f.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return task
