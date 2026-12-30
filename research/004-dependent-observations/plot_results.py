"""Render calibration summary as grouped bars with pointwise Wilson intervals."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
MODELS = ["iid","ar1_moderate","ar1_strong","overlap_5"]
LABELS = ["IID", "AR(1)\nρ = 0.5", "AR(1)\nρ = 0.8", "Overlapping\n5-point windows"]
METHODS = [
    ("iid_normal","Naive IID","#C35A40"),
    ("hac_12","HAC 12","#81AFD3"),
    ("hac_24","HAC 24","#275B89"),
    ("cbb_12","CBB 12","#85C4B6"),
    ("cbb_24","CBB 24","#267A6A"),
    ("oracle","Known-DGP oracle","#7D8793"),
]


def make_figure(summary, target):
    with Path(summary).open(newline="") as f:
        rows={(r["dgp"],int(r["n"]),r["method"]):r for r in csv.DictReader(f)}
    if len(rows) != 48:
        raise ValueError("unexpected calibration table")
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,
                         "axes.spines.right":False,"axes.labelcolor":"#243447",
                         "text.color":"#243447","xtick.color":"#243447","ytick.color":"#243447"})
    fig,axes=plt.subplots(1,2,figsize=(14,6.8),sharey=True)
    offsets=(np.arange(len(METHODS))-(len(METHODS)-1)/2)*.128
    x=np.arange(len(MODELS))
    for ax,n in zip(axes,[240,960]):
        for i,(key,label,color) in enumerate(METHODS):
            selected=[rows[(model,n,key)] for model in MODELS]
            y=np.array([float(r["rejection_rate"])*100 for r in selected])
            lo=np.array([float(r["wilson95_low"])*100 for r in selected])
            hi=np.array([float(r["wilson95_high"])*100 for r in selected])
            ax.bar(x+offsets[i],y,width=.116,color=color,label=label,
                   yerr=np.vstack([y-lo,hi-y]),error_kw={"ecolor":"#283746","elinewidth":.8,"capsize":1.8,"capthick":.8},
                   zorder=3)
            if i==0:
                for xi,rate,upper in zip(x+offsets[i],y,hi):
                    ax.text(xi,upper+1.25,f"{rate:.1f}",ha="center",va="bottom",fontsize=9,color="#923C2A",weight="bold")
        ax.axhline(5,color="#29384A",linestyle=(0,(5,3)),linewidth=1.3,zorder=4,label="Nominal 5%")
        ax.set_title(f"n = {n} observations per series",weight="bold",pad=16,fontsize=14)
        ax.set_xticks(x,LABELS)
        ax.set_ylim(0,59)
        ax.set_yticks(range(0,56,5))
        ax.grid(axis="y",color="#DEE5EB",linewidth=.65,zorder=0)
        ax.tick_params(axis="x",length=0,pad=9)
        ax.tick_params(axis="y",length=3,color="#B1BDC9")
    axes[0].set_ylabel("False-rejection rate (%)",weight="medium")
    handles,labels=axes[0].get_legend_handles_labels()
    # axhline may be first in Matplotlib; order methods first and target last.
    lookup=dict(zip(labels,handles))
    ordered=[name for _,name,_ in METHODS]+["Nominal 5%"]
    fig.legend([lookup[name] for name in ordered],ordered,ncol=4,loc="lower center",
               bbox_to_anchor=(.5,.04),frameon=False,fontsize=11,columnspacing=1.7)
    fig.text(.055,.949,"Dependence undermines nominal 5% inference",fontsize=21,weight="bold")
    fig.text(.055,.907,"True null in every simulation; 2,500 independent replicates per cell",fontsize=12,color="#506276")
    fig.text(.055,.012,"Error bars: pointwise 95% Wilson intervals. HAC lag and circular block length fixed before the main run. Synthetic data only.",
             fontsize=9.4,color="#506276")
    fig.subplots_adjust(left=.075,right=.985,top=.81,bottom=.235,wspace=.065)
    target=Path(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(target,dpi=160,bbox_inches=None,facecolor="white",metadata={"Software":"QuantLab PUB-004"})
    plt.close(fig)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary",type=Path,default=ROOT/"results/calibration_summary.csv")
    parser.add_argument("--output",type=Path,default=ROOT/"figures/dependence_calibration.png")
    args=parser.parse_args()
    make_figure(args.summary,args.output)
