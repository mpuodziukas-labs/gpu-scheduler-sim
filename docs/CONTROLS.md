# Controls

This is a control template, not an operating control. Each row names a NIST control this repo supports and the command that shows it. "Supports" means the repo is evidence toward the control. It does not mean that any system has put the control in place or that the control works there.

<!-- controls:begin sha=1aeee141 -->
| framework | control | control title | what this repo does | proving command |
|---|---|---|---|---|
| NIST SP 800-53 Rev 5 | SA-11 | Developer Testing and Evaluation | Runs the evaluator and the pytest suite against the scheduler simulation. | `make test` |
| NIST SP 800-53 Rev 5 | SA-11(7) | Verify Scope of Testing and Evaluation | Breaks each scheduling rule in sim.py and requires the tests to turn red. | `make mutants` |
| NIST SSDF (SP 800-218) | PW.8 | Test Executable Code to Identify Vulnerabilities | Checks the invariant checker reports a node over-allocation and that evaluate.py then exits nonzero. | `python3 -m pytest -q tests/test_sim.py::test_planted_overallocation_is_caught tests/test_sim.py::test_evaluate_exits_nonzero_if_invariant_fails` |
| NIST SP 800-53 Rev 5 | SI-7 | Software, Firmware, and Information Integrity | Compares the README results block with what report.py prints from the code. | `make check` |
<!-- controls:end -->

The OSCAL file [controls/assessment-results.json](controls/assessment-results.json) also holds the 3 SP 800-53 and AI RMF rows. The receipts-to-oscal tool wrote it in OSCAL 1.1.x from one run of each command. It leaves out the CSF 2.0, SSDF and AI 600-1 rows, because the tool reads only SP 800-53 and AI RMF ids. A script writes this page. To change it, edit the row source and rebuild.
