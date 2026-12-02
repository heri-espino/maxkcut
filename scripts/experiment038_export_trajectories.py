"""E038 read-only export: verify archived prefixes and extensions, never optimize."""
from __future__ import annotations
import argparse, csv, hashlib, json, os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

METHODS=("gw","random-sweep","kmeansnm")
FOLDERS=("gw","hs","kmeansnm")
def sha(p):
    with Path(p).open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def text_sha(p): return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def check(p,h):
    if sha(p)!=h: raise ValueError(f"SHA-256 mismatch: {p}")
def graph_job(job):
    g,record,oldfiles,source,archive,out,policies=job
    folder=source/"graphs"/g
    for name in ("trajectory.npz","manifest.json"): check(folder/name,oldfiles[f"graphs/{g}/{name}"])
    prefix=load(folder/"manifest.json")
    assert prefix["verified"] and prefix["archive_sha256"]==record["identity"]["prefix_sha"]
    ref=float(prefix["reference"]["reference"]); assert ref>0
    with np.load(folder/"trajectory.npz",allow_pickle=False) as z:
        d={k:z[k] for k in ("active","cuts","seconds","intervals")}
    assert d["cuts"].shape==(30,3,101)
    arrays=[[] for _ in METHODS]
    for s,item in enumerate(record["archives"]):
        path=archive/item["path"]; assert item["path"]==f"graphs/{g}/start-{s:02d}.npz"
        check(path,item["sha256"]); check(path.with_suffix(".json"),item["manifest_sha256"])
        meta=load(path.with_suffix(".json")); assert meta["identity"]==record["identity"] and meta["sha256"]==item["sha256"]
        with np.load(path,allow_pickle=False) as z:
            for k,m in enumerate(METHODS):
                n=int(z[f"{k}_prefix_count"]); assert n==int(d["active"][s,k].sum()) and n>0
                a=[np.r_[d[name][s,k,:n],z[f"{k}_{name}"]] for name in ("cuts","seconds","intervals")]
                c,sec,iv=a; row=policies[(m,s+1)]
                assert len(c)==int(row["stop"])+1 and len(sec)==len(iv)==len(c)
                assert np.isfinite(c).all() and np.isfinite(sec).all() and (sec>=0).all()
                np.testing.assert_allclose([c.max(),100*c.max()/ref,sec.cumsum()[-1],iv.sum()],[float(row[x]) for x in ("cut","quality","seconds","intervals")],rtol=1e-10,atol=1e-8)
                arrays[k].append(a)
    output=[]
    for k,method in enumerate(FOLDERS):
        runs=arrays[k];assert len(runs)==30
        offsets=np.r_[0,np.cumsum([len(x[0]) for x in runs])]
        path=out/method/"trajectories"/f"{g}.npz";path.parent.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(path,offsets=offsets,cut=np.concatenate([x[0] for x in runs]),seconds=np.concatenate([x[1] for x in runs]),intervals=np.concatenate([x[2] for x in runs]),reference=ref)
        output.append({"graph":g,"method":method,"path":path.relative_to(out).as_posix(),"sha256":sha(path),"records":int(offsets[-1])})
    return output

def main(data,source,archive,out,workers):
    data,source,archive,out=map(Path,(data,source,archive,out))
    assert source.resolve()!=archive.resolve() and source.resolve() not in out.resolve().parents and archive.resolve() not in out.resolve().parents
    manifest=load(data/"storage_manifest.json"); oldmanifest=source/"storage_manifest.json"
    # E038 hashed the *repository checkout* of E037's manifest, not the VM copy.
    # Require an exact SHA match to one of the two Git checkout line-ending forms.
    committed=Path("results/gset/experiment037-best-known-dashboards/full/data/storage_manifest.json")
    raw=committed.read_bytes(); lf=raw.replace(b"\r\n",b"\n")
    expected=manifest["source_manifest_sha256"]
    assert expected in {hashlib.sha256(v).hexdigest() for v in (raw,lf,lf.replace(b"\n",b"\r\n"))}, "E037 committed source manifest SHA mismatch"
    oldfiles={x["path"]:x["sha256"] for x in load(committed)["files"]}
    vmfiles={x["path"]:x["sha256"] for x in load(oldmanifest)["files"]}
    assert vmfiles==oldfiles, "E037 VM and trusted committed file manifests differ"
    print("Verified committed E037 manifest hash and VM file checksum map",flush=True)
    with (data/"per_start_policy.csv").open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    final=[x for x in rows if int(x["patience"])==300]
    assert len(final)==6390 and len({(x["graph"],x["method"],x["start"]) for x in final})==6390
    pol={}
    for x in final: pol.setdefault(x["graph"],{})[(x["method"],int(x["start"]))]=x
    jobs=[(x["identity"]["graph"],x,oldfiles,source,archive,out,pol[x["identity"]["graph"]]) for x in manifest["graphs"]]
    assert len(jobs)==71 and all(len(x[-1])==90 for x in jobs)
    n=max(1,min(workers,os.cpu_count() or 1,len(jobs)))
    print(f"Read-only export, {n} workers",flush=True)
    with ProcessPoolExecutor(max_workers=n) as pool: outputs=[f for group in pool.map(graph_job,jobs) for f in group]
    for method,folder in zip(METHODS,FOLDERS):
        p=out/folder/"per_start_policy.csv"
        with p.open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");writer.writeheader();writer.writerows(x for x in rows if x["method"]==method)
    (out/"trajectory_manifest.json").write_text(json.dumps({"experiment":"038","source_manifest_sha256":text_sha(data/"storage_manifest.json"),"policy_sha256":text_sha(data/"per_start_policy.csv"),"text_hash_encoding":"LF-normalized","workers":n,"files":outputs},indent=2)+"\n",encoding="utf-8")
    print(f"Export verified: {len(outputs)} files, {sum(x['records'] for x in outputs)} observed attempts including initials",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",required=True);p.add_argument("--source",required=True);p.add_argument("--archive",required=True);p.add_argument("--output",required=True);p.add_argument("--workers",type=int,default=16)
    a=p.parse_args();main(a.data,a.source,a.archive,a.output,a.workers)
