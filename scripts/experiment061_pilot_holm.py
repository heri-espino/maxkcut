"""E061 exploratory graph-level Wilcoxon/Holm extension; no optimization."""
import csv,json,itertools
from fractions import Fraction
from pathlib import Path
import argparse
from plot_three_benchmark_dashboard import ROOT, G, GRAPHS, NAMES, METHODS, BESTS, load_biq_pilot, digest, read_json
from plot_wilcoxon_holm import plot

def exact(d):
    d=[x for x in d if x]
    if not d: return 0,0,1.,0.
    ranks=[sum(abs(y)<abs(x) for y in d)*2+sum(abs(y)==abs(x) for y in d)+1 for x in d]
    total=sum(ranks); pos=sum(r for r,x in zip(ranks,d) if x>0)
    p=sum(abs(sum(s*r for s,r in zip(signs,ranks)))>=abs(2*pos-total)
          for signs in itertools.product((-1,1),repeat=len(d)))/2**len(d)
    return pos/2,(total-pos)/2,p,(2*pos-total)/total

def main(folder):
    _,_,receipt=load_biq_pilot(folder)
    m=read_json(folder/'manifest.json')
    records={(r['graph'],int(r['start']),r['method']):r for r in m['records']}
    q=[[sum(Fraction(str(records[g,s,h]['best_cut'])) for s in (0,1))*50/Fraction(str(BESTS[g])) for h in METHODS] for g in GRAPHS]
    old=ROOT/'results/experiment059-wilcoxon/pairwise.csv'
    assert digest(old)==read_json(old.parent/'holm-figure.json')['source_sha256']
    with old.open(newline='') as f: rows=list(csv.DictReader(f))
    assert len(rows)==30
    new=[]
    for i,j in itertools.combinations(range(6),2):
        d=[round(row[j]-row[i],10) for row in q]
        wp,wm,p,e=exact(d)
        w=sum(x>0 for x in d); l=sum(x<0 for x in d)
        new.append(dict(cohort='Biq Mac',A=NAMES[i],B=NAMES[j],n=3,nonzero=w+l,Wplus=wp,Wminus=wm,p_raw=p,rank_biserial=e,mean_difference_pp=float(sum(d)/3),median_difference_pp=float(sorted(d)[1]),wins=w,ties=3-w-l,losses=l))
    running=0
    for k,row in enumerate(sorted(new,key=lambda r:r['p_raw'])):
        running=max(running,min(1.,(15-k)*row['p_raw']))
        row.update(p_holm=running,reject_0_05=running<=.05)
    assert exact([1,2,3])[2]==.25 and exact([0,0,0])[2]==1
    assert all(r['p_raw']>=.25 and r['p_holm']==1 for r in new)
    out=ROOT/'results/experiment061-biqmac/paper-dashboard'
    out.mkdir(parents=True,exist_ok=True)
    with (out/'pairwise-three-cohorts.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows+new)
    with (out/'biqmac-graphwise.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['graph',*NAMES]);w.writerows([[g,*map(float,row)] for g,row in zip(GRAPHS,q)])
    fig=plot(out/'pairwise-three-cohorts.csv',ROOT/'papers/applied-soft-computing/figures/wilcoxon-holm-three-cohorts')
    fig.update(original_pairwise_sha256=digest(old),pilot_manifest_sha256=receipt['manifest_sha256'],pilot_path_hashes=receipt['compact_sha256'],independent_units='graphs',normalization='pilot observed best per graph',zero_policy='discard after 10-decimal pp rounding')
    (out/'holm-three-cohorts.json').write_text(json.dumps(fig,indent=2)+'\n')
    print('PASS 45 comparisons; Biq Mac 0/15 significant, all adjusted p=1')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--pilot',type=Path,required=True);main(p.parse_args().pilot)
