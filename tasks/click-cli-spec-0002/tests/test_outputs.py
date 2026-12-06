"""Hidden verifier: runs /app/cli.py on every vector and compares (exit code, stdout) exactly."""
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
print("\n".join(fails))
print(f"PASSED {passed}/{total}")
print("RESULT " + json.dumps({"passed": passed, "total": total, "categories": cats}))
sys.exit(0 if passed == total else 1)
