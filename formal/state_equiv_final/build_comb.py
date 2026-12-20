import json
from pathlib import Path

root = Path("formal/state_equiv_final")

mapping = {
    int(k): v
    for k, v in json.loads(
        (root / "mapping.json").read_text()
    ).items()
}

assert set(mapping) == set(range(268))
assert set(mapping.values()) == set(range(268))

for side in ("gold", "gate"):

    design = json.loads(
        (root / f"{side}.json").read_text()
    )

    module = design["modules"]["aes"]

    state = json.loads(
        (root / f"{side}_state.json").read_text()
    )

    order = (
        list(range(268))
        if side == "gold"
        else [mapping[i] for i in range(268)]
    )

    q = [state["q"][i] for i in order]
    d = [state["d"][i] for i in order]

    removed = 0

    for name in list(module["cells"]):
        cell = module["cells"][name]

        if cell["type"] == "$dff":
            removed += len(cell["connections"]["Q"])
            del module["cells"][name]

    assert removed == 268

    for name, direction, bits in [
        ("state_i", "input", q),
        ("state_next", "output", d)
    ]:
        module["ports"][name] = {
            "direction": direction,
            "bits": bits
        }

        module["netnames"][name] = {
            "hide_name": 0,
            "bits": bits,
            "attributes": {}
        }

    module["attributes"].pop("top", None)

    design["modules"] = {
        f"{side}_comb": module
    }

    output = root / f"{side}_comb.json"
    output.write_text(json.dumps(design))

    print(side.upper())
    print("Removed DFF bits:", removed)
    print("Current-state inputs:", len(q))
    print("Next-state outputs:", len(d))
    print("Model:", output)

print("COMBINATIONAL MODELS READY")
