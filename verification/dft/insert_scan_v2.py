import json
import copy
import csv
from pathlib import Path

root = Path("build/dft_v2")

original = json.loads(
    (root / "aes_pre_scan.json").read_text()
)

design = copy.deepcopy(original)

module = design["modules"]["aes"]
cells = module["cells"]

old_type = "sky130_fd_sc_hd__dfxtp_1"
new_type = "sky130_fd_sc_hd__sdfxtp_1"

assert new_type in design["modules"]

scan_ports = design["modules"][new_type]["ports"]

assert set(scan_ports) == {
    "CLK", "D", "Q", "SCD", "SCE"
}, scan_ports

for pin in ["CLK", "D", "SCD", "SCE"]:
    assert scan_ports[pin]["direction"] == "input"

assert scan_ports["Q"]["direction"] == "output"

flops = sorted(
    n for n, c in cells.items()
    if c["type"] == old_type
)

assert len(flops) == 268

# Identify unused JSON signal identifiers.
bits = []

for net in module["netnames"].values():
    bits.extend(net["bits"])

for port in module["ports"].values():
    bits.extend(port["bits"])

for cell in cells.values():
    for connection in cell["connections"].values():
        bits.extend(connection)

next_bit = max(
    b for b in bits if isinstance(b, int)
) + 1

scan_enable = next_bit
scan_in = next_bit + 1

def add_port(name, direction, bit):

    assert name not in module["ports"]
    assert name not in module["netnames"]

    module["ports"][name] = {
        "direction": direction,
        "bits": [bit]
    }

    module["netnames"][name] = {
        "hide_name": 0,
        "bits": [bit],
        "attributes": {}
    }

add_port("scan_enable", "input", scan_enable)
add_port("scan_in", "input", scan_in)

previous = scan_in
chain = []

for index, name in enumerate(flops):

    cell = cells[name]

    old_connections = copy.deepcopy(
        cell["connections"]
    )

    assert set(old_connections) == {"D", "Q", "CLK"}

    cell["type"] = new_type

    cell["connections"]["SCD"] = [previous]
    cell["connections"]["SCE"] = [scan_enable]

    cell["port_directions"]["SCD"] = "input"
    cell["port_directions"]["SCE"] = "input"

    for pin in ["D", "Q", "CLK"]:
        assert cell["connections"][pin] == \
            old_connections[pin]

    q = cell["connections"]["Q"][0]

    assert isinstance(q, int)

    chain.append([
        index, name, previous, q
    ])

    previous = q

add_port("scan_out", "output", previous)

# Verify every non-scan cell is unchanged.
for name, cell in original["modules"]["aes"]["cells"].items():
    if name not in flops:
        assert cells[name] == cell

assert len(set(row[3] for row in chain)) == 268

assert chain[0][2] == scan_in

for i in range(1, len(chain)):
    assert chain[i][2] == chain[i-1][3]

assert module["ports"]["scan_out"]["bits"] == [
    chain[-1][3]
]

assert sum(
    c["type"] == new_type
    for c in cells.values()
) == 268

assert not any(
    c["type"] == old_type
    for c in cells.values()
)

# Remove nonhardware metadata.
module["cells"] = {
    n: c for n, c in cells.items()
    if c["type"] != "$scopeinfo"
}

(root / "aes_scan.json").write_text(
    json.dumps(design)
)

with (root / "scan_chain.csv").open("w") as f:
    writer = csv.writer(f)
    writer.writerow([
        "Index", "Instance", "ScanInputNet", "QNet"
    ])
    writer.writerows(chain)

print("Original registers:", len(flops))
print("Inserted scan registers:", len(chain))
print("Scan chains: 1")
print("Scan chain length:", len(chain))
print("Functional D/Q/CLK connections: UNCHANGED")
print("Non-scan logic: UNCHANGED")
print("FULL SCAN INSERTION PASS")
