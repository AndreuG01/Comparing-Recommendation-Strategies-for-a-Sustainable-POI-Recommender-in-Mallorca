from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

from recommender_sustainable import adequacy, sustainability, static_pillars, gini

POIS = {p["id"]: p for p in json.load(open("pois.json", encoding="utf-8"))["pois"]}
TOURISTS = pd.read_csv("tourists.csv").set_index("tourist_id")
N_POIS = len(POIS)

STRATEGIES = {
    "Popularity": "recommendations_popularity.csv",
    "Interests": "recommendations_interests.csv",
    "Sustainable": "recommendations_sustainable.csv",
}


def dist_metrics(df: pd.DataFrame) -> dict:
    counts = df["poi_id"].value_counts()
    loads = np.zeros(N_POIS)
    loads[:len(counts)] = counts.values
    probs = loads[loads > 0] / loads.sum()
    return {
        "mean_crowd": df["crowd_level"].mean(),
        "distinct": int((loads > 0).sum()),
        "gini": gini(loads),
        "entropy": -(probs * np.log(probs)).sum() / math.log(N_POIS),
    }


def common_satisfaction(df: pd.DataFrame) -> tuple[float, float]:
    """
    Mean adequacy and mean sustainability of recommended POIs, computed with
    the SAME functions for every strategy (so satisfaction is comparable).
    """
    adq, sus = [], []
    for tid, sub in df.groupby("tourist_id"):
        t = TOURISTS.loc[tid]
        for pid in sub["poi_id"]:
            p = POIS[pid]
            adq.append(adequacy(t, p)[0])

            sus.append(sustainability(p, static_pillars(p), 0.0, 1.0)[0])
    return float(np.mean(adq)), float(np.mean(sus))


def intra_list_diversity(df: pd.DataFrame) -> float:
    """
    Average number of distinct POI categories within a tourist's top-k list.
    """
    categories = df.assign(cat=df["poi_id"].map(lambda i: POIS[i]["category"]))
    return categories.groupby("tourist_id")["cat"].nunique().mean()


def main() -> None:
    frames = {k: pd.read_csv(v) for k, v in STRATEGIES.items()}

    print("=== Quality / diversity / distribution ===")
    print(f"{'strategy':<13}{'crowd':>7}{'distinct':>9}{'gini':>7}{'entropy':>9} {'cat_div':>9}{'adequacy':>10}{'sustain':>9}")
    rows = {}
    for name, df in frames.items():
        m = dist_metrics(df)
        adq, sus = common_satisfaction(df)
        cdiv = intra_list_diversity(df)
        rows[name] = {**m, "cat_div": cdiv, "adequacy": adq, "sustain": sus}
        print(f"{name:<13}{m['mean_crowd']:>7.2f}{m['distinct']:>9d}{m['gini']:>7.3f} {m['entropy']:>9.3f}{cdiv:>9.2f}{adq:>10.3f}{sus:>9.3f}")

    print("\n=== Inter-strategy recommendation overlap (mean Jaccard over tourists) ===")
    def sets(df):
        return {tid: set(sub["poi_id"]) for tid, sub in df.groupby("tourist_id")}
    S = {k: sets(v) for k, v in frames.items()}
    names = list(frames)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = S[names[i]], S[names[j]]
            jac = np.mean([len(a[t] & b[t]) / len(a[t] | b[t]) for t in a])
            print(f"{names[i]:<12} vs {names[j]:<12}: {jac:.3f}")

    print("\n=== Tourist movement: Popularity -> Sustainable (per-POI net change) ===")
    pop = frames["Popularity"]["poi_id"].value_counts()
    sus = frames["Sustainable"]["poi_id"].value_counts()
    allids = sorted(POIS)
    delta = pd.DataFrame({
        "poi": [POIS[i]["name"] for i in allids],
        "crowd": [POIS[i]["crowd_level"] for i in allids],
        "popularity": [int(pop.get(i, 0)) for i in allids],
        "sustainable": [int(sus.get(i, 0)) for i in allids],
    })
    delta["change"] = delta["sustainable"] - delta["popularity"]
    moved = delta["change"].abs().sum() / 2
    print(f"total recommendations redistributed: {int(moved):,} ({100*moved/len(frames['Popularity']):.1f}% of all recommendations)")
    print("biggest LOSERS (crowded icons shed by the sustainable recommender):")
    for _, r in delta.sort_values("change").head(6).iterrows():
        print(f"\t{r['change']:>+7d}  (crowd {r['crowd']:.2f})  {r['poi']}")
    print("biggest GAINERS (under-visited POIs that absorb the redirected demand):")
    for _, r in delta.sort_values("change", ascending=False).head(6).iterrows():
        print(f"\t{r['change']:>+7d}  (crowd {r['crowd']:.2f})  {r['poi']}")


if __name__ == "__main__":
    main()
