import hashlib, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import pytest
import sim, evaluate

NODES, G = 8, 8
JOBS = sim.make_workload(seed=7, n=500)
GOOD = ["fifo", "easy_backfill", "gang_binpack"]


def run(name, jobs=JOBS, policies=sim.POLICIES):
    return sim.simulate(jobs, policies[name], NODES, G)


# covers: R2
def test_workload_shape_and_seed():
    assert len(JOBS) == 500
    assert JOBS == sim.make_workload(seed=7, n=500)
    assert JOBS != sim.make_workload(seed=8, n=500)
    assert any(j.gpus > G for j in JOBS) and any(j.gpus == 1 for j in JOBS)


# covers: R4
@pytest.mark.parametrize("name", GOOD)
def test_good_policies_hold_all_invariants(name):
    assert sim.check_invariants(run(name), NODES, G) == []
    assert len(run(name).records) == 500


# covers: R3
@pytest.mark.parametrize("name", GOOD)
def test_never_overallocates_a_node(name):
    res = run(name)
    events = []
    for r in res.records:
        for n, k in r.alloc.items():
            events += [(r.start, 1, n, k), (r.end, 0, n, -k)]
    use = [0] * NODES
    for _, _, n, d in sorted(events):
        use[n] += d
        assert 0 <= use[n] <= G


# covers: R4
@pytest.mark.parametrize("name", GOOD)
def test_gang_all_or_nothing(name):
    for r in run(name).records:
        assert sum(r.alloc.values()) == r.job.gpus
        if r.job.gpus > G:
            assert all(k == G for k in r.alloc.values())
        else:
            assert len(r.alloc) == 1


# covers: R5
def test_backfill_never_delays_head_reservation():
    res = run("easy_backfill")
    assert res.reservations, "no reservation was ever made, test is vacuous"
    by_id = {r.job.id: r for r in res.records}
    for jid, reserved in res.reservations.items():
        assert by_id[jid].start <= reserved


# covers: R5
def test_backfill_actually_backfills():
    res = run("easy_backfill")
    assert res.backfilled > 0


# covers: R2
def test_determinism_same_seed_same_hash():
    def h(seed):
        return hashlib.sha256(evaluate.report(seed).encode()).hexdigest()
    assert h(7) == h(7)
    assert h(7) != h(8)


# covers: R6
def test_planted_overallocation_is_caught():
    res = run("BUG_overallocate", policies=sim.BUGGY)
    bad = sim.check_invariants(res, NODES, G)
    assert any("over-allocated" in b for b in bad)


# covers: R6
def test_planted_partial_gang_is_caught():
    res = run("BUG_partial_gang", policies=sim.BUGGY)
    assert any("all-or-nothing" in b for b in sim.check_invariants(res, NODES, G))


# covers: R6
def test_planted_greedy_backfill_is_caught():
    res = run("BUG_greedy_backfill", policies=sim.BUGGY)
    assert any("reservation" in b for b in sim.check_invariants(res, NODES, G))


# covers: R7
def test_evaluate_exits_nonzero_if_invariant_fails(monkeypatch):
    monkeypatch.setitem(sim.POLICIES, "fifo", sim.BUGGY["BUG_overallocate"])
    assert evaluate.main([]) != 0


# covers: R8
def test_readme_matches_output():
    readme = (pathlib.Path(__file__).parent.parent / "README.md").read_text()
    assert evaluate.report(evaluate.SEED).strip() in readme, "README output drifted from evaluate.py"


# covers: R1
def test_table_rows_and_exit_code(capsys):
    assert evaluate.main([]) == 0
    out = capsys.readouterr().out
    assert "| fifo | 77.9% | 94.9 | 252 | 1503 | 38.3% | PASS |" in out
    assert "| easy_backfill | 82.2% | 41.4 | 153 | 1424 | 33.3% | PASS |" in out
    assert "| gang_binpack | 83.0% | 33.0 | 189 | 1410 | 37.7% | PASS |" in out


# covers: R2
def test_output_hash_is_pinned_and_workload_ranges():
    assert "output sha256: b56e27b0507a64ab" in evaluate.report(7)
    assert {j.gpus for j in JOBS} <= {1, 2, 4, 8, 16, 32}
    assert {j.priority for j in JOBS} == {0, 1, 2}
    arrivals = [j.arrival for j in JOBS]
    assert arrivals == sorted(arrivals)


# covers: R9
def test_sim_and_evaluate_import_only_the_standard_library():
    import ast
    root = pathlib.Path(__file__).parent.parent
    for name in ("sim.py", "evaluate.py"):
        tree = ast.parse((root / name).read_text())
        mods = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                mods.add((node.module or "").split(".")[0])
        assert mods, f"{name}: no imports found, test is vacuous"
        assert all(m in sys.stdlib_module_names or m == "sim" for m in mods), (name, mods)
