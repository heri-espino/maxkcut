"""E040: budgeted elite continuation of audited E039 signed-cut partitions."""
from __future__ import annotations
import argparse, csv, hashlib, json, os, socket, time
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
import numpy as np
from threadpoolctl import threadpool_limits
import experiment039_discrete_refinement as e39

BASE=Path("results/gset/experiment039-discrete-refinement/full")
MANIFEST=BASE/"storage_manifest.json"
SUMMARY=BASE/"latex/summary.json"
EPS=e39.EPS
ARMS=("adaptive-perturb","tabu","adaptive-perturb","relink")
SEED=4001
ELITE=16
SLICE=30.
CERT={"G11","G48","G49","G57","G62","G65","G72","G77","G81"}

@lru_cache(maxsize=2)
def graph(g):return e39.graph_data(g)

def canonical(x):
    return x if x[0]>0 else -x

def unpack(p,n):return 2*np.unpackbits(p)[:n].astype(np.int8)-1
def pack(x):return np.packbits(canonical(x)>0)

def select(pool,values,n):
    # Canonical sign; keep maximum and diverse near-best candidates.
    order=np.argsort(-np.asarray(values),kind="stable")
    seen=set();unique=[]
    for k in order:
        p=pack(pool[k]);key=p.tobytes()
        if key not in seen:
            seen.add(key);unique.append((p,float(values[k])))
    selected=unique[:min(4,len(unique))]
    rest=unique[len(selected):];threshold=max(1,int(.01*n))
    for item in rest:
        x=unpack(item[0],n)
        if all(min(np.count_nonzero(x!=unpack(y[0],n)),np.count_nonzero(x==unpack(y[0],n)))>=threshold for y in selected):
            selected.append(item)
            if len(selected)>=ELITE:break
    used={p.tobytes() for p,_ in selected}
    for item in rest:
        if len(selected)>=ELITE:break
        if item[0].tobytes() not in used:selected.append(item)
    selected.sort(key=lambda a:-a[1])
    return np.stack([p for p,_ in selected]),np.array([v for _,v in selected])

def meta(z):return json.loads(str(z["meta"].item()))
def save(path,info,**arrays):
    arrays["meta"]=np.asarray(json.dumps(info,sort_keys=True,allow_nan=False))
    e39.npz(path,arrays)
def verify_pool(p,values,n,i,j,w):
    assert len(p)==len(values) and 1<=len(p)<=ELITE
    assert np.all(np.diff(values)<=EPS)
    for x,c in zip(p,values):e39.check(e39.score(unpack(x,n),i,j,w),c)

def prepare(job):
    g,source,root,expected,identity,summary=job
    with threadpool_limits(limits=1):
        rec,n,i,j,w,ptr,ix,ew=graph(g);dest=root/"graphs"/g;dest.mkdir(parents=True,exist_ok=True)
        initial=dest/"initial.npz"
        if initial.is_file():
            with np.load(initial,allow_pickle=False) as z:
                m=meta(z);assert m["identity"]==identity
                verify_pool(z["elite"],z["scores"],n,i,j,w)
                e39.check(z["scores"][0],m["initial"])
            return m
        assert expected["identity"]["graph_sha"]==rec["graph_sha256"]
        assert e39.load(source/"graphs"/g/"complete.json")==expected
        files={a["path"]:a for a in expected["files"]}
        rows_path=source/"graphs"/g/"rows.csv"
        a=files[f"graphs/{g}/rows.csv"];assert rows_path.stat().st_size==a["bytes"] and e39.sha(rows_path)==a["sha256"]
        rows=e39.csvread(rows_path)
        lookup={(r["initializer"],int(r["start"]),r["arm"]):r for r in rows}
        assert len(lookup)==len(rows)==expected["rows"]
        pool=[];values=[];origins=[];ref=None;certified=None
        # Freeze comparison to E039's three SDP initializers (no pilot random labels).
        for k,m in enumerate(e39.METHODS):
            for s in range(30):
                p=source/"graphs"/g/f"{m}-{s:02d}.npz"
                for f in (p,p.with_suffix(".json")):
                    a=files[f.relative_to(source).as_posix()]
                    assert f.stat().st_size==a["bytes"] and e39.sha(f)==a["sha256"]
                q=e39.load(p.with_suffix(".json"))
                assert q["identity"]==expected["identity"] and q["sha256"]==files[p.relative_to(source).as_posix()]["sha256"]
                with np.load(p,allow_pickle=False) as z:
                    for a,arm in enumerate(e39.ARMS):
                        row=lookup[m,s+1,arm];r=q["rows"][a]
                        assert r["initializer"]==m and r["start"]==s+1 and r["arm"]==arm
                        x=unpack(z[f"{a}_labels"][-1],n);c=e39.score(x,i,j,w)
                        e39.check(c,z[f"{a}_cuts"][-1]);e39.check(c,row["final"]);e39.check(c,r["final"])
                        pool.append(x);values.append(c);origins.append((m,s+1,arm))
                        b=float(row["reference"]);cc=row["certified"]=="True"
                        if ref is None:ref=b;certified=cc
                        assert ref==b and certified==cc
        assert len(pool)==720 and certified==(g in CERT)
        elite,scores=select(pool,values,n);best=float(scores[0])
        e39.check(100*best/ref,summary)
        if certified:assert best<=ref+EPS
        quality=100*best/ref
        weight=0 if certified and best>=ref-EPS else (.5 if certified else (3 if best>=ref-EPS else (2 if quality>=99.9 else 1)))
        m=dict(graph=g,identity=identity,initial=best,reference=ref,certified=certified,weight=weight,initial_origin=origins[int(np.argmax(values))],verified_source_partitions=len(pool))
        save(initial,m,elite=elite,scores=scores)
        return m

def work(job):
    g,root,previous,idx,budget,absolute_deadline,origin,offset,identity=job
    with threadpool_limits(limits=1):
        rec,n,i,j,w,ptr,ix,ew=graph(g)
        with np.load(previous,allow_pickle=False) as z:
            prev=meta(z);elite=z["elite"];scores=z["scores"]
        assert prev["identity"]==identity
        verify_pool(elite,scores,n,i,j,w)
        rng=np.random.default_rng(np.random.SeedSequence([SEED,int(g[1:]),idx]))
        pop=np.stack([unpack(p,n) for p in elite])
        # Half of slices start at the current best, remainder cycle through elite.
        k=0 if idx%2 else int(rng.integers(len(pop)))
        arm=ARMS[(idx-1)%len(ARMS)]
        h=np.zeros(n)
        left=min(budget,absolute_deadline-time.perf_counter())
        if left<=.05:return None
        start=time.perf_counter()
        z=e39.refine(pop[k],pop,h,arm,rng,left,ptr,ix,ew,i,j,w)
        elapsed=time.perf_counter()-start
        cuts=np.asarray(z["cuts"]);labels=np.asarray(z["labels"],dtype=np.uint8)
        assert np.all(np.diff(cuts)>EPS)
        for x,c in zip(labels,cuts):e39.check(e39.score(unpack(x,n),i,j,w),c)
        newelite,newscores=select(list(pop)+[unpack(labels[-1],n)],list(scores)+[cuts[-1]],n)
        best=float(newscores[0]);assert best>=scores[0]-EPS
        ref=prev["reference"];certified=prev["certified"]
        if certified:assert best<=ref+EPS
        info=dict(graph=g,identity=identity,reference=ref,certified=certified,weight=prev["weight"],initial=prev["initial"],index=idx,arm=arm,initial_elite_index=k,previous=previous.name,previous_sha256=e39.sha(previous),slice_seconds=elapsed,search_seconds=prev.get("search_seconds",0.)+elapsed,wall_end=offset+time.perf_counter()-origin,best=best,previous_best=float(scores[0]),moves=z["moves"],operations=z["ops"],restarts=z["restarts"],stop=z["stop"],record_times=(offset+start-origin+np.asarray(z["times"])).tolist())
        p=root/"graphs"/g/f"step-{idx:06d}.npz"
        assert not p.exists()
        save(p,info,elite=newelite,scores=newscores,cuts=cuts,labels=labels,times=np.asarray(z["times"]),steps=np.asarray(z["steps"]))
        return info

def recover(root,g,identity):
    dest=root/"graphs"/g;p=dest/"initial.npz"
    with np.load(p,allow_pickle=False) as z:
        m=meta(z);assert m["identity"]==identity
        s=dict(m,best=float(z["scores"][0]),index=0,search_seconds=0.,wall_end=0.)
    for f in sorted(dest.glob("step-*.npz")):
        with np.load(f,allow_pickle=False) as z:
            q=meta(z);assert q["identity"]==identity and q["index"]==s["index"]+1
            assert q["previous"]==p.name and q["previous_sha256"]==e39.sha(p)
            e39.check(q["previous_best"],s["best"]);e39.check(q["best"],z["scores"][0])
            assert q["best"]>=s["best"]-EPS
        s=q;p=f
    return s,p

def aggregate(root,states,identity,wall,workers,budget):
    out=root/"compact";out.mkdir(exist_ok=True);rows=[];records=[];files=[]
    for g in e39.GRAPHS:
        s,p=states[g];rec,n,i,j,w,*_=graph(g)
        prev=None;best=s["initial"];ref=s["reference"]
        for f in [root/"graphs"/g/"initial.npz"]+sorted((root/"graphs"/g).glob("step-*.npz")):
            with np.load(f,allow_pickle=False) as z:
                m=meta(z);assert m["identity"]==identity
                verify_pool(z["elite"],z["scores"],n,i,j,w)
                if prev is None:
                    e39.check(z["scores"][0],best)
                    records.append(dict(graph=g,wall_seconds=0.,cut=best,quality=100*best/ref,arm="E039",slice=0))
                else:
                    assert m["previous_sha256"]==e39.sha(prev)
                    for c,lab,t in zip(z["cuts"],z["labels"],m["record_times"]):
                        e39.check(e39.score(unpack(lab,n),i,j,w),c)
                        if c>best+EPS:
                            best=float(c);records.append(dict(graph=g,wall_seconds=t,cut=best,quality=100*best/ref,arm=m["arm"],slice=m["index"]))
                    e39.check(best,z["scores"][0])
                prev=f
            files.append(dict(path=f.relative_to(root).as_posix(),bytes=f.stat().st_size,sha256=e39.sha(f)))
        e39.check(best,s["best"])
        if s["certified"]:assert best<=ref+EPS
        rows.append(dict(graph=g,initial=s["initial"],final=best,reference=ref,certified=s["certified"],initial_quality=100*s["initial"]/ref,final_quality=100*best/ref,delta_cut=best-s["initial"],delta_pp=100*(best-s["initial"])/ref,search_seconds=s["search_seconds"],slices=s["index"],weight=s["weight"],status="certified-optimum" if s["certified"] and best>=ref-EPS else "budget",best_archive=p.relative_to(root).as_posix()))
    e39.csvwrite(out/"per_graph.csv",rows);e39.csvwrite(out/"records.csv",records)
    manifest=dict(experiment="040",identity=identity,archive=str(root.resolve()),runner=socket.gethostname(),run_id=os.getenv("GITHUB_RUN_ID","local"),search_wall_seconds=wall,requested_wall_seconds=budget,workers=workers,source_partitions=71*720,new_eva_solves=0,graphs=71,records=len(records),files=files)
    e39.write(out/"storage_manifest.json",manifest)
    print("COMPLETE",len(rows),"graphs; matches",sum(r["final"]>=r["reference"]-EPS for r in rows),"exceeds",sum(r["final"]>r["reference"]+EPS for r in rows),flush=True)

def test():
    e39.test()
    x=np.array([1,-1,1,-1],np.int8);y=np.array([1,1,-1,-1],np.int8)
    p,v=select([x,-x,y,-y],[4,4,3,3],4)
    assert len(v)==2 and v.tolist()==[4,3]
    assert np.array_equal(unpack(p[0],4),x)
    # Exercise actual slice checkpoint and chain recovery on a signed graph.
    import tempfile
    from scipy.sparse import csr_matrix
    i,j=np.triu_indices(4,1);w=np.array([1.,-2.,3.,2.,-1.,4.])
    a=csr_matrix((np.r_[w,w],(np.r_[i,j],np.r_[j,i])),shape=(4,4))
    global graph
    original=graph
    graph=lambda g:({},4,i,j,w,a.indptr,a.indices,a.data)
    try:
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);d=root/"graphs"/"G1";d.mkdir(parents=True)
            identity={"test":True}
            val=e39.score(x,i,j,w)
            p0=d/"initial.npz"
            save(p0,dict(graph="G1",identity=identity,initial=val,reference=100.,certified=False,weight=1),elite=np.stack([pack(x)]),scores=np.array([val]))
            t=time.perf_counter()
            q=work(("G1",root,p0,1,.1,t+5,t,0.,identity))
            assert q is not None and q["best"]>=val-EPS
            s,p=recover(root,"G1",identity)
            assert s==q and p.name=="step-000001.npz"
            with np.load(p,allow_pickle=False) as z:verify_pool(z["elite"],z["scores"],4,i,j,w)
    finally:graph=original
    print("PASS complement deduplication, elite preservation, signed slice and checkpoint recovery",flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--source",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--hours",type=float,default=8);p.add_argument("--workers",type=int,default=16);a=p.parse_args()
    if a.test:test();return
    assert a.source and a.archive and a.source.is_dir() and a.hours>0 and a.workers>0
    source=a.source.resolve();root=a.archive.resolve()
    assert root!=source and source not in root.parents
    root.mkdir(parents=True,exist_ok=True)
    budget=a.hours*3600;workers=min(a.workers,os.cpu_count() or 1,71)
    manifest=e39.load(MANIFEST);summary=e39.load(SUMMARY)
    assert manifest["run_id"]=="46434283695" and manifest["machine"]=="PCAG103A-13"
    assert manifest["rows"]==52320 and len(manifest["graphs"])==71
    expected={m["identity"]["graph"]:m for m in manifest["graphs"]}
    assert set(expected)==set(e39.GRAPHS)
    baseline={g:max(v for arm in q for v in arm) for g,q in zip(summary["graph_names"],summary["best_per_graph"])}
    identity=dict(source_manifest=e39.canonical_sha(MANIFEST),source_summary=e39.canonical_sha(SUMMARY),driver=e39.canonical_sha(__file__),refiner=e39.canonical_sha(e39.__file__),hours=a.hours,workers=workers,slice_seconds=SLICE,seed=SEED)
    e39.warm()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        # Verify source and build the initial elite pool outside the search clock.
        for f in pool.map(prepare,[(g,source,root,expected[g],identity,baseline[g]) for g in e39.GRAPHS]):print("prepared",f["graph"],f["initial"],flush=True)
        states={g:recover(root,g,identity) for g in e39.GRAPHS}
        clock=root/"clock.json";old=e39.load(clock) if clock.exists() else dict(identity=identity,elapsed=0.)
        assert old["identity"]==identity
        offset=max(old["elapsed"],max(s["wall_end"] for s,p in states.values()))
        origin=time.perf_counter();deadline=origin+max(0.,budget-offset)
        pending={};active=set()
        def eligible(g):
            s,_=states[g]
            return s["weight"]>0 and not (s["certified"] and s["best"]>=s["reference"]-EPS)
        def fill():
            while len(pending)<workers and deadline-time.perf_counter()>.1:
                gs=[g for g in e39.GRAPHS if g not in active and eligible(g)]
                if not gs:break
                g=min(gs,key=lambda g:(states[g][0]["search_seconds"]/states[g][0]["weight"],int(g[1:])))
                s,p=states[g];idx=s["index"]+1
                f=pool.submit(work,(g,root,p,idx,SLICE,deadline,origin,offset,identity));pending[f]=g;active.add(g)
        fill()
        while pending:
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                g=pending.pop(f);active.remove(g);q=f.result()
                if q is not None:
                    states[g]=(q,root/"graphs"/g/f'step-{q["index"]:06d}.npz')
                    if q["best"]>q["previous_best"]+EPS:print("RECORD",g,q["best"],"reference",q["reference"],"wall",round(q["wall_end"],1),flush=True)
                elapsed=offset+time.perf_counter()-origin
                e39.write(clock,dict(identity=identity,elapsed=elapsed))
            fill()
        wall=offset+time.perf_counter()-origin
        e39.write(clock,dict(identity=identity,elapsed=wall))
    aggregate(root,states,identity,wall,workers,budget)
if __name__=="__main__":
    with threadpool_limits(limits=1):main()
