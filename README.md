# gpu-scheduler-sim

Proves: GPU job scheduling trade-offs, as a labelled simulation with invariant checks. Verify in 60s: `python3 evaluate.py`.

Where this fits: NIST SP 800-53 Rev. 5 families System and Communications Protection; System and Information Integrity (family names only, no control text claimed). Sources in SOURCES.md.

Shows how queue policy choice (FIFO, EASY backfill, gang-aware bin-packing) changes GPU utilization, wait time and fragmentation on a shared accelerator cluster, using a seeded simulation.

This is a SIMULATION. It needs no GPU, runs on the Python 3 standard library, and costs nothing to run.

## Ticket

| Field | Value |
|---|---|
| Ticket | gpu-scheduler-sim 2026-10-25 |
| Status | LIVE |
| Severity of a false pass | A scheduling policy that over-allocates a node, starts a partial gang or delays a reserved head job is judged sound because every invariants cell printed PASS, and the utilization and wait figures quoted from the table are not real. |
| Scope (in) | A seeded discrete-event simulation of the policies fifo, easy_backfill and gang_binpack on a synthetic workload, an independent replay of the schedule log that checks the invariants, and three planted buggy policies the checker must report. |
| Out of scope | Real cluster behavior, vendor schedulers, preemption, migration, topology, failures, quotas, multi-tenant isolation and statistical significance across seeds (see Limitations). |
| Owner | Michael Puodziukas, michael@puodziukas.dev |
| Opened | 2026-10-10 |
| Last verified | 2026-10-25, `output sha256: b56e27b0507a64ab` |
| Oracle | `python3 evaluate.py`, last line `output sha256: b56e27b0507a64ab`; `python3 mutants.py`, last line `mutants killed 24/24` |
| Dependencies | Runtime: Python 3 standard library only. Test: pytest (also needed by mutants.py). |
| Supported platforms | macOS (both oracles measured here, rc=0); Linux through the ubuntu-latest runner in .github/workflows/ci.yml (not measured here). |

## Quick start

```bash
python3 evaluate.py
python3 mutants.py
```

## Run it in 60 seconds

```
python3 evaluate.py
python3 -m pip install pytest && python3 -m pytest -q
```

`evaluate.py` finishes in about a second and exits nonzero if any scheduling invariant fails. Output:

```
SIMULATION (synthetic workload, not a production scheduler): seed=7, 500 jobs, 8 nodes x 8 GPUs

| policy | utilization | mean wait (min) | p95 wait (min) | makespan (min) | fragmentation | invariants |
|---|---|---|---|---|---|---|
| fifo | 77.9% | 94.9 | 252 | 1503 | 38.3% | PASS |
| easy_backfill | 82.2% | 41.4 | 153 | 1424 | 33.3% | PASS |
| gang_binpack | 83.0% | 33.0 | 189 | 1410 | 37.7% | PASS |

output sha256: b56e27b0507a64ab
```

Columns: utilization = GPU-minutes of work / (total GPUs x makespan). Wait = start minus arrival, p95 by rank. Fragmentation = time-weighted share of idle GPUs that are not available as one block on a single node, measured only while jobs are waiting. The sha256 line is the hash of the table text, so a rerun with the same seed must reproduce it exactly.

## What is modelled

- 8 nodes x 8 GPUs. 500 jobs from a seeded generator (arrival, GPUs requested from 1 to 32, duration, priority 0 to 2).
- Jobs of up to 8 GPUs run on one node. Jobs of 16 and 32 GPUs are gangs: all of their nodes are allocated together on whole nodes, or the job does not start.
- `fifo`: strict arrival order, the head job blocks the queue.
- `easy_backfill`: FIFO plus EASY backfill. The head job gets a reserved start time; a later job may jump ahead only if it is placeable now and ends before that reservation. Durations are treated as exact.
- `gang_binpack`: priority first, then largest job first so gangs claim whole nodes early; sub-node jobs are best-fit onto the fullest node that still fits.

## Invariants (checked by an independent replay of the schedule log)

1. No node is ever over-allocated.
2. Every job starts with its full allocation (all-or-nothing), and gangs sit on whole nodes.
3. Backfill never starts the reserved head job later than its reservation.
4. Same seed gives an identical output hash; a different seed gives a different one.

Three planted buggy policies (over-allocation, partial gang start, backfill that ignores the reservation) live in `sim.py`; the tests assert the checker reports each of them.

## Normal procedure

1. From the repo root run `python3 evaluate.py`. It prints one report and exits with code zero when every policy row passes its invariant replay, code one when any row reports a failure.
2. Read the report. The first line labels the run as a simulation and names the seed. The table has one row per policy; the last cell of each row is `PASS`, or `FAIL` followed by the first violation the replay found. The final line is the hash of the table text.
3. PASS means every invariants cell reads `PASS` and the final line is reproduced exactly, as quoted here:

```text
output sha256: b56e27b0507a64ab
```

4. Run `python3 mutants.py` to prove the tests can fail. It copies the repo to a temporary directory, applies each planted edit to `sim.py` or `evaluate.py`, and requires `tests/test_sim.py` to go red. PASS ends with `mutants killed 24/24`.

## Abnormal procedure

| Symptom | Cause | Action | Oracle |
|---|---|---|---|
| `evaluate.py` exits with code one and an invariants cell starts with `FAIL` | A policy in `sim.py` broke an invariant: node over-allocation, a partial gang, a late start of a reserved head job, or a job that ran twice | Read the text after `FAIL`, which names the first violation, then inspect the policy named in that row of `sim.py` | `python3 evaluate.py` |
| The last line differs from the one in Results | The workload generator, a policy or the report format changed, so the table text changed | If the change was intended, replace the Results block with the new output; if not, revert the edit | `python3 -m pytest -q` |
| `python3 -m pytest -q` reports that the README drifted from `evaluate.py` | The Results block no longer equals the printed report | Paste the current output of `python3 evaluate.py` into the Results block | `python3 -m pytest -q` |
| `mutants.py` prints a LIVE line | A flipped decision that the tests do not detect, which is a gap in `tests/test_sim.py` | Add or tighten a test until that line prints RED | `python3 mutants.py` |
| `mutants.py` prints `control FAIL` or `pattern matched` | The unmodified tests fail in the copy (for example pytest is missing), or the source line a mutant targets has moved | Run `python3 -m pip install pytest`, or update the pattern in `mutants.py` | `python3 mutants.py` |

## Emergency procedure

The gate printed PASS but a real cluster disagrees: a policy chosen from this table misbehaves on live jobs.

1. Freeze: stop choosing or tuning scheduling policy on the strength of this table, and record the repo commit, the policy and what the real cluster did.
2. Replay: express the observed behavior as a rule in `check_invariants` in `sim.py`, add a planted buggy policy that breaks it, add a test in `tests/test_sim.py` and a mutant in `mutants.py`. Then run `python3 evaluate.py` and `python3 mutants.py` and expect the last lines quoted under Test and mutation evidence.
3. Tell: the owner (michael@puodziukas.dev) and everyone who used the table. Name the missing invariant and the Limitations item that covers it.

## Honesty Statement

Results here are exactly what `python3 evaluate.py` printed for seed 7 on a synthetic workload. They say how these three policies behave on that generated load, not how any real cluster or vendor scheduler behaves. Other seeds, loads and job mixes can change the ranking.

## Limitations

- Synthetic workload only; no production traces.
- A toy model, not a production scheduler: no preemption, no job migration, no topology or interconnect awareness, no failures, no fair-share quotas, no multi-tenant isolation.
- Backfill uses exact job durations; real users misestimate runtimes.
- `gang_binpack` has no starvation protection for low-priority or small jobs, so its p95 wait can be worse than backfill's, as the table shows.
- Single seed in the README table; the tests check invariants, not statistical significance.

## Architecture

| Path | Role | Lines |
|---|---|---|
| `sim.py` | Workload generator, the three policies, planted buggy policies, simulator and invariant replay | 176 |
| `evaluate.py` | The oracle: runs every policy, prints the comparison table and the output hash | 38 |
| `mutants.py` | Mutation check: edits copies of the source and requires red tests | 77 |
| `tests/test_sim.py` | Tests: workload seed, invariants, planted bugs, exit code, README matches output | 94 |

Data flow:

1. `evaluate.py` builds the seeded workload with `sim.make_workload`.
2. For each policy it runs `sim.simulate` and gets the schedule log.
3. It replays the log with `sim.check_invariants` and writes `PASS` or `FAIL` into the row.
4. It prints the table and the hash, and exits with code one if any row failed.
5. `mutants.py` edits copies of `sim.py` and `evaluate.py` and requires `tests/test_sim.py` to go red.

## Test and mutation evidence

Measured on 2026-10-25 on macOS by running both oracles from the repo root. Each exited with code zero (rc=0). First table line printed by `python3 evaluate.py`, then its last line:

```text
| policy | utilization | mean wait (min) | p95 wait (min) | makespan (min) | fragmentation | invariants |
```

```text
output sha256: b56e27b0507a64ab
```

Last line of `python3 mutants.py`:

```text
mutants killed 24/24
```

## Change log

| Date | Change | Oracle after |
|---|---|---|
| 2026-10-25 | Additive restructuring to the README standard: sections added, no old line altered | `python3 evaluate.py` last line `output sha256: b56e27b0507a64ab`; `python3 mutants.py` last line `mutants killed 24/24` |
| 2026-10-10 | First commits: simulator, policies, invariant replay, tests (date from the repo git log) | none: no oracle output was recorded for those commits |

## License

MIT, see [LICENSE](LICENSE).
