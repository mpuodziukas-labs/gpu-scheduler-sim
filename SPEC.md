# Spec

Goal: simulate three GPU scheduling policies on one seeded synthetic workload and check every schedule against independent invariants, so a policy that over-allocates a node, starts a partial gang or delays a reserved job exits nonzero.

Inputs: seed 7, 500 generated jobs (arrival, 1 to 32 GPUs, duration, priority), a cluster of 8 nodes x 8 GPUs. No real cluster data.

Outputs: a results table per policy (utilization, mean and p95 wait, makespan, fragmentation, invariants) and a sha256 of the table text; `mutants killed N/N`.

Invariants: no node is over-allocated, gangs start all-or-nothing on whole nodes, a backfilled job never starts after the head job's reservation, no job runs twice, and the same seed gives the same output hash. Three planted buggy policies must each be caught by the checker.

Limits: simulation only, durations are exact, no preemption, no failures. See the README.

| step | command | what it proves |
|---|---|---|
| oracle | `python3 evaluate.py` | each policy holds every invariant and the table is reproduced |
| test suite | `make test` | the evaluator and the 27 pytest tests pass |
| mutation pass | `make mutants` | each broken rule in `sim.py` turns the tests red, exit 0 only when all are killed |
| results block | `make check` | the README results block equals what `report.py` prints from the code |

## Problem
Queue policy on a shared accelerator cluster changes utilization, wait time and fragmentation, and a scheduler that looks fast can still hand out the same GPU twice or start a multi-node job short of nodes. The repo makes both visible: a table of results per policy, and a separate checker over the schedule log that a planted-buggy policy cannot pass.

## Non-goals
- Not a production scheduler and not a model of any vendor scheduler.
- No GPU is needed or used; the standard library only.
- No preemption, migration, topology or interconnect awareness, failures, fair-share quotas or multi-tenant isolation.
- No production traces. All jobs come from a seeded generator and are synthetic.

## Requirements
Each requirement names the command whose output decides it. A test covers a requirement with the tag `covers: R<n>` in a comment.

- **R1** `evaluate.py` prints the three-policy table for seed 7 with every invariant column PASS and exits 0. Oracle: `python3 evaluate.py` prints `| gang_binpack | 83.0% | 33.0 | 189 | 1410 | 37.7% | PASS |` (and the fifo and easy_backfill rows, also PASS), exit status 0.
- **R2** The workload is deterministic for a seed (500 jobs, GPU requests in {1, 2, 4, 8, 16, 32}, priorities 0 to 2, non-decreasing arrivals), so the output hash is reproducible and a different seed changes it. Oracle: `python3 evaluate.py` prints `output sha256: b56e27b0507a64ab` on every run; `python3 -m pytest -q -k "workload_shape or output_hash or determinism"` ends with `3 passed, 24 deselected`.
- **R3** No node is ever allocated more than its 8 GPUs under any of the three policies, checked by an event replay in the test and by the checker. Oracle: `python3 -m pytest -q -k never_overallocates` ends with `3 passed, 24 deselected`.
- **R4** Every job starts with its full allocation; jobs of 8 GPUs or fewer sit on one node; jobs of 16 and 32 GPUs sit on whole nodes; all 500 jobs run and no job runs twice. Oracle: `python3 -m pytest -q -k "gang_all_or_nothing or good_policies"` ends with `6 passed, 21 deselected`.
- **R5** Under `easy_backfill`, at least one reservation is made, no reserved head job starts after its reservation, and at least one job is backfilled. Oracle: `python3 -m pytest -q -k "backfill_never_delays or actually_backfills"` ends with `2 passed, 25 deselected`.
- **R6** The checker reports each of the three planted-buggy policies: over-allocation, partial gang start, backfill that ignores its reservation. Oracle: `python3 -m pytest -q -k planted` ends with `4 passed, 23 deselected`.
- **R7** `evaluate.py` exits nonzero when any invariant fails (tested by swapping a buggy policy in for `fifo`). Oracle: `python3 -m pytest -q -k exits_nonzero` ends with `1 passed, 26 deselected`.
- **R8** The output block in README.md equals the current `evaluate.py` output, so the README cannot drift from the code. Oracle: `python3 -m pytest -q -k readme_matches` ends with `1 passed, 26 deselected`.
- **R9** `sim.py` and `evaluate.py` import only the Python standard library (the test needs Python 3.10 or newer for `sys.stdlib_module_names`). Oracle: `python3 -m pytest -q -k standard_library` ends with `1 passed, 26 deselected`.
- **R10** Every requirement in this file is covered by a tagged test and every tag names a requirement; the test command fails otherwise. Oracle: `python3 tools/spec_trace.py SPEC.md tests` prints `spec-trace: GREEN requirements covered 10/10`.

## Edge cases
| proving command | case | expected | requirement |
|---|---|---|---|
| `python3 -m pytest -q tests/test_sim.py::test_planted_overallocation_is_caught tests/test_sim.py::test_evaluate_exits_nonzero_if_invariant_fails` | a policy starts a job on a full node | checker reports `over-allocated`; `evaluate.py` exits nonzero | R6, R7 |
| `python3 -m pytest -q tests/test_sim.py::test_planted_partial_gang_is_caught` | a gang starts one node short | checker reports `all-or-nothing violated` | R6 |
| `python3 -m pytest -q tests/test_sim.py::test_planted_greedy_backfill_is_caught` | backfill ignores the head job's reservation | checker reports `after its reservation` | R6 |
| `python3 -m pytest -q tests/test_sim.py::test_determinism_same_seed_same_hash` | seed 8 instead of 7 | different output hash | R2 |
| `python3 -m pytest -q tests/test_sim.py::test_readme_matches_output` | README table edited by hand | README test fails | R8 |
| `python3 -m pytest -q tests/test_spec_trace.py::test_an_uncovered_requirement_turns_the_checker_red` | a requirement added with no tagged test | `tests/test_spec_trace.py` fails naming it | R10 |

## Failure modes (pre-mortem)
| proving command | cause | check |
|---|---|---|
| `python3 -m pytest -q tests/test_sim.py::test_readme_matches_output` | a README number drifts from the code | R8 compares the README block to the run output |
| `python3 -m pytest -q tests/test_sim.py::test_planted_overallocation_is_caught tests/test_sim.py::test_planted_partial_gang_is_caught tests/test_sim.py::test_planted_greedy_backfill_is_caught` | a test passes against a broken policy | R6: each of three planted bugs must be reported by the checker |
| `python3 -m pytest -q tests/test_sim.py::test_backfill_never_delays_head_reservation tests/test_sim.py::test_backfill_actually_backfills` | the reservation test passes vacuously | R5 asserts that reservations exist and backfills happen |

## Not yet proved
- A pytest count in this file goes stale when tests are added. The R-line oracles above are re-run when the test count changes; R10 does not check counts, and no command here proves it.

## Latency budget
`python3 evaluate.py`: about 0.1 s wall time on one laptop, timed once, standard library only. `python3 -m pytest -q`: pytest reports about 0.3 seconds for the 27 tests.

## Traceability
`python3 tools/spec_trace.py --table` prints the requirement-to-test map. `python3 -m pytest -q` runs `tests/test_spec_trace.py`, which fails on any uncovered requirement or unknown tag.
