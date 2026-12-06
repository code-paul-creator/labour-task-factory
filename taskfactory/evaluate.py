"""Evaluate solvers on the generated tasks and report pass rate overall and per skill category.

Solvers:  oracle | empty | mutant:<name> | gemini:<model-name>   (comma-separated list)
Gemini needs GEMINI_API_KEY. This is a direct one-shot evaluation (instruction -> cli.py);
for full agentic runs use Harbor:  harbor run -p tasks/<task> -a <agent> -m <model>
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from .render import render_cli

PROMPT = """You are solving a programming task. Read the specification and reply with ONLY the complete
contents of /app/cli.py as a single Python code block, no explanation.

{instruction}"""


def gemini_solve(model: str, instruction: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": PROMPT.format(instruction=instruction)}]}],
                       "generationConfig": {"temperature": 0}}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json",
                                             "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.load(r)
    text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    m = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
    return m.group(1) if m else text


def get_source(solver: str, task: Path):
    spec = json.loads((task / "tests" / "spec.json").read_text())
    if solver == "oracle":
        return render_cli(spec)
    if solver == "empty":
        return None
    if solver.startswith("mutant:"):
        return render_cli(spec, solver.split(":", 1)[1])
    if solver.startswith("gemini:"):
        return gemini_solve(solver.split(":", 1)[1], (task / "instruction.md").read_text())
    raise SystemExit(f"unknown solver {solver}")


def score(task: Path, source) -> dict:
    d = Path(tempfile.mkdtemp())
    if source is not None:
        (d / "cli.py").write_text(source)
    p = subprocess.run([sys.executable, str(task / "tests" / "test_outputs.py")],
                       env=dict(os.environ, APP_DIR=str(d)), capture_output=True, text=True)
    line = [l for l in p.stdout.splitlines() if l.startswith("RESULT ")][-1]
    return json.loads(line[7:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="tasks")
    ap.add_argument("--solvers", default="oracle,empty")
    ap.add_argument("--out", default="reports/eval_results.json")
    a = ap.parse_args()
    tasks = sorted(Path(a.tasks).glob("click-cli-spec-*"))
    summary = {}
    for solver in a.solvers.split(","):
        cats, solved, passed, total = {}, 0, 0, 0
        for t in tasks:
            try:
                r = score(t, get_source(solver, t))
            except Exception as e:  # API/network error counts as a failed attempt
                print(f"[{solver}] {t.name}: ERROR {e}", file=sys.stderr)
                continue
            solved += r["passed"] == r["total"]
            passed += r["passed"]
            total += r["total"]
            for c, (ok, n) in r["categories"].items():
                x = cats.setdefault(c, [0, 0])
                x[0] += ok
                x[1] += n
        summary[solver] = {"tasks_fully_solved": f"{solved}/{len(tasks)}",
                           "check_pass_rate": round(passed / total, 3) if total else None,
                           "by_category": {c: round(ok / n, 2) for c, (ok, n) in cats.items()}}
        print(f"{solver:28s} solved {solved}/{len(tasks)}  checks {passed}/{total}")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
