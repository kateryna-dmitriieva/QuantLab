"""Generate two figures from the recorded synthetic results; no new simulation."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parent
MODELS=["iid","ar1_moderate","ar1_strong","overlap_5"]
LABELS=["IID","AR(1)\nρ = 0.5","AR(1)\nρ = 0.8","Overlapping\n5-point windows"]
STYLES={
    "iid_nominal":("Naive IID, nominal","#C35A40","--"),
    "hac24_nominal":("HAC 24, nominal","#9A6E44",":"),
    "iid_calibrated":("IID score, null-calibrated","#275B89","-"),
    "hac24_calibrated":("HAC 24, null-calibrated","#267A6A","-"),
}


def read(path):
    with Path(path).open(newline="") as f: return list(csv.DictReader(f))


def style():
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,
        "axes.spines.right":False,"axes.labelcolor":"#243447","text.color":"#243447",
        "xtick.color":"#243447","ytick.color":"#243447"})


def power_figure(results,output):
    rows=read(results/"power_curves.csv")
    fig,axes=plt.subplots(1,2,figsize=(14,6.7),sharey=True)
    for ax,n in zip(axes,[240,960]):
        subset=[r for r in rows if r["dgp"]=="ar1_strong" and int(r["n"])==n]
        for method,(lab,color,ls) in STYLES.items():
            selected=[r for r in subset if r["method"]==method]
            x=[float(r["effect_sd"]) for r in selected]; y=[100*float(r["rejection_rate"]) for r in selected]
            ax.plot(x,y,label=lab,color=color,ls=ls,marker="o" if method.endswith("calibrated") else None,
                    markersize=3,linewidth=2.2,zorder=3)
        oracle=[r for r in subset if r["method"]=="oracle"]
        x=[float(r["effect_sd"]) for r in oracle]
        ax.plot(x,[100*float(r["exact_oracle_power"]) for r in oracle],color="#263341",linewidth=2,
                ls="-.",label="Exact Gaussian oracle",zorder=3)
        ax.scatter(x,[100*float(r["rejection_rate"]) for r in oracle],s=17,facecolor="white",edgecolor="#263341",
                   linewidth=.85,label="Simulated oracle",zorder=4)
        ax.axhline(80,color="#697B8B",ls=(0,(5,3)),linewidth=1,zorder=1,label="80% target")
        ax.axhline(5,color="#9CAAB5",ls=(0,(2,3)),linewidth=1,zorder=1,label="5% nominal null")
        ax.set_title(f"n = {n}",fontsize=15,weight="bold",pad=12)
        ax.set_xlim(-.012,.66); ax.set_ylim(0,103)
        ax.set_xticks(np.arange(0,.61,.1))
        ax.set_yticks(range(0,101,20))
        ax.set_xlabel("Mean shift (marginal SD units)")
        ax.grid(axis="both",color="#DEE5EB",linewidth=.65,zorder=0)
        ax.tick_params(length=3,color="#B1BDC9")
    axes[0].set_ylabel("Rejection probability (%)")
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,ncol=4,loc="lower center",bbox_to_anchor=(.5,.045),frameon=False,
               fontsize=10,columnspacing=1.5)
    fig.text(.055,.949,"Inflated rejection is not evidence of high power",fontsize=21,weight="bold")
    fig.text(.055,.907,"Strong AR(1) dependence (ρ = 0.8); 4,999 calibration and 5,000 separate evaluation series per cell",
             fontsize=12,color="#506276")
    fig.text(.055,.012,"Methods share evaluation noise across shifts. Nominal IID and HAC curves are not size-controlled; exact oracle assumes known covariance.",
             fontsize=9.4,color="#506276")
    fig.subplots_adjust(left=.075,right=.985,top=.81,bottom=.245,wspace=.07)
    fig.savefig(output,dpi=160,facecolor="white",metadata={"Software":"QuantLab PUB-005"})
    plt.close(fig)


def benchmark_figure(results,output):
    diag={(r["dgp"],int(r["n"])):r for r in read(results/"cell_diagnostics.csv")}
    plan={(r["dgp"],r["effect_sd"]):r for r in read(results/"oracle_planning.csv")}
    fig,axes=plt.subplots(1,2,figsize=(14,6.5))
    colors=["#275B89","#85C4B6"]
    x=np.arange(len(MODELS)); width=.32
    for i,n in enumerate([240,960]):
        y=[float(diag[m,n]["oracle_mde"]) for m in MODELS]
        bars=axes[0].bar(x+(i-.5)*width,y,width=width*.92,color=colors[i],label=f"n = {n}",zorder=3)
        for bar,value in zip(bars,y):
            axes[0].text(bar.get_x()+bar.get_width()/2,value+.014,f"{value:.3f}",ha="center",fontsize=10,weight="bold")
    axes[0].set_ylim(0,.63); axes[0].set_ylabel("Exact 80% MDE (marginal SD units)")
    axes[0].set_title("Minimum detectable mean shift",weight="bold",pad=12)
    axes[0].legend(frameon=False,loc="upper left")
    for i,delta in enumerate(["0.100","0.200"]):
        y=[int(plan[m,delta]["minimum_n"]) for m in MODELS]
        bars=axes[1].bar(x+(i-.5)*width,y,width=width*.92,color=colors[i],label=f"Effect = {float(delta):.1f} SD",zorder=3)
        for bar,value in zip(bars,y):
            axes[1].text(bar.get_x()+bar.get_width()/2,value+155,f"{value:,}",ha="center",fontsize=10,weight="bold")
    axes[1].set_ylim(0,8200); axes[1].set_ylabel("Minimum number of observations")
    axes[1].set_title("Exact sample-size requirement",weight="bold",pad=12)
    axes[1].legend(frameon=False,loc="upper left")
    for ax in axes:
        ax.set_xticks(x,LABELS)
        ax.grid(axis="y",color="#DEE5EB",linewidth=.65,zorder=0)
        ax.tick_params(axis="x",length=0,pad=9)
    fig.text(.055,.949,"Dependence increases the evidence required",fontsize=21,weight="bold")
    fig.text(.055,.907,"Analytical Gaussian mean-test benchmark; nominal α = 5%, target power = 80%",
             fontsize=12,color="#506276")
    fig.text(.055,.025,"Exact results depend on the assumed synthetic covariance. These are not empirical market estimates or recommended trading sample sizes.",
             fontsize=9.4,color="#506276")
    fig.subplots_adjust(left=.082,right=.98,top=.81,bottom=.18,wspace=.25)
    fig.savefig(output,dpi=160,facecolor="white",metadata={"Software":"QuantLab PUB-005"})
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results",type=Path,default=ROOT/"results")
    parser.add_argument("--output-dir",type=Path,default=ROOT/"figures")
    args=parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    style()
    power_figure(args.results,args.output_dir/"power_curves.png")
    benchmark_figure(args.results,args.output_dir/"mde_and_sample_size.png")
