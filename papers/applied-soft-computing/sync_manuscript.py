"""Build a self-contained CAS source tree from the canonical manuscript."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"hyperplane-sweep-unified"
DEST=Path(__file__).resolve().parent/"els-cas-templates"
for name in ("abstract.tex","theory.tex","methods.tex","empirical.tex","small-exact.tex","references.bib"):
    shutil.copy2(SRC/name,DEST/name)
for path in (SRC/"figures").glob("six-*.pdf"):
    target=DEST/"figures"/path.name
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(path,target)
assert len(list((DEST/"figures").glob("six-*.pdf")))==6
