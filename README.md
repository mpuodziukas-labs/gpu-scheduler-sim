# gpu-scheduler-sim

Shows: GPU job scheduling trade-offs, as a labelled simulation with invariant checks. Run it in 60s: `python3 evaluate.py`.

<!-- if-then:begin sha=e7eb131d -->
Fails a policy that over-allocates a node, splits a gang job or backfills too far.

| if | then | expect |
|---|---|---|
| you want to see three planted buggy scheduler policies each rejected by the invariant checker | run `bash scripts/planted-demo.sh` | exit 1, last lines below |

```text
FAIL BUG_overallocate node 0 over-allocated (11/8) by job 5
FAIL BUG_partial_gang job 4: all-or-nothing violated (8/16 GPUs at start)
FAIL BUG_greedy_backfill job 49: started 137 after its reservation 127
```

| caught | limit |
|---|---|
| BUG_overallocate: node 0 over-allocated (11/8) by job 5; BUG_partial_gang: job 4 all-or-nothing violated (8/16 GPUs at start); BUG_greedy_backfill: job 49 started 137 after its reservation 127 | A toy simulation on one synthetic workload. It has no preemption, migration, topology, failures or fair-share quotas. |

Exit 1 here is the gate holding this repo's own planted cases. It does not grade any other result.
<!-- if-then:end -->

Requirements: Python 3, pytest.

Result: `python3 -m pytest -q` prints `27 passed`.

Shows how queue policy choice (FIFO, EASY backfill, gang-aware bin-packing) changes GPU utilization, wait time and fragmentation on a shared accelerator cluster. It uses a seeded simulation.

This is a SIMULATION. It needs no GPU, runs on the Python 3 standard library, and costs nothing to run.

Spec: [SPEC.md](SPEC.md), one oracle command per requirement. `python3 tools/spec_trace.py --table` prints which test covers each requirement.

## Running the simulation

```
python3 evaluate.py
python3 -m pip install --require-hashes -r requirements-dev.txt && python3 -m pytest -q
```

`evaluate.py` took about 0.1 s of wall time on one laptop (timed once) and exits nonzero if any scheduling invariant fails. Output:

<!-- results:start -->
```text
SIMULATION (synthetic workload, not a production scheduler): seed=7, 500 jobs, 8 nodes x 8 GPUs

| policy | utilization | mean wait (min) | p95 wait (min) | makespan (min) | fragmentation | invariants |
|---|---|---|---|---|---|---|
| fifo | 77.9% | 94.9 | 252 | 1503 | 38.3% | PASS |
| easy_backfill | 82.2% | 41.4 | 153 | 1424 | 33.3% | PASS |
| gang_binpack | 83.0% | 33.0 | 189 | 1410 | 37.7% | PASS |

output sha256: b56e27b0507a64ab
```
<!-- results:end -->

Columns: utilization = GPU-minutes of work / (total GPUs x makespan). Wait = start minus arrival, p95 by rank. Fragmentation = time-weighted share of idle GPUs that are not available as one block on a single node, measured only while jobs are waiting. The sha256 line is the hash of the table text, so a rerun with the same seed must reproduce it exactly.

## Quickstart

```sh
make test
```

`make selftest` runs the planted-bug check: each planted bug must make the tests fail.

## Across 50 seeds

`python3 seeds.py` (or `make seeds`) reruns all three policies on 50 seeds (1 to 50) and exits nonzero if any invariant fails:

```text
SIMULATION sweep: 50 seeds, 500 jobs each, 8 nodes x 8 GPUs

| policy | mean utilization | min | max | highest utilization (seeds) |
|---|---|---|---|---|
| fifo | 76.1% | 66.9% | 81.2% | 0/50 |
| easy_backfill | 84.7% | 75.7% | 91.3% | 16/50 |
| gang_binpack | 85.6% | 78.0% | 90.0% | 34/50 |

invariants: 150/150 runs pass
```

The seed-7 table above is one draw. Across 50 seeds, `easy_backfill` and `gang_binpack` each beat FIFO on 50/50 seeds, and `gang_binpack` has the highest utilization on most of them but not all.

## What is modelled

- 8 nodes x 8 GPUs. 500 jobs from a seeded generator (arrival, GPUs requested from 1 to 32, duration, priority 0 to 2).
- Jobs of up to 8 GPUs run on one node. Jobs of 16 and 32 GPUs are gangs: all of their nodes are allocated together on whole nodes, or the job does not start.
- `fifo`: strict arrival order, the head job blocks the queue.
- `easy_backfill`: FIFO plus EASY backfill. The head job gets a reserved start time; a later job may jump ahead only if it is placeable now and ends before that reservation. Durations are treated as exact.
- `gang_binpack`: priority first, then largest job first so gangs claim whole nodes early; sub-node jobs are best-fit onto the fullest node that still fits.

## Invariants (a separate replay function in this repo checks them on the schedule log of each run)

1. No node is over-allocated at any point in a replayed log.
2. Every job starts with its full allocation (all-or-nothing), and gangs sit on whole nodes.
3. In the replayed logs, backfill starts the reserved head job no later than its reservation.
4. Same seed gives an identical output hash; a different seed gives a different one.

Three planted buggy policies (over-allocation, partial gang start, backfill that ignores the reservation) live in `sim.py`; the tests assert the checker reports each of them.

## Honesty Statement

Results here are exactly what `python3 evaluate.py` printed for seed 7 on a synthetic workload. They say how these three policies behave on that generated load, not how any real cluster or vendor scheduler behaves. Other seeds, loads and job mixes can change the ranking.

## Limitations

- Synthetic workload only; no production traces.
- A toy model, not a production scheduler: no preemption, no job migration, no topology or interconnect awareness, no failures, no fair-share quotas, no multi-tenant isolation.
- Backfill uses exact job durations; real users misestimate runtimes.
- `gang_binpack` has no starvation protection for low-priority or small jobs, so its p95 wait can be worse than backfill's, as the table shows.
- The 50-seed sweep reports spread and win counts, not a significance test; all seeds share one workload generator.
