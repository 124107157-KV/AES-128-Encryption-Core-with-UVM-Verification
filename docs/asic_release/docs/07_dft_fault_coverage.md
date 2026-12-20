# 07 | DFT and stuck-at fault coverage report

## Scope

Separate logical `aes_scan` implementation in `build/dft_v2/`, not the frozen routed GDS. All 268 ordinary DFFs were replaced with SKY130 `sdfxtp_1` scan flip-flops. One serial chain is ordered by the recorded instance list; scan input enters index 0 and scan output comes from index 267. With scan enabled, each rising edge shifts the chain; with scan disabled, a rising edge captures the original functional D input. Full scan exposes internal key state and requires secure test access in a production cryptographic device.

| Measure | Result |
|---|---:|
| Scan insertion | 268/268 |
| Additional interface signals | scan_enable, scan_in, scan_out |
| Scan V2 mapped cells | 3,973 |
| Pre-scan cell area | 38,700.8672 µm² |
| Post-scan cell area | 40,377.4752 µm² |
| Scan insertion cell-area increase | 1,676.6080 µm² (4.33%) |
| Scan-shift test | 4,022 shifts; 3,755 comparisons |
| Scan-disabled KAT / reset-abort | 130/130 / PASS |
| Scan-disabled state equivalence | 397 compared bits, PASS |

### Debug history

V1 scan shifting passed but the pre-scan and scan-disabled KAT both failed with unknown ciphertext. Traces matched: RCON first became partially unknown at launch, then key and data became unknown. Independent scan-cell test passed all ten checks. Preserving mux boundaries by technology mapping `$_MUX_` to `mux2_1` before ABC resolved the failure in V2; the revised pre-scan and scan regressions passed without RTL edits or forced initialization. This strongly supports synthesis-induced X pessimism; the exact original gate-level mechanism was not independently proven.

## Fault simulation approach

The scan-cut model exposes each Q as a controllable input and each functional D as an observable output. It retains 3,705 combinational standard cells, 57 cell types, 527 input bits (including unused clock) and 397 output bits. Fault 0.9.4 and nl2bench were attempted. Liberty test-cell metadata, unsupported literal constants, Yosys identifier API mismatch, and a direct Fault execution crash (exit 132) prevented successful use. No Fault or deterministic ATPG coverage is claimed.

The replacement Python simulator extracts exhaustive binary truth tables for the 57 cell types from actual functional Verilog models, validates topology, then simulates one fault per bit lane with a fault-free reference lane. Each target has stuck-at-0 and stuck-at-1 faults. Input-pin branch faults alter only the selected cell input; output stems alter every downstream branch. Detected faults are dropped from subsequent simulation; first detecting pattern is recorded. Constants remain as originally connected, both reset levels are exercised, clock is excluded because unused in the cut model.

| Fault category | Sites | Faults |
|---|---:|---:|
| Primary input stems (including scan Q) | 526 | 1,052 |
| Cell input-pin branches | 9,035 | 18,070 |
| Cell output stems | 3,705 | 7,410 |
| **Total uncollapsed** | **13,266** | **26,532** |

## Coverage results

| Patterns | Detected | Undetected | Coverage |
|---:|---:|---:|---:|
| 16 | 22,884 | 3,648 | 86.2506% |
| 32 | 25,522 | 1,010 | 96.1933% |
| 48 | 25,966 | 566 | 97.8667% |
| 64 | 26,149 | 383 | 98.5565% |
| 80 | 26,293 | 239 | 99.0992% |
| 96 | 26,348 | 184 | 99.3065% |
| 112 | 26,390 | 142 | 99.4648% |
| 128 | 26,417 | 115 | 99.5666% |

Coverage = detected / total uncollapsed modeled faults. Target ≥95% exceeded at 32 patterns; final campaign completed in 14.468 s. The 115 faults are undetected by these patterns, not necessarily untestable. Patterns are all-zero, all-one and seeded pseudorandom; no deterministic ATPG or formal redundant-fault classification was completed.

## Independent cross-check

All 128 fault-free cut-model responses matched Icarus gate-level replay. Nine individual faults were independently injected into generated Verilog copies and simulated against the 128-pattern set: six detected cases with exact first-detection indices, three undetected cases with no difference. All nine agreed. This is sampled validation of injection behavior, not exhaustive independent validation of all 26,532 fault classifications.

## Actual scan replay

For each of 128 patterns, shift Q state into the chain in reverse index order, check 129 primary outputs before capture, perform one functional capture, then compare the 268 shifted-out D state bits in reverse index order. All comparisons use four-state case comparison.

| Replay metric | Result |
|---|---:|
| Scan load / unload shifts | 34,304 / 34,304 |
| Total shifts | 68,608 |
| Functional captures | 128 |
| Primary output / captured state comparisons | 16,512 / 34,304 |
| Total bit comparisons | 50,816 |
| Mismatches | 0 |
| Runtime | 18m 15.642s |

This confirms fault-free applicability through the logical scan chain; it does not simulate every detected fault through physical scan circuitry. Internal scan-cell faults, individual external output-branch faults, clock-tree faults, transition-delay faults and physical defects are not included. Area is pre-layout and excludes scan routing/CTS overhead. Physical implementation, secure scan and production test qualification are future scope.

## Evidence

`build/dft_v2/scan_chain.csv`, `reports/dft_v2/scan_simulation.log`, `reports/dft_v2/functional_kat.log`, `reports/dft_v2/formal/equivalence.log`, `build/atpg/aes_cut.json`, `verification/atpg/parallel_fault_sim.py`, `reports/atpg/parallel128/{summary.json,patterns.json,fault_inventory.csv,cell_truth_tables.json}`, `verification/atpg/validate_faults.py`, `reports/atpg/crosscheck/results.csv`, `verification/atpg/scan_replay_tb.sv`, `reports/atpg/scan_replay/full.log`.
