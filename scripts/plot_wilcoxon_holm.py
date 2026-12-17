"""Plot E059 Holm-adjusted pairwise comparisons; no solver or test reruns."""
from pathlib import Path
from itertools import combinations
import argparse, csv, hashlib, json, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
ROOT = Path(__file__).resolve().parents[1]
NAMES = ['GW', 'KMeansNM', 'HS', 'CHS', 'PHS32', 'PHS96']
COLORS = {'column': '#c5dfeb', 'row': '#f4cda9', 'ns': '#e9e9e9'}

def plot(source, output):
    with source.open(newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) in (30, 45)
    three = len(rows) == 45
    plt.rcParams.update({'font.family':'STIXGeneral', 'font.size':10, 'pdf.fonttype':42})
    fig, axes = plt.subplots(1, 3 if three else 2, figsize=(10.8 if three else 7.4, 3.85))
    fig.subplots_adjust(left=.115, right=.985, top=.80, bottom=.18, wspace=.40)
    counts = {}
    for ax, cohort, title in zip(axes, ['G-set','SNAP','Biq Mac'], ['(a) G-set ($n=71$)', '(b) SNAP/DIMACS10 ($n=14$)', '(c) Biq Mac pilot ($n=3$)']):
        rr = [r for r in rows if r['cohort'] == cohort]
        assert len(rr) == 15
        assert {(r['A'],r['B']) for r in rr} == set(combinations(NAMES,2))
        running = 0.0
        for k,r in enumerate(sorted(rr,key=lambda r:float(r['p_raw']))):
            running=max(running,min(1.,(15-k)*float(r['p_raw'])))
            assert math.isclose(float(r['p_holm']),running,rel_tol=1e-12,abs_tol=0)
        counts[cohort] = 0
        for r in rr:
            i,j = NAMES.index(r['A']),NAMES.index(r['B'])-1
            p,e = float(r['p_holm']),float(r['rank_biserial'])
            significant = p <= .05
            assert significant == (r['reject_0_05'] == 'True')
            counts[cohort] += int(significant)
            assert not significant or e != 0
            category = ('column' if e>0 else 'row') if significant else 'ns'
            ax.add_patch(Rectangle((j-.47,i-.47),.94,.94,facecolor=COLORS[category],edgecolor='white',linewidth=.7))
            if p < .001:
                mantissa,exp=f'{p:.1e}'.split('e')
                label=f'{mantissa}e{int(exp)}'
            else:
                label=f'{p:.4f}' if p<.1 else f'{p:.3g}'
            ax.text(j,i,label,ha='center',va='center',fontsize=8.5,color='#182b35')
        ax.set(xlim=(-.5,4.5),ylim=(4.5,-.5),aspect='equal')
        ax.set_xticks(range(5),NAMES[1:],rotation=38,ha='left',rotation_mode='anchor')
        ax.set_yticks(range(5),NAMES[:-1])
        ax.xaxis.tick_top();ax.tick_params(axis='both',length=0,pad=4,labelsize=9.2)
        for sp in ax.spines.values():sp.set_visible(False)
        ax.text(.5,-.055,f'{counts[cohort]}/15 significant',transform=ax.transAxes,ha='center',va='top',fontsize=10)
        ax.set_title(title,pad=42,fontsize=12)
    assert counts == ({'G-set':14,'SNAP':9,'Biq Mac':0} if three else {'G-set':14,'SNAP':9})
    handles=[Patch(facecolor=COLORS[k],label=l) for k,l in [('column','Column favored'),('row','Row favored'),('ns','Not significant')]]
    fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.012),ncol=3,frameon=False,fontsize=10,handlelength=1.3,columnspacing=1.8)
    output.parent.mkdir(parents=True,exist_ok=True)
    for ext in ['pdf','png']:
        fig.savefig(output.with_suffix('.'+ext),dpi=300)
    plt.close(fig)
    receipt={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'alpha':.05,'significant_counts':counts,'direction':'rank-biserial sign of B-A, with Holm p <= alpha','adjustment':'15 pairs separately per cohort','pdf_sha256':hashlib.sha256(output.with_suffix('.pdf').read_bytes()).hexdigest(),'png_sha256':hashlib.sha256(output.with_suffix('.png').read_bytes()).hexdigest()}
    return receipt

if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=ROOT/'results/experiment059-wilcoxon/pairwise.csv');p.add_argument('--output',type=Path,default=ROOT/'papers/applied-soft-computing/figures/wilcoxon-holm');p.add_argument('--receipt',type=Path);a=p.parse_args()
    receipt=plot(a.input,a.output)
    if a.receipt:a.receipt.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
