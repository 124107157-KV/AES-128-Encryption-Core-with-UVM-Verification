import json
import csv
import re
import random
import sys
import subprocess
from pathlib import Path

N = int(sys.argv[1]) if len(sys.argv) > 1 else 128
assert N >= 2

root = Path.cwd()
work = Path("build/atpg/parallel")
reports = Path(f"reports/atpg/parallel{N}")

work.mkdir(parents=True, exist_ok=True)
reports.mkdir(parents=True, exist_ok=True)

design = json.loads(
    Path("build/atpg/aes_cut.json").read_text()
)

m = design["modules"]["aes"]
cells = m["cells"]
ports = m["ports"]

assert len(cells) == 3705

types = {}

for name, c in cells.items():
    directions = c["port_directions"]

    ins = sorted(
        p for p in directions
        if directions[p] == "input"
    )

    outs = sorted(
        p for p in directions
        if directions[p] == "output"
    )

    assert len(outs) == 1, name
    assert len(ins) <= 8, name

    assert all(
        len(c["connections"][p]) == 1
        for p in ins + outs
    )

    signature = (ins, outs[0])

    if c["type"] in types:
        assert types[c["type"]] == signature

    types[c["type"]] = signature

assert len(types) == 57

def run(args, logfile, timeout=300):

    p = subprocess.run(
        args,
        cwd=root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout
    )

    logfile.write_text(p.stdout)

    if p.returncode:
        print(p.stdout[-4000:])
        raise RuntimeError(
            f"Command failed: {args[0]}, "
            f"exit={p.returncode}"
        )

    return p.stdout

# -------------------------------------------------
# Phase 1: Exhaustive cell truth-table extraction
# -------------------------------------------------

type_names = sorted(types)

sv = [
    "`timescale 1ns/1ps",
    "module cell_truth_tb;"
]

for i, typ in enumerate(type_names):

    ins, out = types[typ]

    sv.append(f"reg [{len(ins)-1}:0] a{i};")
    sv.append(f"wire y{i};")

    connections = [
        f".{p}(a{i}[{k}])"
        for k, p in enumerate(ins)
    ]

    connections.append(f".{out}(y{i})")

    sv.append(
        f"{typ} u{i}("
        + ",".join(connections)
        + ");"
    )

sv.append("initial begin")

for i, typ in enumerate(type_names):

    ins, out = types[typ]

    for value in range(1 << len(ins)):

        sv.append(
            f"a{i} = {len(ins)}'d{value};"
        )

        sv.append("#5;")

        sv.append(
            f'$display("TT {i} {value} %b", y{i});'
        )

sv += ["$finish;", "end", "endmodule"]

truth_tb = work / "cell_truth_tb.sv"

truth_tb.write_text("\n".join(sv))

run(
    [
        "iverilog", "-g2012",
        "-s", "cell_truth_tb",
        "-o", str(work / "truth.vvp"),
        "build/atpg/cell_models.v",
        str(truth_tb)
    ],
    reports / "truth_compile.log"
)

output = run(
    ["vvp", str(work / "truth.vvp")],
    reports / "truth_simulation.log"
)

tables = {}

for i, value, result in re.findall(
    r"(?m)^TT (\d+) (\d+) ([01xz])$",
    output
):

    assert result in ("0", "1"), (
        i, value, result
    )

    tables.setdefault(int(i), {})[
        int(value)
    ] = int(result)

functions = {}

# Convert a truth table into a Boolean expression
# evaluated using Python integer bit operations.

def expression(table, level=0):

    if all(v == 0 for v in table):
        return "0"

    if all(v == 1 for v in table):
        return "M"

    x = f"a{level}"

    lo = expression(table[0::2], level+1)
    hi = expression(table[1::2], level+1)

    if lo == hi:
        return lo

    if lo == "0":
        return f"({x}&{hi})"

    if hi == "0":
        return f"((M^{x})&{lo})"

    if lo == "M":
        return f"((M^{x})|{hi})"

    if hi == "M":
        return f"({x}|{lo})"

    return f"(({x}&{hi})|((M^{x})&{lo}))"

truth_inventory = {}

for i, typ in enumerate(type_names):

    ins, out = types[typ]
    count = 1 << len(ins)

    assert set(tables[i]) == set(range(count))

    table = [tables[i][v] for v in range(count)]

    args = ",".join(
        ["M"] + [
            f"a{k}" for k in range(len(ins))
        ]
    )

    fn = eval(
        f"lambda {args}: {expression(table)}",
        {"__builtins__": {}}
    )

    # Independently check every generated function
    # against its extracted truth table.

    for value, expected in enumerate(table):

        actual = fn(
            1,
            *[
                (value >> k) & 1
                for k in range(len(ins))
            ]
        )

        assert actual == expected, typ

    functions[typ] = fn

    truth_inventory[typ] = {
        "input_pins": ins,
        "output_pin": out,
        "truth_table": table
    }

(reports / "cell_truth_tables.json").write_text(
    json.dumps(truth_inventory, indent=2)
)

print(
    "CELL TRUTH TABLE VALIDATION PASS:",
    len(functions), "cell types",
    flush=True
)

# -------------------------------------------------
# Phase 2: Topological netlist validation
# -------------------------------------------------

inputs = {
    n: p["bits"]
    for n, p in ports.items()
    if p["direction"] == "input"
}

outputs = {
    n: p["bits"]
    for n, p in ports.items()
    if p["direction"] == "output"
}

primary = [
    b for bits in inputs.values()
    for b in bits
]

observed = [
    b for bits in outputs.values()
    for b in bits
]

assert len(primary) == 527
assert len(observed) == 397
assert len(set(primary)) == len(primary)

assert all(isinstance(b, int) for b in primary)

pending = []

for name, c in cells.items():

    ins, out = types[c["type"]]

    ib = [
        c["connections"][p][0]
        for p in ins
    ]

    ob = c["connections"][out][0]

    assert isinstance(ob, int)

    pending.append(
        (name, c["type"], ins, ib, out, ob)
    )

clock = inputs["clk"][0]

assert not any(
    clock in item[3] for item in pending
)

assert clock not in observed

available = set(primary) | {"0", "1"}

ordered = []

while pending:

    remaining = []

    for item in pending:

        name, typ, ins, ib, out, ob = item

        if all(b in available for b in ib):

            assert ob not in available, (
                "Duplicate driver", name, ob
            )

            available.add(ob)
            ordered.append(item)

        else:
            remaining.append(item)

    assert len(remaining) < len(pending), (
        "Unresolved combinational dependencies",
        remaining[:3]
    )

    pending = remaining

assert all(b in available for b in observed)

print(
    "NETLIST TOPOLOGICAL VALIDATION PASS:",
    len(ordered), "cells",
    flush=True
)

# -------------------------------------------------
# Phase 3: Uncollapsed stuck-at fault inventory
# -------------------------------------------------

faults = []
primary_masks = {}
compiled = []

def create_site(kind, name, pin, signal):

    masks = []

    for stuck in (0, 1):

        fid = len(faults) + 1

        faults.append(
            (fid, kind, name, pin, signal, stuck)
        )

        masks.append(1 << fid)

    return tuple(masks)

for name, bits in inputs.items():

    if name == "clk":
        continue

    for index, bit in enumerate(bits):

        primary_masks[bit] = create_site(
            "PRIMARY_STEM",
            name, str(index), bit
        )

for name, typ, ins, ib, out, ob in ordered:

    branches = [
        create_site("INPUT_BRANCH", name, p, b)
        for p, b in zip(ins, ib)
    ]

    stem = create_site(
        "CELL_OUTPUT_STEM", name, out, ob
    )

    compiled.append(
        (functions[typ], ib, branches, ob, stem)
    )

total = len(faults)

print("Total fault sites:", total // 2, flush=True)
print("Total SA0/SA1 faults:", total, flush=True)

# -------------------------------------------------
# Phase 4: Bit-parallel fault simulation
# -------------------------------------------------

# Lane 0 is fault-free.
# Every remaining lane contains exactly one fault.

undetected = (1 << (total+1)) - 2

witness = {}
patterns = []

rng = random.Random(128)

def inject(value, masks, active):

    zero, one = masks

    return (
        (value & ~zero)
        | (one & active)
    )

def port_value(bits, values):

    return sum(
        (values[b] & 1) << i
        for i, b in enumerate(bits)
    )

for index in range(N):

    active = undetected | 1

    values = {"0": 0, "1": active}

    input_pattern = {}

    for name, bits in inputs.items():

        if name == "clk":
            word = 0

        elif index == 0:
            word = 0

        elif index == 1:
            word = (1 << len(bits)) - 1

        else:
            word = rng.getrandbits(len(bits))

        input_pattern[name] = word

        for i, bit in enumerate(bits):

            v = active if (word >> i) & 1 else 0

            if bit in primary_masks:
                v = inject(
                    v, primary_masks[bit], active
                )

            values[bit] = v

    for fn, ib, branches, ob, stem in compiled:

        args = [
            inject(values[b], masks, active)
            for b, masks in zip(ib, branches)
        ]

        result = fn(active, *args)

        values[ob] = inject(
            result, stem, active
        )

    detected = 0

    for bit in observed:

        value = values[bit]

        expected = active if value & 1 else 0

        detected |= value ^ expected

    detected &= undetected

    new_count = detected.bit_count()

    undetected &= ~detected

    while detected:

        lane = detected & -detected

        fid = lane.bit_length() - 1

        witness[fid] = index

        detected ^= lane

    expected_outputs = {
        name: port_value(bits, values)
        for name, bits in outputs.items()
    }

    patterns.append({
        "index": index,
        "inputs": input_pattern,
        "outputs": expected_outputs,
        "newly_detected": new_count
    })

    if (index+1) % 16 == 0 or index == N-1:

        print(
            f"Patterns {index+1:4d}/{N} | "
            f"Detected {len(witness)}/{total} | "
            f"Coverage {100*len(witness)/total:.4f}%",
            flush=True
        )

    if not undetected:
        break

(reports / "patterns.json").write_text(
    json.dumps(patterns)
)

with (reports / "fault_inventory.csv").open("w") as f:

    writer = csv.writer(f)

    writer.writerow([
        "ID", "Kind", "InstanceOrPort",
        "PinOrBit", "Signal", "StuckAt",
        "Status", "FirstDetectionPattern"
    ])

    for row in faults:

        fid = row[0]

        writer.writerow([
            *row,
            "DETECTED" if fid in witness
            else "UNDETECTED",
            witness.get(fid, "")
        ])

# -------------------------------------------------
# Phase 5: Independent fault-free Verilog replay
# -------------------------------------------------

sv = [
    "`timescale 1ns/1ps",
    "module cut_replay_tb;"
]

connections = []

for i, (name, p) in enumerate(ports.items()):

    assert re.fullmatch(r"[A-Za-z_]\w*", name)

    width = len(p["bits"])

    kind = (
        "reg" if p["direction"] == "input"
        else "wire"
    )

    sv.append(f"{kind} [{width-1}:0] p{i};")

    connections.append(f".{name}(p{i})")

sv.append(
    "aes_cut dut("
    + ",".join(connections)
    + ");"
)

sv.append("initial begin")

for pattern in patterns:

    index = pattern["index"]

    for i, (name, p) in enumerate(ports.items()):

        if p["direction"] != "input":
            continue

        width = len(p["bits"])

        value = pattern["inputs"][name]

        sv.append(
            f"p{i} = {width}'h{value:x};"
        )

    sv.append("#5;")

    for i, (name, p) in enumerate(ports.items()):

        if p["direction"] != "output":
            continue

        width = len(p["bits"])

        value = pattern["outputs"][name]

        sv.append(
            f"if (p{i} !== {width}'h{value:x}) "
            f'$fatal(1, "Pattern {index}: '
            f'{name} mismatch");'
        )

sv.append(
    f'$display("CUT REPLAY PASS: '
    f'{len(patterns)} patterns");'
)

sv += ["$finish;", "end", "endmodule"]

replay_tb = work / "cut_replay_tb.sv"

replay_tb.write_text("\n".join(sv))

run(
    [
        "iverilog", "-g2012",
        "-s", "cut_replay_tb",
        "-o", str(work / "replay.vvp"),
        "build/atpg/cell_models.v",
        "build/atpg/aes_cut.v",
        str(replay_tb)
    ],
    reports / "replay_compile.log"
)

replay = run(
    ["vvp", str(work / "replay.vvp")],
    reports / "replay_simulation.log"
)

assert f"CUT REPLAY PASS: {len(patterns)} patterns" in replay

print(replay)

# -------------------------------------------------
# Final report
# -------------------------------------------------

coverage = 100 * len(witness) / total

summary = {
    "cell_types": len(types),
    "combinational_cells": len(cells),
    "patterns": len(patterns),
    "faults": total,
    "detected": len(witness),
    "undetected": total-len(witness),
    "raw_fault_coverage_percent": coverage,
    "fault_free_verilog_replay": "PASS"
}

(reports / "summary.json").write_text(
    json.dumps(summary, indent=2)
)

print("\n===== FAULT COVERAGE SUMMARY =====")

for key, value in summary.items():
    print(f"{key}: {value}")

print("PARALLEL STUCK-AT SIMULATION COMPLETE")
