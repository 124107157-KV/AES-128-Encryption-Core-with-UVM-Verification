# 05 | Physical implementation report

## Release definition

Frozen non-scan run: `AES_ECO3_20261220_074114`; technology SKY130A, `sky130_fd_sc_hd`. Clock target 50 ns, initial core utilization target 40%. The physical flow used LibreLane, Yosys, OpenROAD, OpenSTA, Magic, KLayout and Netgen. Stages include synthesis, floorplanning, pin placement, PDN, placement, CTS, global/detailed routing, antenna repair, filler insertion, parasitic extraction, multi-corner STA and layout checks.

## Electrical optimization history

| Run | Worst-corner max slew violations | Notes |
|---|---:|---|
| AES_20261220_032035 | 2,029 | Original routed baseline |
| AES_SLEW_20261220_051253 | 562 | Post-placement/routing repair |
| AES_SLEW_V2_20261220_053538 | 60 | Slow-corner driven aggressive repair; increased buffering |
| AES_ECO_COMPAT_20261220_061652 | 21 | Targeted cell swaps and buffer placement, then reroute |
| AES_ECO2_20261220_070017 | 4 | Five additional targeted replacements |
| AES_ECO3_20261220_074114 | 0 | Two XOR driver upsizes; reroute and fresh extraction |

Stale-SPEF what-if evaluations were used only to select ECO candidates, not as final timing evidence. Each accepted physical ECO used the compatible OpenROAD executable `/foss/tools/openroad-librelane/bin/openroad`; the standalone OpenROAD reader was incompatible with the LibreLane ODB schema. ECO flow reran routing, extraction, multi-corner timing and DRC/LVS checks. Worst-corner slew count reduced from 2,029 to zero. No additional optimization is required for the specified 50 ns target.

## Final metrics

| Metric | Value |
|---|---:|
| Die area | 165,368 µm² (0.165368 mm²) |
| Non-filler standard-cell count (reported metric) | 14,234 |
| Reported utilization | 76.7491% |
| Setup WNS / TNS | +19.186206944 ns / 0 ns |
| Hold WNS / TNS | +0.118526137 ns / 0 ns |
| Max slew, cap, fanout violations | 0 / 0 / 0 |
| Setup / hold violation counts | 0 / 0 |
| Detailed route DRC / antenna | 0 / 0 |
| Magic / KLayout DRC | 0 / 0 |
| LVS errors / layout XOR differences | 0 / 0 |

Netgen reported a unique LVS match. Standard-cell interiors were treated using the flow's cell-level blackbox abstraction; this is not transistor-level LVS of every cell interior. The nine corner electrical/timing metric groups were independently checked for zero violations. The flow was explicitly stopped at Checker.LVS, so later native checkers including native EQY were not run to completion. The custom metric audit and independent SAT/STA checks provide documented scope-specific evidence instead.

## Remaining signoff limitations

LEF58 cutclass support warnings, missing VSRC source data for IR analysis, unset wire-length threshold and unclassified warnings remain. No foundry-qualified rule-deck signoff, electromigration signoff, package/board constraints, physical scan implementation or production tapeout approval is claimed. The power metric originally printed by LibreLane (~256.389 mW) is not directly comparable to the later VCD-driven standalone analysis; report them as different estimation setups.

## Final deliverables

Under `runs/AES_ECO3_20261220_074114/final/`: `nl/aes.nl.v`, `pnl/aes.pnl.v`, `gds/aes.gds`, `def/aes.def`, `odb/aes.odb`, `sdc/aes.sdc`, `metrics.json`, `lef/aes.lef`, `spice/aes.spice`, `spef/`, `sdf/`, `lib/`, and `render/aes.png`. The six-file frozen manifest covers the RTL, final netlist, GDS, ODB, SDC and metrics, not all files in this directory. SDF originals have their own nine-file manifest.

Evidence: `reports/eco3_physical/implementation.log`, `reports/eco3_physical/closure.txt`, `reports/eco3_physical/gate_level_kat.log`, `reports/final/artifact_checksums.sha256`.
