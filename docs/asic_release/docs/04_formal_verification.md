# 04 | Formal verification report

## Protocol proof

SBY proof used ABC PDR and cover used SMTBMC/Z3. The instrumented RTL and reference pending pipeline assert legal FSM values, reset behavior, idle acceptance, normal progression, terminal return to idle, unused FSM carry and result-valid alignment. Assumptions initialize with reset and prohibit overlapping requests. Seven assertions passed. The optimized cover model (flattened and purged of irrelevant datapath logic) reached all 28 cover properties, including 12 legal states, 13 normal state arcs and transaction/abort scenarios. The initial cover attempt was stopped after a slow search; optimized cover completed. This is not proof of every reset arc or uncontracted input sequence.

## RTL-to-routed-netlist equivalence

Native EQY did not produce a PASS: the installed flow encountered missing preprocessing support, PDK-model issues and identifier encoding incompatibility. Subsequent partitioning exposed counterexamples involving free cutpoints; the feedback-bound alternative timed out. These results remain unresolved as native EQY results, not waived or represented as a native PASS.

An independent state-cut method normalized original RTL and the actual frozen routed netlist using functional PDK models. All 268 positive-edge DFF bits were identified. Simulated state signatures from 16 transactions (176 samples) gave a unique correspondence for every bit. Both implementations were transformed into combinational functions of common state and primary inputs, with next state and original outputs exposed. A Yosys SAT miter proved equality of 268 next-state and 129 functional output bits for arbitrary corresponding defined states and inputs. Signature matching alone is not the proof; the subsequent UNSAT result validates the proposed correspondence.

| Final routed proof | Result |
|---|---|
| State bits | 268/268 |
| Compared next-state/output bits | 397 |
| SAT variables / clauses | 373,200 / 974,106 |
| Runtime / peak memory | approximately 484 s / 642.12 MB |
| Counterexample | None (UNSAT; proof PASS) |

Additional independent gold-model SAT proofs establish reset-to-idle, idle stability with no request, and convergence of two arbitrary initial datapath states on a common legal launch. Together with state equivalence these support sequential behavior after reset and launch. The unreset state before launch is not claimed to be identical in both implementations.

## DFT V2 equivalence

The scan-enabled netlist was wrapped with `scan_enable=0`, `scan_in=0` and unused scan output. Its functional standard-cell model was flattened and normalized. Direct preserved register aliases established the 268-bit mapping and the SAT miter then proved 397-bit equality.

| DFT proof | Result |
|---|---|
| SAT variables / clauses | 298,925 / 781,677 |
| Runtime / peak memory | 262.30 s / 451.69 MB |
| Result | UNSAT / PASS |

The proof is for binary-state behavior in scan-disabled mode. Scan shifting is separately simulated. Neither proof establishes four-state equivalence for all unknown initial values, analog timing equivalence, cryptographic side-channel resistance, or foundry-qualified equivalence signoff.

## Evidence paths

`formal/protocol/`, `reports/protocol/proof.log`, `reports/protocol/coverage_fast.log`, `formal/state_equiv_final/`, `reports/final/`, `formal/dft_equiv/build_miter.py`, `formal/dft_equiv/prove.ys`, `reports/dft_v2/formal/state_mapping.log`, `reports/dft_v2/formal/equivalence.log`.
