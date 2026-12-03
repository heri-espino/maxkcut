"""Reproduce the small tutorial instance; no benchmark or private inputs."""
import csv, json
from pathlib import Path
from itertools import product
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
E = np.array([[1,2,5],[1,5,-8],[1,6,3],[2,3,-6],[2,7,4],[3,4,7],[3,8,-2],
 [4,5,9],[4,9,-5],[5,10,4],[6,8,-6],[6,9,3],[7,9,7],[7,10,-5],[8,10,8]])
i,j=E[:,:2].T-1; w=E[:,2]
W=np.zeros((10,10)); W[i,j]=W[j,i]=w
neighbors=[np.flatnonzero(row) for row in W]
def objective(Y):
    return float(w@(1-np.einsum("ij,ij->i",Y[i],Y[j]))/2)
def eva(p,tol=1e-3,displacement=False):
    rng=np.random.default_rng(2026)
    Y=rng.random((10,p)); Y/=np.linalg.norm(Y,axis=1)[:,None]
    history=[Y.copy()]
    for k in range(10000):
        angles=[]; delta=0.
        for a,b in enumerate(neighbors):
            h=W[a,b]@Y[b]; new=-h/np.linalg.norm(h)
            angles.append(np.arccos(np.clip(Y[a]@new,-1,1)))
            delta=max(delta,np.linalg.norm(Y[a]-new)); Y[a]=new
        history.append(Y.copy())
        if (delta if displacement else max(angles))<tol: break
    else: raise RuntimeError("EVA did not converge")
    assert np.allclose(np.linalg.norm(Y,axis=1),1)
    assert min(np.diff([objective(s) for s in history]))>=-1e-10
    return Y,history
labels=np.array([(1,)+x for x in product([-1,1],repeat=9)])
cuts=(labels[:,i]!=labels[:,j])@w
assert cuts.max()==36 and (cuts==36).sum()==2
data={"edge_list":E.tolist(),"exact_cut":36,"optimal_partitions":labels[cuts==36].tolist(),"ranks":[]}
records=[]
for p in [2,3,4,5]:
    Y,history=eva(p)
    data["ranks"].append(dict(p=p,passes=len(history)-1,objective=objective(Y),
        singular_values=np.linalg.svd(Y,compute_uv=False).tolist()))
    for k,s in enumerate(history):
        sv=np.linalg.svd(s,compute_uv=False)
        records.append(dict(p=p,pass_no=k,objective=objective(s),
            **{f"sigma_{a+1}":float(sv[a]) if a<len(sv) else "" for a in range(5)}))
Y,history=eva(2,1e-12,True)
M=W+np.diag(np.linalg.norm(W@Y,axis=1)); eig=np.linalg.eigvalsh(M)
shift=max(0.,-eig[0])+1e-8
upper=w.sum()/2+(np.trace(M)+len(W)*shift)/4
data["dual_check"]=dict(passes=len(history)-1,lower=objective(Y),upper=float(upper),
    eigenvalues=eig.tolist(),shift=float(shift),residual=float(np.linalg.norm(M@Y)))
assert 0<=upper-objective(Y)<1e-6
assert eig[2]>1 and max(abs(eig[:2]))<1e-9
(HERE/"numerical_results.json").write_text(json.dumps(data,indent=2)+"\n")
with (HERE/"trajectories.csv").open("w",newline="") as f:
    out=csv.DictWriter(f,fieldnames=list(records[0]));out.writeheader();out.writerows(records)
rr=[x for x in records if x["p"]==3]
plt.rcParams.update({"font.family":"serif","font.size":10,"axes.spines.top":False,"axes.spines.right":False})
fig,ax=plt.subplots(1,2,figsize=(7.4,2.65),layout="constrained")
k=[x["pass_no"] for x in rr]
ax[0].plot(k,[x["objective"] for x in rr],color="#35658c",lw=1.8)
ax[0].axhline(36,ls=":",color=".4",label="Exact discrete optimum")
ax[0].set(xlabel="EVA pass",ylabel="Relaxed objective");ax[0].legend(fontsize=8)
for a,color in enumerate(["#35658c","#32805c","#b65463"],1):
    ax[1].semilogy(k,[x[f"sigma_{a}"] for x in rr],color=color,label=rf"$\sigma_{a}$",lw=1.8)
ax[1].set(xlabel="EVA pass",ylabel="Singular value");ax[1].legend(fontsize=8)
for a in ax:a.grid(alpha=.18);a.axvline(3,color=".5",ls="--",lw=.8)
fig.savefig(HERE/"rank_diagnostics.pdf");plt.close(fig)
print(json.dumps(data["dual_check"],indent=2))
