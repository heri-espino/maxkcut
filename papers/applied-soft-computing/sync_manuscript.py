"""Build a self-contained CAS source tree from the canonical manuscript."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"hyperplane-sweep-unified"
DEST=Path(__file__).resolve().parent/"els-cas-templates"
for name in ("abstract.tex","theory.tex","methods.tex","empirical.tex","small-exact.tex","budget-pilot.tex","budget-10m.tex","references.bib"):
    if name.endswith(".tex"):
        # CAS float options are key/value rather than article placement strings.
        content=(SRC/name).read_text(encoding="utf-8")
        content=content.replace(r"\begin{table}[htbp]",r"\begin{table}[pos=htbp]")
        content=content.replace(r"\begin{figure}[htbp]",r"\begin{figure}[pos=htbp]")
        (DEST/name).write_text(content,encoding="utf-8")
    else:
        shutil.copy2(SRC/name,DEST/name)
for path in list((SRC/"figures").glob("six-*.pdf")) + list((SRC/"figures").glob("e056-*.pdf")):
    target=DEST/"figures"/path.name
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(path,target)
assert len(list((DEST/"figures").glob("six-*.pdf")))==6

# CAS captures its abstract verbatim into a temporary file; it must be literal
# LaTeX text, not an input command. Keep the canonical and journal copies aligned.
import re
main=DEST/"main.tex"
text=main.read_text(encoding="utf-8")
body=(SRC/"abstract.tex").read_text(encoding="utf-8").strip()
match=re.search(r"\\begin\{abstract\}\s*(.*?)\s*\\end\{abstract\}",text,re.S)
assert match and match.group(1)==body, "CAS abstract must match canonical literal text"
