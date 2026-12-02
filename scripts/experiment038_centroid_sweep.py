"""E038 additive centroid arm: E036 direction rules, E038 matched starts and patience."""
from __future__ import annotations
import argparse,csv,json,os,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from threadpoolctl import threadpool_limits
import experiment033_raw_hyperplane_sweep as e33
import experiment036_inertia_guided as e36
import experiment037_best_known as e37
import experiment038_patience300 as e38
from experiment038_export_trajectories import sha,text_sha

def trace(graph,y,r,initial_x,initial_cut,zs,patience=300,cap=5000):
    edges=e33.edge_arrays(graph)
    x=initial_x.copy();r=r.copy();best=float(initial_cut);last=0
    # E036 marks its t=0 as a rejection (no update), so first real proposal is random.
    failed=True
    cuts=[best];seconds=[0.];intervals=[1];normals=[r.copy()];labels=[np.packbits(x)]
    codes=[0];fallback=[False];valid=[True];accepted=[False];angles=[0.]
    for t,z in enumerate(zs[:cap],1):
        clock=time.perf_counter()
        # Include centroid computation in measured search time; E036 did not.
        random=failed
        q=None
        if not random:
            _,a,b=e36.geometry(y,x)
            q=e36.direction(a,b,"centroid")
        v,fb=e36.tangent(r,q,z)
        if random:fb=False
        rr,xx,info=e33.optimize_semicircle(graph,y,r,v)
        xx=xx.astype(np.uint8);c=e33.score(edges,xx)
        assert abs(c-info["realized_arc_cut"])<=1e-7 and c>=best-1e-7
        hit=c>best+e38.EPS
        if hit:r,x,best,last=rr.copy(),xx.copy(),c,t
        failed=not hit
        elapsed=time.perf_counter()-clock
        cuts.append(c);seconds.append(elapsed);intervals.append(info["distinct_events"]+1)
        normals.append(rr.copy());labels.append(np.packbits(xx));codes.append(3 if random else 1)
        fallback.append(fb);valid.append(bool(info["numerically_valid"]));accepted.append(hit);angles.append(info["theta"])
        if t-last>=patience:break
    return {k:np.asarray(v) for k,v in dict(cut=cuts,seconds=seconds,intervals=intervals,normals=normals,labels=labels,direction_code=codes,fallback=fallback,valid=valid,accepted=accepted,theta=angles).items()}

def audit(d,y,raw,ref,initial_cut,cap,patience=300):
    i,j=raw[:,:2].astype(int).T-1;w=raw[:,2];c=d["cut"]
    assert len(c)==len(d["seconds"])==len(d["labels"])==len(d["normals"])
    assert np.isfinite(c).all() and np.isfinite(d["seconds"]).all() and (d["seconds"]>=0).all()
    assert abs(c[0]-initial_cut)<=1e-7 and d["seconds"][0]==0
    stop,b,last,reason=e38.policy(c,patience)
    assert stop==len(c)-1 and (reason!="cap" or stop==cap)
    assert np.all(c[1:]>=np.maximum.accumulate(c)[:-1]-1e-7)
    if ref["certified"]:assert c.max()<=ref["reference"]+1e-7
    assert d["direction_code"][1]==3
    np.testing.assert_array_equal(d["direction_code"][2:],np.where(d["accepted"][1:-1],1,3))
    np.testing.assert_allclose(np.linalg.norm(d["normals"],axis=1),1,atol=1e-9,rtol=0)
    for packed,r,v in zip(d["labels"],d["normals"],c):
        x=np.unpackbits(packed)[:len(y)];p=y@r
        assert not np.any(np.abs(p[(p>0)!=x])>1e-10)
        assert abs(float(w[x[i]!=x[j]].sum())-v)<=1e-7

def job(args):
    g,source,archive,out,identity,expected,oldfiles=args
    with threadpool_limits(limits=1):
        graph,y,rec=e33.inputs(g);ref=e37.references()[g]
        assert rec["factor_sha256"]==identity["factor_sha"] and rec["graph_sha256"]==identity["graph_sha"]
        p=source/"graphs"/g/"trajectory.npz";pm=p.with_name("manifest.json")
        assert sha(p)==identity["prefix_sha"]==oldfiles[f"graphs/{g}/trajectory.npz"]
        assert sha(pm)==oldfiles[f"graphs/{g}/manifest.json"]
        meta=json.loads(pm.read_text());assert meta["verified"] and meta["reference"]==ref
        with np.load(p,allow_pickle=False) as f:
            normals=f["normals"][:,0,0].copy();labels=f["labels"][:,0,0].copy();cuts=f["cuts"][:,0,0].copy()
        raw=np.loadtxt(Path(rec["graph_path"].replace("\\","/")),skiprows=1,ndmin=2)
        ident=dict(graph=g,prefix_sha=identity["prefix_sha"],factor_sha=identity["factor_sha"],graph_sha=identity["graph_sha"],cap=5000,patience=300,driver=e33.source_sha(__file__),e036=e33.source_sha(e36.__file__),e033=e33.source_sha(e33.__file__),sweep=e33.source_sha("src/maxkcut/eva_direct_rounding.py"))
        dest=archive/"graphs"/g;dest.mkdir(parents=True,exist_ok=True)
        e33.warmup();runs=[];rows=[];files=[]
        for s in range(30):
            f=dest/f"start-{s:02d}.npz";m=f.with_suffix(".json")
            assert abs(100*cuts[s]/ref["reference"]-expected[s+1])<=1e-8
            if m.exists():
                saved=json.loads(m.read_text());assert saved["identity"]==ident and saved["sha256"]==sha(f)
                with np.load(f,allow_pickle=False) as z:d={k:z[k] for k in z.files}
            else:
                rng=np.random.default_rng(np.random.SeedSequence([e37.SEED,37,int(g[1:]),s,1]))
                zs=rng.standard_normal((5000,y.shape[1]))
                d=trace(graph,y,normals[s],np.unpackbits(labels[s])[:len(y)],cuts[s],zs)
                audit(d,y,raw,ref,cuts[s],5000)
                e38.write_npz(f,d);e38.write_json(m,dict(identity=ident,sha256=sha(f)))
            assert abs(d["cut"][0]-cuts[s])<=1e-7
            files.append(dict(path=f.relative_to(archive).as_posix(),bytes=f.stat().st_size,sha256=sha(f),manifest_sha256=sha(m)))
            runs.append(d)
            sec=np.cumsum(d["seconds"]);iv=np.cumsum(d["intervals"])
            for patience in e38.PATIENCES:
                t,v,last,why=e38.policy(d["cut"],patience)
                rows.append(dict(graph=g,start=s+1,method="centroid-sweep",patience=patience,stop=t,last_record=last,reason=why,quality=100*v/ref["reference"],cut=v,initial=100*cuts[s]/ref["reference"],seconds=sec[t],intervals=int(iv[t]),demo_quality=100*d["cut"][:101].max()/ref["reference"]))
        p=out/"centroid-sweep"/"trajectories"/f"{g}.npz";p.parent.mkdir(parents=True,exist_ok=True)
        offsets=np.r_[0,np.cumsum([len(d["cut"]) for d in runs])]
        e38.write_npz(p,dict(offsets=offsets,reference=ref["reference"],**{k:np.concatenate([d[k] for d in runs]) for k in ("cut","seconds","intervals","direction_code","fallback","valid","accepted")}))
        print(g,"verified",int(offsets[-1]),"records",flush=True)
        return rows,dict(graph=g,method="centroid-sweep",path=p.relative_to(out).as_posix(),sha256=sha(p),records=int(offsets[-1]),identity=ident,archives=files)

def main(data,source,archive,out,workers):
    data,source,archive,out=map(Path,(data,source,archive,out))
    assert archive.resolve()!=source.resolve() and archive.resolve() not in source.resolve().parents and source.resolve() not in archive.resolve().parents
    manifest=json.loads((data/"storage_manifest.json").read_text())
    oldmanifest=Path("results/gset/experiment037-best-known-dashboards/full/data/storage_manifest.json")
    import hashlib
    raw=oldmanifest.read_bytes();lf=raw.replace(b"\r\n",b"\n")
    assert manifest["source_manifest_sha256"] in {hashlib.sha256(v).hexdigest() for v in (raw,lf,lf.replace(b"\n",b"\r\n"))}
    oldfiles={x["path"]:x["sha256"] for x in json.loads(lf)["files"]}
    with (data/"per_start_policy.csv").open(newline="",encoding="utf8") as f:
        rows=list(csv.DictReader(f))
    expected={}
    for row in rows:
        if row["method"]=="gw" and int(row["patience"])==300:
            expected.setdefault(row["graph"],{})[int(row["start"])]=float(row["initial"])
    assert len(expected)==71 and all(len(v)==30 for v in expected.values())
    jobs=[(x["identity"]["graph"],source,archive,out,x["identity"],expected[x["identity"]["graph"]],oldfiles) for x in manifest["graphs"]]
    assert len(jobs)==71
    n=min(workers,os.cpu_count() or 1,71);assert n>0
    print("Requested/effective workers",workers,n,flush=True)
    clock=time.perf_counter()
    with ProcessPoolExecutor(max_workers=n) as pool:results=list(pool.map(job,jobs))
    rr=[r for rows,m in results for r in rows];assert len(rr)==71*30*9
    path=out/"centroid-sweep"/"per_start_policy.csv"
    with path.open("w",newline="",encoding="utf8") as f:
        wr=csv.DictWriter(f,fieldnames=list(rr[0]),lineterminator="\n");wr.writeheader();wr.writerows(rr)
    e38.write_json(out/"centroid_manifest.json",dict(experiment="038",method="centroid-sweep",source_manifest_sha256=text_sha(data/"storage_manifest.json"),policy_sha256=text_sha(path),archive_root=str(archive.resolve()),workers=n,wall_seconds=time.perf_counter()-clock,files=[m for rows,m in results],new_eva_solves=0))

def test():
    from scipy import sparse
    rng=np.random.default_rng(36);y=rng.normal(size=(17,5));y/=np.linalg.norm(y,axis=1)[:,None]
    a=np.triu(rng.integers(-3,6,size=(17,17)),1);graph=sparse.csr_matrix(a+a.T,dtype=float)
    i,j=np.triu_indices(len(y),1);raw=np.column_stack((i+1,j+1,a[i,j]));r=e33.unit(rng.normal(size=5));x=(y@r>0).astype(np.uint8);c=e33.score(e33.edge_arrays(graph),x)
    zs=rng.normal(size=(20,5));e33.warmup()
    d=trace(graph,y,r,x,c,zs,patience=300,cap=20)
    original,nn,xx,_=e36.run_arm(graph,y,r,zs,"centroid-sweep")
    np.testing.assert_allclose(d["cut"],original[:,1],atol=1e-7,rtol=0)
    np.testing.assert_array_equal(d["labels"],xx)
    np.testing.assert_array_equal(d["direction_code"],original[:,15])
    np.testing.assert_array_equal(d["accepted"],original[:,12])
    audit(d,y,raw,{"certified":False},c,20,300)
    short=trace(graph,y,r,x,c,zs,patience=3,cap=20)
    t,_,_,_=e38.policy(d["cut"],3)
    np.testing.assert_array_equal(short["cut"],d["cut"][:t+1])
    print("PASS exact E036 proposals and labels, independent signed cut audit, adaptive first hit",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--data");p.add_argument("--source");p.add_argument("--archive");p.add_argument("--output");p.add_argument("--workers",type=int,default=16);a=p.parse_args()
    if a.test:test()
    else:main(a.data,a.source,a.archive,a.output,a.workers)
