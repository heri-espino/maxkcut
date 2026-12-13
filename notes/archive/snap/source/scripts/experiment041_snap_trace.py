"""E041: E038 fair-runtime rounding kernels, joint stopping horizons."""
import time
from array import array
import numpy as np
import experiment033_raw_hyperplane_sweep as e33
import experiment036_inertia_guided as e36
import experiment038_patience300 as e38
from experiment038_prepared_sweep import optimize_prepared
BUDGET_NS=100_000_000_000

def trace(graph,y,r,x,c,km_rng,rng,k,prepared,certified=None,budget_ns=BUDGET_NS,test_steps=None,min_steps=2000,patience=300):
    """Continue until all three horizons hold, except natural stable/certified stops.
    """
    edges=prepared[1];r=r.copy();x=x.copy();previous=x.copy();best=float(c);failed=True
    cuts=array("d",[c]);wall=array("q",[0]);cpu=array("q",[0]);intervals=array("q",[1])
    record_idx=[0];record_labels=[np.packbits(x)]
    if certified is not None:
        assert c<=certified+1e-7
    if certified is not None and c>=certified-1e-8:
        reason="certified_optimum";actual_wall=actual_cpu=0
    else:
        w0=time.perf_counter_ns();p0=time.process_time_ns()
        reason="joint_horizon"
        while True:
            stable=False
            if k!=2:z=rng.standard_normal(y.shape[1])
            if k==0:
                rr=e33.unit(z);xx=(y@rr>0).astype(np.uint8)
                v=e33.score(edges,xx);iv=1
            elif k in (1,3):
                if k==3:
                    q=None
                    if not failed:q=e36.direction(y[x==1].sum(axis=0),y[x==0].sum(axis=0),"centroid")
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
                centers=e38.update_centers(y,previous,km_rng)
                xx=np.argmax(y@centers.T,axis=1).astype(np.uint8);v=e33.score(edges,xx);iv=1
                stable=np.array_equal(xx,previous)
                if not stable:previous=xx.copy()
            if v>best+e38.EPS:
                best=v;record_idx.append(len(cuts));record_labels.append(np.packbits(xx))
            cuts.append(v);intervals.append(iv)
            pc=time.process_time_ns()-p0;wc=time.perf_counter_ns()-w0
            cpu.append(pc);wall.append(wc)
            if certified is not None:assert best<=certified+1e-7
            if certified is not None and best>=certified-1e-8:
                reason="certified_optimum";break
            if stable:reason="stable";break
            if len(cuts)-1>=min_steps and wc>=budget_ns and len(cuts)-1-record_idx[-1]>=patience:
                reason="joint_horizon";break
            if test_steps is not None and len(cuts)-1>=test_steps:
                reason="test_steps";break
        actual_cpu=time.process_time_ns()-p0;actual_wall=time.perf_counter_ns()-w0
    return dict(cut=np.asarray(cuts),wall_ns=np.asarray(wall),cpu_ns=np.asarray(cpu),intervals=np.asarray(intervals),record_idx=np.asarray(record_idx,dtype=np.int64),record_labels=np.asarray(record_labels,dtype=np.uint8),actual_wall_ns=np.int64(actual_wall),actual_cpu_ns=np.int64(actual_cpu),reason=np.asarray(reason))

