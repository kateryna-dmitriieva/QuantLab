"""Visualise the declared availability example and measured violation counts."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from temporal_study import HERE


def plot(summary_path:Path,output:Path):
    summary=json.loads(summary_path.read_text())
    navy,teal,red,gray="#163447","#147d83","#b94c49","#546573"
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,
        "text.color":navy,"axes.spines.top":False,"axes.spines.right":False,
        "axes.spines.left":False,"axes.spines.bottom":False})
    fig=plt.figure(figsize=(11.7,7.4),facecolor="white")
    gs=fig.add_gridspec(2,1,height_ratios=[1,1.8],left=.22,right=.94,top=.81,bottom=.15,hspace=.74)
    fig.text(.055,.94,"Temporal integrity | when is a bar actually knowable?",fontsize=19,fontweight="bold")
    fig.text(.055,.895,"PUB-003  •  Fictional minute observations  •  Assumed 30-second post-close latency",fontsize=10.4,color=gray)
    ax=fig.add_subplot(gs[0])
    ax.set_title("One synthetic bar: opening label is not availability",loc="left",fontweight="bold",pad=16)
    ax.set_xlim(-5,135);ax.set_ylim(-.6,.7);ax.axis("off")
    ax.hlines(0,0,120,color="#b8c5cc",linewidth=2)
    ax.hlines(0,0,60,color=teal,linewidth=13)
    for x,label,desc,color,y in [(0,"09:00","Bar opens",teal,.22),(60,"09:01","Bar closes",red,.22),
                                (90,"09:01:30","Available",teal,-.24),(120,"09:02","Decision",teal,.22)]:
        ax.scatter(x,0,s=70,color=color,zorder=3)
        ax.text(x,y,label,ha="center",va="center",fontweight="bold",color=color)
        ax.text(x,y+(.18 if y>0 else -.18),desc,ha="center",va="center",fontsize=9.8,color=gray)
    ax.text(72,.64,"09:01 decision cannot use this close",ha="center",fontsize=11,color=red)
    bx=fig.add_subplot(gs[1])
    bx.set_title("Future-information violations per 240 decision keys",loc="left",fontweight="bold",pad=14)
    groups=[("clean",1,"Clean | latest"),("clean",3,"Clean | 3-bar mean"),
            ("challenge",1,"Challenge | latest"),("challenge",3,"Challenge | 3-bar mean")]
    for y,(fixture,width,label) in zip(range(3,-1,-1),groups):
        n=summary["bar_experiment"][fixture][f"naive_{width}"]["violations"]
        c=summary["bar_experiment"][fixture][f"causal_{width}"]["violations"]
        bx.barh(y,n,height=.48,color=red)
        bx.text(n+4,y,f"{n}",va="center",fontweight="bold",color=red)
        if c==0:
            bx.scatter(0,y,s=45,color=teal,zorder=3)
        else:
            bx.barh(y,c,height=.20,color=teal)
        bx.text(264,y,f"Causal: {c}",va="center",fontweight="bold",color=teal)
    bx.axvline(240,ls="--",lw=1,color="#a4b4bf")
    bx.set_xlim(-2,322);bx.set_ylim(-.6,3.8)
    bx.set_yticks(range(3,-1,-1),[g[2] for g in groups])
    bx.set_xticks([0,60,120,180,240]);bx.tick_params(length=0)
    bx.set_xlabel("Violating feature evaluations (naive in red)",color=gray,labelpad=9)
    fig.text(.055,.065,"Causal evaluations can be absent when prior history or required quality-approved inputs are missing.",fontsize=10,color=gray)
    fig.text(.055,.036,"Designed synthetic fixtures; counts describe these feature evaluations only, not market leak rates.",fontsize=9.7,color=gray)
    output.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(output,dpi=160,facecolor="white",metadata={"Software":"QuantLab PUB-003"})
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--summary",type=Path,default=HERE/"results/summary.json")
    p.add_argument("--output",type=Path,default=HERE/"figures/temporal_integrity.png")
    a=p.parse_args()
    plot(a.summary,a.output)


if __name__=="__main__":
    main()
