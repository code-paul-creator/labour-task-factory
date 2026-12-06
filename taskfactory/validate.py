"""Validate every generated task WITHOUT Docker (Harbor's own oracle run is the final gate).

Per task:
  1. structure     required Harbor files exist, scripts executable, task.toml sections present
  2. oracle        solution/solve.sh -> tests/test.sh must give reward 1
  3. empty         no solution -> reward 0 (tests are not trivially satisfied)
  4. mutants       each injected bug -> reward 0 (tests discriminate; not just 'does it run')
  5. key vs click  the independent model's answer key agrees with real click (done by step 2)
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .render import MUTATIONS, render_cli

REQUIRED = ["instruction.md", "task.toml", "environment/Dockerfile", "solution/solve.sh",
            "tests/test.sh", "tests/test_outputs.py", "tests/vectors.json"]


def run_tests(task: Path, app_dir: Path) -> int:
    log = Path(tempfile.mkdtemp())
    env = dict(os.environ, APP_DIR=str(app_dir), TESTS_DIR=str(task / "tests"), LOG_DIR=str(log))
    subprocess.run(["bash", str(task / "tests" / "test.sh")], env=env, capture_output=True, text=True)
    return int((log / "reward.txt").read_text().strip())


def validate_task(task: Path) -> dict:
    res = {"task": task.name, "checks": {}}
    missing = [f for f in REQUIRED if not (task / f).exists()]
    toml = (task / "task.toml").read_text() if (task / "task.toml").exists() else ""
    ok_struct = not missing and all(s in toml for s in ("[metadata]", "[verifier]", "[agent]", "[environment]"))
    ok_struct = ok_struct and all(os.access(task / f, os.X_OK) for f in ("solution/solve.sh", "tests/test.sh"))
    res["checks"]["structure"] = ok_struct

    app = Path(tempfile.mkdtemp())
    env = dict(os.environ, APP_DIR=str(app))
    subprocess.run(["bash", str(task / "solution" / "solve.sh")], env=env, check=True)
    res["checks"]["oracle_reward_1"] = run_tests(task, app) == 1
    res["checks"]["empty_reward_0"] = run_tests(task, Path(tempfile.mkdtemp())) == 0

    spec = json.loads((task / "tests" / "spec.json").read_text())
    caught = {}
    for m in MUTATIONS:
        d = Path(tempfile.mkdtemp())
        (d / "cli.py").write_text(render_cli(spec, m))
        caught[m] = run_tests(task, d) == 0
    res["mutants_caught"] = caught
    res["checks"]["all_mutants_caught"] = all(caught.values())
    res["passed"] = all(res["checks"].values())
    return res


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tasks", default="tasks")
    p.add_argument("--report", default="reports/validation_report.json")
    a = p.parse_args()
    results = [validate_task(t) for t in sorted(Path(a.tasks).glob("click-cli-spec-*"))]
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(results, indent=1) + "\n")
    for r in results:
        print(("PASS" if r["passed"] else "FAIL"), r["task"], r["checks"])
        if not r["passed"]:
            print("   mutants:", r["mutants_caught"])
    sys.exit(0 if results and all(r["passed"] for r in results) else 1)


if __name__ == "__main__":
    main()
