import re
import csv
import tempfile
import subprocess
from pathlib import Path

root = Path.cwd()

rtl = (root / "design/design.sv").read_text()

tb = (root / "verification/aes_kat.sv").read_text()

# Avoid generating large waveform files.
tb = re.sub(
    r"(?m)^\s*\$dump(?:file|vars)\(.*?\);\s*$",
    "",
    tb
)

reports = root / "reports/mutation"
reports.mkdir(parents=True, exist_ok=True)

mutations = [
    (
        "M01", "SBOX_XOR_TO_AND",
        "t[37] = t[36] ^ t[34];",
        "t[37] = t[36] & t[34];"
    ),
    (
        "M02", "RCON_SHIFT",
        "{ key_rcon_i[6:0], 1'b0}",
        "{ key_rcon_i[6:0], 1'b1}"
    ),
    (
        "M03", "INITIAL_RCON",
        "data_v_i ? 8'b0000_0001 : key_rcon_q",
        "data_v_i ? 8'b0000_0010 : key_rcon_q"
    ),
    (
        "M04", "KEY_ROTATION",
        "key_rot[31:24] = key_w3_i[7:0];",
        "key_rot[31:24] = key_w3_i[15:8];"
    ),
    (
        "M05", "KEY_COLUMN_CHAIN",
        "key_col_next[1] = key_col_next[0] ^ key_col[1];",
        "key_col_next[1] = key_col[0] ^ key_col[1];"
    ),
    (
        "M06", "ADDROUNDKEY_BYPASS",
        "round_key = round_key_next ^ key_current;",
        "round_key = round_key_next;"
    ),
    (
        "M07", "FINAL_ROUND_MIX",
        "last_iter_v ?  shift_row : mix_columns",
        "last_iter_v ? mix_columns : mix_columns"
    ),
    (
        "M08", "EARLY_COMPLETION",
        "finished_v = fsm_q[3] & fsm_q[1] & fsm_q[0];",
        "finished_v = fsm_q[3] & fsm_q[1];"
    ),
    (
        "M09", "RESET_STATE",
        "fsm_q <= 4'b0000;",
        "fsm_q <= 4'b0001;"
    ),
    (
        "M10", "IGNORE_REQUEST",
        "fsm_en = |(fsm_q) | data_v_i;",
        "fsm_en = |(fsm_q);"
    ),
    (
        "M11", "STALE_ROUND_KEY",
        "key_q      <= key_next;",
        "key_q      <= key_current;"
    ),
    (
        "M12", "OUTPUT_BIT_FLIP",
        "res_o   = data_q;",
        "res_o   = data_q ^ 128'h1;"
    ),
    (
        "E01", "BINARY_EQUIVALENT_CONTROL",
        "t[37] = t[36] ^ t[34];",
        "t[37] = t[36] | t[34];"
    )
]

# Validate source patterns before starting.
for mid, name, old, new in mutations:
    assert rtl.count(old) == 1, (
        mid, name, rtl.count(old), old
    )

def run_case(mid, source):

    with tempfile.TemporaryDirectory(
        prefix=f"aes_mut_{mid}_"
    ) as directory:

        work = Path(directory)

        design = work / "design.sv"
        bench = work / "aes_kat.sv"
        binary = work / "sim.vvp"

        design.write_text(source)
        bench.write_text(tb)

        try:
            compile_result = subprocess.run(
                [
                    "iverilog", "-g2012",
                    "-s", "aes_kat",
                    "-o", str(binary),
                    str(design), str(bench)
                ],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=120
            )
        except subprocess.TimeoutExpired:
            return "COMPILE_TIMEOUT"

        (reports / f"{mid}_compile.log").write_text(
            compile_result.stdout + compile_result.stderr
        )

        if compile_result.returncode != 0:
            return "COMPILE_ERROR"

        try:
            result = subprocess.run(
                ["vvp", str(binary)],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=180
            )
        except subprocess.TimeoutExpired:
            return "SIM_TIMEOUT"

        output = result.stdout + result.stderr

        (reports / f"{mid}_simulation.log").write_text(
            output
        )

        passed = (
            result.returncode == 0
            and "AES KAT PASS: 130 vectors" in output
            and "RESET ABORT PASS" in output
        )

        if passed:
            return "PASSED"

        if result.returncode != 0 and re.search(
            r"FATAL:.*(?:AES mismatch|Invalid latency|"
            r"Unexpected output valid|"
            r"Output valid must pulse once|"
            r"Unexpected result after reset|"
            r"Watchdog timeout)",
            output, re.I
        ):
            return "DETECTED"

        return "EXECUTION_ERROR"

print("===== BASELINE VALIDATION =====", flush=True)

baseline = run_case("BASELINE", rtl)

print("Baseline:", baseline, flush=True)

assert baseline == "PASSED"

results = []

print("\n===== MUTATION CAMPAIGN =====", flush=True)

for mid, name, old, new in mutations:

    status = run_case(
        mid, rtl.replace(old, new, 1)
    )

    if status == "PASSED":
        status = "SURVIVED"
    elif status == "DETECTED":
        status = "KILLED"

    results.append((mid, name, status))

    print(
        f"{mid:4} {name:30} {status}",
        flush=True
    )

with (reports / "results.csv").open("w") as f:
    writer = csv.writer(f)
    writer.writerow(["ID", "Mutation", "Status"])
    writer.writerows(results)

faults = [x for x in results if x[0].startswith("M")]

killed = sum(x[2] == "KILLED" for x in faults)
survived = sum(x[2] == "SURVIVED" for x in faults)
errors = len(faults) - killed - survived

control = next(x for x in results if x[0] == "E01")

print("\n===== MUTATION SUMMARY =====")
print("Targeted faults:", len(faults))
print("Killed:", killed)
print("Survived:", survived)
print("Unresolved or execution errors:", errors)
print("Equivalent control:", control[2])

if errors == 0:
    print(f"Targeted mutation score: "
          f"{100*killed/len(faults):.2f}%")
else:
    print("Final score pending unresolved mutants")

if killed == 12 and control[2] == "SURVIVED":
    print("TARGETED MUTATION CAMPAIGN PASS")
else:
    print("MUTATION RESULTS REQUIRE REVIEW")
