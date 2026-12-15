"""Reconcile all 71 external reference cuts with all recorded policy rows."""
import csv, hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(p):
    with p.open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))
def main():
    target=ROOT/"supplementary/gset-reference-values.csv"
    rows=read(target)
    assert len(rows)==71
    refs={r["graph"]:float(r["reference_cut"]) for r in rows}
    assert len(refs)==71 and all(v>0 for v in refs.values())
    cert=[r for r in rows if r["certification"]=="conditional_published_optimum"]
    assert len(cert)==9 and refs["G62"]==4872
    for r in rows:
        vals=[float(r[k]) for k in ("quicopt_cut","quicopt_best_known","openising_best_known") if r[k]]
        assert float(r["original_reference_cut"])==max(vals)
    data=ROOT/"data/parallel/hs96_per_start_policy.csv"
    policy=read(data)
    primary=[r for r in policy if int(r["patience"])==300]
    assert len(primary)==12780
    for r in policy:
        assert float(r["reference"])==refs[r["graph"]],r["graph"]
        assert abs(float(r["quality"])-100*float(r["cut"])/refs[r["graph"]])<1e-8
    best={g:max(float(r["cut"]) for r in primary if r["graph"]==g) for g in refs}
    ties=[g for g in refs if best[g]==refs[g]]
    exceeded=[g for g in refs if best[g]>refs[g]]
    below=[g for g in refs if best[g]<refs[g]]
    assert ties==["G48","G49","G50"] and not exceeded and len(below)==68
    receipt=dict(reference_matches=ties,reference_exceedances=exceeded,reference_below_count=len(below),graphs=71,patience300_paths=len(primary),all_policy_rows=len(policy),conditional_certificates=9,
        snapshot="https://github.com/heri-espino/maxkcut/blob/082aa6f7c0db6e09329ff7c4197918b9d9532ef3/documents/presentations/data/experiment025_gset_reference_snapshot_2026-11-05.csv",source_driver="082aa6f7c0db6e09329ff7c4197918b9d9532ef3",table_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
        all_denominators_and_quality_verified=True)
    (ROOT/"generated/reference-normalization-provenance.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("PASS: all 71 frozen denominators and all recorded quality values reconcile.")
if __name__=="__main__":main()
