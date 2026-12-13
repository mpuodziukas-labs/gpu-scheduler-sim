# Spec

Goal: simulate three GPU scheduling policies on one seeded synthetic workload and check every schedule against independent invariants, so a policy that over-allocates a node, starts a partial gang or delays a reserved job exits nonzero.

Inputs: seed 7, 500 generated jobs (arrival, 1 to 32 GPUs, duration, priority), a cluster of 8 nodes x 8 GPUs. No real cluster data.

Outputs: a results table per policy (utilization, mean and p95 wait, makespan, fragmentation, invariants) and a sha256 of the table text; `mutants killed N/N`.

Invariants: no node is over-allocated, gangs start all-or-nothing on whole nodes, a backfilled job never starts after the head job's reservation, no job runs twice, and the same seed gives the same output hash. Three planted buggy policies must each be caught by the checker.

Limits: simulation only, durations are exact, no preemption, no failures. See the README.

| step | command | what it proves |
|---|---|---|
| oracle | `python3 evaluate.py` | each policy holds every invariant and the table is reproduced |
| test suite | `make test` | the evaluator and the 18 pytest tests pass |
| mutation pass | `make mutants` | each broken rule in `sim.py` turns the tests red, exit 0 only when all are killed |
| results block | `make check` | the README results block equals what `report.py` prints from the code |
