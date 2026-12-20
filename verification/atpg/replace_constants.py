import json
import copy
from pathlib import Path
from collections import Counter

root = Path("build/atpg")

original = json.loads(
    (root / "aes_cut.json").read_text()
)

design = copy.deepcopy(original)

m = design["modules"]["aes"]

cells = m["cells"]

assert len(cells) == 3705

all_bits = []

for net in m["netnames"].values():
    all_bits.extend(net["bits"])

for port in m["ports"].values():
    all_bits.extend(port["bits"])

for cell in cells.values():
    for connection in cell["connections"].values():
        all_bits.extend(connection)

next_bit = max(
    b for b in all_bits if isinstance(b, int)
) + 1

constant_map = {
    "0": next_bit,
    "1": next_bit + 1
}

counts = Counter()

def replace(bits):
    result = []

    for bit in bits:

        if isinstance(bit, int):
            result.append(bit)

        elif bit in constant_map:
            counts[bit] += 1
            result.append(constant_map[bit])

        else:
            raise RuntimeError(
                f"Unexpected constant: {bit}"
            )

    return result

for cell in cells.values():
    for pin, bits in cell["connections"].items():
        cell["connections"][pin] = replace(bits)

for port in m["ports"].values():
    port["bits"] = replace(port["bits"])

# Remove undefined aliases that are not hardware
# connections or external ports.
for name in list(m["netnames"]):

    net = m["netnames"][name]

    if any(b in ("x", "z") for b in net["bits"]):

        assert name not in m["ports"]

        del m["netnames"][name]

    else:
        net["bits"] = replace(net["bits"])

for value, bit in constant_map.items():

    name = f"atpg_const{value}"

    assert name not in m["ports"]
    assert name not in m["netnames"]

    m["ports"][name] = {
        "direction": "input",
        "bits": [bit]
    }

    m["netnames"][name] = {
        "hide_name": 0,
        "bits": [bit],
        "attributes": {}
    }

# Reverse the substitutions and verify that
# every original cell connection is preserved.
reverse = {
    v: k for k, v in constant_map.items()
}

def restore(bits):
    return [reverse.get(b, b) for b in bits]

old = original["modules"]["aes"]

assert set(cells) == set(old["cells"])

for name, cell in cells.items():

    previous = old["cells"][name]

    assert cell["type"] == previous["type"]

    for pin, bits in cell["connections"].items():

        assert restore(bits) == \
            previous["connections"][pin]

        assert all(
            isinstance(b, int) for b in bits
        )

for name, port in old["ports"].items():
    assert restore(m["ports"][name]["bits"]) == \
        port["bits"]

(root / "aes_cut_compatible.json").write_text(
    json.dumps(design)
)

print("Combinational cells:", len(cells))
print("Constant zero substitutions:", counts["0"])
print("Constant one substitutions:", counts["1"])
print("Original connectivity: VERIFIED")
print("Constant constraints: atpg_const0=0, atpg_const1=1")
print("ATPG CONSTANT SUBSTITUTION PASS")
