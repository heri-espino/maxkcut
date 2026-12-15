"""E038 PHS32: E052 exact signed grouped-event kernel, adapted to dense frozen G-set factors."""
import numpy as np
from numba import njit, prange
from experiment038_prepared_sweep import prepare, optimize_prepared
def unit(x):
    n=np.linalg.norm(x)
    if not np.isfinite(n) or n<=1e-13:raise ValueError("Degenerate direction")
    return x/n

def tangent(r,z):
    v=z-(z@r)*r
    if np.linalg.norm(v)<=1e-13:
        v=np.zeros_like(r);v[np.argmin(np.abs(r))]=1.;v-=v@r*r
    return unit(v)

@njit(cache=True,nogil=True)
def score(ptr,idx,w,x):
    value=0.
    for i in range(len(x)):
        for e in range(ptr[i],ptr[i+1]):
            j=idx[e]
            if j>i and x[i]!=x[j]:value+=w[e]
    return value

@njit(cache=True,nogil=True)
def arc(ptr,idx,w,a,b):
    """Exact signed flip gains with grouped equal-angle events."""
    n=len(a)
    first=np.empty(n,np.uint8);angles=np.empty(n,np.float64)
    vertices=np.empty(n,np.int32);count=0
    for i in range(n):
        if b[i]==0:
            first[i]=a[i]>0
        else:
            first[i]=b[i]<0
            angles[count]=np.arctan(-a[i]/b[i]);vertices[count]=i;count+=1
    order=np.argsort(angles[:count])
    spins=1.-2.*first.astype(np.float64)
    gains=np.empty(n,np.float64)
    for i in range(n):
        h=0.
        for e in range(ptr[i],ptr[i+1]):h+=w[e]*spins[idx[e]]
        gains[i]=spins[i]*h
    value=score(ptr,idx,w,first);best=value;prefix=0;t=0;distinct=0
    while t<count:
        angle=angles[order[t]];distinct+=1
        while t<count and angles[order[t]]==angle:
            i=vertices[order[t]];g=gains[i];value+=g
            for e in range(ptr[i],ptr[i+1]):
                j=idx[e];gains[j]-=2.*w[e]*spins[i]*spins[j]
            spins[i]=-spins[i];gains[i]=-g;t+=1
        if value>best+1e-8:best=value;prefix=t
    for k in range(prefix):first[vertices[order[k]]]^=1
    lo=angles[order[prefix-1]] if prefix else -np.pi/2
    hi=angles[order[prefix]] if prefix<count else np.pi/2
    return .5*lo+.5*hi,first,best,distinct+1

@njit(cache=True,parallel=True,nogil=True)
def arcs(ptr,idx,w,a,b):
    k=b.shape[0];n=len(a)
    theta=np.empty(k,np.float64);expected=np.empty((k,n),np.uint8)
    predicted=np.empty(k,np.float64);intervals=np.empty(k,np.int64)
    for j in prange(k):
        theta[j],expected[j],predicted[j],intervals[j]=arc(ptr,idx,w,a,b[j])
    return theta,expected,predicted,intervals

@njit(cache=True,parallel=True,nogil=True)
def audit_candidates(ptr,idx,w,expected,predicted,actual,baseline):
    k=len(predicted);values=np.empty(k,np.float64);valid=np.zeros(k,np.bool_)
    for j in prange(k):
        x=actual[j]
        value=score(ptr,idx,w,x)
        same=True
        for i in range(len(x)):
            if x[i]!=expected[j,i]:same=False;break
        ok=same and abs(value-predicted[j])<=1e-6 and value>=baseline-1e-8
        valid[j]=ok;values[j]=value if ok else baseline
    return values,valid


def batch(prepared,y,r,x,best,rng,size=32):
    """All size directions share r; only one incumbent update after evaluation."""
    csr,_=prepared
    tangents=np.array([tangent(r,z) for z in rng.standard_normal((size,y.shape[1]))])
    aa=y@r
    bb=np.ascontiguousarray((y@tangents.T).T)
    theta,expected,predicted,iv=arcs(csr.indptr,csr.indices,csr.data,aa,bb)
    normals=np.array([unit(np.cos(t)*r+np.sin(t)*v) for t,v in zip(theta,tangents)])
    actual=np.ascontiguousarray((y@normals.T>0).T,dtype=np.uint8)
    values,valid=audit_candidates(csr.indptr,csr.indices,csr.data,expected,predicted,actual,best)
    winner=float(best);rr=r;xx=x
    for j,v in enumerate(values):
        if valid[j] and v>winner+1e-8:
            winner=float(v);rr=normals[j];xx=actual[j]
    return rr.copy(),xx.copy(),winner,values,iv,valid

def test():
    from scipy import sparse
    from numba import get_num_threads,set_num_threads
    rng=np.random.default_rng(38053)
    a=np.triu(rng.integers(-3,6,(23,23)),1);g=sparse.csr_matrix(a+a.T,dtype=float)
    y=rng.normal(size=(23,5));y/=np.linalg.norm(y,axis=1)[:,None]
    p=prepare(g);r=unit(rng.normal(size=5));x=(y@r>0).astype(np.uint8)
    csr=p[0];c=score(csr.indptr,csr.indices,csr.data,x)
    n=get_num_threads()
    try:
        set_num_threads(1);q=batch(p,y,r,x,c,np.random.default_rng(1))
        set_num_threads(n);z=batch(p,y,r,x,c,np.random.default_rng(1))
        for j in range(6):np.testing.assert_array_equal(q[j],z[j])
        directions=np.random.default_rng(1).standard_normal((32,y.shape[1]))
        for j,v in enumerate(directions):
            _,_,info=optimize_prepared(p,y,r,tangent(r,v))
            np.testing.assert_allclose(q[3][j],info["realized_arc_cut"],atol=1e-7,rtol=0)
        assert q[2]==max(c,q[3].max()) and q[4].shape==(32,)
    finally:set_num_threads(n)
    print("PASS E052 exact signed arcs, serial equivalence and thread-count invariance",flush=True)
if __name__=="__main__":test()
