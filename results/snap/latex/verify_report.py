"""Render every page, verify embedded appendices and write a review contact sheet."""
import json, math, hashlib
from pathlib import Path
import fitz
from PIL import Image, ImageDraw
pdf=fitz.open("main.pdf")
a=fitz.open("figures/published_v4.pdf"); b=fitz.open("figures/pcag15_recovered.pdf")
assert len(a)==24 and len(b)==7, (len(a),len(b))
assert len(pdf)>=len(a)+len(b)+9
log=Path("main.log").read_text(errors="replace")
assert "Overfull \\hbox" not in log, "Overfull horizontal box"
assert "There were undefined references" not in log
fonts={f[3] for p in pdf for f in p.get_fonts()}
assert any("STIX" in f.upper() for f in fonts), fonts
thumbs=[]
for i,page in enumerate(pdf):
    pix=page.get_pixmap(matrix=fitz.Matrix(.32,.32),alpha=False)
    img=Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
    assert len(page.get_text().strip())>10, f"empty page {i+1}"
    img.thumbnail((220,280)); cell=Image.new("RGB",(232,304),"white")
    cell.paste(img,((232-img.width)//2,5));ImageDraw.Draw(cell).text((8,284),str(i+1),fill="black");thumbs.append(cell)
sheet=Image.new("RGB",(232*5,304*math.ceil(len(thumbs)/5)),"#e5e7eb")
for i,img in enumerate(thumbs):sheet.paste(img,((i%5)*232,(i//5)*304))
sheet.save("contact-sheet.png")
# The two included documents remain separate in the source bundle.
Path("verification.json").write_text(json.dumps({"pages":len(pdf),"published_plot_pages":len(a),"recovered_plot_pages":len(b),"rendered_all_pages":True,"fonts":sorted(fonts),"pdf_sha256":hashlib.sha256(Path("main.pdf").read_bytes()).hexdigest(),"visual_review":"automated rasterization/contact sheet only; human visual review not asserted"},indent=2)+"\n")
print("PASS report",len(pdf),"pages, all pages rasterized; original PDFs",len(a),len(b))
