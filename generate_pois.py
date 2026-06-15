from __future__ import annotations

import argparse
import json

# Thematic interest dimensions, in the same order/keys as the tourist dataset.
INTEREST_KEYS = [
    "culture_heritage", "nature", "beach_sun",
    "gastronomy", "nightlife", "shopping", "sports_adventure",
]

VISITORS = {
    1:  (1_000_000, 2023, "verified",  "875k in 2014 (Ultima Hora); #1 Balearic monument, scaled with tourism growth"),
    2:  (400_000,   2023, "estimated", "Among Palma's most-visited monuments; no exact count published"),
    3:  (200_000,   2019, "estimated", "Patrimonio Nacional palace; estimated from comparable mid-tier sites"),
    4:  (120_000,   2023, "estimated", "Contemporary art museum; estimated from regional museum attendance"),
    5:  (100_000,   2023, "estimated", "Single-artist art foundation; estimated from comparables"),
    6:  (90_000,    2023, "estimated", "Small ticketed monument on Palma circuit; estimated"),
    7:  (150_000,   2023, "estimated", "Sant Francesc cloister among top Balearic monuments; estimated"),
    8:  (1_500_000, 2023, "estimated", "Main Palma food market (locals + tourists); estimated from footfall"),
    9:  (150_000,   2023, "estimated", "Paid open-air attraction; estimated from comparable sites"),
    10: (450_000,   2023, "verified",  "400k+ annual, ~1,000+/day (operator/Wikipedia)"),
    11: (200_000,   2015, "verified",  "200k (Economia de Mallorca Balearic monuments ranking)"),
    12: (300_000,   2023, "estimated", "Heavily visited Tramuntana village; estimated from tour volumes"),
    13: (800_000,   2023, "estimated", "Tramuntana hub tied to Sóller train (~1M pax); estimated footfall"),
    14: (1_000_000, 2022, "verified",  "~850k tickets / ~1M pax train+tram 2022 (Ultima Hora)"),
    15: (120_000,   2023, "estimated", "Small village near Sóller; estimated below Deià"),
    16: (80_000,    2023, "estimated", "Paid historic gardens on Sóller route; estimated"),
    17: (500_000,   2015, "verified",  "500k (Economia de Mallorca Balearic monuments ranking)"),
    18: (500_000,   2023, "estimated", "Viewpoint with regulated shuttle/300-space lot; estimated from caps"),
    19: (450_000,   2023, "estimated", "Main Formentor stop; estimated similar to Cap de Formentor"),
    20: (400_000,   2023, "estimated", "Popular northern town (Calvari); estimated footfall"),
    21: (400_000,   2023, "estimated", "Capped access: 30 buses/day + cars/boats (Ultima Hora)"),
    22: (250_000,   2023, "estimated", "Gorge reached via Sa Calobra; subset of Sa Calobra flow"),
    23: (150_000,   2023, "estimated", "Popular Deià coast hike/viewpoint; estimated"),
    24: (120_000,   2023, "estimated", "Free mountain hike to castle ruins; estimated"),
    25: (100_000,   2023, "estimated", "Terraced Tramuntana village day-trip stop; estimated"),
    26: (100_000,   2023, "estimated", "Paid historic-estate museum on excursion circuit; estimated"),
    27: (70_000,    2019, "verified",  "65k in 2019 (Govern/CAIB, IB3); ~70k recent"),
    28: (500_000,   2023, "estimated", "Walled old town in major resort zone; estimated"),
    29: (60_000,    2023, "estimated", "Ticketed Roman site + museum; estimated"),
    30: (110_000,   2023, "verified",  "~100-120k/year (park sources, Sa Roca counter)"),
    31: (1_500_000, 2023, "estimated", "Long busy resort beach; estimated from seasonal occupancy"),
    32: (1_000_000, 2023, "verified",  "~1M/year, most-visited cave, 2,500+/day (multiple sources)"),
    33: (250_000,   2023, "estimated", "Smaller show cave near Porto Cristo; fraction of Drach"),
    34: (200_000,   2023, "estimated", "Major show cave (Canyamel); estimated below Drach"),
    35: (100_000,   2023, "estimated", "Ticketed medieval fortress; estimated"),
    36: (120_000,   2023, "estimated", "Hilltop sanctuary/viewpoint, free; estimated"),
    37: (300_000,   2023, "estimated", "Protected park with popular beaches; estimated"),
    38: (400_000,   2023, "estimated", "Heavily crowded summer beach (Ultima Hora); estimated"),
    39: (200_000,   2023, "estimated", "Picturesque fishing village day-trip stop; estimated"),
    40: (600_000,   2023, "estimated", "Iconic beach, thousands/day with access limits; estimated"),
    41: (500_000,   2023, "estimated", "Large popular beach near Cala Rajada; estimated"),
    42: (120_000,   2023, "estimated", "Small crowded cove, limited access; estimated"),
    43: (300_000,   2023, "estimated", "Beach with 300-space lot + shuttle; estimated from caps"),
    44: (150_000,   2023, "estimated", "Inland market town (Wednesday market); estimated"),
    45: (200_000,   2023, "estimated", "Town with Sant Salvador fortress-church; estimated"),
    46: (60_000,    2023, "estimated", "Small inland town (Juníper Serra birthplace); estimated low"),
    47: (3_000_000, 2023, "estimated", "UNESCO range; aggregate across Sóller/Valldemossa/Lluc/Formentor"),
    48: (80_000,    2023, "estimated", "Remote southern lighthouse/viewpoint; estimated"),
    49: (80_000,    2023, "estimated", "DO wine area (wineries/Festa des Vermar); estimated"),
    50: (40_000,    2023, "estimated", "Small lesser-known show cave near Palma; estimated"),
}

R_PALMA, R_TRAM = "Palma", "Serra de Tramuntana"
R_NORTH, R_EAST = "North", "East"
R_SOUTH, R_PLA = "South", "Es Pla / Center"

SPRING, SUMMER, AUTUMN, WINTER = "spring", "summer", "autumn", "winter"
ALL_YEAR = [SPRING, SUMMER, AUTUMN, WINTER]

POIS = [
    # id, name, municipality, region, lat, lon, category, fee, pt, in/out, min, crowd, env, kid, effort, wc, seasons, interests
    (1, "Catedral de Mallorca (La Seu)", "Palma", R_PALMA, 39.56739, 2.64857, "cathedral", 10, True, "indoor", 90, 0.90, 0.25, 0.6, 0.2, True, ALL_YEAR, [1.0, 0.1, 0.0, 0.1, 0.0, 0.1, 0.0]),
    (2, "Castell de Bellver", "Palma", R_PALMA, 39.56412, 2.61963, "castle", 4, True, "mixed", 75, 0.60, 0.30, 0.7, 0.4, False, ALL_YEAR, [0.85, 0.4, 0.0, 0.0, 0.0, 0.0, 0.2]),
    (3, "Palau de l'Almudaina", "Palma", R_PALMA, 39.56625, 2.64726, "monument", 8, True, "indoor", 60, 0.55, 0.20, 0.5, 0.2, True, ALL_YEAR, [0.9, 0.05, 0.0, 0.0, 0.0, 0.0, 0.0]),
    (4, "Es Baluard Museu d'Art Contemporani", "Palma", R_PALMA, 39.57045, 2.64083, "museum", 6, True, "indoor", 75, 0.45, 0.10, 0.4, 0.2, True, ALL_YEAR, [0.85, 0.0, 0.0, 0.1, 0.0, 0.1, 0.0]),
    (5, "Fundació Miró Mallorca", "Palma", R_PALMA, 39.55505, 2.60648, "museum", 10, True, "indoor", 75, 0.40, 0.10, 0.4, 0.2, True, ALL_YEAR, [0.85, 0.1, 0.0, 0.0, 0.0, 0.1, 0.0]),
    (6, "Banys Àrabs (Arab Baths)", "Palma", R_PALMA, 39.56935, 2.65169, "monument", 3.5, True, "mixed", 30, 0.50, 0.30, 0.4, 0.1, False, ALL_YEAR, [0.75, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0]),
    (7, "Basílica de Sant Francesc", "Palma", R_PALMA, 39.57025, 2.65196, "religious", 5, True, "indoor", 45, 0.50, 0.20, 0.4, 0.2, True, ALL_YEAR, [0.85, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
    (8, "Mercat de l'Olivar", "Palma", R_PALMA, 39.57318, 2.65300, "market", 0, True, "indoor", 45, 0.60, 0.10, 0.6, 0.2, True, ALL_YEAR, [0.4, 0.0, 0.0, 0.9, 0.1, 0.6, 0.0]),
    (9, "Poble Espanyol", "Palma", R_PALMA, 39.56814, 2.62847, "attraction", 9, True, "mixed", 90, 0.40, 0.10, 0.7, 0.3, False, ALL_YEAR, [0.6, 0.1, 0.0, 0.2, 0.0, 0.4, 0.0]),
    (10, "Palma Aquarium", "Palma", R_PALMA, 39.52337, 2.73389, "attraction", 30.5, True, "indoor", 150, 0.70, 0.20, 1.0, 0.2, True, ALL_YEAR, [0.2, 0.5, 0.1, 0.0, 0.0, 0.1, 0.1]),
    (11, "Cartoixa de Valldemossa", "Valldemossa", R_TRAM, 39.71131, 2.62193, "monument", 12, True, "mixed", 90, 0.85, 0.40, 0.5, 0.4, False, ALL_YEAR, [0.9, 0.4, 0.0, 0.3, 0.0, 0.2, 0.0]),
    (12, "Deià village", "Deià", R_TRAM, 39.74899, 2.64852, "village", 0, True, "outdoor", 90, 0.70, 0.50, 0.5, 0.4, False, [SPRING, SUMMER, AUTUMN], [0.6, 0.6, 0.1, 0.6, 0.1, 0.2, 0.2]),
    (13, "Sóller old town", "Sóller", R_TRAM, 39.76680, 2.71492, "village", 0, True, "outdoor", 120, 0.70, 0.30, 0.6, 0.3, True, ALL_YEAR, [0.6, 0.4, 0.0, 0.6, 0.1, 0.3, 0.1]),
    (14, "Tren de Sóller (historic train)", "Sóller", R_TRAM, 39.76730, 2.71370, "attraction", "varies", True, "mixed", 60, 0.80, 0.30, 0.8, 0.1, False, ALL_YEAR, [0.6, 0.6, 0.0, 0.1, 0.0, 0.0, 0.1]),
    (15, "Fornalutx village", "Fornalutx", R_TRAM, 39.77543, 2.72946, "village", 0, True, "outdoor", 60, 0.40, 0.40, 0.4, 0.5, False, [SPRING, SUMMER, AUTUMN], [0.5, 0.6, 0.0, 0.3, 0.0, 0.1, 0.2]),
    (16, "Jardins d'Alfàbia", "Bunyola", R_TRAM, 39.74686, 2.69828, "garden", 9, True, "outdoor", 75, 0.40, 0.50, 0.6, 0.3, False, [SPRING, SUMMER, AUTUMN], [0.4, 0.8, 0.0, 0.1, 0.0, 0.0, 0.1]),
    (17, "Santuari de Lluc", "Escorca", R_TRAM, 39.82151, 2.88735, "sanctuary", 0, True, "mixed", 90, 0.60, 0.40, 0.6, 0.3, True, ALL_YEAR, [0.6, 0.7, 0.0, 0.3, 0.0, 0.1, 0.3]),
    (18, "Cap de Formentor lighthouse", "Pollença", R_NORTH, 39.96214, 3.21261, "viewpoint", 0, True, "outdoor", 60, 0.85, 0.60, 0.5, 0.3, False, [SPRING, SUMMER, AUTUMN], [0.1, 0.9, 0.1, 0.0, 0.0, 0.0, 0.3]),
    (19, "Mirador des Colomer (Formentor)", "Pollença", R_NORTH, 39.93330, 3.13386, "viewpoint", 0, True, "outdoor", 30, 0.80, 0.60, 0.4, 0.3, False, [SPRING, SUMMER, AUTUMN], [0.1, 0.9, 0.0, 0.0, 0.0, 0.0, 0.2]),
    (20, "Pollença (Calvari steps / old town)", "Pollença", R_NORTH, 39.87697, 3.01654, "village", 0, True, "outdoor", 90, 0.60, 0.30, 0.5, 0.6, False, ALL_YEAR, [0.7, 0.4, 0.0, 0.5, 0.1, 0.3, 0.2]),
    (21, "Sa Calobra", "Escorca", R_TRAM, 39.85145, 2.79761, "beach", 0, False, "outdoor", 150, 0.85, 0.70, 0.4, 0.5, False, [SPRING, SUMMER, AUTUMN], [0.1, 0.9, 0.7, 0.0, 0.0, 0.0, 0.4]),
    (22, "Torrent de Pareis", "Escorca", R_TRAM, 39.85052, 2.80008, "natural_gorge", 0, False, "outdoor", 240, 0.60, 0.85, 0.2, 0.85, False, [SPRING, AUTUMN], [0.1, 0.95, 0.3, 0.0, 0.0, 0.0, 0.9]),
    (23, "Mirador de Sa Foradada", "Deià", R_TRAM, 39.73469, 2.62356, "viewpoint", 0, True, "outdoor", 120, 0.55, 0.60, 0.3, 0.6, False, [SPRING, SUMMER, AUTUMN], [0.1, 0.9, 0.2, 0.2, 0.0, 0.0, 0.5]),
    (24, "Castell d'Alaró", "Alaró", R_TRAM, 39.74010, 2.78650, "castle", 0, False, "outdoor", 210, 0.45, 0.60, 0.3, 0.9, False, [SPRING, AUTUMN, WINTER], [0.5, 0.85, 0.0, 0.1, 0.0, 0.0, 0.8]),
    (25, "Banyalbufar village", "Banyalbufar", R_TRAM, 39.68760, 2.51442, "village", 0, True, "outdoor", 60, 0.40, 0.50, 0.4, 0.4, False, [SPRING, SUMMER, AUTUMN], [0.5, 0.7, 0.2, 0.4, 0.0, 0.0, 0.3]),
    (26, "La Granja de Esporles", "Esporles", R_TRAM, 39.66617, 2.56690, "museum", 15.5, False, "mixed", 120, 0.40, 0.30, 0.8, 0.3, False, ALL_YEAR, [0.7, 0.5, 0.0, 0.4, 0.0, 0.1, 0.1]),
    (27, "Sa Dragonera Natural Park", "Andratx", R_TRAM, 39.58333, 2.32500, "natural_park", 0, False, "outdoor", 240, 0.35, 0.85, 0.4, 0.6, False, [SPRING, SUMMER, AUTUMN], [0.1, 0.95, 0.2, 0.0, 0.0, 0.0, 0.5]),
    (28, "Alcúdia old town (Roman walls)", "Alcúdia", R_NORTH, 39.85333, 3.12126, "village", 0, True, "outdoor", 90, 0.60, 0.30, 0.5, 0.3, True, ALL_YEAR, [0.8, 0.2, 0.0, 0.4, 0.1, 0.3, 0.1]),
    (29, "Pollentia Roman ruins", "Alcúdia", R_NORTH, 39.84878, 3.12278, "archaeological", 4, True, "outdoor", 60, 0.40, 0.40, 0.4, 0.3, False, ALL_YEAR, [0.85, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0]),
    (30, "S'Albufera Natural Park", "Muro", R_NORTH, 39.78611, 3.10833, "natural_park", 0, True, "outdoor", 180, 0.40, 0.80, 0.6, 0.4, True, ALL_YEAR, [0.1, 0.95, 0.1, 0.0, 0.0, 0.0, 0.4]),
    (31, "Platja de Muro", "Muro", R_NORTH, 39.80361, 3.13556, "beach", 0, True, "outdoor", 180, 0.65, 0.50, 0.9, 0.2, True, [SPRING, SUMMER, AUTUMN], [0.0, 0.3, 0.95, 0.1, 0.1, 0.0, 0.3]),
    (32, "Cuevas del Drach (Drach Caves)", "Manacor", R_EAST, 39.53486, 3.32877, "cave", 19.5, True, "indoor", 90, 0.90, 0.60, 0.8, 0.4, False, ALL_YEAR, [0.4, 0.7, 0.0, 0.0, 0.0, 0.0, 0.1]),
    (33, "Coves dels Hams", "Manacor", R_EAST, 39.54165, 3.31494, "cave", 17, True, "indoor", 75, 0.60, 0.60, 0.8, 0.4, False, ALL_YEAR, [0.3, 0.6, 0.0, 0.0, 0.0, 0.0, 0.1]),
    (34, "Coves d'Artà", "Capdepera", R_EAST, 39.68047, 3.44144, "cave", 15, False, "indoor", 75, 0.55, 0.60, 0.7, 0.5, False, ALL_YEAR, [0.3, 0.7, 0.0, 0.0, 0.0, 0.0, 0.1]),
    (35, "Castell de Capdepera", "Capdepera", R_EAST, 39.70233, 3.43525, "castle", 3, True, "mixed", 75, 0.45, 0.30, 0.6, 0.4, False, ALL_YEAR, [0.7, 0.4, 0.0, 0.1, 0.0, 0.0, 0.2]),
    (36, "Santuari de Sant Salvador (Felanitx)", "Felanitx", R_SOUTH, 39.45748, 3.18743, "sanctuary", 0, False, "mixed", 90, 0.40, 0.40, 0.5, 0.4, False, ALL_YEAR, [0.6, 0.7, 0.0, 0.2, 0.0, 0.0, 0.3]),
    (37, "Parc Natural de Mondragó", "Santanyí", R_SOUTH, 39.34889, 3.18389, "natural_park", 0, False, "outdoor", 150, 0.50, 0.80, 0.7, 0.4, False, [SPRING, SUMMER, AUTUMN], [0.1, 0.9, 0.7, 0.0, 0.0, 0.0, 0.3]),
    (38, "Cala Mondragó", "Santanyí", R_SOUTH, 39.34611, 3.18639, "beach", 0, False, "outdoor", 180, 0.60, 0.70, 0.8, 0.3, False, [SPRING, SUMMER, AUTUMN], [0.0, 0.6, 0.95, 0.0, 0.0, 0.0, 0.2]),
    (39, "Cala Figuera (fishing village)", "Santanyí", R_SOUTH, 39.32593, 3.16710, "village", 0, True, "outdoor", 90, 0.45, 0.50, 0.5, 0.3, False, ALL_YEAR, [0.5, 0.6, 0.3, 0.5, 0.0, 0.1, 0.1]),
    (40, "Es Trenc beach", "Campos", R_SOUTH, 39.34750, 2.98861, "beach", 0, False, "outdoor", 240, 0.70, 0.80, 0.7, 0.4, False, [SPRING, SUMMER, AUTUMN], [0.0, 0.6, 1.0, 0.0, 0.0, 0.0, 0.2]),
    (41, "Cala Agulla", "Capdepera", R_EAST, 39.71694, 3.46361, "beach", 0, True, "outdoor", 180, 0.65, 0.60, 0.85, 0.3, False, [SPRING, SUMMER, AUTUMN], [0.0, 0.5, 0.95, 0.0, 0.1, 0.0, 0.3]),
    (42, "Cala Deià", "Deià", R_TRAM, 39.75258, 2.62881, "beach", 0, False, "outdoor", 150, 0.70, 0.60, 0.4, 0.5, False, [SPRING, SUMMER, AUTUMN], [0.2, 0.7, 0.7, 0.4, 0.0, 0.0, 0.2]),
    (43, "Platja de Formentor", "Pollença", R_NORTH, 39.92556, 3.12972, "beach", 0, True, "outdoor", 180, 0.75, 0.60, 0.7, 0.3, False, [SPRING, SUMMER, AUTUMN], [0.0, 0.6, 0.9, 0.0, 0.0, 0.0, 0.2]),
    (44, "Sineu (Wednesday market town)", "Sineu", R_PLA, 39.64325, 3.01069, "village", 0, True, "outdoor", 90, 0.35, 0.20, 0.5, 0.3, True, ALL_YEAR, [0.6, 0.2, 0.0, 0.7, 0.1, 0.4, 0.0]),
    (45, "Artà (Sant Salvador / old town)", "Artà", R_EAST, 39.69399, 3.34970, "village", 0, True, "outdoor", 120, 0.40, 0.30, 0.5, 0.6, False, ALL_YEAR, [0.7, 0.5, 0.0, 0.4, 0.0, 0.2, 0.2]),
    (46, "Petra (birthplace of Juníper Serra)", "Petra", R_PLA, 39.61472, 3.10250, "village", 0, True, "outdoor", 75, 0.25, 0.20, 0.4, 0.3, True, ALL_YEAR, [0.7, 0.2, 0.0, 0.5, 0.0, 0.1, 0.0]),
    (47, "Serra de Tramuntana (UNESCO range)", "Escorca", R_TRAM, 39.81000, 2.81000, "mountain", 0, False, "outdoor", 300, 0.40, 0.80, 0.3, 0.85, False, [SPRING, AUTUMN, WINTER], [0.2, 1.0, 0.1, 0.1, 0.0, 0.0, 0.9]),
    (48, "Cap de ses Salines lighthouse", "Santanyí", R_SOUTH, 39.26417, 3.05444, "viewpoint", 0, False, "outdoor", 60, 0.30, 0.70, 0.3, 0.4, False, [SPRING, SUMMER, AUTUMN], [0.1, 0.8, 0.3, 0.0, 0.0, 0.0, 0.3]),
    (49, "Binissalem wine region", "Binissalem", R_PLA, 39.68861, 2.83861, "wine", 0, True, "mixed", 90, 0.30, 0.20, 0.3, 0.3, True, ALL_YEAR, [0.5, 0.2, 0.0, 0.9, 0.2, 0.2, 0.0]),
    (50, "Coves de Gènova", "Palma", R_PALMA, 39.55556, 2.60361, "cave", 12, True, "indoor", 45, 0.40, 0.50, 0.6, 0.4, False, ALL_YEAR, [0.3, 0.5, 0.0, 0.1, 0.0, 0.0, 0.1]),
]


def cost_level(fee) -> str:
    """Map an entrance fee to a coarse cost tier (matches budget reasoning)."""
    if fee == "varies":
        return "medium"
    if fee == 0:
        return "free"
    if fee <= 5:
        return "low"
    if fee <= 12:
        return "medium"
    return "high"


def build_records() -> list[dict]:
    records = []
    for row in POIS:
        (pid, name, muni, region, lat, lon, category, fee, pt, io, vmin,
         crowd, env, kid, effort, wc, seasons, interests) = row

        visitors, v_year, v_conf, v_source = VISITORS[pid]

        records.append({
            "id": pid,
            "name": name,
            # --- location ---
            "municipality": muni,
            "region": region,
            "latitude": lat,
            "longitude": lon,
            # --- classification ---
            "category": category,
            "indoor_outdoor": io,
            # --- visit logistics (match tourist budget & mobility) ---
            "entrance_fee_eur": fee,
            "cost_level": cost_level(fee),
            "avg_visit_duration_min": vmin,
            # --- popularity (real / estimated annual visitor counts) ---
            "annual_visitors": visitors,
            "visitors_year": v_year,
            "visitors_confidence": v_conf,
            "visitors_source": v_source,
            "public_transport_accessible": pt,
            "wheelchair_accessible": wc,
            "physical_effort": effort,
            "kid_friendly": kid,
            "best_seasons": seasons,
            # --- sustainability signals (core of the recommender) ---
            "crowd_level": crowd,
            "environmental_sensitivity": env,
            "protected_area": category in {"natural_park", "natural_gorge", "mountain"} or env >= 0.8,
            "off_the_beaten_path": crowd < 0.45,
            # --- thematic interest vector (keys match tourist dataset) ---
            "interests": {k: v for k, v in zip(INTEREST_KEYS, interests)},
        })
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Mallorca POI dataset (pois.json).")
    parser.add_argument("-o", "--output", default="pois.json", help="output JSON path (default: pois.json)")
    args = parser.parse_args()

    records = build_records()
    data = {
        "pois": records,
    }

    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

    print(f"Wrote {len(records)} POIs -> {args.output}")


if __name__ == "__main__":
    main()
