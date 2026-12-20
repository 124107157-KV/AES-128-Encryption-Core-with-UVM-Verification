import json
from pathlib import Path

root = Path("formal/state_equiv_final")

for side in ("gold", "gate"):
    design = json.loads(
        (root / f"{side}.json").read_text()
    )

    m = design["modules"]["aes"]

    registers = {}

    for name, cell in m["cells"].items():
        if cell["type"] == "$dff":
            c = cell["connections"]

            assert c["CLK"] == m["ports"]["clk"]["bits"]

            for q, d in zip(c["Q"], c["D"]):
                assert q not in registers
                registers[q] = d

    assert len(registers) == 268, (
        side, len(registers)
    )

    if side == "gold":
        order = []

        for name in (
            "data_q", "key_q",
            "key_rcon_q", "fsm_q"
        ):
            order.extend(
                m["netnames"][name]["bits"]
            )
    else:
        order = sorted(registers)

    assert len(order) == 268
    assert set(order) == set(registers)

    (root / f"{side}_state.json").write_text(
        json.dumps({
            "q": order,
            "d": [registers[q] for q in order]
        })
    )

    m["ports"]["state_probe"] = {
        "direction": "output",
        "bits": order
    }

    m["netnames"]["state_probe"] = {
        "hide_name": 0,
        "bits": order,
        "attributes": {}
    }

    (root / f"{side}_probe.json").write_text(
        json.dumps(design)
    )

    print(side.upper(), "268 state bits exposed")
