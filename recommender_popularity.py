from __future__ import annotations

import argparse
import csv
import json

import pandas as pd

TOP_K = 10                    
MIN_K = 5                      

def _fee_value(poi: dict) -> float:
    fee = poi["entrance_fee_eur"]
    if fee == "varies":
        return 25.0   # assumed entrance fee
    return float(fee)


def is_feasible(tourist: pd.Series, poi: dict, *, use_season: bool = True) -> bool:

    if _fee_value(poi) > 0.5 * tourist["budget_eur_per_day"]:
        return False

    
    if tourist["mobility_mode"] != "rental_car" and not poi["public_transport_accessible"]:
        return False

    if tourist["accessibility_needs"] and (
        not poi["wheelchair_accessible"] or poi["physical_effort"] > 0.4
    ):
        return False

    max_effort = min(1.0, max(0.2, tourist["walking_tolerance_km"] / 10.0))
    if poi["physical_effort"] > max_effort:
        return False

    if tourist["travels_with_kids"] and poi["kid_friendly"] < 0.35:
        return False

    if use_season and tourist["season"] not in poi["best_seasons"]:
        return False

    return True


def feasible_pois(tourist: pd.Series, pois: list[dict]) -> list[dict]:
    feasible = [p for p in pois if is_feasible(tourist, p, use_season=True)]
    if len(feasible) < MIN_K:
        feasible = [p for p in pois if is_feasible(tourist, p, use_season=False)]
    return feasible




def recommend(tourist: pd.Series, pois: list[dict], k: int = TOP_K) -> list[dict]:
    candidates = feasible_pois(tourist, pois)
    candidates.sort(key=lambda p: (-p["annual_visitors"], p["crowd_level"]))
    return candidates[:k]



def __print_single(tourist: pd.Series, recs: list[dict]) -> None:
    
    print(f"\nTourist #{int(tourist['tourist_id'])}: {tourist['party_type']}, age {int(tourist['age'])}, {tourist['nationality']}, {tourist['season']}")
    print(f"  budget €{tourist['budget_eur_per_day']:.0f}/day | mobility {tourist['mobility_mode']} | walk {tourist['walking_tolerance_km']:.1f} km | kids {bool(tourist['travels_with_kids'])} | accessibility {bool(tourist['accessibility_needs'])}")
    print(f"\n  Top {len(recs)} popularity-based candidates:")
    print(f"  {'#':<3}{'visitors/yr':>12}  {'crowd':>5}  {'fee':>6}  name")
    
    for i, p in enumerate(recs, 1):
        fee = p["entrance_fee_eur"]
        fee_s = "free" if fee == 0 else ("varies" if fee == "varies" else f"€{fee:g}")
        print(f"  {i:<3}{p['annual_visitors']:>12,}  {p['crowd_level']:>5.2f}  {fee_s:>6}  {p['name']}")



def main() -> None:
    parser = argparse.ArgumentParser(description="Popularity-based POI recommender (baseline).")
    parser.add_argument("--pois", default="pois.json", help="POI dataset (default: pois.json)")
    parser.add_argument("--tourists", default="tourists.csv", help="tourist population (default: tourists.csv)")
    parser.add_argument("--tourist-id", type=int, help="show candidates for a single tourist id")
    parser.add_argument("--batch", action="store_true", help="write recommendations for every tourist")
    parser.add_argument("-o", "--output", default="recommendations_popularity.csv", help="output CSV for --batch (default: recommendations_popularity.csv)")
    parser.add_argument("-k", "--top-k", type=int, default=TOP_K, help=f"candidates per tourist (default: {TOP_K})")
    args = parser.parse_args()

    pois = json.load(open(args.pois, encoding="utf-8"))["pois"]
    tourists = pd.read_csv(args.tourists)

    if args.tourist_id is not None:
        row = tourists.loc[tourists["tourist_id"] == args.tourist_id]
        if row.empty:
            raise SystemExit(f"tourist_id {args.tourist_id} not found")
        __print_single(row.iloc[0], recommend(row.iloc[0], pois, args.top_k))
        return

    if args.batch:
        with open(args.output, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["tourist_id", "rank", "poi_id", "poi_name", "annual_visitors", "crowd_level", "region"])
            for _, tourist in tourists.iterrows():
                for rank, p in enumerate(recommend(tourist, pois, args.top_k), 1):
                    writer.writerow([int(tourist["tourist_id"]), rank, p["id"], p["name"], p["annual_visitors"], p["crowd_level"], p["region"]])
        
        n = len(tourists)
        
        print(f"Wrote recommendations for {n} tourists -> {args.output}")
        
        recs = pd.read_csv(args.output)
        avg_crowd = recs["crowd_level"].mean()
        
        print(f"mean crowd_level of recommended POIs: {avg_crowd:.2f} (popularity baseline skews toward crowded sites)")
        
        top = recs["poi_name"].value_counts().head(5)
        
        print("most-recommended POIs:")
        
        for name, cnt in top.items():
            print(f"{cnt:>6} x  {name}")
        return

    parser.error("specify --tourist-id N or --batch")


if __name__ == "__main__":
    main()
