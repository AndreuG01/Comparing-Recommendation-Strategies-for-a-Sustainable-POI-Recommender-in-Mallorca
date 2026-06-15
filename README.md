# Sustainable POI Recommender for Mallorca

This project compares three Point-of-Interest (POI) recommendation strategies for the island of Mallorca and studies how each of them spreads tourists across the island. The three strategies are:

1. **Popularity** — a non-personalized baseline that ranks feasible POIs by their annual visitor counts.
2. **Interests** — a content-based recommender that ranks feasible POIs by how well they match each tourist's interests.
3. **Sustainable** — a hierarchical multi-criteria recommender that balances adequacy (fit to the user) against sustainability, with a live congestion mechanism that diverts tourists away from sites as they fill up.

All three are evaluated on the same synthetic population of 5,000 tourists and the same dataset of 50 real POIs. The full report is in [`report/report.pdf`](report/report.pdf).

## Requirements

The project targets **Python 3.11** and is managed with [`uv`](https://docs.astral.sh/uv/). All dependencies are declared in `pyproject.toml` and pinned in `uv.lock`. To install them:

```bash
uv sync
```

Then run any script with `uv run python <script>.py`. The main dependencies are `numpy`, `pandas`, `matplotlib`, `seaborn`, `folium`, `cartopy`, `geopandas`, `shapely`, and `contextily`.

> Note: `explore_tourists.py` renders figure text with LaTeX (`text.usetex=True`), so a working LaTeX installation is needed to run that particular script.

## Project structure

### Data generation

| File | Description |
| --- | --- |
| `generate_pois.py` | Builds the catalogue of 50 Mallorca POIs (regions, fees, crowd levels, interest vectors, sustainability fields, etc.) and writes it to `pois.json`. |
| `generate_tourists.py` | Samples a synthetic population of tourists with correlated attributes (socio-demographics, budget, mobility, preferences, interests) and writes it to `tourists.csv`. Uses a fixed random seed for reproducibility. |

### Recommenders

| File | Description |
| --- | --- |
| `recommender_popularity.py` | Popularity baseline. Defines the shared **feasibility filter** (`is_feasible` / `feasible_pois`) reused by the other recommenders, and ranks the feasible POIs by annual visitors. |
| `recommender_interests.py` | Content-based recommender. Ranks feasible POIs by cosine similarity between the tourist's and the POI's interest vectors, blended with an outdoor-preference alignment term. |
| `recommender_sustainable.py` | Sustainable / distribution-aware recommender. Scores each feasible POI as a weighted combination of **adequacy** and **sustainability**, with a per-POI carrying capacity and a live congestion term that disperses tourists. Also contains the `adequacy`, `sustainability`, `static_pillars` and `gini` functions reused by the analysis. |

### Analysis and figures

| File | Description |
| --- | --- |
| `analyze_recommenders.py` | Computes the comparison metrics across the three strategies (mean crowd, distinct POIs, Gini, entropy, intra-list category diversity, mean adequacy and sustainability), the per-tourist Jaccard overlap between strategies, and the tourist movement from the popularity to the sustainable recommender. |
| `explore_tourists.py` | Exploratory plots of the generated tourist population (categorical mixes, continuous distributions, score distributions, correlation heatmap, design relationships). Writes `figures/01_*.png` … `05_*.png`. |
| `map_pois.py` | Draws the POI map of Mallorca (colored/sized by crowd level) using Cartopy. Writes `figures/poi_map.png`. |
| `plot_comparison.py` | Two-panel comparison figure: (a) sorted load-per-POI curves for the three strategies, (b) the largest tourist movements from popularity to sustainable. Writes `figures/recommender_comparison.png`. |

### Generated artifacts

| File | Description |
| --- | --- |
| `pois.json` | The POI catalogue (output of `generate_pois.py`). |
| `tourists.csv` | The synthetic tourist population (output of `generate_tourists.py`). |
| `recommendations_popularity.csv` | Top-10 recommendations per tourist for the popularity strategy. |
| `recommendations_interests.csv` | Top-10 recommendations per tourist for the interests strategy. |
| `recommendations_sustainable.csv` | Top-10 recommendations per tourist for the sustainable strategy. |
| `figures/` | All generated figures used in the report. |
| `report/` | The LaTeX report (`report.tex`) and its compiled `report.pdf`, plus `references.bib`. |
| `resources/` | Reference papers used as the basis for the multi-criteria framework. |


## How to run

The scripts form a pipeline. Run them in this order to reproduce everything from
scratch.

### 1. Generate the data

```bash
uv run python generate_pois.py
uv run python generate_tourists.py
```


### 2. Generate the recommendations

Each recommender supports a single-tourist explanation mode (`--tourist-id N`) and a batch mode (`--batch`) that writes a CSV for the whole population.

```bash
# Inspect the recommendations for one tourist:
uv run python recommender_popularity.py --tourist-id 1
uv run python recommender_interests.py --tourist-id 1
uv run python recommender_sustainable.py --tourist-id 1

# Produce the recommendation CSVs for all tourists:
uv run python recommender_popularity.py --batch
uv run python recommender_interests.py --batch
uv run python recommender_sustainable.py --batch
```

### 3. Analyze and plot

```bash
uv run python analyze_recommenders.py
uv run python explore_tourists.py
uv run python map_pois.py
uv run python plot_comparison.py
```



## Reproducibility

The tourist population is sampled with a fixed seed (default `42`), so `generate_tourists.py` produces the same `tourists.csv` every time. The POI catalogue is static. Re-running the full pipeline therefore reproduces the same recommendations, metrics, and figures reported in the report.
