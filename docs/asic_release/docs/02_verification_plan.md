# 02 | Verification plan and closure matrix

## Objective and acceptance rules

The project verifies AES algorithm behavior, interface protocol, RTL and scan-enabled equivalence, physical implementation checks, timing, power estimation, and manufacturing-oriented combinational stuck-at detection. Each stage requires a positive result and retained evidence. Tool execution failure, timeouts and unclassified faults are not passes.

| ID | Requirement / scenario | Method and acceptance | Reported closure |
|---|---|---|---|
| F01 | Correct AES-128 ciphertext and byte order | Independent OpenSSL known answers: FIPS example, zero and seeded random; case-equality comparisons | 130/130 |
| F02 | Directed and random block/key combinations | UVM scoreboard; all transactions match, no UVM error/fatal | 2,244/2,244 |
| F03 | Exact acceptance-to-valid latency | 10 periods; valid pulse checks in KAT, protocol formal model | PASS |
| F04 | Reset abort | Reset during active request; no stale result, subsequent request correct | PASS |
| F05 | Idle behavior and legal state transitions | Formal FSM properties and covers | PASS |
| F06 | First launch overwrites arbitrary initial datapath state | Formal two-copy launch synchronization | PASS |
| C01 | Functional coverage | Two covergroups; original per-run target 90%; merged bins tracked | 337/337 |
| C02 | Code coverage | DUT-only line, branch, expression, toggle coverage; review exclusions | 99.9249% raw |
| C03 | FSM coverage | Formal cover all 12 states and 13 normal arcs; abort cover separately | PASS |
| M01 | Verification sensitivity | Selected non-equivalent mutation failures; equivalent control survives | 12/12 detected |
| E01 | RTL ↔ frozen routed netlist | 268 corresponding state bits and 129 output bits, SAT proof | PASS |
| P01 | Physical design checks | Route, antenna, Magic, KLayout, Netgen LVS, XOR | Zero reported errors in checked metrics |
| P02 | Timing and electrical closure | Nine RC/PVT combinations, setup/hold slack nonnegative; slew/cap/fanout zero violations | PASS |
| T01 | Timed gate-level encryption | Nine propagation-delay SDF runs, 130 vectors + abort each | 9/9 corners |
| W01 | Activity-based power | 32-vector gate workload; activity annotation and nine-corner estimation | PASS |
| D01 | Scan insertion | Replace all 268 DFFs, check topology, scan shift and reset override | PASS |
| D02 | Scan disabled functional behavior | KAT and binary state-equivalence proof | PASS |
| D03 | Fault coverage | Uncollapsed combinational stuck-at model; ≥95% raw coverage | 99.5666% |
| D04 | Fault simulation validation | Independent Verilog replay and sampled individual injections | 128 patterns; 9 faults |
| D05 | Scan pattern applicability | Load/capture/unload each pattern on actual logical scan netlist | 128/128 |
| A01 | Evidence preservation | Check original, DFT, power, SDF and fault evidence manifests | 38/38 listed checks |

## Verification methods

UVM supplies directed and constrained-random stimulus with transaction driver, monitor, scoreboard and functional covergroups. Independent known-answer testing checks exact timing and unknown outputs using four-state simulation. Formal verification uses Yosys/SAT and SBY proof/cover; simulation alone is not used to establish universal properties. Physical closure is evaluated against the documented SDC and PDK corners, and the scan-cut fault model is verified separately from the routed design.

## Test constraints and exclusions

Only idle requests are legal in functional tests. DFT scan-cut tests deliberately allow arbitrary register states, including unreachable FSM values, to model scan controllability. They are not functional AES transactions. Functional coverage exclusions are specific to reachable binary behavior and supported by formal or exhaustive evidence. No claim is made for all possible reset arcs, illegal overlapping requests, X-equivalence for arbitrary states, clock-domain crossing beyond the single-clock structure, physical scan timing, security certification or transition defects.

## Evidence links

See [verification report](03_verification_report.md), [formal](04_formal_verification.md), [physical](05_physical_implementation.md), [timing and power](06_timing_power.md), [DFT](07_dft_fault_coverage.md), and [evidence guide](08_evidence_reproduction.md). The matrix records reported outcomes, not a fresh rerun of local tools.
