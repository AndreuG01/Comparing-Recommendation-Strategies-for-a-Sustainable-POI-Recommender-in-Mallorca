from __future__ import annotations

import argparse
import os


import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

plt.rcParams.update({"text.usetex": True})

sns.set_theme(style="whitegrid", palette="viridis")

# Columns grouped by role, used throughout the plots.
CONTINUOUS_DEMO = ["age", "trip_duration_days", "budget_eur_per_day", "walking_tolerance_km"]

PREFERENCE_SCORES = [
    "crowd_aversion",
    "sustainability_sensitivity",
    "outdoor_preference",
    "willingness_to_explore",
    "local_authenticity_pref",
    "pace_preference",
    "physical_fitness",
]

INTEREST_SCORES = [
    "interest_culture_heritage",
    "interest_nature",
    "interest_beach_sun",
    "interest_gastronomy",
    "interest_nightlife",
    "interest_shopping",
    "interest_sports_adventure",
]


def __save(fig: plt.Figure, outdir: str, name: str) -> None:
    path = os.path.join(outdir, name)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  created figure {path}")




def plot_categorical_mixes(df: pd.DataFrame, outdir: str) -> None:
    cats = ["nationality", "party_type", "season", "mobility_mode", "budget_category", "accommodation_type"]
    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    for ax, col in zip(axes.ravel(), cats):
        order = df[col].value_counts().index
        sns.countplot(data=df, y=col, order=order, ax=ax, hue=col, legend=False, palette="turbo", edgecolor="black")
        ax.set_title(col, fontsize=12, fontweight="bold")
        ax.set_xlabel("count")
        ax.set_ylabel("")
    fig.suptitle("Categorical attribute mixes", fontsize=15, fontweight="bold")
    fig.tight_layout()
    __save(fig, outdir, "01_categorical_mixes.png")


def plot_continuous_distributions(df: pd.DataFrame, outdir: str) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    for ax, col in zip(axes.ravel(), CONTINUOUS_DEMO):
        sns.histplot(df[col], kde=True, ax=ax, color="#3f6edd", edgecolor="black")
        ax.axvline(df[col].mean(), color="crimson", ls="--", lw=1.5, label=f"$\mu$={df[col].mean():.1f}")
        ax.set_title(col, fontsize=12, fontweight="bold")
        ax.legend()
    fig.suptitle("Distributions of continuous demographic / economic attributes", fontsize=15, fontweight="bold")
    fig.tight_layout()
    __save(fig, outdir, "02_continuous_distributions.png")


def plot_score_distributions(df: pd.DataFrame, outdir: str) -> None:
    """
    Violin plots of all [0, 1] scores on a shared axis for comparison.
    """
    scores = PREFERENCE_SCORES + INTEREST_SCORES
    long = df[scores].melt(var_name="attribute", value_name="score")
    fig, ax = plt.subplots(figsize=(14, 8))
    sns.violinplot(data=long, x="score", y="attribute", ax=ax, hue="attribute", legend=False, cut=0, density_norm="width")
    ax.set_xlim(0, 1)
    ax.set_title("Distribution of preference and interest scores (0-1)", fontsize=15, fontweight="bold")
    ax.set_ylabel("")
    fig.tight_layout()
    __save(fig, outdir, "03_score_distributions.png")


def plot_correlation_heatmap(df: pd.DataFrame, outdir: str) -> None:
    numeric = df.select_dtypes(include="number").drop(columns=["tourist_id"])
    corr = numeric.corr()
    fig, ax = plt.subplots(figsize=(13, 11))
    sns.heatmap(corr, cmap="coolwarm", center=0, vmin=-1, vmax=1, square=True, linewidths=0.5, cbar_kws={"shrink": 0.7}, ax=ax)
    ax.set_title("Correlation matrix of numeric features", fontsize=15, fontweight="bold")
    fig.tight_layout()
    __save(fig, outdir, "04_correlation_heatmap.png")


def plot_design_relationships(df: pd.DataFrame, outdir: str) -> None:
    """
    Sanity-check the correlations intentionally built into the generator.
    """
    fig, axes = plt.subplots(2, 2, figsize=(15, 11))

    # (a) Mobility mode vs sustainability sensitivity.
    order = df.groupby("mobility_mode")["sustainability_sensitivity"].median().sort_values().index
    sns.boxplot(data=df, x="sustainability_sensitivity", y="mobility_mode", order=order, ax=axes[0, 0], hue="mobility_mode", legend=False)
    axes[0, 0].set_title("Mobility mode vs sustainability sensitivity", fontweight="bold")

    # (b) Budget by accommodation type.
    accom_order = df.groupby("accommodation_type")["budget_eur_per_day"].median().sort_values().index
    sns.boxplot(data=df, x="budget_eur_per_day", y="accommodation_type", order=accom_order, ax=axes[0, 1], hue="accommodation_type", legend=False)
    axes[0, 1].set_title("Daily budget by accommodation type", fontweight="bold")

    # (c) Age vs walking tolerance, coloured by travelling with kids.
    sns.scatterplot(data=df.sample(min(len(df), 2000)), x="age", y="walking_tolerance_km", hue="travels_with_kids", alpha=0.5, ax=axes[1, 0])
    axes[1, 0].set_title("Age vs walking tolerance (by kids)", fontweight="bold")

    # (d) Crowd aversion vs willingness to explore (the spreading lever).
    sns.scatterplot(data=df.sample(min(len(df), 2000)), x="crowd_aversion", y="willingness_to_explore", hue="sustainability_sensitivity", palette="viridis", alpha=0.6, ax=axes[1, 1])
    axes[1, 1].set_title("Crowd aversion vs willingness to explore", fontweight="bold")

    fig.suptitle("Design-assumption sanity checks", fontsize=15, fontweight="bold")
    fig.tight_layout()
    __save(fig, outdir, "05_design_relationships.png")


def main() -> None:
    parser = argparse.ArgumentParser(description="EDA visualizations for the tourist population.")
    parser.add_argument("-i", "--input", default="tourists.csv", help="input CSV (default: tourists.csv)")
    parser.add_argument("-o", "--outdir", default="figures", help="output directory (default: figures)")
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    os.makedirs(args.outdir, exist_ok=True)
    print(f"Loaded {len(df)} tourists from {args.input}; writing figures to {args.outdir}/")

    plot_categorical_mixes(df, args.outdir)
    plot_continuous_distributions(df, args.outdir)
    plot_score_distributions(df, args.outdir)
    plot_correlation_heatmap(df, args.outdir)
    plot_design_relationships(df, args.outdir)



if __name__ == "__main__":
    main()
