"""E039: signed discrete search on SHA-verified frozen E037/E038 winners."""
from __future__ import annotations
import argparse,csv,hashlib,json,os,socket,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
import numpy as np
from numba import njit
from scipy.sparse import csr_matrix
from threadpoolctl import threadpool_limits

GRAPHS=tuple([f"G{i}" for i in range(1,68)]+["G70","G72","G77","G81"])
PILOT=("G1","G6","G11","G14","G72")
METHODS=("gw","random-sweep","kmeansnm")
ARMS=("none","greedy","pair","tabu","adaptive-perturb","relink","entropy-block","random-block")
ROOT=Path("results/gset")
M37=ROOT/"experiment037-best-known-dashboards/full/data/storage_manifest.json"
D38=ROOT/"experiment038-patience300/full/data"
M38=D38/"storage_manifest.json"
INV=ROOT/"experiment021-complete-71-gset/inventory.json"
EPS=1e-8
BLOCK=12
SEED=3901

def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def canonical_sha(p):return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding="utf8"))
def write(p,v):
    p=Path(p);tmp=p.with_suffix(".tmp")
    tmp.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n",encoding="utf8",newline="\n");os.replace(tmp,p)
def npz(p,d):
    p=Path(p);tmp=p.with_suffix(".tmp.npz");np.savez_compressed(tmp,**d);os.replace(tmp,p)
def csvread(p):
    with Path(p).open(newline="",encoding="utf8") as f:return list(csv.DictReader(f))
def csvwrite(p,rows):
    with Path(p).open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
def check(a,b):assert abs(float(a)-float(b))<=EPS,(a,b)
def score(x,i,j,w):return float(w[x[i]!=x[j]].sum())

@njit(cache=True)
def gains(x,ptr,ix,w):
    g=np.zeros(len(x))
    for i in range(len(x)):
        for k in range(ptr[i],ptr[i+1]):g[i]+=w[k]*x[i]*x[ix[k]]
    return g

@njit(cache=True)
def flip(x,g,i,ptr,ix,w):
    delta=g[i]
    for k in range(ptr[i],ptr[i+1]):
        j=ix[k];g[j]-=2*w[k]*x[i]*x[j]
    x[i]=-x[i];g[i]=-delta
    return delta

@njit(cache=True)
def choose(g,tabu,step,c,best):
    i=-1;v=-np.inf
    for j in range(len(g)):
        if (tabu[j]<=step or c+g[j]>best+1e-8) and g[j]>v:
            i=j;v=g[j]
    return i

@njit(cache=True)
def pair(x,g,ptr,ix,w):
    a=-1;b=-1;v=1e-8
    for i in range(len(x)):
        for k in range(ptr[i],ptr[i+1]):
            j=ix[k]
            if j>i:
                d=g[i]+g[j]-2*w[k]*x[i]*x[j]
                if d>v:a=i;b=j;v=d
    return a,b,v

@njit(cache=True)
def block_opt(x,g,ids,ptr,ix,w):
    # Exact Gray-code enumeration of every subset of the selected block.
    k=len(ids);local=g[ids].copy();s=x[ids].copy();a=np.zeros((k,k))
    for u in range(k):
        for e in range(ptr[ids[u]],ptr[ids[u]+1]):
            for v in range(k):
                if ix[e]==ids[v]:a[u,v]=w[e];break
    cur=0.;best=0.;mask=0;bestmask=0
    for t in range(1,1<<k):
        bit=0;z=t
        while z%2==0:bit+=1;z//=2
        delta=local[bit];cur+=delta
        for j in range(k):
            if j!=bit:local[j]-=2*a[bit,j]*s[bit]*s[j]
        s[bit]=-s[bit];local[bit]=-delta;mask^=1<<bit
        if cur>best+1e-8:best=cur;bestmask=mask
    return best,bestmask

def align(x,y):
    return -y if np.count_nonzero(x!=y)>len(x)/2 else y
def entropy(pop,anchor):
    p=np.mean(np.stack([align(anchor,x) for x in pop])>0,axis=0)
    q=np.clip(p,1e-15,1-1e-15)
    h=-(q*np.log2(q)+(1-q)*np.log2(1-q))
    return np.where((p==0)|(p==1),0.,h)

def refine(x0,pop,h,arm,rng,budget,ptr,ix,ew,i,j,w):
    clock=time.perf_counter();deadline=clock+budget
    x=x0.copy();c=score(x,i,j,w);best=c;bx=x.copy()
    times=[0.];cuts=[c];labels=[np.packbits(x>0)];steps=[0]
    moves=0;ops=0;blocks=0;restarts=0;over=0
    if arm=="none":return dict(times=times,cuts=cuts,labels=labels,steps=steps,moves=0,ops=0,blocks=0,restarts=0,seconds=0.,stop="control")
    g=gains(x,ptr,ix,ew)
    tabu=np.zeros(len(x),dtype=np.int64)
    stagnation=0;last_local=None;target=None;need_polish=False
    order=np.argsort([-score(y,i,j,w) for y in pop],kind="stable")
    elite=[pop[k] for k in order[:min(10,len(order))]]
    def record():
        nonlocal best,bx
        if c>best+EPS:
            check(c,score(x,i,j,w));best=c;bx=x.copy()
            times.append(time.perf_counter()-clock);cuts.append(c);labels.append(np.packbits(x>0));steps.append(moves)
    def move(k):
        nonlocal c,moves
        c+=flip(x,g,int(k),ptr,ix,ew);moves+=1;record()
    def reset():
        nonlocal x,g,c
        x=bx.copy();c=best;g=gains(x,ptr,ix,ew)
    stop="budget"
    while time.perf_counter()<deadline:
        ops+=1
        if arm=="tabu":
            k=choose(g,tabu,moves,c,best)
            if k<0:tabu[:]=0;continue
            move(k);tabu[k]=moves+int(7+rng.integers(8)+np.sqrt(len(x))/4)
            continue
        if arm=="relink" and target is not None:
            d=np.flatnonzero(x!=target)
            if len(d):
                move(d[np.argmax(g[d])]);continue
            reset();target=None;need_polish=True
        k=int(np.argmax(g))
        if g[k]>EPS:move(k);continue
        if arm=="greedy":stop="1-flip-optimal";break
        if arm=="pair":
            a,b,d=pair(x,g,ptr,ix,ew)
            if a<0:stop="2-flip-optimal";break
            before=c
            # Atomic pair: no intermediate state is an accepted search move.
            c+=flip(x,g,a,ptr,ix,ew);c+=flip(x,g,b,ptr,ix,ew);moves+=2
            check(c-before,d);record();continue
        if arm=="adaptive-perturb":
            # BLS-inspired, not a reproduction of Benlic-Hao.
            stagnation=stagnation+1 if last_local is not None and c<=last_local+EPS else 0
            last_local=c
            strength=min(max(2,len(x)//10),max(2,int(np.sqrt(len(x))/2)*(1+stagnation//3)))
            chosen=set()
            for _ in range(strength):
                if time.perf_counter()>=deadline:break
                if rng.random()<.7:
                    candidates=np.argpartition(g,-min(16,len(x)))[-min(16,len(x)):]
                    candidates=[int(v) for v in candidates if int(v) not in chosen]
                    k=int(rng.choice(candidates)) if candidates else int(rng.integers(len(x)))
                else:k=int(rng.integers(len(x)))
                if k in chosen:continue
                chosen.add(k);move(k)
            restarts+=1
            if stagnation>=15:reset();stagnation=0
            continue
        if arm=="relink":
            if need_polish:need_polish=False
            candidates=[align(x,y) for y in elite]
            candidates=[y for y in candidates if np.any(y!=x)]
            if not candidates:stop="no-distinct-guide";break
            target=candidates[int(rng.integers(len(candidates)))].copy();restarts+=1;continue
        if arm in ("entropy-block","random-block"):
            prob=None
            if arm=="entropy-block":
                prob=h+.05;prob=prob/prob.sum()
            ids=rng.choice(len(x),size=min(BLOCK,len(x)),replace=False,p=prob).astype(np.int64)
            d,mask=block_opt(x,g,ids,ptr,ix,ew);blocks+=1
            if d>EPS:
                before=c
                for k in range(len(ids)):
                    if mask&(1<<k):c+=flip(x,g,ids[k],ptr,ix,ew);moves+=1
                check(c-before,d);record()
            continue
        raise ValueError(arm)
    check(best,score(bx,i,j,w));check(c,score(x,i,j,w))
    assert best>=cuts[0]-EPS
    return dict(times=times,cuts=cuts,labels=labels,steps=steps,moves=moves,ops=ops,blocks=blocks,restarts=restarts,seconds=time.perf_counter()-clock,stop=stop)

def graph_data(g):
    rec=next(a for a in load(INV)["records"] if a["graph"]==g)
    p=Path(rec["graph_path"].replace("\\","/"));raw=p.read_bytes();lf=raw.replace(b"\r\n",b"\n")
    assert rec["graph_sha256"] in {hashlib.sha256(t).hexdigest() for t in (raw,lf,lf.replace(b"\n",b"\r\n"))}
    n,m=map(int,raw.splitlines()[0].split());a=np.loadtxt(p,skiprows=1,ndmin=2)
    assert len(a)==m and n==rec["vertices"]
    i,j=a[:,:2].astype(np.int64).T-1;w=a[:,2]
    assert np.all(i!=j) and np.all(np.isfinite(w))
    mat=csr_matrix((np.r_[w,w],(np.r_[i,j],np.r_[j,i])),shape=(n,n))
    mat.sum_duplicates();mat.sort_indices()
    return rec,n,i,j,w,mat.indptr,mat.indices,mat.data

def inputs(g,s37,s38,rec,n,i,j,w):
    m37={a["path"]:a["sha256"] for a in load(M37)["files"]}
    manifest=load(M38);mg=next(a for a in manifest["graphs"] if a["identity"]["graph"]==g)
    assert mg["identity"]["factor_sha" ]==rec["factor_sha256"] and mg["identity"]["graph_sha"]==rec["graph_sha256"]
    for name in ("trajectory.npz","manifest.json"):
        p=s37/"graphs"/g/name;assert sha(p)==m37[f"graphs/{g}/{name}"]
    p37=load(s37/"graphs"/g/"manifest.json");assert p37["verified"] and p37["archive_sha256"]==mg["identity"]["prefix_sha"]
    ref=p37["reference"];assert ref["graph"]==g
    assert load(s38/"graphs"/g/"complete.json")==mg
    with np.load(s37/"graphs"/g/"trajectory.npz",allow_pickle=False) as f:
        pc=f["cuts"];pl=f["labels"]
    published={(int(a["start"])-1,a["method"]):float(a["cut"]) for a in csvread(D38/"per_start_policy.csv") if a["graph"]==g and a["patience"]=="300"}
    assert len(published)==90
    pop=np.empty((3,30,n),dtype=np.int8)
    archives={a["path"]:a for a in mg["archives"]}
    for s in range(30):
        f=s38/"graphs"/g/f"start-{s:02d}.npz";a=archives[f"graphs/{g}/start-{s:02d}.npz"]
        assert sha(f)==a["sha256"] and f.stat().st_size==a["bytes"] and sha(f.with_suffix(".json"))==a["manifest_sha256"]
        meta=load(f.with_suffix(".json"));assert meta["identity"]==mg["identity"] and meta["sha256"]==a["sha256"]
        with np.load(f,allow_pickle=False) as z:
            for k,m in enumerate(METHODS):
                count=int(z[f"{k}_prefix_count"]);c=np.r_[pc[s,k,:count],z[f"{k}_cuts"]]
                t=int(np.argmax(c));packed=pl[s,k,t] if t<count else z[f"{k}_labels"][t-count]
                x=2*np.unpackbits(packed)[:n].astype(np.int8)-1
                check(score(x,i,j,w),c[t]);check(c[t],published[s,m]);pop[k,s]=x
    return pop,ref

def warm():
    x=np.array([1,-1,1],np.int8);ptr=np.array([0,1,3,4],np.int32);ix=np.array([1,0,2,1],np.int32);w=np.array([1.,1.,-2.,-2.])
    g=gains(x,ptr,ix,w);choose(g,np.zeros(3,np.int64),0,0.,0.);pair(x,g,ptr,ix,w);block_opt(x,g,np.arange(3,dtype=np.int64),ptr,ix,w);flip(x,g,0,ptr,ix,w)

def one(job):
    g,s37,s38,root,budget=job
    with threadpool_limits(limits=1):
        warm();rec,n,i,j,w,ptr,ix,ew=graph_data(g)
        pop,ref=inputs(g,s37,s38,rec,n,i,j,w)
        if g in PILOT:
            random=np.stack([np.random.default_rng(np.random.SeedSequence([SEED,int(g[1:]),s,99])).choice(np.array([-1,1],np.int8),n) for s in range(30)])
            pop=np.concatenate((pop,random[None]),axis=0)
        names=METHODS+(("random-init",) if g in PILOT else ())
        dest=root/"graphs"/g;dest.mkdir(parents=True,exist_ok=True)
        rows=[];files=[]
        identity=dict(graph=g,graph_sha=rec["graph_sha256"],factor_sha=rec["factor_sha256"],source38=canonical_sha(M38),source37=canonical_sha(M37),driver=canonical_sha(__file__),budget=budget,block=BLOCK,seed=SEED)
        for k,m in enumerate(names):
            scores=np.array([score(x,i,j,w) for x in pop[k]])
            h=entropy(pop[k],pop[k,int(np.argmax(scores))])
            for s,x in enumerate(pop[k]):
                p=dest/f"{m}-{s:02d}.npz";meta=p.with_suffix(".json")
                if meta.exists():
                    q=load(meta);assert q["identity"]==identity and sha(p)==q["sha256"]
                    with np.load(p,allow_pickle=False) as z:
                        for a,arm in enumerate(ARMS):
                            check(z[f"{a}_cuts"][0],scores[s])
                            check(score(2*np.unpackbits(z[f"{a}_labels"][-1])[:n].astype(np.int8)-1,i,j,w),q["rows"][a]["final"])
                else:
                    packed={};rr=[]
                    for a,arm in enumerate(ARMS):
                        # Common random seed in the two exact-block controls.
                        rng=np.random.default_rng(np.random.SeedSequence([SEED,int(g[1:]),s,k,6 if a==7 else a]))
                        result=refine(x,pop[k],h,arm,rng,budget,ptr,ix,ew,i,j,w)
                        cuts=np.asarray(result["cuts"]);labs=np.asarray(result["labels"],dtype=np.uint8)
                        assert np.all(np.diff(cuts)>EPS)
                        for t,lab in enumerate(labs):check(score(2*np.unpackbits(lab)[:n].astype(np.int8)-1,i,j,w),cuts[t])
                        if ref["certified"]:assert cuts[-1]<=ref["reference"]+EPS
                        for key in ("times","cuts","labels","steps"):packed[f"{a}_{key}"]=np.asarray(result[key])
                        rr.append(dict(graph=g,start=s+1,initializer=m,arm=arm,initial=float(cuts[0]),final=float(cuts[-1]),reference=ref["reference"],certified=ref["certified"],family=ref["family"],seconds=result["seconds"],moves=result["moves"],operations=result["ops"],blocks=result["blocks"],restarts=result["restarts"],records=len(cuts)-1,stop=result["stop"]))
                    npz(p,packed);q=dict(identity=identity,sha256=sha(p),rows=rr);write(meta,q)
                rows+=q["rows"]
                for f in (p,meta):files.append(dict(path=f.relative_to(root).as_posix(),bytes=f.stat().st_size,sha256=sha(f)))
        assert len(rows)==len(names)*30*len(ARMS)
        csvwrite(dest/"rows.csv",rows);files.append(dict(path=(dest/"rows.csv").relative_to(root).as_posix(),bytes=(dest/"rows.csv").stat().st_size,sha256=sha(dest/"rows.csv")))
        write(dest/"complete.json",dict(identity=identity,rows=len(rows),files=files))
        print(g,len(rows),"audited refinement arms",flush=True)

def aggregate(root,graphs,phase,budget,workers):
    out=root/phase;out.mkdir(exist_ok=True);rows=[];manifest=[]
    for g in graphs:
        dest=root/"graphs"/g;q=load(dest/"complete.json")
        for a in q["files"]:
            p=root/a["path"];assert p.stat().st_size==a["bytes"] and sha(p)==a["sha256"]
        rows+=csvread(dest/"rows.csv");manifest.append(q)
    keys={(r["graph"],r["initializer"],r["start"],r["arm"]) for r in rows}
    assert len(keys)==len(rows)==(len(graphs)*3+sum(g in PILOT for g in graphs))*30*len(ARMS)
    csvwrite(out/"per_start.csv",rows)
    write(out/"storage_manifest.json",dict(experiment="039",phase=phase,archive=str(root.resolve()),machine=socket.gethostname(),run_id=os.getenv("GITHUB_RUN_ID","local"),workers=workers,budget_seconds=budget,new_eva_solves=0,graphs=manifest,rows=len(rows),source37=str(M37),source38=str(M38)))
    print(phase,"COMPLETE",len(rows),flush=True)

def test():
    warm();rng=np.random.default_rng(39)
    for n in (4,7,12):
        i,j=np.triu_indices(n,1);w=rng.integers(-3,4,len(i)).astype(float)
        a=csr_matrix((np.r_[w,w],(np.r_[i,j],np.r_[j,i])),shape=(n,n))
        x=rng.choice(np.array([-1,1],np.int8),n);g=gains(x,a.indptr,a.indices,a.data);c=score(x,i,j,w)
        for k in range(n):
            y=x.copy();y[k]*=-1;check(g[k],score(y,i,j,w)-c)
        ids=np.arange(n,dtype=np.int64)
        d,mask=block_opt(x,g,ids,a.indptr,a.indices,a.data)
        exhaustive=max(score(x*np.array([(-1 if t&(1<<k) else 1) for k in range(n)]),i,j,w) for t in range(1<<n))
        check(c+d,exhaustive);y=x.copy()
        for k in range(n):
            if mask&(1<<k):y[k]*=-1
        check(score(y,i,j,w),exhaustive)
        y=x.copy();gg=g.copy();check(c+flip(y,gg,0,a.indptr,a.indices,a.data),score(y,i,j,w));np.testing.assert_allclose(gg,gains(y,a.indptr,a.indices,a.data))
        pop=np.stack([rng.choice(np.array([-1,1],np.int8),n) for _ in range(6)])
        for arm in ARMS:
            z=refine(x,pop,entropy(pop,x),arm,rng,.015,a.indptr,a.indices,a.data,i,j,w)
            assert z["cuts"][-1]>=c-EPS
            for cut,lab in zip(z["cuts"],z["labels"]):check(cut,score(2*np.unpackbits(lab)[:n].astype(np.int8)-1,i,j,w))
        y=refine(x,pop,entropy(pop,x),"pair",rng,.1,a.indptr,a.indices,a.data,i,j,w)
        if y["stop"]=="2-flip-optimal":
            z=2*np.unpackbits(y["labels"][-1])[:n].astype(np.int8)-1
            for k in range(n):
                t=z.copy();t[k]*=-1;assert score(t,i,j,w)<=y["cuts"][-1]+EPS
                for l in range(k+1,n):
                    t=z.copy();t[[k,l]]*=-1;assert score(t,i,j,w)<=y["cuts"][-1]+EPS
    print("PASS signed gains, exact blocks vs exhaustive enumeration, pair optimum, all eight arms and signed rescoring",flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--phase",choices=("test","pilot","full"),default="test");p.add_argument("--source37",type=Path);p.add_argument("--source38",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--workers",type=int,default=16);p.add_argument("--seconds",type=float,default=1.);a=p.parse_args()
    if a.phase=="test":test();return
    assert a.source37 and a.source38 and a.archive and a.seconds>0 and a.workers>=1
    assert len({a.source37.resolve(),a.source38.resolve(),a.archive.resolve()})==3
    assert a.source37.is_dir() and a.source38.is_dir()
    a.archive.mkdir(parents=True,exist_ok=True)
    graphs=PILOT if a.phase=="pilot" else GRAPHS
    if a.phase=="full":assert (a.archive/"pilot/storage_manifest.json").is_file(),"Pilot gate required"
    warm();workers=min(a.workers,os.cpu_count() or 1,len(graphs));print("requested/effective workers",a.workers,workers,flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for f in as_completed([pool.submit(one,(g,a.source37,a.source38,a.archive,a.seconds)) for g in graphs]):f.result()
    aggregate(a.archive,graphs,a.phase,a.seconds,workers)

if __name__=="__main__":
    with threadpool_limits(limits=1):main()
