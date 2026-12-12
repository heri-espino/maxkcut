"""Build a self-contained CAS source tree from the canonical manuscript."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"hyperplane-sweep-unified"
DEST=Path(__file__).resolve().parent/"els-cas-templates"
for name in ("abstract.tex","theory.tex","methods.tex","empirical.tex","small-exact.tex","references.bib"):
    if name.endswith(".tex"):
        # CAS float options are key/value rather than article placement strings.
        content=(SRC/name).read_text(encoding="utf-8")
        content=content.replace(r"\begin{table}[htbp]",r"\begin{table}[pos=htbp]")
        content=content.replace(r"\begin{figure}[htbp]",r"\begin{figure}[pos=htbp]")
        (DEST/name).write_text(content,encoding="utf-8")
    else:
        shutil.copy2(SRC/name,DEST/name)
for path in (SRC/"figures").glob("six-*.pdf"):
    target=DEST/"figures"/path.name
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(path,target)
assert len(list((DEST/"figures").glob("six-*.pdf")))==6
