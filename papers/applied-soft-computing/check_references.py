#!/usr/bin/env python3
"""Check citation keys, references and common unnumbered display labels."""
from pathlib import Path
import re

root = Path(__file__).resolve().parent
main = (root / "main.tex").read_text(encoding="utf-8")
inputs = re.findall(r"\\input\{(sections/[^}]+)\}", main)
sources = [("main.tex", main)]
for name in inputs:
    path = root / (name if name.endswith(".tex") else name + ".tex")
    sources.append((str(path.relative_to(root)), path.read_text(encoding="utf-8")))
keys = re.findall(r"@\w+\{([^,]+),", (root / "references.bib").read_text(encoding="utf-8"))
cited, refs, labels, bad = set(), set(), [], []
for path, source in sources:
    source = re.sub(r"(?<!\\)%[^\n]*", "", source)
    for group in re.findall(r"\\cite[pt]?\{([^}]+)\}", source):
        cited.update(k.strip() for k in group.split(","))
    labels.extend(re.findall(r"\\label\{([^}]+)\}", source))
    for group in re.findall(r"\\(?:eqref|ref|cref|Cref)\{([^}]+)\}", source):
        refs.update(k.strip() for k in group.split(","))
    for display in re.finditer(r"\\\[[\s\S]*?\\\]|\\begin\{(?:equation|align|gather|multline)\*\}[\s\S]*?\\end\{(?:equation|align|gather|multline)\*\}", source):
        for label in re.findall(r"\\label\{([^}]+)\}", display.group()):
            bad.append(f"{path}: {label}")
errors = {
    "missing citation keys": sorted(cited - set(keys)),
    "missing labels": sorted(refs - set(labels)),
    "labels in unnumbered displays": bad,
    "duplicate bibliography keys": len(keys) != len(set(keys)),
    "duplicate labels": len(labels) != len(set(labels)),
}
if any(errors.values()):
    raise SystemExit(str(errors))
print(f"Passed: {len(cited)} cited keys, {len(keys)} bibliography entries, {len(labels)} unique labels.")
