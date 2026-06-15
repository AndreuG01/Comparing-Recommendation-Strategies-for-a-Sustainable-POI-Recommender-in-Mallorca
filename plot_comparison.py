from __future__ import annotations

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

POIS = {p["id"]: p for p in json.load(open("pois.json", encoding="utf-8"))["pois"]}
STRATEGIES = {
    "Popularity": ("recommendations_popularity.csv", "#d73027"),
    "Interests": ("recommendations_interests.csv", "#fc8d59"),
    "Sustainable": ("recommendations_sustainable.csv", "#2ca25f"),
}


def main() -> None:
    os.makedirs("figures", exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

    # (a) sorted load distribution
    for name, (path, color) in STRATEGIES.items():
        counts = pd.read_csv(path)["poi_id"].value_counts()
        loads = np.zeros(len(POIS))
        loads[:len(counts)] = sorted(counts.values, reverse=True)
        ax1.plot(range(1, len(loads) + 1), loads, marker="o", ms=3, color=color, label=name)
    ax1.set_xlabel("POI rank (most- to least-recommended)")
    ax1.set_ylabel("number of recommendations")
    ax1.set_title("(a) Recommendation load per POI\n(flatter = more even tourist distribution)", fontweight="bold")
    ax1.legend()
    ax1.grid(True, ls=":", alpha=0.5)

    # (b) movement Popularity -> Sustainable
    pop = pd.read_csv(STRATEGIES["Popularity"][0])["poi_id"].value_counts()
    sus = pd.read_csv(STRATEGIES["Sustainable"][0])["poi_id"].value_counts()
    ids = sorted(POIS)
    change = pd.Series({i: int(sus.get(i, 0)) - int(pop.get(i, 0)) for i in ids})
    extremes = pd.concat([change.nsmallest(6), change.nlargest(6)]).sort_values()
    names = [POIS[i]["name"].split("(")[0].strip()[:22] for i in extremes.index]
    colors = ["#d73027" if v < 0 else "#2ca25f" for v in extremes.values]
    ax2.barh(names, extremes.values, color=colors)
    ax2.axvline(0, color="#333", lw=0.8)
    ax2.set_xlabel("change in recommendations (Sustainable - Popularity)")
    ax2.set_title("(b) Tourist movement: relieved icons (red)\nvs. boosted under-visited POIs (green)", fontweight="bold")
    ax2.grid(True, axis="x", ls=":", alpha=0.5)

    fig.tight_layout()
    out = "figures/recommender_comparison.png"
    fig.savefig(out, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
