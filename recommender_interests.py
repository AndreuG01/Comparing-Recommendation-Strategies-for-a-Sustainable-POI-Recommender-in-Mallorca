from __future__ import annotations

import argparse
import csv
import json

import numpy as np
import pandas as pd

from generate_pois import INTEREST_KEYS
from recommender_popularity import TOP_K, feasible_pois

# how much the tourist outdoor preference (vs if the poi is indoor/outdoor) contributes (0 = purely interests)
DEFAULT_OUTDOOR_WEIGHT = 0.20

_IO_SCORE = {"indoor": 0.0, "mixed": 0.5, "outdoor": 1.0}


def tourist_interest_vector(tourist: pd.Series) -> np.ndarray:
    return np.array([tourist[f"interest_{k}"] for k in INTEREST_KEYS], dtype=float)



def poi_interest_vector(poi: dict) -> np.ndarray:
    return np.array([poi["interests"][k] for k in INTEREST_KEYS], dtype=float)


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0



def interest_score(tourist: pd.Series, poi: dict, outdoor_weight: float) -> float:
    sim = cosine(tourist_interest_vector(tourist), poi_interest_vector(poi))
    
    if outdoor_weight <= 0:
        return sim

    outdoor_align = 1.0 - abs(tourist["outdoor_preference"] - _IO_SCORE[poi["indoor_outdoor"]])
    return (1.0 - outdoor_weight) * sim + outdoor_weight * outdoor_align




def recommend(tourist: pd.Series, pois: list[dict], k: int = TOP_K, outdoor_weight: float = DEFAULT_OUTDOOR_WEIGHT) -> list[tuple[dict, float]]:

    candidates = feasible_pois(tourist, pois)
    scored = [(p, interest_score(tourist, p, outdoor_weight)) for p in candidates]
    scored.sort(key=lambda ps: (-ps[1], ps[0]["crowd_level"]))
    return scored[:k]



def __top_interests(tourist: pd.Series, n: int = 3) -> str:
    vals = {k: tourist[f"interest_{k}"] for k in INTEREST_KEYS}
    top = sorted(vals.items(), key=lambda kv: kv[1], reverse=True)[:n]
    return ", ".join(f"{k.replace('_', ' ')} ({v:.2f})" for k, v in top)



def __print_single(tourist: pd.Series, recs: list[tuple[dict, float]]) -> None:
    print(f"\nTourist #{int(tourist['tourist_id'])}: {tourist['party_type']}, age {int(tourist['age'])}, {tourist['nationality']}, {tourist['season']}")
    print(f"  outdoor pref {tourist['outdoor_preference']:.2f} | top interests: {__top_interests(tourist)}")
    print(f"\n  Top {len(recs)} interest-based candidates:")
    print(f"  {'#':<3}{'match':>6}  {'crowd':>5}  {'visitors/yr':>12}  name")

    for i, (p, s) in enumerate(recs, 1):
        print(f"  {i:<3}{s:>6.3f}  {p['crowd_level']:>5.2f}  {p['annual_visitors']:>12,}  {p['name']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Interests-based personalized POI recommender.")
    parser.add_argument("--pois", default="pois.json")
    parser.add_argument("--tourists", default="tourists.csv")
    parser.add_argument("--tourist-id", type=int, help="show candidates for a single tourist id")
    parser.add_argument("--batch", action="store_true", help="write recommendations for every tourist")
    parser.add_argument("-o", "--output", default="recommendations_interests.csv")
    parser.add_argument("-k", "--top-k", type=int, default=TOP_K)
    parser.add_argument("--outdoor-weight", type=float, default=DEFAULT_OUTDOOR_WEIGHT, help=f"blend of outdoor-preference term (0=pure interests, default {DEFAULT_OUTDOOR_WEIGHT})")
    args = parser.parse_args()

    pois = json.load(open(args.pois, encoding="utf-8"))["pois"]
    tourists = pd.read_csv(args.tourists)

    if args.tourist_id is not None:
        
        row = tourists.loc[tourists["tourist_id"] == args.tourist_id]
        
        if row.empty:
            raise SystemExit(f"tourist_id {args.tourist_id} not found")
        __print_single(row.iloc[0], recommend(row.iloc[0], pois, args.top_k, args.outdoor_weight))
        
        return

    if args.batch:
        with open(args.output, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["tourist_id", "rank", "poi_id", "poi_name", "interest_match", "crowd_level", "annual_visitors", "region"])
            for _, tourist in tourists.iterrows():
                for rank, (p, s) in enumerate(recommend(tourist, pois, args.top_k, args.outdoor_weight), 1):
                    writer.writerow([int(tourist["tourist_id"]), rank, p["id"], p["name"],
                                     round(s, 4), p["crowd_level"], p["annual_visitors"], p["region"]])
        print(f"Wrote recommendations for {len(tourists)} tourists -> {args.output}")

        recs = pd.read_csv(args.output)
       
        print(f"mean interest_match of recommended POIs: {recs['interest_match'].mean():.3f}")
        
        print(f"mean crowd_level of recommended POIs: {recs['crowd_level'].mean():.2f} (popularity baseline was 0.71)")
        print(f"distinct POIs ever recommended: {recs['poi_id'].nunique()} / {len(pois)} (higher = more personalized / better spread)")
        
        top = recs["poi_name"].value_counts().head(5)
        print("most-recommended POIs:")
        
        for name, cnt in top.items():
            print(f"{cnt:>6} x  {name}")
        return

    parser.error("specify --tourist-id N or --batch")


if __name__ == "__main__":
    main()
