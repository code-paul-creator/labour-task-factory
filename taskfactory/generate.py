"""CLI: python -m taskfactory.generate --n 5 --click-ref <verified baseline commit>"""
import argparse
from pathlib import Path

from .render import write_task


def main():
    p = argparse.ArgumentParser(description="Generate Harbor tasks from pallets/click.")
    p.add_argument("--n", type=int, default=5, help="number of tasks (seeds 1..n)")
    p.add_argument("--start-seed", type=int, default=1)
    p.add_argument("--out", default="tasks")
    p.add_argument("--click-ref", default="8.2.1",
                   help="git ref/commit of pallets/click to pin in each Dockerfile "
                        "(use the verified baseline commit from the hackathon report)")
    p.add_argument("--author", default="Your Team")
    p.add_argument("--email", default="team@example.com")
    a = p.parse_args()
    for s in range(a.start_seed, a.start_seed + a.n):
        print("generated", write_task(Path(a.out), s, a.click_ref, a.author, a.email))


if __name__ == "__main__":
    main()
