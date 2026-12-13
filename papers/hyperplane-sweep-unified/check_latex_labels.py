"""Catch labels in unnumbered displays before the expensive PDF build."""
from pathlib import Path
import re
root=Path(__file__).resolve().parent
files=[root/n for n in ("theory.tex","methods.tex","empirical.tex","small-exact.tex")]
text="\n".join(p.read_text(encoding="utf-8") for p in files)
bad=[]
for m in re.finditer(r"\\\[(.*?)\\\]|\\begin\{(?:equation|align|gather|multline)\*\}(.*?)\\end\{(?:equation|align|gather|multline)\*\}",text,re.S):
    bad.extend(re.findall(r"\\label\{([^}]+)\}",m.group()))
assert not bad, f"Labels inside unnumbered displays: {bad}"
labels=re.findall(r"\\label\{([^}]+)\}",text)
refs=[k.strip() for group in re.findall(r"\\(?:ref|eqref|cref|Cref)\{([^}]+)\}",text) for k in group.split(",")]
assert len(labels)==len(set(labels)), "Duplicate labels"
assert set(refs)<=set(labels), f"Missing labels: {set(refs)-set(labels)}"
print(f"PASS: {len(labels)} unique labels; all {len(refs)} cross-references defined; no labels in unnumbered displays.")
