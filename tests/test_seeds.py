"""seeds.py: 50-seed sweep is deterministic, counts invariants, and ranks policies per seed."""
import seeds


def test_sweep_counts_every_run():
    s = seeds.sweep(range(1, 6))
    assert s["runs"] == 5 * 3
    assert s["invariant_pass"] == s["runs"]


def test_sweep_is_deterministic():
    assert seeds.render(seeds.sweep(range(1, 4))) == seeds.render(seeds.sweep(range(1, 4)))


def test_render_names_seed_count():
    out = seeds.render(seeds.sweep(range(1, 4)))
    assert "3 seeds" in out and "fifo" in out


def test_planted_bug_policy_is_caught():
    import sim
    s = seeds.sweep(range(1, 4), policies={"bug": sim.bug_overallocate})
    assert s["invariant_pass"] < s["runs"]
