"""
uv run recommender_sustainable.py --tourist-id 1
"""


from __future__ import annotations

import argparse
import csv
import json
import math

import numpy as np
import pandas as pd

from generate_pois import INTEREST_KEYS
from recommender_popularity import TOP_K, feasible_pois, _fee_value
from recommender_interests import (cosine, poi_interest_vector, tourist_interest_vector, _IO_SCORE)


SUST_WEIGHT_MIN, SUST_WEIGHT_MAX = 0.25, 0.70  

# adequacy sub-weights
W_GENERAL, W_TRIP = 0.60, 0.40
WP_INTEREST, WP_OUTDOOR, WP_BUDGET, WP_CROWD = 0.50, 0.15, 0.20, 0.15  
WT_SEASON, WT_KID, WT_COMFORT = 0.40, 0.30, 0.30                     

W_ENV, W_CULT, W_SOC, W_ECON = 0.25, 0.15, 0.40, 0.20

SOC_INTRINSIC, SOC_CONGESTION = 0.25, 0.75    
CONGESTION_POWER = 2.0                         

CULTURAL_VALUE = {
    "cathedral": 1.00, "monument": 0.90, "archaeological": 0.90, "religious": 0.85,
    "sanctuary": 0.80, "museum": 0.80, "castle": 0.80, "village": 0.70,
    "market": 0.60, "wine": 0.60, "attraction": 0.40, "garden": 0.40,
    "cave": 0.35, "mountain": 0.30, "natural_park": 0.25, "natural_gorge": 0.25,
    "viewpoint": 0.20, "beach": 0.15,
}

# We give more weight to regions where there is not so much tourists.
REGION_ECON = {
    "Palma": 0.30, "Serra de Tramuntana": 0.60, "North": 0.55,
    "East": 0.60, "South": 0.60, "Es Pla / Center": 0.90,
}
LOCAL_SPEND_CATEGORIES = {"village", "wine", "market"} 


def static_pillars(poi: dict) -> dict:
    env = 1.0 - poi["environmental_sensitivity"]             
    cult = CULTURAL_VALUE.get(poi["category"], 0.4)
    econ = REGION_ECON.get(poi["region"], 0.5)
    
    if poi["off_the_beaten_path"]:
        econ += 0.15
    
    if poi["category"] in LOCAL_SPEND_CATEGORIES:
        econ += 0.10
    
    econ = min(1.0, econ)
    return {"env": env, "cult": cult, "econ": econ}


def compute_capacities(pois: list[dict], total_slots: int, slack: float) -> dict:
    
    abs_headroom = np.array([p["annual_visitors"] * (1.0 - p["crowd_level"]) for p in pois])
    share = abs_headroom / abs_headroom.sum()
    return {p["id"]: total_slots * slack * share[i] for i, p in enumerate(pois)}


def adequacy(tourist: pd.Series, poi: dict) -> tuple[float, dict]:

    interest = cosine(tourist_interest_vector(tourist), poi_interest_vector(poi))
    outdoor = 1.0 - abs(tourist["outdoor_preference"] - _IO_SCORE[poi["indoor_outdoor"]])
    fee = _fee_value(poi)

    budget = 1.0 if fee == 0 else max(0.0, 1.0 - fee / (0.5 * tourist["budget_eur_per_day"]))
    crowd_taste = 1.0 - tourist["crowd_aversion"] * poi["crowd_level"] 
    general = (WP_INTEREST * interest + WP_OUTDOOR * outdoor + WP_BUDGET * budget + WP_CROWD * crowd_taste)
    
    season = 1.0 if tourist["season"] in poi["best_seasons"] else 0.4
    kid = poi["kid_friendly"] if tourist["travels_with_kids"] else 1.0
    comfort = max(0.0, 1.0 - poi["physical_effort"] * (1.0 - tourist["physical_fitness"]))
    trip = WT_SEASON * season + WT_KID * kid + WT_COMFORT * comfort

    score = W_GENERAL * general + W_TRIP * trip
    return score, {"interest": interest, "general_pref": general, "trip_char": trip}



def congestion_utility(load: float, capacity: float) -> float:
    return 1.0 / (1.0 + (load / capacity) ** CONGESTION_POWER)


def sustainability(poi: dict, static: dict, load: float, capacity: float) -> tuple[float, dict]:
    congestion = congestion_utility(load, capacity)
    social = SOC_INTRINSIC * (1.0 - poi["crowd_level"]) + SOC_CONGESTION * congestion
    score = W_ENV * static["env"] + W_CULT * static["cult"] + W_SOC * social + W_ECON * static["econ"]
    
    return score, {
                    "env": static["env"],
                    "cult": static["cult"],
                    "social": social,
                    "econ": static["econ"],
                    "congestion": congestion
                }



def sust_weight(tourist: pd.Series) -> float:
    return SUST_WEIGHT_MIN + (SUST_WEIGHT_MAX - SUST_WEIGHT_MIN) * tourist["sustainability_sensitivity"]


def score_poi(tourist: pd.Series, poi: dict, static: dict, load: float, capacity: float, w_sust: float) -> tuple[float, dict]:
    adeq, adeq_b = adequacy(tourist, poi)
    sust, sust_b = sustainability(poi, static, load, capacity)
    final = (1.0 - w_sust) * adeq + w_sust * sust
    
    return final, {"adequacy": adeq, "sustainability": sust, **adeq_b, **sust_b}


def allocate(tourists: pd.DataFrame, pois: list[dict], k: int, slack: float):

    total_slots = len(tourists) * k
    capacity = compute_capacities(pois, total_slots, slack)
    statics = {p["id"]: static_pillars(p) for p in pois}
    loads = {p["id"]: 0 for p in pois}

    recommendations: dict[int, list] = {}
    for _, tourist in tourists.iterrows():
        w_sust = sust_weight(tourist)
        scored = []
        
        for p in feasible_pois(tourist, pois):
            s, b = score_poi(tourist, p, statics[p["id"]], loads[p["id"]], capacity[p["id"]], w_sust)
            scored.append((p, s, b))
        scored.sort(key=lambda x: -x[1])
        top = scored[:k]
        
        for p, _, _ in top:
            loads[p["id"]] += 1
        recommendations[int(tourist["tourist_id"])] = top
    
    return recommendations, loads, capacity


def gini(values: np.ndarray) -> float:
    x = np.sort(np.asarray(values, dtype=float))
    n = len(x)
    
    if n == 0 or x.sum() == 0:
        return 0.0
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def distribution_metrics(poi_ids: list[int], crowd_levels: list[float], n_pois: int) -> dict:
    
    counts = pd.Series(poi_ids).value_counts()
    loads = np.zeros(n_pois)
    loads[:len(counts)] = counts.values
    probs = loads[loads > 0] / loads.sum()
    entropy = -(probs * np.log(probs)).sum() / math.log(n_pois) 
    
    return {
        "mean_crowd": float(np.mean(crowd_levels)),
        "distinct_pois": int((loads > 0).sum()),
        "gini_load": gini(loads),
        "entropy": float(entropy),
    }


def __print_single(tourist: pd.Series, recs: list, capacity: dict) -> None:
    w = sust_weight(tourist)
    
    print(f"\nTourist #{int(tourist['tourist_id'])}: {tourist['party_type']}, age {int(tourist['age'])}, {tourist['nationality']}, {tourist['season']}")
    
    print(f"  budget €{tourist['budget_eur_per_day']:.0f}/day | mobility {tourist['mobility_mode']} | "
          f"sustainability sensitivity {tourist['sustainability_sensitivity']:.2f} "
          f"-> objective weights: adequacy {1-w:.2f} / sustainability {w:.2f}")
    
    print(f"\n  Top {len(recs)} sustainability-aware candidates (after island-wide allocation):")
    
    print(f"  {'#':<3}{'score':>6}{'adeq':>6}{'sust':>6} | {'env':>4}{'cult':>5}{'soc':>5}{'econ':>5} {'cong':>6} | {'crowd':>6}  name")
    
    for i, (p, s, b) in enumerate(recs, 1):
        print(f"  {i:<3}{s:>6.3f}{b['adequacy']:>6.2f}{b['sustainability']:>6.2f} | "
              f"{b['env']:>4.2f}{b['cult']:>5.2f}{b['social']:>5.2f}{b['econ']:>5.2f}{b['congestion']:>6.2f} | "
              f"{p['crowd_level']:>6.2f}  {p['name']}")



def __baseline_metrics(path: str, n_pois: int) -> dict | None:
    try:
        df = pd.read_csv(path)
    except FileNotFoundError:
        return None
    return distribution_metrics(df["poi_id"].tolist(), df["crowd_level"].tolist(), n_pois)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sustainability- & distribution-aware POI recommender.")
    parser.add_argument("--pois", default="pois.json")
    parser.add_argument("--tourists", default="tourists.csv")
    parser.add_argument("--tourist-id", type=int)
    parser.add_argument("--batch", action="store_true")
    parser.add_argument("-o", "--output", default="recommendations_sustainable.csv")
    parser.add_argument("-k", "--top-k", type=int, default=TOP_K)
    parser.add_argument("--slack", type=float, default=1.2, help="capacity headroom multiplier (lower = stricter spreading, default 1.2)")
    args = parser.parse_args()

    pois = json.load(open(args.pois, encoding="utf-8"))["pois"]
    tourists = pd.read_csv(args.tourists)

    recommendations, loads, capacity = allocate(tourists, pois, args.top_k, args.slack)

    if args.tourist_id is not None:
        if args.tourist_id not in recommendations:
            raise SystemExit(f"tourist_id {args.tourist_id} not found")
        row = tourists.loc[tourists["tourist_id"] == args.tourist_id].iloc[0]
        __print_single(row, recommendations[args.tourist_id], capacity)
        return

    if args.batch:
        with open(args.output, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["tourist_id", "rank", "poi_id", "poi_name", "region",
                             "final_score", "adequacy", "sustainability",
                             "env", "cultural", "social", "economic", "congestion",
                             "crowd_level", "annual_visitors"])
            for tid, recs in recommendations.items():
                for rank, (p, s, b) in enumerate(recs, 1):
                    writer.writerow([tid, rank, p["id"], p["name"], p["region"],
                                     round(s, 4), round(b["adequacy"], 4), round(b["sustainability"], 4),
                                     round(b["env"], 3), round(b["cult"], 3), round(b["social"], 3),
                                     round(b["econ"], 3), round(b["congestion"], 3),
                                     p["crowd_level"], p["annual_visitors"]])
        print(f"Wrote recommendations for {len(tourists)} tourists -> {args.output}\n")

        recs = pd.read_csv(args.output)
        n = len(pois)
        sust_m = distribution_metrics(recs["poi_id"].tolist(), recs["crowd_level"].tolist(), n)

        
        rows = [("Sustainable (this)", sust_m,
                 recs["adequacy"].mean(), recs["sustainability"].mean())]
        for label, path in [("Popularity baseline", "recommendations_popularity.csv"), ("Interests-based", "recommendations_interests.csv")]:
            m = __baseline_metrics(path, n)
            if m:
                rows.append((label, m, None, None))

        
        print("  Comparison (lower crowd & Gini = better; higher distinct, entropy = better spread):")
        
        print(f"  {'recommender':<22}{'mean_crowd':>11}{'distinct':>10}{'gini_load':>11}{'entropy':>9}")
        
        for label, m, _, _ in rows:
            print(f"  {label:<22}{m['mean_crowd']:>11.2f}{m['distinct_pois']:>10d}"
                  f"{m['gini_load']:>11.3f}{m['entropy']:>9.3f}")
        
        print(f"\n  Mean user adequacy (satisfaction): {recs['adequacy'].mean():.3f} | "
              f"mean sustainability: {recs['sustainability'].mean():.3f}")


        reg = (recs["region"].value_counts(normalize=True) * 100).round(1)
        
        print("  Regional distribution of recommendations (%):")
        
        for region, pct in reg.items():
            print(f"    {pct:>5} %  {region}")

        occ = sorted(((loads[p["id"]] / capacity[p["id"]], p["name"], loads[p["id"]]) for p in pois),
                     reverse=True)
        
        print("  Highest load/capacity (kept in check by congestion term):")
        
        for ratio, name, load in occ[:5]:
            print(f"    {ratio:>5.2f}  ({load:>5} recs)  {name}")
        return

    
    parser.error("specify --tourist-id N or --batch")


if __name__ == "__main__":
    main()
