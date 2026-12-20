# 03 | Functional verification, coverage and mutation report

## Functional verification

Independent OpenSSL-generated known-answer vectors: 130 (two directed reference vectors and 128 seeded random vectors). `verification/aes_kat.sv` checks ciphertext with four-state comparisons, ten-period latency, valid pulse and reset-abort. The RTL, frozen gate netlist and DFT V2 scan-disabled netlist each passed the reported KAT. The frozen implementation also passed the formal-model KAT.

## UVM environment and results

Testbench: `testbench/testbench.sv`, top `testbench_top`. UVM driver serializes requests, monitor observes one in-flight request, scoreboard compares transactions. Two covergroups classify byte values and transaction patterns. Each seed runs 61 directed plus 500 random transactions (561 total). Verilator with UVM 2020.3.2 non-DPI was used.

| Seed | Transactions | Byte coverage | Transaction coverage | Average of groups |
|---:|---:|---:|---:|---:|
| 128 | 561 | 99.11% | 100% | 99.55% |
| 129 | 561 | 99.64% | 100% | 99.82% |
| 130 | 561 | 99.64% | 100% | 99.82% |
| 131 | 561 | 98.75% | 100% | 99.38% |

Total 2,244 successful comparisons, 2,000 random + 244 directed; zero UVM errors and fatals. Merged covergroup points: 337/337. The merged bin count is not the arithmetic mean of seed percentages. The two-state UVM path is supplemented by four-state KAT; coverage classes are not an exhaustive cryptographic proof. The latency covergroup uses a broader range than the exact latency requirement, which is enforced in KAT and formal protocol checks.

## DUT-only code coverage

Coverage was filtered to `design/design.sv` rather than counting UVM library/testbench code. A targeted KAT coverage run recovered the previously missing falling reset transition and was merged by matching exact coverage point keys.

| Metric | Hit | Total | Coverage |
|---|---:|---:|---:|
| Line | 4 | 4 | 100% |
| Branch | 14 | 14 | 100% |
| Toggle | 6,180 | 6,184 | 99.9353% |
| Expression | 450 | 451 | 99.7783% |
| **All instrumented DUT points** | **6,648** | **6,653** | **99.9249%** |

The five unhit points are supported by the following evidence: one S-box expression combination (t[36] and t[34] both 1) never occurs across all 256 binary inputs; two RCON-next LSB toggle directions are impossible for the constant-zero signal; two unused FSM carry toggle directions are unreachable after reset under the proven FSM contract. With these five specific exclusions, the justified reachable instrumented coverage is 6,648/6,648. This does not imply 100% source-line, path or all imaginable behavioral coverage. Automatic FSM coverage was not instrumented; SBY cover is reported independently.

## Mutation testing

Targeted changes include S-box XOR→AND, RCON shift, initial RCON, key rotation, key-column chaining, AddRoundKey bypass, final-round MixColumns, early completion, reset-state behavior, ignored request, stale key and output bit flip. All 12 selected non-equivalent mutants were killed by the independent KAT; the binary-equivalent S-box XOR→OR control survived as expected. No unresolved executions. Selected mutation score 12/12 = 100%; not a mutation score for the UVM testbench or all possible faults.

## Diagnostics and outstanding review

Earlier style lint reported 14 Verible warnings and two intentional Verilator lint categories. The UVM build reported 142 warnings (71 WIDTHTRUNC, 58 WIDTHEXPAND, 11 UNOPTFLAT, one TIMESCALEMOD and one ASCRANGE); these were not individually classified in the reported closure. Do not blanket-waive them or claim warning-free lint. Structural Yosys checks found zero reported problems. A potential reset-release scheduling race in the original UVM testbench remains a review item; it did not prevent the reported regression passes.

## Evidence

`verification/vectors.txt`, `verification/aes_kat.sv`, `reports/uvm/`, `reports/coverage_closure/`, `reports/mutation/results.csv`, `reports/mutation/summary.log`, `reports/final/formal_model_kat.log`, `reports/dft_v2/functional_kat.log`.
