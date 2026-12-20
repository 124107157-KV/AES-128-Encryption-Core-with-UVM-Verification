# Reproduction and Portability

The implementation configurations preserve the original
validated IIC-OSIC-TOOLS environment.

## Environment

- PDK: SKY130A
- Standard-cell library: sky130_fd_sc_hd
- Yosys: 0.71
- PDK revision:
  18519922fbe66f4bb44388c662ab9bb1daa19f53

Absolute PDK paths must be adapted when reproducing
the implementation in another environment.

The repository contains selected verification evidence,
source files and reproduction scripts.

Large generated databases, intermediate formal models,
complete implementation runs and switching-activity
files are retained separately in the original workspace.

Checksum manifests describe the original local artifacts.
Some referenced artifacts are not included in Git.

The routed ASIC and pre-layout scan-enabled DFT
implementation are separate verified variants.
