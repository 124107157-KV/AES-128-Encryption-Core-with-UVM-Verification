import csv
import json
import random
import subprocess
from pathlib import Path

root = Path("build/atpg/crosscheck")
reports = Path("reports/atpg/crosscheck")
source = Path("reports/atpg/parallel128")

root.mkdir(parents=True, exist_ok=True)
reports.mkdir(parents=True, exist_ok=True)

m = json.loads(
    Path("build/atpg/aes_cut.json").read_text()
)["modules"]["aes"]

patterns = json.loads(
    (source / "patterns.json").read_text()
)

with (source / "fault_inventory.csv").open() as f:
    faults = list(csv.DictReader(f))

assert len(faults) == 26532
assert len(patterns) == 128

inputs = {
    n: p["bits"]
    for n, p in m["ports"].items()
    if p["direction"] == "input"
}

outputs = {
    n: p["bits"]
    for n, p in m["ports"].items()
    if p["direction"] == "output"
}

assert sum(map(len, inputs.values())) == 527
assert sum(map(len, outputs.values())) == 397

rng = random.Random(128)
selected = []

for status in ["DETECTED", "UNDETECTED"]:
    for kind in [
        "PRIMARY_STEM",
        "INPUT_BRANCH",
        "CELL_OUTPUT_STEM"
    ]:
        for stuck in ["0", "1"]:

            candidates = [
                f for f in faults
                if f["Status"] == status
                and f["Kind"] == kind
                and f["StuckAt"] == stuck
            ]

            if candidates:
                selected.append(rng.choice(candidates))

assert sum(
    f["Status"] == "DETECTED"
    for f in selected
) == 6

def pack(values, ports):
    word = 0
    offset = 0

    for name, bits in ports.items():
        word |= values[name] << offset
        offset += len(bits)

    return word

(root / "inputs.hex").write_text(
    "\n".join(
        f'{pack(p["inputs"], inputs):0132x}'
        for p in patterns
    ) + "\n"
)

(root / "outputs.hex").write_text(
    "\n".join(
        f'{pack(p["outputs"], outputs):0100x}'
        for p in patterns
    ) + "\n"
)

def signal(bit):
    if isinstance(bit, int):
        return f"n{bit}"

    assert bit in ("0", "1")
    return f"1'b{bit}"

def generate_mutant(fault):

    target = fault["InstanceOrPort"]
    pin = fault["PinOrBit"]
    stuck = f"1'b{fault['StuckAt']}"
    kind = fault["Kind"]

    used = set()

    for bits in m["ports"].values():
        used.update(
            b for b in bits["bits"]
            if isinstance(b, int)
        )

    for cell in m["cells"].values():
        for bits in cell["connections"].values():
            used.update(
                b for b in bits
                if isinstance(b, int)
            )

    sv = [
        "module mutant(",
        "input wire [526:0] pi,",
        "output wire [396:0] po);"
    ]

    sv.extend(
        f"wire n{b};" for b in sorted(used)
    )

    applied = 0
    offset = 0

    for name, bits in inputs.items():
        for index, bit in enumerate(bits):

            value = f"pi[{offset}]"

            if (
                kind == "PRIMARY_STEM"
                and name == target
                and index == int(pin)
            ):
                assert str(bit) == fault["Signal"]
                value = stuck
                applied += 1

            sv.append(
                f"assign {signal(bit)} = {value};"
            )
            offset += 1

    for index, (name, cell) in enumerate(
        m["cells"].items()
    ):

        connections = []

        for p, bits in cell["connections"].items():

            assert len(bits) == 1

            bit = bits[0]
            value = signal(bit)

            if name == target and p == pin:

                assert str(bit) == fault["Signal"]

                if kind == "INPUT_BRANCH":

                    assert cell["port_directions"][p] == \
                        "input"

                    value = stuck
                    applied += 1

                elif kind == "CELL_OUTPUT_STEM":

                    assert cell["port_directions"][p] == \
                        "output"

                    sv.append(f"wire unused_{index};")

                    sv.append(
                        f"assign {value} = {stuck};"
                    )

                    value = f"unused_{index}"
                    applied += 1

            connections.append(f".{p}({value})")

        sv.append(
            f"{cell['type']} u{index}("
            + ",".join(connections)
            + ");"
        )

    offset = 0

    for bits in outputs.values():
        for bit in bits:

            sv.append(
                f"assign po[{offset}] = {signal(bit)};"
            )

            offset += 1

    assert applied == 1, fault

    sv.append("endmodule")

    (root / "mutant.v").write_text(
        "\n".join(sv)
    )

connections = []

for ports, bus in [(inputs, "pi"), (outputs, "gold")]:

    offset = 0

    for name, bits in ports.items():

        width = len(bits)

        connections.append(
            f".{name}({bus}[{offset} +: {width}])"
        )

        offset += width

tb = f'''
`timescale 1ns/1ps

module crosscheck_tb;

reg [526:0] pi;
wire [396:0] gold;
wire [396:0] faulty;

reg [526:0] vectors [0:127];
reg [396:0] expected [0:127];

integer first_detection = -1;

aes_cut reference_dut(
    {",".join(connections)}
);

mutant faulty_dut(
    .pi(pi), .po(faulty)
);

initial begin

    $readmemh("{root}/inputs.hex", vectors);
    $readmemh("{root}/outputs.hex", expected);

    for (integer p=0; p<128; p++) begin

        pi = vectors[p];

        #5;

        if (gold !== expected[p])
            $fatal(1, "Reference mismatch %0d", p);

        if ($isunknown(faulty))
            $fatal(1, "Unknown faulty output %0d", p);

        if (faulty !== gold && first_detection == -1)
            first_detection = p;

    end

    $display("FIRST_DETECTION %0d", first_detection);
    $finish;

end

endmodule
'''

(root / "crosscheck_tb.sv").write_text(tb)

results = []

for fault in selected:

    fid = fault["ID"]

    generate_mutant(fault)

    cmd = [
        "iverilog", "-g2012",
        "-s", "crosscheck_tb",
        "-o", str(root / "crosscheck.vvp"),
        "build/atpg/cell_models.v",
        "build/atpg/aes_cut.v",
        str(root / "mutant.v"),
        str(root / "crosscheck_tb.sv")
    ]

    compile_result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=120
    )

    (reports / f"fault_{fid}_compile.log").write_text(
        compile_result.stdout + compile_result.stderr
    )

    assert compile_result.returncode == 0, fid

    result = subprocess.run(
        ["vvp", str(root / "crosscheck.vvp")],
        capture_output=True,
        text=True,
        timeout=180
    )

    (reports / f"fault_{fid}.log").write_text(
        result.stdout + result.stderr
    )

    assert result.returncode == 0, fid

    actual = int(
        result.stdout.split(
            "FIRST_DETECTION "
        )[1].splitlines()[0]
    )

    expected = (
        int(fault["FirstDetectionPattern"])
        if fault["Status"] == "DETECTED"
        else -1
    )

    assert actual == expected, (
        fid, actual, expected
    )

    results.append([
        fid, fault["Kind"],
        fault["StuckAt"],
        expected, actual, "PASS"
    ])

    print(
        f"Fault {fid}: {fault['Kind']} "
        f"SA{fault['StuckAt']} "
        f"expected={expected} actual={actual} PASS",
        flush=True
    )

with (reports / "results.csv").open("w") as f:

    writer = csv.writer(f)

    writer.writerow([
        "ID", "Kind", "StuckAt",
        "ExpectedFirstDetection",
        "ActualFirstDetection", "Result"
    ])

    writer.writerows(results)

print("Validated faults:", len(results))
print("INDEPENDENT FAULT INJECTION CROSSCHECK PASS")
