# 08 | Evidence, reproducibility and release guide

## Environment and provenance

Project root in the EDA container: `/foss/designs/AES128_ASIC`. Original repository branch reported as `asic-implementation`, source commit `5e75a18b8ac010a10c1c6e3dd5ec00dca695cc03`; generated and local changes should be checked with `git status` before publication. The frozen release tag is the local LibreLane run name `AES_ECO3_20261220_074114`, not a Git tag. Tool versions and paths refer to the reported IIC-OSIC-TOOLS 2026.12 Docker environment. PDK models and license terms are external prerequisites.

The documentation was assembled from the project conversation and reported terminal evidence; the authoring environment did not independently access the complete local repository, all raw reports, or tool binaries. The commands below use the existing workspace, not a clean-room reproduction. Check paths and local scripts before running. Never rerun into the frozen run directory or delete evidence to save disk space.

## Verify preserved evidence

```bash
cd /foss/designs/AES128_ASIC
set -e
sha256sum -c reports/final/artifact_checksums.sha256
sha256sum -c reports/dft_v2/artifact_checksums.sha256
sha256sum -c reports/power/power_artifact_checksums.sha256
sha256sum -c reports/sdf_compatible/original_sdf.sha256
sha256sum -c reports/final/atpg_checksums.sha256
```

Reported 6 + 8 + 4 + 9 + 11 = 38 successful listed checksum checks. SDF manifest uses absolute paths in the current container; on relocation, verify using the corresponding original path mapping. Hashes demonstrate unchanged bytes relative to the manifests, not independent technical correctness. `reports/final/evidence_inventory.tsv` lists files in reports, formal and verification; it is not an exhaustive hash manifest and may include failed or intermediate runs.

## Evidence index

| Stage | Primary local evidence |
|---|---|
| Reference stimulus | `verification/vectors.txt`, `verification/aes_kat.sv` |
| UVM | `reports/uvm/simulation_seed128.log` through seed131; `reports/uvm/coverage_merged.dat` |
| Coverage | `reports/coverage_closure/final_summary.txt`, `unreachable.log`, `closure.log` |
| Formal protocol | `reports/protocol/proof.log`, `coverage_fast.log` |
| Final RTL equivalence | `formal/state_equiv_final/prove.ys`, `reports/final/` |
| Physical closure | `reports/eco3_physical/closure.txt`, frozen `final/metrics.json` |
| Timing | `reports/sdc_validation/` |
| SDF | `reports/sdf_compatible/final_summary.txt`, `original_sdf.sha256` |
| Power | `reports/power/final_summary.txt`, `nom_tt_power.log`, VCD gzip |
| Mutation | `reports/mutation/results.csv`, `summary.log` |
| DFT | `reports/dft_v2/scan_simulation.log`, `functional_kat.log`, `formal/equivalence.log` |
| Fault simulation | `reports/atpg/parallel128/summary.json`, `fault_inventory.csv`, `patterns.json` |
| Independent cross-check | `reports/atpg/crosscheck/results.csv` |
| Scan replay | `reports/atpg/scan_replay/full.log` |
| Final integrity | `reports/final/final_integrity.log` and the five checksum manifests |

## Reproduction examples (existing workspace)

### RTL known-answer simulation

Run in the existing project root; testbench expects its vector input at the configured project-relative path. This creates a temporary executable and may create the testbench's VCD in the current working directory. Inspect the dump path first to avoid overwriting a valuable trace.

```bash
iverilog -g2012 -s aes_kat -o /tmp/aes_release_kat.vvp \
  design/design.sv verification/aes_kat.sv
vvp /tmp/aes_release_kat.vvp
```

Expected: `RESET ABORT PASS`, `AES KAT PASS: 130 vectors`.

### Formal state equivalence

Inspect the input JSON and scripts under `formal/state_equiv_final/` and `formal/dft_equiv/`. These are generated artifacts tied to their specific netlists. Regenerate from source when changing RTL or scan implementation; do not reuse old state mappings for changed designs. The proof scripts use fixed paths including possible counterexample output. Prefer an isolated workspace copy for fresh runs.

```bash
yosys -s formal/state_equiv_final/prove.ys
yosys -s formal/dft_equiv/prove.ys
```

Expected for each: `SAT proof finished - no model found: SUCCESS!`. Timeout is inconclusive, not a pass.

### Scan-pattern replay

Use the existing checked packed vectors and preprocessed cell models. Compile to `/tmp` to preserve the original executable, run from project root:

```bash
iverilog -g2012 -s scan_replay_tb -o /tmp/aes_release_scan.vvp \
  build/atpg/cell_models.v build/dft_v2/aes_scan.v \
  verification/atpg/scan_replay_tb.sv
vvp /tmp/aes_release_scan.vvp +LIMIT=16
vvp /tmp/aes_release_scan.vvp +LIMIT=128
```

Expected full result: 128 patterns, 68,608 shifts, 128 captures, 50,816 comparisons and `SCAN LOAD CAPTURE UNLOAD PASS`.

For a fresh fault simulation in an isolated copy, `python3 verification/atpg/parallel_fault_sim.py 128` regenerates `build/atpg/parallel/` and `reports/atpg/parallel128/`; `python3 verification/atpg/validate_faults.py` generates cross-check reports. These scripts write into fixed directories, so do not rerun them over the evidence release. A fresh run is a new verification result and should get its own manifests.

## Publication checklist

- Preserve the original license and attribute external AES, tool and PDK sources correctly.
- Keep non-scan GDS and logical scan variant clearly labeled.
- Do not publish private paths, credentials, personal metadata or large logs inadvertently.
- Review license obligations before redistributing PDK model files, standard-cell Verilog, generated physical outputs or vendor libraries. Publish reproduction instructions rather than bundling third-party files where redistribution is not authorized.
- Review generated documentation against local reports; do not replace the original README without inspecting it.
- Retain failed run records, unclassified warnings and the 115 undetected fault records.
- Do not claim deterministic ATPG, production scan timing, secure scan, physical silicon validation or foundry signoff.

## Engineering closure

All 25 previously defined engineering milestones are reported complete. The remaining documentation milestone is satisfied by the eight-document package once reviewed and retained in the project workspace. This is project-scope completion, not a percentage of every industrial signoff requirement.
