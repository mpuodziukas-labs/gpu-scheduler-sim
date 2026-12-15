"""Multi-seed sweep: python3 seeds.py [N]  (default 50 seeds; exit 1 if any invariant fails).
# prevents: a policy ranking read from one seed; reports utilization spread and win counts over N seeds.
"""
import sys
import evaluate
import sim


def sweep(seed_range, policies=None):
    pols = policies or sim.POLICIES
    util = {n: [] for n in pols}
    wins = {n: 0 for n in pols}
    runs = ok = 0
    seed_list = list(seed_range)
    for seed in seed_list:
        jobs = sim.make_workload(seed, evaluate.JOBS)
        best = None
        for name, pol in pols.items():
            res = sim.simulate(jobs, pol, evaluate.NODES, evaluate.G)
            runs += 1
            ok += not sim.check_invariants(res, evaluate.NODES, evaluate.G)
            work = sum(r.job.gpus * r.job.duration for r in res.records)
            span = max(r.end for r in res.records)
            u = work / (evaluate.NODES * evaluate.G * span)
            util[name].append(u)
            if best is None or u > best[1]:
                best = (name, u)
        wins[best[0]] += 1
    return {"seeds": len(seed_list), "runs": runs, "invariant_pass": ok, "util": util, "wins": wins}


def render(s):
    rows = [f"SIMULATION sweep: {s['seeds']} seeds, {evaluate.JOBS} jobs each, "
            f"{evaluate.NODES} nodes x {evaluate.G} GPUs", "",
            "| policy | mean utilization | min | max | highest utilization (seeds) |", "|---|---|---|---|---|"]
    for n, us in s["util"].items():
        rows.append(f"| {n} | {sum(us) / len(us):.1%} | {min(us):.1%} | {max(us):.1%} | {s['wins'][n]}/{s['seeds']} |")
    rows += ["", f"invariants: {s['invariant_pass']}/{s['runs']} runs pass"]
    return "\n".join(rows) + "\n"


def main(argv):
    n = int(argv[0]) if argv else 50
    s = sweep(range(1, n + 1))
    print(render(s), end="")
    return 0 if s["invariant_pass"] == s["runs"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
