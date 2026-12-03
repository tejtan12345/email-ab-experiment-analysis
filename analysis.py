import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

CONTROL = "No E-Mail"
TREATMENTS = ("Mens E-Mail", "Womens E-Mail")
OUTCOMES = ("conversion", "visit", "spend")


def holm(pvalues):
    p = np.asarray(pvalues)
    order = np.argsort(p)
    adjusted = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(len(p),0,-1)))
    result = np.empty(len(p))
    result[order] = adjusted
    return result


def validate(frame):
    mandatory = {"segment","conversion","visit","spend","history","recency","channel"}
    if not mandatory <= set(frame):
        raise ValueError(f"Missing columns: {mandatory-set(frame)}")
    if frame[list(mandatory)].isna().any().any():
        raise ValueError("Unexpected missing experiment values")
    if (not frame["conversion"].isin([0,1]).all() or not frame["visit"].isin([0,1]).all()
        or (frame["spend"] < 0).any() or (frame["conversion"] > frame["visit"]).any()):
        raise ValueError("Invalid outcome")
    if frame["segment"].value_counts().index.size != 3 or set(frame["segment"]) != {CONTROL,*TREATMENTS}:
        raise ValueError("Expected the three original randomized groups")


def effect(treatment, control, metric):
    a, b = np.asarray(treatment,dtype=float), np.asarray(control,dtype=float)
    if min(len(a),len(b)) < 2:
        raise ValueError("Both groups require at least two observations")
    diff = a.mean()-b.mean()
    va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    se = np.sqrt(va+vb)
    if metric == "spend":
        # Welch inference on average spend per assigned customer, including zeros.
        df = (va+vb)**2/(va**2/(len(a)-1)+vb**2/(len(b)-1)) if se else np.inf
        critical = stats.t.ppf(.975,df)
        p = 2*stats.t.sf(abs(diff/se),df) if se else float(diff==0)
    else:
        pooled = (a.sum()+b.sum())/(len(a)+len(b))
        null_se = np.sqrt(pooled*(1-pooled)*(1/len(a)+1/len(b)))
        p = 2*stats.norm.sf(abs(diff/null_se)) if null_se else float(diff==0)
        critical = stats.norm.ppf(.975)
    return dict(treatment_n=len(a),control_n=len(b),treatment_mean=float(a.mean()),
                control_mean=float(b.mean()),difference=float(diff),
                ci95=[float(diff-critical*se),float(diff+critical*se)],p_value=float(p),
                relative_lift=float(diff/b.mean()) if b.mean() else None)


def run(frame, output):
    validate(frame)
    output.mkdir(parents=True,exist_ok=True)
    groups = {name:part for name,part in frame.groupby("segment")}
    counts = [len(groups[g]) for g in (CONTROL,*TREATMENTS)]
    allocation = stats.chisquare(counts)
    comparisons = []
    for treatment in TREATMENTS:
        for metric in OUTCOMES:
            comparisons.append({"treatment":treatment,"metric":metric,
                                **effect(groups[treatment][metric],groups[CONTROL][metric],metric)})
    for row, p in zip(comparisons,holm([row["p_value"] for row in comparisons])):
        row["holm_p"] = float(p)
        row["reject_at_05"] = bool(p < .05)
    direct = [{"metric":metric, **effect(groups[TREATMENTS[0]][metric],
                                         groups[TREATMENTS[1]][metric], metric)}
              for metric in OUTCOMES]
    for row, p in zip(direct, holm([row["p_value"] for row in direct])):
        row["holm_p_exploratory"] = float(p)
    # Exploratory heterogeneity across baseline customer acquisition channels.
    segments = []
    for channel, part in frame.groupby("channel"):
        for treatment in TREATMENTS:
            a = part.loc[part.segment==treatment,"conversion"]
            b = part.loc[part.segment==CONTROL,"conversion"]
            segments.append({"channel":str(channel),"treatment":treatment,**effect(a,b,"conversion")})
    for row,p in zip(segments,holm([row["p_value"] for row in segments])):
        row["holm_p_exploratory"] = float(p)
    baseline = groups[CONTROL]
    balance = {}
    for treatment in TREATMENTS:
        balance[treatment] = {}
        for col in ("history","recency"):
            a,b = groups[treatment][col], baseline[col]
            denom = np.sqrt((a.var()+b.var())/2)
            balance[treatment][col] = float((a.mean()-b.mean())/denom) if denom else 0
    conversion = baseline["conversion"].mean()
    n = min(counts)
    mde = (stats.norm.ppf(1-.05/(2*6)) + stats.norm.ppf(.8))*np.sqrt(2*conversion*(1-conversion)/n)
    fig, axes = plt.subplots(1,2,figsize=(10,4),layout="constrained")
    groupnames = ["Control","Men's email","Women's email"]
    for ax,metric in zip(axes,("visit","conversion")):
        values = [groups[group][metric].mean()*100 for group in (CONTROL,*TREATMENTS)]
        ax.bar(groupnames,values,color=["#9aa5b1","#315e9b","#168577"])
        ax.tick_params(axis="x",labelrotation=10)
        ax.set(title=f"{metric.capitalize()} rate",ylabel="Percent of assigned customers")
    fig.savefig(output/"group_rates.svg",metadata={"Date":None})
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7,3.3),layout="constrained")
    rows = [row for row in comparisons if row["metric"]=="conversion"]
    means = np.array([row["difference"] for row in rows])*100
    cis = np.array([row["ci95"] for row in rows])*100
    ax.errorbar(means,["Men's email","Women's email"],xerr=np.array([means-cis[:,0],cis[:,1]-means]),
                fmt="o",color="#315e9b",capsize=4)
    ax.axvline(0,color="#777777",linestyle="--")
    ax.set(title="Conversion effect vs no email",xlabel="Percentage points (unadjusted 95% CI)")
    fig.savefig(output/"conversion_effects.svg",metadata={"Date":None})
    plt.close(fig)
    fig, axes = plt.subplots(1,2,figsize=(9,3.6),layout="constrained")
    for name, label in zip((CONTROL,*TREATMENTS),groupnames):
        data = groups[name]
        axes[0].hist(data["history"],bins=np.linspace(0,1000,26),histtype="step",
                     density=True,label=label)
        positive = data.loc[data["spend"]>0,"spend"]
        axes[1].hist(positive,bins=np.linspace(0,300,25),histtype="step",
                     density=True,label=label)
    axes[0].set(title="Pre-experiment spend",xlabel="Historical spend",ylabel="Density")
    axes[1].set(title="Positive post-test spend",xlabel="Spend (zeros omitted for display)",ylabel="Density")
    axes[0].legend(fontsize=8)
    fig.savefig(output/"spend_distributions.svg",metadata={"Date":None})
    plt.close(fig)
    group_summary = {g:{"customers":len(part),"visits":int(part.visit.sum()),
                        "conversions":int(part.conversion.sum()),"total_spend":float(part.spend.sum()),
                        "positive_spend_share":float((part.spend>0).mean()),
                        "channel_counts":part.channel.value_counts().to_dict()}
                     for g,part in groups.items()}
    return dict(rows=len(frame),missing={k:int(v) for k,v in frame.isna().sum().items()},
                identical_rows=int(frame.duplicated().sum()),
                group_counts=dict(zip((CONTROL,*TREATMENTS),counts)),
                group_summary=group_summary,
                sample_ratio_mismatch_p=float(allocation.pvalue),covariate_standardized_differences=balance,
                primary_outcome="conversion",comparisons=comparisons,
                exploratory_direct_mens_vs_womens=direct,
                exploratory_channel_effects=segments,
                planning_conversion_mde_80pct_in_absolute_probability=float(mde))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv",type=Path)
    parser.add_argument("--output",type=Path,default=Path("reports"))
    args = parser.parse_args()
    frame = pd.read_csv(args.csv)
    frame.columns = [name.strip().lower() for name in frame.columns]
    report = run(frame,args.output)
    (args.output/"results.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
