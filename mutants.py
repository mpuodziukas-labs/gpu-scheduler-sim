"""Mutation check: break one rule of sim.py in a scratch copy, the tests must go RED.
A control copy must pass first. A mutant that hangs past 120 s counts as killed.
Usage: python3 mutants.py"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
TIMEOUT = 120
# (name, file, text to take out, text to put in)
MUTANTS = [
    ("checker: node over-allocation goes unreported", "sim.py", "if use[n] > g:", "if use[n] > g + 1000:"),
    ("checker: a partial gang start goes unreported", "sim.py", "if sum(r.alloc.values()) != j.gpus:", "if False:"),
    ("checker: a start after the reservation goes unreported", "sim.py", "if start[jid] > reserved:", "if False:"),
    ("backfill: the reservation is ignored", "sim.py", "if respect_shadow and ctx.t + j.duration > sh:", "if False:"),
    ("placement: a gang may take part-used nodes", "sim.py", "empty = [n for n, f in enumerate(free) if f == g]", "empty = [n for n, f in enumerate(free) if f > 0]"),
    ("binpack: priority order is dropped", "sim.py", "key=lambda j: (-j.priority, -j.gpus, j.arrival, j.id)", "key=lambda j: (-j.gpus, j.arrival, j.id)"),
]


def pytest_rc(tree):
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
                           cwd=tree, capture_output=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return 124
    return r.returncode


def fresh(tmp, name):
    dst = pathlib.Path(tmp) / name
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    return dst


def main():
    killed = 0
    with tempfile.TemporaryDirectory() as tmp:
        if pytest_rc(fresh(tmp, "control")) != 0:
            print("control FAIL: the unmodified copy does not pass its tests")
            return 1
        print("control: unmodified copy passes")
        for i, (name, f, old, new) in enumerate(MUTANTS):
            tree = fresh(tmp, f"m{i}")
            src = (tree / f).read_text()
            if src.count(old) != 1:
                print(f"mutant {name}: pattern matched {src.count(old)} times, want 1")
                return 1
            (tree / f).write_text(src.replace(old, new, 1))
            red = pytest_rc(tree) != 0
            killed += red
            print(f"{'RED ' if red else 'LIVE'} {name}")
    print(f"mutants killed {killed}/{len(MUTANTS)}")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
