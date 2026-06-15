from __future__ import annotations

import argparse
import json
import os

import folium
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.transforms import offset_copy
from branca.element import Template, MacroElement
from matplotlib.lines import Line2D
import cartopy.crs as ccrs
import cartopy.feature as cfeature


def crowd_color(crowd: float) -> str:
    if crowd < 0.40:
        return "#2ca25f"
    if crowd < 0.60:
        return "#fee08b"
    if crowd < 0.80:
        return "#fc8d59"
    return "#d73027"


def build_static_map(pois: list[dict], path: str) -> None:
    lons = [p["longitude"] for p in pois]
    lats = [p["latitude"] for p in pois]

    
    fig = plt.figure(figsize=(11, 11))
    ax = plt.axes(projection=ccrs.Mercator())

    margin = 0.07
    ax.set_extent([min(lons) - margin, max(lons) + margin, min(lats) - margin, max(lats) + margin], crs=ccrs.PlateCarree())

    ax.add_feature(cfeature.OCEAN.with_scale("10m"), facecolor="#cfe6f2")
    ax.add_feature(cfeature.LAND.with_scale("10m"), facecolor="#f3efe6")
    ax.add_feature(cfeature.COASTLINE.with_scale("10m"), linewidth=0.6, edgecolor="#7a7a7a")

    colors = [crowd_color(p["crowd_level"]) for p in pois]
    sizes = [60 + 320 * p["crowd_level"] for p in pois]

    ax.scatter(
        lons,
        lats,
        c=colors,
        s=sizes,
        edgecolors="#333",
        linewidths=0.8,
        alpha=0.9,
        zorder=3,
        transform=ccrs.PlateCarree(),
    )

    # Label the ten busiest POIs, offset a few points from their marker.
    label_transform = offset_copy(
        ccrs.PlateCarree()._as_mpl_transform(ax), units="dots", x=5, y=5
    )
    for p in sorted(pois, key=lambda q: q["crowd_level"], reverse=True)[:10]:
        ax.text(
            p["longitude"],
            p["latitude"],
            p["name"].split("(")[0].strip(),
            fontsize=7.5,
            transform=label_transform,
            zorder=4,
        )

    legend_handles = [
        Line2D([0], [0], marker="o", linestyle="", markersize=9, markerfacecolor=c, markeredgecolor="#333", label=lbl)
        for c, lbl in [
            ("#2ca25f", "< 0.40 quiet"),
            ("#fee08b", "0.40-0.60 moderate"),
            ("#fc8d59", "0.60-0.80 busy"),
            ("#d73027", ">= 0.80 saturated"),
        ]
    ]
    ax.legend(handles=legend_handles, title="Crowd level (peak season)", loc="lower left", fontsize=9, title_fontsize=9, framealpha=0.9)

    ax.set_title("Mallorca POIs by crowd level", fontsize=14, fontweight="bold")

    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Map the Mallorca POIs.")
    parser.add_argument("-i", "--input", default="pois.json", help="input JSON (default: pois.json)")
    parser.add_argument("-o", "--outdir", default="figures", help="output directory (default: figures)")
    args = parser.parse_args()

    pois = json.load(open(args.input, encoding="utf-8"))["pois"]
    os.makedirs(args.outdir, exist_ok=True)
    print(f"Mapping {len(pois)} POIs -> {args.outdir}/")

    build_static_map(pois, os.path.join(args.outdir, "poi_map.png"))
    print("Done.")


if __name__ == "__main__":
    main()
