#!/bin/bash
# Planted-failure demo for the README first screen: runs on a scratch copy or a temp file,
# never edits the tree. Expected exit code: 1.
python3 -c "import sim,sys;j=sim.make_workload(7,500);r={n:sim.check_invariants(sim.simulate(j,p,8,8),8,8) for n,p in sim.BUGGY.items()};[print('FAIL',n,b[0]) for n,b in r.items() if b];sys.exit(1 if any(r.values()) else 0)"
