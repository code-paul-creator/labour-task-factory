"""Seeded task specs, test vectors, and an INDEPENDENT pure-Python reference model.

The model never imports click. Expected outputs for the hidden tests come from this
model, so the answer key is established independently of click, of the reference
solution, and of any model under evaluation.
"""
import random

MODE_WORDS = ["fast", "slow", "eco", "turbo", "safe", "debug", "lazy", "strict", "plain", "rich"]
TAGS = ["red", "blue", "green", "gold", "teal", "plum", "gray", "navy"]
NAMES = ["alice", "bob", "carol", "dave", "erin", "frank", "grace", "heidi"]
PREFIXES = ["APP", "TOOL", "SVC", "RUNNER", "JOB", "FACTORY"]


def make_spec(seed: int) -> dict:
    r = random.Random(seed)
    lo = r.randint(0, 3)
    hi = r.randint(6, 20)
    modes = r.sample(MODE_WORDS, 3)
    return {
        "seed": seed,
        "lo": lo,
        "hi": hi,
        "default": r.randint(lo, hi),
        "modes": modes,
        "default_mode": r.choice(modes),
        "sep": r.choice([",", ";", "|", "+"]),
        "env_var": f"{r.choice(PREFIXES)}_COUNT",
        "tags": r.sample(TAGS, 4),
        "names": r.sample(NAMES, 3),
    }


def model(spec: dict, argv: list, env: dict):
    """Return (exit_code, stdout) the CLI must produce. Usage errors -> (2, '')."""
    count = None
    mode = spec["default_mode"]
    tags = []
    sep = spec["sep"]
    loud = False
    pos = []
    valopts = {"-c": "count", "--count": "count", "--mode": "mode",
               "-t": "tag", "--tag": "tag", "--sep": "sep"}

    def assign(key, val):
        nonlocal count, mode, sep
        if key == "count":
            count = val
        elif key == "mode":
            mode = val
        elif key == "tag":
            tags.append(val)
        elif key == "sep":
            sep = val

    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--loud":
            loud = True
        elif a == "--quiet":
            loud = False
        elif a in valopts:
            if i + 1 >= len(argv):
                return 2, ""
            assign(valopts[a], argv[i + 1])
            i += 1
        elif a.startswith("--") and "=" in a and a.split("=", 1)[0] in valopts:
            k, v = a.split("=", 1)
            assign(valopts[k], v)
        elif a.startswith("-"):
            return 2, ""
        else:
            pos.append(a)
        i += 1

    raw = count if count is not None else env.get(spec["env_var"])
    if raw is None:
        n = spec["default"]
    else:
        try:
            n = int(raw)
        except ValueError:
            return 2, ""
        if not (spec["lo"] <= n <= spec["hi"]):
            return 2, ""
    if mode not in spec["modes"] or len(pos) != 1:
        return 2, ""
    line = f"{pos[0]}|count={n}|mode={mode}|tags={sep.join(tags) if tags else '-'}"
    return 0, (line.upper() if loud else line) + "\n"


def make_vectors(spec: dict) -> list:
    r = random.Random(spec["seed"] * 7919 + 1)
    lo, hi, d = spec["lo"], spec["hi"], spec["default"]
    modes, tags, name, ev = spec["modes"], spec["tags"], spec["names"][0], spec["env_var"]
    in_range = [x for x in range(lo, hi + 1) if x != d]
    mid = r.choice(in_range)
    other = r.choice([x for x in in_range if x != mid])
    raw = []

    def add(cat, argv, env=None):
        raw.append({"category": cat, "argv": argv, "env": env or {}})

    add("default", [name])
    add("boundary_valid", [name, "--count", str(hi)])
    add("boundary_valid", [name, "-c", str(lo)])
    add("out_of_range", [name, "--count", str(hi + 1)])
    add("out_of_range", [name, "--count", str(lo - 1)])
    add("non_int", [name, "--count=abc"])
    add("choice_valid", [name, "--mode", modes[1]])
    add("choice_case", [name, "--mode", modes[0].upper()])
    add("choice_invalid", [name, "--mode", "zzz"])
    add("multi_tag", [name, "-t", tags[0], "-t", tags[1], "--tag", tags[2]])
    add("separator", [name, "-t", tags[0], "-t", tags[1], "--sep", "/"])
    add("flag", [name, "--loud", "-t", tags[0]])
    add("flag_order", [name, "--loud", "--quiet"])
    add("flag_order", [name, "--quiet", "--loud"])
    add("missing_arg", [])
    add("extra_arg", [name, "extra"])
    add("env_default", [name], {ev: str(mid)})
    add("env_precedence", [name, "--count", str(other)], {ev: str(mid)})
    add("env_invalid", [name], {ev: str(hi + 1)})
    add("env_invalid", [name], {ev: "abc"})
    add("unknown_option", [name, "--bogus"])
    add("missing_value", [name, "--count"])
    for _ in range(6):
        argv = []
        opts = r.sample(["count", "mode", "tag", "sep", "flag"], r.randint(1, 5))
        for o in opts:
            if o == "count":
                argv += ["--count", str(r.randint(lo, hi))]
            elif o == "mode":
                argv += ["--mode", r.choice(modes)]
            elif o == "tag":
                for t in r.sample(tags, r.randint(1, 3)):
                    argv += ["-t", t]
            elif o == "sep":
                argv += ["--sep", r.choice([":", "~", " & "])]
            else:
                argv += [r.choice(["--loud", "--quiet"])]
        # insert the positional NAME at a token boundary (never between an option and its value)
        bounds, i = [0], 0
        while i < len(argv):
            i += 1 if argv[i] in ("--loud", "--quiet") else 2
            bounds.append(i)
        k = r.choice(bounds)
        argv = argv[:k] + [r.choice(spec["names"])] + argv[k:]
        env = {ev: str(r.randint(lo, hi))} if r.random() < 0.4 else {}
        add("random_combo", argv, env)

    for v in raw:
        v["exit_code"], v["stdout"] = model(spec, v["argv"], v["env"])
    return raw
