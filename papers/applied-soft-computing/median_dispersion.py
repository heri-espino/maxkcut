"""Empirical percentile fans of the 71 graphwise medians (not estimator CIs)."""
import numpy as np
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator
TAILS=(.25,.15,.10,.05)
LEVELS=(50,70,80,90)
ALPHAS=(.055,.11,.18,.28)
YLIM=(84,100)

def bands(graphmed,center,iqr):
    assert graphmed.shape==(6,71,center.shape[1])
    np.testing.assert_allclose(np.median(graphmed,axis=1),center,atol=1e-10,rtol=0)
    b=np.stack([np.quantile(graphmed,[t,1-t],axis=1).transpose(1,0,2) for t in TAILS],axis=1)
    np.testing.assert_allclose(b[:,0],iqr,atol=1e-10,rtol=0)
    assert np.isfinite(b).all() and (b[:,:,0]<=b[:,:,1]).all()
    assert (np.diff(b[:,:,0],axis=1)<=1e-10).all()
    assert (np.diff(b[:,:,1],axis=1)>=-1e-10).all()
    return b

def draw(ax,x,c,b,colors,labels):
    for j in range(3,0,-1):
        a=ALPHAS[3-j]
        for i,color in enumerate(colors):
            ax.fill_between(x,b[i,j,0],b[i,j-1,0],step="post",color=color,alpha=a,linewidth=0)
            ax.fill_between(x,b[i,j-1,1],b[i,j,1],step="post",color=color,alpha=a,linewidth=0)
    for i,color in enumerate(colors):
        ax.fill_between(x,b[i,0,0],b[i,0,1],step="post",color=color,alpha=ALPHAS[-1],linewidth=0)
    for i,name in enumerate(labels):
        line,=ax.step(x,c[i],where="post",color=colors[i],lw=1.45,linestyle="-",marker=None,label=name)
        np.testing.assert_array_equal(line.get_ydata(),c[i])
    ax.set_ylim(*YLIM)
    ax.yaxis.set_major_locator(FixedLocator(range(84,101,2)))
    assert ax.get_ylim()==YLIM

def legend_handles():
    return [Patch(facecolor="#333333",alpha=a,label=l) for l,a in zip(("5–95%","10–90%","15–85%","25–75% (IQR)"),ALPHAS)]

def export_npz(path,x,c,b):
    np.savez_compressed(path,grid=x,median=c,bands=b,tail_probabilities=TAILS,central_levels=LEVELS,ylim=YLIM)
