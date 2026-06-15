from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, asdict, fields

import numpy as np


NATIONALITIES = {
    "Germany": 0.28,
    "UK": 0.18,
    "Spain": 0.15,   # domestic tourism
    "France": 0.07,
    "Scandinavia": 0.07,
    "Netherlands": 0.05,
    "Italy": 0.05,
    "Ireland": 0.03,
    "Switzerland": 0.03,
    "Other": 0.09,
}

PARTY_TYPES = {
    "solo": 0.12,
    "couple": 0.40,
    "family": 0.30,
    "friends": 0.18,
}

MOBILITY_MODES = ["walking", "public_transport", "bicycle", "rental_car", "tour_bus"]

ACCOMMODATION_TYPES = ["hostel", "apartment", "hotel", "resort", "rural_agrotourism"]
ACCOMMODATION_WEIGHTS = {
    "low": {"hostel": .35, "apartment": .40, "hotel": .20, "resort": .03, "rural_agrotourism": .02},
    "medium": {"hostel": .08, "apartment": .35, "hotel": .40, "resort": .12, "rural_agrotourism": .05},
    "high":   {"hostel": .01, "apartment": .15, "hotel": .34, "resort": .35, "rural_agrotourism": .15},
}

SEASONS = {
    "spring": 0.22,
    "summer": 0.48,
    "autumn": 0.22,
    "winter": 0.08,
}

INTEREST_THEMES = [
    "culture_heritage", # museums, monuments, old towns
    "nature", # Serra de Tramuntana, natural parks, hiking
    "beach_sun", # the classic sun-and-sand product
    "gastronomy", # local food, wine, markets
    "nightlife", # bars, clubs
    "shopping",
    "sports_adventure", # cycling, watersports, climbing
]


@dataclass
class Tourist:
    tourist_id: int

    # Socio-demographics
    age: int
    nationality: str
    party_type: str
    group_size: int
    travels_with_kids: bool
    trip_duration_days: int
    season: str

    # Economic
    budget_eur_per_day: float # daily spend per person, euros
    budget_category: str # low / medium / high (derived from above)
    accommodation_type: str

    # Mobility & physical ability
    mobility_mode: str # primary mode of transport on the island
    walking_tolerance_km: float # max distance willing to walk in one go
    physical_fitness: float # [0, 1], higher = fitter
    accessibility_needs: bool

    # Sustainability & social preference scores ([0, 1])
    crowd_aversion: float # dislike of crowded / overtouristed spots
    sustainability_sensitivity: float # weight given to environmental/social impact
    outdoor_preference: float # indoor (0) <-> outdoor (1) activities
    willingness_to_explore: float # taste for off-the-beaten-path / lesser POIs
    local_authenticity_pref: float # preference for authentic vs touristy options
    pace_preference: float # relaxed (0) <-> packed itinerary (1)

    # Thematic interest scores ([0, 1])
    interest_culture_heritage: float
    interest_nature: float
    interest_beach_sun: float
    interest_gastronomy: float
    interest_nightlife: float
    interest_shopping: float
    interest_sports_adventure: float




def __choice(rng: np.random.Generator, mapping: dict[str, float]) -> str:
    """
    Weighted categorical draw from a {label: weight} mapping.
    """
    labels = list(mapping.keys())
    weights = np.array(list(mapping.values()), dtype=float)
    weights /= weights.sum()
    return str(rng.choice(labels, p=weights))


def __clip01(x: float) -> float:
    return float(min(1.0, max(0.0, x)))


def __beta(rng: np.random.Generator, a: float, b: float) -> float:
    """
    Beta-distributed score in [0, 1]. Mean = a / (a + b).
    """
    return float(rng.beta(a, b))


def sample_tourist(tourist_id: int, rng: np.random.Generator) -> Tourist:
    """
    Sample a single tourist, applying mild inter-feature correlations.
    """

    # Socio-demographics
    nationality = __choice(rng, NATIONALITIES)
    party_type = __choice(rng, PARTY_TYPES)
    season = __choice(rng, SEASONS)

    # Age: between 18 and 80, centred on 40.
    age = int(np.clip(rng.normal(42, 14), 18, 80))

    # Group size depends on the party type.
    if party_type == "solo":
        group_size = 1
    elif party_type == "couple":
        group_size = 2
    elif party_type == "family":
        group_size = int(rng.integers(3, 6)) # 3-5 people
    else: # friends
        group_size = int(rng.integers(2, 7)) # 2-6 people

    travels_with_kids = party_type == "family" and rng.random() < 0.9

    # Trip duration: most stays are 1-2 weeks.
    trip_duration_days = int(np.clip(round(rng.gamma(shape=4.0, scale=2.0)), 1, 30))

    # Economics
    # Daily spend per person (EUR). Log-normal -> right-skewed, always positive.
    budget = float(np.clip(rng.lognormal(mean=np.log(110), sigma=0.5), 25, 600))
    if budget < 80:
        budget_category = "low"
    elif budget < 180:
        budget_category = "medium"
    else:
        budget_category = "high"

    # Accommodation based on budget tier.
    accom_weights = ACCOMMODATION_WEIGHTS[budget_category]
    accommodation_type = __choice(rng, accom_weights)

    # Physical ability
    # Fitness declines with age (with noise)
    fitness = __clip01(rng.normal(1.0 - (age - 18) / 90.0, 0.15))
    physical_fitness = round(fitness, 3)

    # Accessibility needs rise with age and are more likely for low fitness.
    p_access = 0.02 + 0.20 * max(0.0, (age - 60) / 20.0) + 0.10 * (1.0 - fitness)
    accessibility_needs = rng.random() < min(0.5, p_access)

    # Walking tolerance: driven by fitness, reduced by age, kids and accessibility needs.
    base_walk = 1.0 + 9.0 * fitness
    base_walk *= 1.0 - 0.25 * travels_with_kids
    base_walk *= 0.5 if accessibility_needs else 1.0
    walking_tolerance_km = round(float(np.clip(base_walk * rng.normal(1.0, 0.15), 0.3, 15.0)), 2)

    # Sustainability & social preferences
    sustainability_sensitivity = __beta(rng, 2.0, 2.5)
    crowd_aversion = __beta(rng, 2.0, 2.0)
    # Crowd aversion and sustainability tend to move together.
    crowd_aversion = __clip01(0.7 * crowd_aversion + 0.3 * sustainability_sensitivity)

    # Outdoor preference: kids and good weather (summer) push it up a bit.
    outdoor_preference = __clip01(__beta(rng, 2.5, 2.0) + 0.10 * travels_with_kids + (0.05 if season == "summer" else 0.0))

    # Willingness to explore lesser-known POIs: the lever for spreading tourists.
    # Boosted by sustainability sensitivity and crowd aversion.
    willingness_to_explore = __clip01(0.5 * __beta(rng, 2.0, 2.0) + 0.30 * sustainability_sensitivity + 0.20 * crowd_aversion - 0.10 * travels_with_kids)

    local_authenticity_pref = __clip01(0.6 * __beta(rng, 2.0, 2.0) + 0.4 * sustainability_sensitivity)

    # Pace: families and older tourists prefer a more relaxed itinerary.
    pace_preference = __clip01(__beta(rng, 2.0, 2.0) - 0.15 * travels_with_kids - 0.20 * max(0.0, (age - 55) / 25.0))

    # Mobility mode
    # Start from base shares, then tilt by sustainability, budget, kids, fitness.
    mob = dict(zip(MOBILITY_MODES, [0.15, 0.20, 0.10, 0.40, 0.15]))
    mob["rental_car"] *= (1.5 if budget_category == "high" else 1.0) * (1.0 - 0.6 * sustainability_sensitivity)
    mob["public_transport"] *= 1.0 + 1.2 * sustainability_sensitivity
    mob["bicycle"] *= (1.0 + 1.5 * sustainability_sensitivity) * (0.4 + physical_fitness) * (0.3 if travels_with_kids else 1.0)
    mob["walking"] *= (0.4 + 1.2 * physical_fitness)
    mob["tour_bus"] *= 1.0 + 0.5 * (age > 60)
    mobility_mode = __choice(rng, mob)

    # Thematic interests
    interests: dict[str, float] = {t: __beta(rng, 2.0, 2.0) for t in INTEREST_THEMES}
    # Couple interests to the rest of the profile.
    interests["nature"] = __clip01(interests["nature"] + 0.25 * outdoor_preference)
    interests["sports_adventure"] = __clip01(interests["sports_adventure"] + 0.30 * physical_fitness - 0.20 * travels_with_kids)
    interests["nightlife"] = __clip01(interests["nightlife"] - 0.30 * travels_with_kids - 0.25 * max(0.0, (age - 45) / 35.0))
    interests["beach_sun"] = __clip01(interests["beach_sun"] + (0.15 if season == "summer" else -0.05))
    interests["culture_heritage"] = __clip01(interests["culture_heritage"] + 0.20 * local_authenticity_pref)
    interests["gastronomy"] = __clip01(interests["gastronomy"] + 0.20 * local_authenticity_pref)

    return Tourist(
        tourist_id=tourist_id,
        age=age,
        nationality=nationality,
        party_type=party_type,
        group_size=group_size,
        travels_with_kids=travels_with_kids,
        trip_duration_days=trip_duration_days,
        season=season,
        budget_eur_per_day=round(budget, 2),
        budget_category=budget_category,
        accommodation_type=accommodation_type,
        mobility_mode=mobility_mode,
        walking_tolerance_km=walking_tolerance_km,
        physical_fitness=physical_fitness,
        accessibility_needs=accessibility_needs,
        crowd_aversion=round(crowd_aversion, 3),
        sustainability_sensitivity=round(sustainability_sensitivity, 3),
        outdoor_preference=round(outdoor_preference, 3),
        willingness_to_explore=round(willingness_to_explore, 3),
        local_authenticity_pref=round(local_authenticity_pref, 3),
        pace_preference=round(pace_preference, 3),
        interest_culture_heritage=round(interests["culture_heritage"], 3),
        interest_nature=round(interests["nature"], 3),
        interest_beach_sun=round(interests["beach_sun"], 3),
        interest_gastronomy=round(interests["gastronomy"], 3),
        interest_nightlife=round(interests["nightlife"], 3),
        interest_shopping=round(interests["shopping"], 3),
        interest_sports_adventure=round(interests["sports_adventure"], 3),
    )



def generate_population(n: int, seed: int) -> list[Tourist]:
    rng = np.random.default_rng(seed)
    return [sample_tourist(i, rng) for i in range(1, n + 1)]


def write_csv(population: list[Tourist], path: str) -> None:
    header = [f.name for f in fields(Tourist)]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        for tourist in population:
            writer.writerow(asdict(tourist))


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a synthetic population of Mallorca tourists.")
    parser.add_argument("-n", "--num", type=int, default=5000, help="number of tourists to generate (default: 5000)")
    parser.add_argument("-o", "--output", type=str, default="tourists.csv", help="output CSV path (default: tourists.csv)")
    parser.add_argument("--seed", type=int, default=42, help="random seed for reproducibility (default: 42)")
    args = parser.parse_args()

    population = generate_population(args.num, args.seed)
    write_csv(population, args.output)
    print(f"Generated {len(population)} tourists -> {args.output}")


if __name__ == "__main__":
    main()
