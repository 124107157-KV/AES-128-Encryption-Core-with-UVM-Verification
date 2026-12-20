import json
import csv
from pathlib import Path

root = Path("build/dft_v2")

design = json.loads(
    (root / "aes_scan.json").read_text()
)

m = design["modules"]["aes"]

cells = m["cells"]

with (root / "scan_chain.csv").open() as f:
    chain = list(csv.DictReader(f))

assert len(chain) == 268

for port in ["scan_enable", "scan_in", "scan_out"]:
    del m["ports"][port]

def add_port(name, direction, bit):

    assert name not in m["ports"]
    assert name not in m["netnames"]

    m["ports"][name] = {
        "direction": direction,
        "bits": [bit]
    }

    m["netnames"][name] = {
        "hide_name": 0,
        "bits": [bit],
        "attributes": {}
    }

mapping = []

for index, row in enumerate(chain):

    assert int(row["Index"]) == index

    name = row["Instance"]

    cell = cells[name]

    assert cell["type"] == \
        "sky130_fd_sc_hd__sdfxtp_1"

    c = cell["connections"]

    q = c["Q"][0]
    d = c["D"][0]

    assert q == int(row["QNet"])

    q_port = f"scan_q_{index:03d}"
    d_port = f"scan_d_{index:03d}"

    add_port(q_port, "input", q)
    add_port(d_port, "output", d)

    mapping.append([
        index, name, q_port, d_port
    ])

    del cells[name]

assert not any(
    "__sdfxtp_" in c["type"]
    for c in cells.values()
)

assert len(cells) == 3705

assert sum(
    n.startswith("scan_q_")
    for n in m["ports"]
) == 268

assert sum(
    n.startswith("scan_d_")
    for n in m["ports"]
) == 268

out = Path("build/atpg")

(out / "aes_cut.json").write_text(
    json.dumps(design)
)

with (out / "scan_mapping.csv").open("w") as f:

    writer = csv.writer(f)

    writer.writerow([
        "Index", "Instance",
        "ControllableQ", "ObservableD"
    ])

    writer.writerows(mapping)

print("Removed scan flip-flops: 268")
print("Controllable state bits: 268")
print("Observable next-state bits: 268")
print("Remaining combinational cells:", len(cells))
print("COMBINATIONAL SCAN CUT PASS")
