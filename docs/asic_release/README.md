# AES-128 Encryption Core | Open-source ASIC implementation and verification

A round-iterative AES-128 encryption core implemented in SystemVerilog, verified using simulation and formal methods, and physically implemented with the SKY130 high-density standard-cell library. A separate logical full-scan variant demonstrates design-for-test (DFT) and stuck-at fault simulation.

**Release status:** engineering verification complete within the documented project scope; not foundry-qualified tapeout signoff. Results are taken from the reported project runs through 20 December 2026. The documentation package does not contain the RTL, GDSII, EDA installations, or raw simulation artifacts; those remain in the project workspace.

## Results at a glance

| Metric | Result |
|---|---:|
| Technology / target frequency | SKY130 / 20 MHz |
| Encryption latency / initiation interval | 10 / 12 clock periods |
| Peak theoretical throughput | 213.33 Mb/s |
| UVM transactions | 2,244 passed across four seeds |
| Merged functional coverage | 337/337 bins (100%) |
| Raw DUT coverage points | 6,648/6,653 (99.9249%) |
| Formal properties | 7 assertions and 28 covers passed |
| RTL-to-routed-netlist state equivalence | PASS |
| Die area | 0.165368 mm² |
| Worst setup / hold slack across 9 corners | +19.186 / +0.1185 ns |
| Reported physical and electrical violations | 0 in the checked metrics |
| SDF propagation-delay KAT | 1,170/1,170 comparisons, nine reset-abort tests |
| Nominal activity-based power | 11.106 mW |
| Targeted mutation campaign | 12/12 non-equivalent selected mutants detected |
| Separate DFT variant | 268 scan registers; 4.33% synthesized cell-area overhead |
| Combinational stuck-at coverage | 26,417/26,532 (99.5666%) |
| Scan pattern replay | 128/128; 50,816 bit comparisons |
| Final checksum checks | 38/38 passed |

## Implementation variants

* **Frozen physical implementation:** `runs/AES_ECO3_20261220_074114/final/`, top `aes`. GDSII, ODB, netlist, SDC, parasitics and timing data belong to this non-scan design.
* **Logical DFT V2 implementation:** `build/dft_v2/aes_scan.v`, top `aes_scan`, with `scan_enable`, `scan_in` and `scan_out`. It is functionally and formally verified with scan disabled. It has not been placed and routed or signed off for scan timing.

## Documentation

| Document | Purpose |
|---|---|
| [01 Design specification](docs/01_design_specification.md) | Interface, architecture, algorithm and transaction timing |
| [02 Verification plan](docs/02_verification_plan.md) | Requirements and test matrix |
| [03 Verification report](docs/03_verification_report.md) | Simulation, coverage, mutation and limitations |
| [04 Formal verification report](docs/04_formal_verification.md) | State equivalence and protocol proof |
| [05 Physical implementation report](docs/05_physical_implementation.md) | Synthesis, routing, ECO and checks |
| [06 Timing and power report](docs/06_timing_power.md) | Multi-corner timing, SDF and power |
| [07 DFT and fault coverage report](docs/07_dft_fault_coverage.md) | Scan insertion, fault model and replay |
| [08 Evidence and reproduction guide](docs/08_evidence_reproduction.md) | Artifact paths, integrity commands and release limitations |

## Toolchain

SystemVerilog, Yosys 0.71, Verilator 5.054, UVM 2020.3.2, Icarus Verilog 14 development build, SBY, Z3, LibreLane, OpenROAD, OpenSTA, Magic, KLayout, Netgen, Python and OpenSSL. The documented physical ECOs use the LibreLane-compatible OpenROAD executable, not the incompatible standalone ODB reader. Fault 0.9.4 and nl2bench were attempted but did not complete the AES campaign; the reported fault coverage comes from a custom Python simulator cross-checked against Icarus Verilog.

## Quick evidence check

From the existing project root in the EDA container:

```bash
cd /foss/designs/AES128_ASIC
set -e
sha256sum -c reports/final/artifact_checksums.sha256
sha256sum -c reports/dft_v2/artifact_checksums.sha256
sha256sum -c reports/power/power_artifact_checksums.sha256
sha256sum -c reports/sdf_compatible/original_sdf.sha256
sha256sum -c reports/final/atpg_checksums.sha256
cat reports/atpg/parallel128/summary.json
```

This checks preserved evidence, not a fresh execution of verification. See the reproduction guide before rerunning any stages.

## Scope and limitations

No claim of silicon validation, foundry-qualified signoff, side-channel resistance, production secure scan, transition-fault coverage or certification is made. The 115 undetected faults remain undetected, not proven redundant. Timing checks use STA; SDF simulations used propagation-delay-only copies because of simulator timing-check compatibility. The nine-corner power estimates reuse nominal switching activity. The original source license and third-party tool/PDK licenses remain applicable; this package grants no additional license to them.
