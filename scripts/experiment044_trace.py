"""E044: later-of horizons or early convergence; resumable rounding."""
import time,json
from array import array
import numpy as np
import experiment033_raw_hyperplane_sweep as e33
import experiment036_inertia_guided as e36
import experiment038_patience300 as e38
from experiment038_prepared_sweep import optimize_prepared
BUDGET_NS=100_000_000_000

def sums(y,x):
    out=np.zeros((2,y.shape[1]),dtype=np.float64)
    for lo in range(0,len(x),8192):
        block=y[lo:lo+8192];labels=x[lo:lo+8192]
        for k in (0,1):out[k]+=block[labels==k].sum(axis=0)
    return out

def centers_blocked(y,x,rng):
    raw=sums(y,x);out=[]
    for k in (0,1):
        norm=np.linalg.norm(raw[k])
        out.append(raw[k]/norm if norm>1e-12 else y[rng.integers(len(y))])
    return np.asarray(out)


def trace(graph,y,r,x,c,km_rng,rng,k,prepared,certified=None,budget_ns=BUDGET_NS,test_steps=None,min_steps=1000,patience=100,progress=None,key=None):
    """Later of both horizons; early stable/certified/stagnation stops. Resume atomic prefixes."""
    edges=prepared[1];r=r.copy();x=x.copy();previous=x.copy();best=float(c);failed=True
    cuts=array("d",[c]);wall=array("q",[0]);cpu=array("q",[0]);intervals=array("q",[1])
    record_idx=[0];record_labels=[np.packbits(x)]
    prior_wall=prior_cpu=0
    if progress is not None and progress.is_file():
        with np.load(progress,allow_pickle=False) as z:
            state=json.loads(str(z["state"].item()))
            assert state["key"]==key and float(z["cut"][0])==c
            r=z["r"].copy();x=z["x"].copy();previous=z["previous"].copy()
            cuts=array("d",z["cut"]);wall=array("q",z["wall_ns"]);cpu=array("q",z["cpu_ns"])
            intervals=array("q",z["intervals"]);record_idx=z["record_idx"].tolist()
            record_labels=list(z["record_labels"])
            best=float(state["best"]);failed=state["failed"]
            km_rng.bit_generator.state=state["km_rng"];rng.bit_generator.state=state["rng"]
        prior_wall=wall[-1];prior_cpu=cpu[-1]
        assert len(cuts)==len(wall)==len(cpu)==len(intervals) and best==max(cuts)
    if certified is not None:
        assert c<=certified+1e-7
    if certified is not None and c>=certified-1e-8:
        reason="certified_optimum";actual_wall=actual_cpu=0
    else:
        w0=time.perf_counter_ns();p0=time.process_time_ns()
        reason="joint_horizon"
        last_saved=len(cuts)-1;last_checkpoint=prior_wall
        while True:
            stable=False
            if k!=2:z=rng.standard_normal(y.shape[1])
            if k==0:
                rr=e33.unit(z);xx=(y@rr>0).astype(np.uint8)
                v=e33.score(edges,xx);iv=1
            elif k in (1,3):
                if k==3:
                    q=None
                    if not failed:
                        totals=sums(y,x);q=e36.direction(totals[1],totals[0],"centroid")
                    u,_=e36.tangent(r,q,z)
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
                centers=centers_blocked(y,previous,km_rng)
                xx=np.argmax(y@centers.T,axis=1).astype(np.uint8);v=e33.score(edges,xx);iv=1
                stable=np.array_equal(xx,previous)
                if not stable:previous=xx.copy()
            if v>best+e38.EPS:
                best=v;record_idx.append(len(cuts));record_labels.append(np.packbits(xx))
            cuts.append(v);intervals.append(iv)
            pc=prior_cpu+time.process_time_ns()-p0;wc=prior_wall+time.perf_counter_ns()-w0
            cpu.append(pc);wall.append(wc)
            if certified is not None:assert best<=certified+1e-7
            if certified is not None and best>=certified-1e-8:
                reason="certified_optimum";break
            if stable:reason="stable";break
            if len(cuts)-1>=min_steps and wc>=budget_ns:reason="joint_horizon";break
            if k!=2 and len(cuts)-1-record_idx[-1]>=patience:reason="stagnation";break
            test_stop=test_steps is not None and len(cuts)-1>=test_steps
            if progress is not None and (test_stop or len(cuts)-1-last_saved>=25 or wc-last_checkpoint>=60_000_000_000):
                e38.write_npz(progress,dict(cut=np.asarray(cuts),wall_ns=np.asarray(wall),
                    cpu_ns=np.asarray(cpu),intervals=np.asarray(intervals),record_idx=np.asarray(record_idx),
                    record_labels=np.asarray(record_labels,dtype=np.uint8),r=r,x=x,previous=previous,
                    state=np.asarray(json.dumps(dict(key=key,best=best,failed=bool(failed),
                        km_rng=km_rng.bit_generator.state,rng=rng.bit_generator.state),sort_keys=True))))
                prior_cpu=pc;prior_wall=wc;p0=time.process_time_ns();w0=time.perf_counter_ns()
                last_saved=len(cuts)-1;last_checkpoint=wc
            if test_stop:reason="test_steps";break
        actual_cpu=prior_cpu+time.process_time_ns()-p0;actual_wall=prior_wall+time.perf_counter_ns()-w0
    return dict(cut=np.asarray(cuts),wall_ns=np.asarray(wall),cpu_ns=np.asarray(cpu),intervals=np.asarray(intervals),record_idx=np.asarray(record_idx,dtype=np.int64),record_labels=np.asarray(record_labels,dtype=np.uint8),actual_wall_ns=np.int64(actual_wall),actual_cpu_ns=np.int64(actual_cpu),reason=np.asarray(reason))

