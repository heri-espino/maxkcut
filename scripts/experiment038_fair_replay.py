"""Experiment038 fair timing replay; equal initial state and prepared graphs.
Historical optimization paths are immutable. Verify all candidate cuts/labels.
"""
from __future__ import annotations
import argparse,hashlib,json,os,platform,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from threadpoolctl import threadpool_limits
import experiment033_raw_hyperplane_sweep as e33
import experiment036_inertia_guided as e36
import experiment037_best_known as e37
import experiment038_patience300 as e38
import experiment038_centroid_sweep as cs
from experiment038_export_trajectories import sha,text_sha
from experiment038_prepared_sweep import prepare,optimize_prepared

METHODS=("gw","random-sweep","kmeansnm","centroid-sweep")
FOLDERS=("gw","hs","kmeansnm","centroid-sweep")
def read(p):return json.loads(Path(p).read_text(encoding="utf8"))
def checked(p,h):
    assert sha(p)==h, f"SHA mismatch: {p}"
def replay(graph,y,r,x,c,zs,km_rng,method,nsteps,prepared=None,proposal_rng=None):
    """Same available initial cut; measure all method-specific search work.
    Input zs is a deterministic test fixture; real jobs generate the paired
    random proposals INSIDE both clocks. KMeans updates BEFORE next assignment.
    """
    if prepared is None:prepared=prepare(graph)
    edges=prepared[1];r=r.copy();x=x.copy();best=float(c);failed=True;last=0
    if method==2:
        # Consume exactly the historical initial RNG draw for any later empty
        # cluster fallback. The shared initial normal/labels already exist.
        km_rng.standard_normal((2,y.shape[1]))
        previous=x.copy()
    cuts=[float(c)];labels=[np.packbits(x)];intervals=[1];cpu=[0];wall=[0]
    w0=time.perf_counter_ns();p0=time.process_time_ns()
    for t in range(nsteps):
        stable=False
        if method!=2:
            z=proposal_rng.standard_normal(y.shape[1]) if proposal_rng is not None else zs[t]
        if method==0:
            rr=e33.unit(z);xx=(y@rr>0).astype(np.uint8);v=e33.score(edges,xx);iv=1
        elif method in (1,3):
            q=None
            if method==3 and not failed:
                # Only the sums are needed for the same E036 direction; avoid
                # calculating unused inertia and angle diagnostics.
                a=y[x==1].sum(axis=0);b=y[x==0].sum(axis=0)
                q=e36.direction(a,b,"centroid")
            if method==3:u,_=e36.tangent(r,q,z)
            else:
                u=z-(z@r)*r
                if np.linalg.norm(u)<=1e-13:
                    u=np.eye(len(r))[np.argmin(np.abs(r))];u-=(u@r)*r
                u=e33.unit(u)
            rr,xx,info=optimize_prepared(prepared,y,r,u);xx=xx.astype(np.uint8)
            v=e33.score(edges,xx);iv=info["distinct_events"]+1
            assert abs(v-info["realized_arc_cut"])<=1e-7 and v>=best-1e-7
            hit=v>best+e38.EPS
            if hit:r,x=rr.copy(),xx.copy()
            failed=not hit
        else:
            centers=e38.update_centers(y,previous,km_rng)
            xx=np.argmax(y@centers.T,axis=1).astype(np.uint8);v=e33.score(edges,xx);iv=1
            stable=np.array_equal(xx,previous)
            if not stable:previous=xx.copy()
        if v>best+e38.EPS:best=v;last=t+1
        stopped=stable or (t+1-last>=e38.P) or (t+1>=e38.CAP)
        # Capture candidate availability after scoring/acceptance/stopping.
        # Same minimal logging overhead for all methods; no file IO/audit.
        cuts.append(v);labels.append(np.packbits(xx));intervals.append(iv)
        cpu.append(time.process_time_ns()-p0);wall.append(time.perf_counter_ns()-w0)
        if stopped:assert t==nsteps-1
    d={k:np.asarray(v) for k,v in dict(cut=cuts,labels=labels,intervals=intervals,cpu_ns=cpu,replay_elapsed_ns=wall).items()}
    for k in ("cpu_ns","replay_elapsed_ns"):assert d[k][0]==0 and (np.diff(d[k])>=0).all()
    return d

def job(args):
    g,src,archive,csarchive,base,centroid,output,checkpoint,bmeta,cmeta,origin,oldfiles,identity=args
    with threadpool_limits(limits=1):
        graph,y,rec=e33.inputs(g)
        assert rec["factor_sha256"]==origin["identity"]["factor_sha"] and rec["graph_sha256"]==origin["identity"]["graph_sha"]
        prepared=prepare(graph)
        e33.warmup()
        p=src/"graphs"/g/"trajectory.npz";pm=p.with_name("manifest.json")
        checked(p,oldfiles[f"graphs/{g}/trajectory.npz"]);checked(pm,oldfiles[f"graphs/{g}/manifest.json"])
        assert sha(p)==origin["identity"]["prefix_sha"]
        with np.load(p,allow_pickle=False) as f:prefix={k:f[k] for k in ("cuts","active","normals","labels")}
        ref=float(read(pm)["reference"]["reference"]);assert ref>0
        # Warm each actual graph/embedding and dtype before measurement.
        warm_r=prefix["normals"][0,0,0];warm_x=np.unpackbits(prefix["labels"][0,0,0])[:len(y)]
        for k in range(4):
            wrng=np.random.default_rng(np.random.SeedSequence([e37.SEED,37,int(g[1:]),0,1]))
            replay(graph,y,warm_r,warm_x,prefix["cuts"][0,0,0],None,e37.rng_for(g,0),k,1,prepared,wrng)
        compact=[]
        for k,folder in enumerate(FOLDERS):
            parent=base if k<3 else centroid;item=bmeta[f"{folder}/trajectories/{g}.npz"] if k<3 else cmeta[f"{folder}/trajectories/{g}.npz"]
            p=parent/item["path"];checked(p,item["sha256"])
            with np.load(p,allow_pickle=False) as f:
                d={key:f[key] for key in ("cut","seconds","intervals","offsets")}
                assert float(f["reference"])==ref
            assert len(d["offsets"])==31 and d["offsets"][-1]==len(d["cut"])==item["records"]
            compact.append(d)
        dest=checkpoint/"graphs"/g;dest.mkdir(parents=True,exist_ok=True)
        allruns=[[] for _ in METHODS]
        for s in range(30):
            olditem=origin["archives"][s];cp=archive/olditem["path"];checked(cp,olditem["sha256"])
            csitem=cmeta[f"centroid-sweep/trajectories/{g}.npz"]["archives"][s];sp=csarchive/csitem["path"];checked(sp,csitem["sha256"])
            with np.load(cp,allow_pickle=False) as f:
                expected_labels=[np.concatenate((prefix["labels"][s,k,:int(prefix["active"][s,k].sum())],f[f"{k}_labels"])) for k in range(3)]
            with np.load(sp,allow_pickle=False) as f:expected_labels.append(f["labels"])
            # Rotate method order over starts to reduce order effects.
            for k in np.roll(np.arange(4),-(s%4)):
                k=int(k);d=compact[k];a,b=map(int,d["offsets"][s:s+2]);nsteps=b-a-1
                assert 0<nsteps<=5000 and len(expected_labels[k])==nsteps+1
                original_cut=d["cut"][a:b];original_iv=d["intervals"][a:b]
                r=prefix["normals"][s,0,0];x=np.unpackbits(prefix["labels"][s,0,0])[:len(y)]
                assert abs(original_cut[0]-prefix["cuts"][s,0,0])<=1e-7
                f=dest/f"start-{s:02d}-{k}.npz";m=f.with_suffix(".json")
                ident=dict(identity,graph=g,start=s,method=METHODS[k],factor_sha=rec["factor_sha256"],prefix_sha=origin["identity"]["prefix_sha"],compact_sha=(bmeta if k<3 else cmeta)[f"{FOLDERS[k]}/trajectories/{g}.npz"]["sha256"])
                if m.exists():
                    saved=read(m);assert saved["identity"]==ident;checked(f,saved["sha256"])
                    with np.load(f,allow_pickle=False) as z:run={key:z[key] for key in z.files}
                else:
                    rng=np.random.default_rng(np.random.SeedSequence([e37.SEED,37,int(g[1:]),s,1]))
                    run=replay(graph,y,r,x,original_cut[0],None,e37.rng_for(g,s),k,nsteps,prepared,rng)
                    np.testing.assert_allclose(run["cut"],original_cut,rtol=0,atol=1e-7)
                    np.testing.assert_array_equal(run["labels"],expected_labels[k])
                    np.testing.assert_array_equal(run["intervals"],original_iv)
                    run={key:run[key] for key in ("cpu_ns","replay_elapsed_ns")}
                    e38.write_npz(f,run);e38.write_json(m,dict(identity=ident,sha256=sha(f),clock_info={c:vars(time.get_clock_info(c)) for c in ("process_time","perf_counter")}))
                for key in ("cpu_ns","replay_elapsed_ns"):
                    assert len(run[key])==nsteps+1 and run[key][0]==0 and (np.diff(run[key])>=0).all()
                allruns[k].append((s,run))
        result=[]
        for k,folder in enumerate(FOLDERS):
            rr=[x[1] for x in sorted(allruns[k],key=lambda x:x[0])]
            d=compact[k];p=output/"measurements"/folder/f"{g}.npz";p.parent.mkdir(parents=True,exist_ok=True)
            e38.write_npz(p,dict(offsets=d["offsets"],reference=ref,**{key:np.concatenate([x[key] for x in rr]) for key in ("cpu_ns","replay_elapsed_ns")}))
            result.append(dict(graph=g,method=METHODS[k],path=p.relative_to(output).as_posix(),sha256=sha(p),records=len(d["cut"])))
        print(g,"verified CPU replays",sum(len(x["cut"]) for x in compact),flush=True)
        return result

def main(data,src,archive,csarchive,base,centroid,checkpoint,output,workers):
    data,src,archive,csarchive,base,centroid,checkpoint,output=map(Path,(data,src,archive,csarchive,base,centroid,checkpoint,output))
    for target in (checkpoint,output):
        assert all(target.resolve()!=p.resolve() and p.resolve() not in target.resolve().parents for p in (src,archive,csarchive,base,centroid))
    bm=read(base/"trajectory_manifest.json");cm=read(centroid/"centroid_manifest.json");old=read(data/"storage_manifest.json")
    assert bm["source_manifest_sha256"]==cm["source_manifest_sha256"]==text_sha(data/"storage_manifest.json")
    assert bm["policy_sha256"]==text_sha(data/"per_start_policy.csv")
    assert cm["policy_sha256"]==text_sha(centroid/"centroid-sweep/per_start_policy.csv")
    bmeta={x["path"]:x for x in bm["files"]};cmeta={x["path"]:x for x in cm["files"]}
    assert len(bmeta)==213 and len(cmeta)==71
    om=Path("results/gset/experiment037-best-known-dashboards/full/data/storage_manifest.json")
    raw=om.read_bytes();lf=raw.replace(b"\r\n",b"\n")
    assert old["source_manifest_sha256"] in {hashlib.sha256(v).hexdigest() for v in (raw,lf,lf.replace(b"\n",b"\r\n"))}
    oldfiles={x["path"]:x["sha256"] for x in read(om)["files"]}
    n=min(workers,os.cpu_count() or 1,71);assert n>=1
    ident=dict(experiment="038",protocol="fair-runtime-v2",prepared_sweep=e33.source_sha("scripts/experiment038_prepared_sweep.py"),driver=e33.source_sha(__file__),e033=e33.source_sha(e33.__file__),e036=e33.source_sha(e36.__file__),e037=e33.source_sha(e37.__file__),e038=e33.source_sha(e38.__file__),centroid=e33.source_sha(cs.__file__),sweep=e33.source_sha("src/maxkcut/eva_direct_rounding.py"),baseline_manifest=text_sha(base/"trajectory_manifest.json"),centroid_manifest=text_sha(centroid/"centroid_manifest.json"),workers=n,machine=platform.node(),python=platform.python_version(),numpy=np.__version__,platform=platform.platform(),threadpools=__import__("threadpoolctl").threadpool_info(),clock_info={c:vars(time.get_clock_info(c)) for c in ("process_time","perf_counter")})
    output.mkdir(parents=True,exist_ok=True)
    jobs=[(x["identity"]["graph"],src,archive,csarchive,base,centroid,output,checkpoint,bmeta,cmeta,x,oldfiles,ident) for x in old["graphs"]];assert len(jobs)==71
    print("CPU replay workers",n,"clock",ident["clock_info"],flush=True)
    with ProcessPoolExecutor(max_workers=n) as pool:files=[x for group in pool.map(job,jobs) for x in group]
    assert len(files)==284
    e38.write_json(output/"cpu_manifest.json",dict(identity=ident,files=files,checkpoint_root=str(checkpoint.resolve()),verified_starts=8520,new_eva_solves=0,source_manifest_sha256=text_sha(data/"storage_manifest.json")))
    print("CPU measurement complete; 8,520 exact archived cut/label paths",flush=True)

def test():
    from scipy import sparse
    rng=np.random.default_rng(3804);y=rng.normal(size=(21,5));y/=np.linalg.norm(y,axis=1)[:,None]
    a=np.triu(rng.integers(-3,6,size=(21,21)),1);graph=sparse.csr_matrix(a+a.T,dtype=float);e33.warmup()
    g="G1";s=2;old=e37.run_start(g,s,graph,y,20)
    r=old["normals"][0,0];x=np.unpackbits(old["labels"][0,0])[:len(y)]
    zs=np.random.default_rng(np.random.SeedSequence([e37.SEED,37,1,s,1])).standard_normal((20,y.shape[1]))
    for k in range(4):
        if k<3:
            n=int(old["active"][k].sum());c=old["cuts"][k,:n];lab=old["labels"][k,:n];iv=old["intervals"][k,:n]
        else:
            z=cs.trace(graph,y,r,x,old["cuts"][0,0],zs,patience=300,cap=20);c=z["cut"];lab=z["labels"];iv=z["intervals"]
        d=replay(graph,y,r,x,c[0],zs,e37.rng_for(g,s),k,len(c)-1)
        np.testing.assert_allclose(d["cut"],c,atol=1e-7,rtol=0);np.testing.assert_array_equal(d["labels"],lab);np.testing.assert_array_equal(d["intervals"],iv)
        d2=replay(graph,y,r,x,c[0],None,e37.rng_for(g,s),k,len(c)-1,prepare(graph),np.random.default_rng(np.random.SeedSequence([e37.SEED,37,1,s,1])))
        np.testing.assert_allclose(d2["cut"],c,atol=1e-7,rtol=0);np.testing.assert_array_equal(d2["labels"],lab);np.testing.assert_array_equal(d2["intervals"],iv)
    # Compare exact sweep outputs, including metadata, over random arcs.
    for _ in range(20):
        rr=e33.unit(rng.normal(size=y.shape[1]));v,_=e36.tangent(rr,None,rng.normal(size=y.shape[1]))
        aa,ax,ai=e33.optimize_semicircle(graph,y,rr,v);bb,bx,bi=optimize_prepared(prepare(graph),y,rr,v)
        np.testing.assert_array_equal(ax,bx);np.testing.assert_allclose(aa,bb,rtol=0,atol=0);assert ai==bi
    print("PASS prepared sweep, four exact timing replays, online RNG and monotone clocks",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true")
    for k in ("data","source","archive","csarchive","baseline","centroid","checkpoint","output"):p.add_argument("--"+k)
    p.add_argument("--workers",type=int,default=16);a=p.parse_args()
    if a.test:test()
    else:main(a.data,a.source,a.archive,a.csarchive,a.baseline,a.centroid,a.checkpoint,a.output,a.workers)
