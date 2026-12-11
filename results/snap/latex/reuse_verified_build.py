"""Reuse only a hash-verified, identical-input PDF from the first build."""
import hashlib, json, sys, shutil
from pathlib import Path
import fitz
root=Path(sys.argv[1])
receipt=json.loads((root/"latex/verification.json").read_text())
before=json.loads((root/"latex/report_provenance.json").read_text())
now=json.loads(Path("report_provenance.json").read_text())
assert before==now,"Source inputs changed"
pdf=root/"SNAP_Partial_Report.pdf"
assert hashlib.sha256(pdf.read_bytes()).hexdigest()==receipt["pdf_sha256"]
assert receipt["rendered_all_pages"] and receipt["published_plot_pages"]==24 and receipt["recovered_plot_pages"]==7
with fitz.open(pdf) as d:
    assert len(d)==receipt["pages"]
    for p in d:
        assert len(p.get_text().strip())>10
        p.get_pixmap(matrix=fitz.Matrix(.15,.15),alpha=False)
shutil.copyfile(pdf,"main.pdf")
for p in ("verification.json","contact-sheet.png"):
    shutil.copyfile(root/"latex"/p,p)
print("PASS reuse of previously compiled and rendered PDF",receipt["pages"],"pages")
