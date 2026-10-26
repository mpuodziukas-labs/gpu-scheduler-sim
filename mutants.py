"""Mutation check: flip each decision in a scratch copy, the matching tests must go RED.
A control copy must pass first. A mutant that hangs past TIMEOUT counts as killed.
Usage: python3 mutants.py [repo_dir]   (default: the directory holding this file)"""
import pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent
TIMEOUT = 120                                           # seconds per test run
T = "tests/test_sim.py"
S = "sim.py"
V = "evaluate.py"
# (name, file, text to remove, text to put in, test file that must fail)
MUTANTS = [
    ("place: first fit takes the last candidate", S, "else cands[0])", "else cands[-1])", T),
    ("place: best fit prefers the emptiest node", S, "key=lambda n: (free[n], n)", "key=lambda n: (-free[n], n)", T),
    ("place: a gang needs one node fewer", S, "k = job.gpus // g", "k = job.gpus // g - 1", T),
    ("place: a sub-node job needs no free GPU", S, "if f >= job.gpus]", "if f >= 0]", T),
    ("shadow: running jobs are released latest first", S, "for end, _, alloc in sorted(ctx.running):", "for end, _, alloc in sorted(ctx.running, reverse=True):", T),
    ("backfill: the shadow check lets a late job in", S, "if respect_shadow and ctx.t + j.duration > sh:", "if respect_shadow and ctx.t + j.duration > sh + 1000:", T),
    ("backfill: the shadow is never respected", S, "_backfill(ctx, True)", "_backfill(ctx, False)", T),
    ("backfill: the reservation is overwritten each pass", S, 'ctx.state.setdefault("reservations", {}).setdefault(head.id, sh)', 'ctx.state.setdefault("reservations", {})[head.id] = sh', T),
    ("binpack: lowest priority goes first", S, "key=lambda j: (-j.priority, -j.gpus, j.arrival, j.id)", "key=lambda j: (j.priority, -j.gpus, j.arrival, j.id)", T),
    ("binpack: smallest job goes first", S, "key=lambda j: (-j.priority, -j.gpus, j.arrival, j.id)", "key=lambda j: (-j.priority, j.gpus, j.arrival, j.id)", T),
    ("binpack: best fit is off", S, "place(ctx.free, j, ctx.g, best_fit=True)", "place(ctx.free, j, ctx.g, best_fit=False)", T),
    ("bug: the greedy backfill respects its reservation", S, "_backfill(ctx, False)  # computes", "_backfill(ctx, True)  # computes", T),
    ("bug: the partial gang starts whole", S, "a = dict(list(a.items())[:-1])", "a = dict(list(a.items())[:])", T),
    ("workload: arrival rate moves", S, "rng.expovariate(1 / 2.8)", "rng.expovariate(1 / 2.9)", T),
    ("workload: priority 2 is never drawn", S, "rng.choice([0, 1, 2])", "rng.choice([0, 1])", T),
    ("workload: the duration scale moves", S, "rng.lognormvariate(3.0, 0.8)", "rng.lognormvariate(3.1, 0.8)", T),
    ("frag: idle share is inverted", S, "(1 - max(free) / sum(free))", "(max(free) / sum(free))", T),
    ("check: a short allocation passes", S, "if sum(r.alloc.values()) != j.gpus:", "if sum(r.alloc.values()) > j.gpus:", T),
    ("check: node over-allocation needs 100 extra GPUs", S, "if use[n] > g:", "if use[n] > g + 100:", T),
    ("check: a late start is tolerated", S, "if start[jid] > reserved:", "if start[jid] > reserved + 10**9:", T),
    ("check: releases sort after starts", S, "ev += [(r.start, 1, n, k, j.id), (r.end, 0, n, -k, j.id)]", "ev += [(r.start, 0, n, k, j.id), (r.end, 1, n, -k, j.id)]", T),
    ("report: utilization is halved", V, "{work / (NODES * G * span):.1%}", "{work / (NODES * G * span) / 2:.1%}", T),
    ("report: the p95 index shifts by one", V, "xs[min(len(xs) - 1, int(p * len(xs)))]", "xs[min(len(xs) - 1, int(p * len(xs)) - 1)]", T),
    ("cli: a failed invariant exits 0", V, 'return 1 if "FAIL" in out.split("\\n\\n", 1)[1] else 0', "return 0", T),
]


def pytest_rc(tree, test):
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test],
                           cwd=tree, capture_output=True, timeout=TIMEOUT,
                           env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    except subprocess.TimeoutExpired:
        return 124                                      # a mutant that hangs the tests is caught
    return r.returncode


def fresh(tmp, name):
    dst = pathlib.Path(tmp) / name
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    return dst


def main():
    killed = 0
    tests = sorted({m[4] for m in MUTANTS})
    with tempfile.TemporaryDirectory() as tmp:
        for t in tests:
            if pytest_rc(fresh(tmp, "control-" + pathlib.Path(t).stem), t) != 0:
                print(f"control FAIL {t}"); return 1
        print(f"control {len(tests)}/{len(tests)} test files pass unmodified")
        for i, (name, f, old, new, test) in enumerate(MUTANTS):
            tree = fresh(tmp, f"m{i}")
            src = (tree / f).read_text()
            if src.count(old) != 1:
                print(f"mutant {name}: pattern matched {src.count(old)} times, want 1"); return 1
            (tree / f).write_text(src.replace(old, new, 1))
            red = pytest_rc(tree, test) != 0
            killed += red
            print(f"{'RED ' if red else 'LIVE'} {name}")
    print(f"mutants killed {killed}/{len(MUTANTS)}")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
