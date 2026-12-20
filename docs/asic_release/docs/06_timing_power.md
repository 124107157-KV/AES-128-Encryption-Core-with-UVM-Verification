# 06 | Timing and power analysis

## Timing assumptions

Target clock period 50 ns (20 MHz). SDC uses assumed input/output delay 10 ns, clock uncertainty 0.25 ns, maximum transition 0.75 ns, maximum capacitance 0.2 pF, maximum fanout 10, output load 0.0334 pF, and early/late derates 0.95/1.05. These budgets are project assumptions, not an external interface specification. A future integrator must supply real timing constraints. Static timing uses propagated clocks and extracted parasitics.

## Independent nine-corner STA and SDF results

SS = 100°C, 1.60 V; TT = 25°C, 1.80 V; FF = −40°C, 1.95 V. Each is evaluated with max, nominal and min interconnect RC. STA values below are rounded from the independent SDC audit; global full-precision WNS is given in the physical report.

| RC | PVT | Setup slack (ns) | Hold slack (ns) | SDF clock-to-valid witness (ns) |
|---|---|---:|---:|---:|
| max | SS | 19.19 | 0.91 | 3.388 |
| max | TT | 28.97 | 0.34 | 1.825 |
| max | FF | 32.72 | 0.13 | 1.219 |
| nom | SS | 19.50 | 0.90 | 3.294 |
| nom | TT | 29.15 | 0.33 | 1.766 |
| nom | FF | 32.92 | 0.12 | 1.174 |
| min | SS | 19.79 | 0.89 | 3.216 |
| min | TT | 29.31 | 0.33 | 1.721 |
| min | FF | 33.03 | 0.12 | 1.142 |

All nine reported setup/hold TNS and violation counts are zero, as are checked slew/capacitance/fanout counts. Worst internal minimum-period estimate at max SS is 22.11 ns (~45.23 MHz); this is not a validated full-interface maximum frequency. The project claims only its verified 20 MHz target.

## SDF simulation

Original SDF timing-check constructs caused Icarus compatibility errors (negative/nonpositive setup-hold windows and missing typical metadata). Separate simulation copies omitted TIMINGCHECK blocks and filled identical missing typ metadata; 28,438 IOPATH and 24,094 INTERCONNECT lines per corner were checked unchanged. Original SDF files were preserved and hashed. The nine propagation-delay simulations passed 130 vectors and reset abort each, with 130 nonzero clock-to-valid witnesses each (1,170 comparisons total). Timing-check enforcement is not claimed; setup/hold relies on STA. A clock-to-valid witness demonstrates annotation activity, not full annotation coverage.

## Activity-based power

A 32-vector workload (seeded sample of independent random vectors) ran on the frozen nominal delay-annotated gate netlist. Simulated duration 21 µs; all 32 encryptions passed. OpenSTA reported 36,403 annotated pins and zero unannotated pins. The same nominal VCD was applied to all nine corner analyses, so corner-specific glitch activity was not independently resimulated.

| RC | PVT | Internal (mW) | Switching (mW) | Total (mW) |
|---|---|---:|---:|---:|
| max | SS | 4.342964 | 4.635721 | 9.047810 |
| max | TT | 5.464283 | 5.895306 | 11.359650 |
| max | FF | 6.083814 | 6.939498 | 13.023470 |
| nom | SS | 4.342872 | 4.435908 | 8.847904 |
| nom | TT | 5.463661 | 5.642392 | 11.106110 |
| nom | FF | 6.080902 | 6.642693 | 12.723750 |
| min | SS | 4.342150 | 4.227077 | 8.638352 |
| min | TT | 5.462600 | 5.378128 | 10.840790 |
| min | FF | 6.077560 | 6.332525 | 12.410240 |

Total includes leakage. Nominal leakage ~59.66 nW; SS leakage ~69.125 µW, FF ~155.26 nW, per library estimates. Nominal default-activity estimate was 3.973228 mW; VCD-based estimate is 2.80 times larger. Different flow estimates must not be conflated.

Nominal workload derived metrics: 195.05 Mb/s (4096 encrypted bits / 21 µs), approximately 233.23 nJ over the workload, 7.288 nJ per block and 56.94 pJ per encrypted bit, including the workload's idle/reset intervals. These are simulation-based estimates, not measured silicon power or an energy specification. Physical-only fill/tap cells are not fully characterized by this analysis; missing VSRC precludes a production IR-drop claim.

## Evidence

`reports/sdc_validation/`, `build/sdc_audit.tcl`, `reports/sdf_compatible/final_summary.txt`, `reports/sdf_compatible/preparation.log`, `reports/sdf_compatible/original_sdf.sha256`, `reports/power/final_summary.txt`, `reports/power/nom_tt_power.log`, `reports/power/aes_activity.vcd.gz`, `reports/power/power_artifact_checksums.sha256`, `build/activity_power.tcl`.
