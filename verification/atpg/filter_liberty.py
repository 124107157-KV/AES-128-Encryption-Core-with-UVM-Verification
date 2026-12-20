import re
import json
from pathlib import Path

design = json.loads(
    Path("build/atpg/aes_cut.json").read_text()
)

cells = design["modules"]["aes"]["cells"]

required = {c["type"] for c in cells.values()}

assert len(cells) == 3705

assert all(
    c.startswith("sky130_fd_sc_hd__")
    for c in required
)

source = Path("build/dft/sky130_tt.lib").read_text()

pattern = re.compile(
    r'(?m)^[ \t]*cell\s*\(\s*"?'
    r'([^"\s)]+)"?\s*\)\s*\{'
)

matches = list(pattern.finditer(source))

assert matches, "No Liberty cell groups found"

# Ignore braces inside strings and comments.
tokens = re.compile(
    r'"(?:\\.|[^"\\])*"'
    r'|/\*[\s\S]*?\*/'
    r'|//[^\n]*'
    r'|[{}]'
)

def extract_group(match):

    depth = 1

    for token in tokens.finditer(source, match.end()):

        value = token.group()

        if value == "{":
            depth += 1
        elif value == "}":
            depth -= 1

        if depth == 0:
            return source[match.start():token.end()]

    raise RuntimeError("Unbalanced Liberty group")

selected = {}

for match in matches:

    name = match.group(1)

    if name not in required:
        continue

    group = extract_group(match)

    assert name not in selected

    assert not re.search(
        r'\b(?:ff|latch|test_cell)\s*\(',
        group
    ), name

    selected[name] = group

missing = required - set(selected)

assert not missing, missing

header = source[:matches[0].start()]

output = (
    header
    + "\n"
    + "\n\n".join(selected.values())
    + "\n}\n"
)

path = Path("build/atpg/sky130_comb.lib")

path.write_text(output)

print("Original library cell types:", len(matches))
print("Required combinational cell types:", len(required))
print("Retained cell types:", len(selected))
print("Excluded cell types:", len(matches)-len(selected))
print("Missing cell types:", len(missing))
print("Original library size:", len(source))
print("Reduced library size:", path.stat().st_size)
print("COMBINATIONAL LIBERTY FILTER PASS")
