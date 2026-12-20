import json
from pathlib import Path

root = Path("formal/dft_equiv")

registers = [
    ("data_q", 128),
    ("key_q", 128),
    ("key_rcon_q", 8),
    ("fsm_q", 4)
]

def build(side):

    j = json.loads(
        (root / f"{side}.json").read_text()
    )

    m = j["modules"]["aes"]

    cells = m["cells"]
    nets = m["netnames"]

    dffs = {
        n: c for n, c in cells.items()
        if c["type"] == "$dff"
    }

    assert dffs, side

    q_to_d = {}

    clock = m["ports"]["clk"]["bits"]

    for name, cell in dffs.items():

        c = cell["connections"]

        polarity = cell["parameters"]["CLK_POLARITY"]

        assert int(polarity, 2) == 1

        assert c["CLK"] == clock

        assert len(c["D"]) == len(c["Q"])

        for q, d in zip(c["Q"], c["D"]):

            assert isinstance(q, int)
            assert q not in q_to_d

            q_to_d[q] = d

    assert len(q_to_d) == 268, (
        side, len(q_to_d)
    )

    state = []

    for name, width in registers:

        matches = [
            n for n in nets
            if n == name or n.endswith("." + name)
        ]

        matches = [
            n for n in matches
            if len(nets[n]["bits"]) == width
            and all(b in q_to_d for b in nets[n]["bits"])
        ]

        assert matches, (side, name)

        bits = nets[matches[0]]["bits"]

        assert all(
            nets[n]["bits"] == bits
            for n in matches
        )

        state.extend(bits)

        print(
            side, name, width,
            "bits mapped to", matches[0]
        )

    assert len(state) == 268

    assert len(set(state)) == 268

    assert set(state) == set(q_to_d)

    next_state = [
        q_to_d[q] for q in state
    ]

    for name in dffs:
        del cells[name]

    m["cells"] = {
        n: c for n, c in cells.items()
        if c["type"] != "$scopeinfo"
    }

    for name, direction, bits in [
        ("state_i", "input", state),
        ("state_next", "output", next_state)
    ]:

        assert name not in m["ports"]
        assert name not in nets

        m["ports"][name] = {
            "direction": direction,
            "bits": bits
        }

        nets[name] = {
            "hide_name": 0,
            "bits": bits,
            "attributes": {}
        }

    m["attributes"].pop("top", None)

    output = {
        "modules": {
            f"{side}_comb": m
        }
    }

    (root / f"{side}_comb.json").write_text(
        json.dumps(output)
    )

    print(side, "REGISTER MAPPING PASS")

build("gold")
build("gate")

print("ALL 268 CORRESPONDING STATE BITS MAPPED")
print("FORMAL COMBINATIONAL MODELS READY")
