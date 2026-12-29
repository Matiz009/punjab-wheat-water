"""District map, scatter, ranked chart and the one-page PDF, all from data/processed/."""
import textwrap
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapefile
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path as MPath

from ranking import spearman
from units import BOUNDARY_TO_UNIT

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data/processed", ROOT / "outputs"
ZIP = ROOT / "data/raw/pak_admin_boundaries.shp.zip"
SEASONS = ["2022-23", "2023-24"]
GROUP_COLOR = {"top": "#0f4a96", "middle": "#338ced", "bottom": "#84b9f3"}  # ordinal, validated
KIND_COLOR = {"irrigated": "#257de0", "rainfed": "#f47230"}
INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
SHORT = {"Dera Ghazi Khan": "D.G. Khan", "Mandi Bahauddin": "M.B. Din", "Toba Tek Singh": "T.T. Singh",
         "Rahim Yar Khan": "R.Y. Khan"}
# label -> (dx, dy, horizontal alignment) in points; (unit, season) overrides unit
RIGHT, LEFT, BELOW = (6, -7, "left"), (-6, -3, "right"), (0, -13, "center")
SCATTER_LABELS = {"Okara": LEFT, ("Okara", "2022-23"): RIGHT, "Layyah": (6, 0, "left"), ("Layyah", "2022-23"): BELOW,
                  "Bhakkar": LEFT, "Gujrat": RIGHT, "Khushab": LEFT, "Attock": BELOW, "Rajanpur": RIGHT,
                  "Narowal": RIGHT}
HALO = [pe.withStroke(linewidth=2, foreground="white")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                     "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})


def load_shapes():
    """unit -> list of rings (lon/lat arrays)."""
    shapes = {}
    with shapefile.Reader(f"{ZIP}/pak_admin3.shp") as r:
        for sr in r.iterShapeRecords():
            rec = sr.record.as_dict()
            if rec["adm1_name"] not in ("Punjab", "Islamabad"):
                continue
            unit = BOUNDARY_TO_UNIT.get(rec["adm3_name"], rec["adm3_name"])
            pts, cuts = np.array(sr.shape.points)[:, :2], list(sr.shape.parts) + [len(sr.shape.points)]
            shapes.setdefault(unit, []).extend(pts[a:b] for a, b in zip(cuts, cuts[1:]))
    assert len(shapes) == 37
    return shapes


def outline(rings):
    """Lines to draw, without the border between districts merged into one unit."""
    seg = [(tuple(a), tuple(b)) for r in rings for a, b in zip(r[:-1], r[1:])]
    n = Counter(tuple(sorted(s)) for s in seg)
    once = [s for s in seg if n[tuple(sorted(s))] == 1]
    return rings if len(once) == len(seg) else once


def centroid(ring):
    x, y = ring[:, 0] - ring[0, 0], ring[:, 1] - ring[0, 1]
    c = x[:-1] * y[1:] - x[1:] * y[:-1]
    a = c.sum() * 3
    return ring[0] + np.array([((x[:-1] + x[1:]) * c).sum(), ((y[:-1] + y[1:]) * c).sum()]) / a


def draw_map(ax, s, shapes, fs):
    s = s.set_index("unit")
    for unit, rings in shapes.items():
        row = s.loc[unit]
        path = MPath.make_compound_path(*[MPath(r, closed=True) for r in rings])
        color = GROUP_COLOR[row.group_headline]
        ax.add_patch(PathPatch(path, facecolor=color, edgecolor=color, lw=0.3))
        if row.group == "rainfed":
            ax.add_patch(PathPatch(path, facecolor="none", edgecolor="white", hatch="////", lw=0))
        ax.add_collection(LineCollection(outline(rings), colors="white", linewidths=0.8))
        x, y = centroid(max(rings, key=len))
        ax.text(x, y, SHORT.get(unit, unit).replace(" ", "\n") + ("*" if row.uncertain else ""), fontsize=fs,
                ha="center", va="center", linespacing=0.9, path_effects=HALO)
    ax.autoscale_view()
    ax.set_aspect(1 / np.cos(np.radians(31)))
    ax.axis("off")


def map_legend(fig, y, fs):
    h = [Patch(color=c, label=f"{g.title()} third") for g, c in GROUP_COLOR.items()]
    h += [Patch(facecolor=MUTED, edgecolor="white", hatch="////", label="Rainfed (ranked separately)"),
          Line2D([], [], ls="", marker="$*$", color=INK, label="Uncertain: a stress test changes its group")]
    fig.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, y), ncol=5, frameon=False, fontsize=fs,
               handlelength=1.6, columnspacing=1.4)


def draw_scatter(ax, s, xlim, ylim, fs):
    for wp in (0.75, 1.0, 1.25):
        x = np.array(xlim)
        ax.plot(x, x * 10 * wp / 1000, color="#c4c4c4", lw=0.8, zorder=1)
        xe = min(xlim[1], ylim[1] * 100 / wp)
        ax.text(xe - 1, xe * wp / 100, f"{wp:g} kg/m³", fontsize=fs, color=MUTED, ha="right", va="bottom",
                path_effects=HALO)
    for kind, g in s.groupby("group"):
        ax.scatter(g.aeti_mm, g.crs_yield_kg_ha / 1000, s=34, color=KIND_COLOR[kind], edgecolor="white", lw=1,
                   marker="o" if kind == "irrigated" else "D", label=kind.title(), zorder=3)
    for r in s[s.unit.isin(SCATTER_LABELS)].itertuples():
        dx, dy, ha = SCATTER_LABELS.get((r.unit, r.season), SCATTER_LABELS[r.unit])
        ax.annotate(r.unit, (r.aeti_mm, r.crs_yield_kg_ha / 1000), xytext=(dx, dy), textcoords="offset points",
                    ha=ha, fontsize=fs, path_effects=HALO, zorder=4)
    ax.set(xlim=xlim, ylim=ylim)
    ax.set_xlabel("Water consumed, Nov–Apr (mm)", fontsize=fs + 1)
    ax.set_ylabel("Wheat yield (t/ha)", fontsize=fs + 1)
    ax.tick_params(labelsize=fs)
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def draw_ranked(ax, s):
    y, ticks = 0, []
    for kind in ("irrigated", "rainfed"):
        ax.text(0.6, y - 0.1, f"{kind.title()} districts", fontsize=9, weight="bold", va="center")
        y += 1
        for r in s[s.group == kind].sort_values("headline", ascending=False).itertuples():
            c = GROUP_COLOR[r.group_headline]
            ax.plot([r.headline_min, r.headline_max], [y, y], color=c, lw=2, solid_capstyle="round", zorder=2)
            ax.scatter(r.headline, y, s=48, color=c, edgecolor="white", lw=1.2, zorder=3)
            ticks.append((y, r.unit + ("*" if r.uncertain else "")))
            y += 1
        y += 0.6
    ax.set_yticks([t[0] for t in ticks], [t[1] for t in ticks], color=INK)
    ax.set(ylim=(y - 0.4, -0.8), xlim=(0.58, 1.52), xlabel="Wheat per m³ of water consumed (kg/m³)")
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, facecolor="white")
    plt.close(fig)


def main():
    df = pd.read_csv(DATA / "ranking.csv")
    water = pd.read_csv(DATA / "water_applied_vs_consumed.csv").set_index("unit")
    by = {s: df[df.season == s] for s in SEASONS}
    shapes = load_shapes()
    lims = dict(xlim=(210, 405), ylim=(1.4, 4.6))

    fig, axes = plt.subplots(1, 2, figsize=(14, 8.6))
    fig.subplots_adjust(0.01, 0.02, 0.99, 0.84, 0.02)
    fig.text(0.02, 0.955, "Wheat per cubic metre of water consumed: Punjab districts in thirds", fontsize=16, weight="bold")
    for ax, s in zip(axes, SEASONS):
        draw_map(ax, by[s], shapes, 6.5)
        ax.set_title(s, fontsize=12, loc="left", x=0.06)
    map_legend(fig, 0.94, 9)
    save(fig, "map.png")

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8), sharey=True)
    fig.subplots_adjust(0.06, 0.1, 0.98, 0.82, 0.07)
    fig.text(0.02, 0.945, "Wheat yield against water consumed, by district", fontsize=15, weight="bold")
    for ax, s in zip(axes, SEASONS):
        draw_scatter(ax, by[s], fs=8, **lims)
        ax.set_title(s, fontsize=11, loc="left")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.015, 0.935), ncol=2,
               frameon=False)
    fig.text(0.98, 0.905, "Grey lines: equal water productivity", ha="right", color=MUTED)
    save(fig, "scatter.png")

    fig, axes = plt.subplots(1, 2, figsize=(13, 10.5))
    fig.subplots_adjust(0.115, 0.05, 0.985, 0.875, 0.3)
    fig.text(0.02, 0.965, "Water productivity by district, with stress-test range", fontsize=15, weight="bold")
    fig.text(0.02, 0.942, "Dot: main result. Line: lowest to highest across 50% and 70% masks and an 11 Nov–20 Apr "
             "season. The short season gives the high end.\nOrder is by value; read the thirds, not exact places.",
             color=MUTED, va="center", linespacing=1.4)
    for ax, s in zip(axes, SEASONS):
        draw_ranked(ax, by[s])
        ax.set_title(s, fontsize=11, loc="left")
    h = [Line2D([], [], marker="o", lw=2, color=c, label=f"{g.title()} third") for g, c in GROUP_COLOR.items()]
    h.append(Line2D([], [], ls="", marker="$*$", color=INK, label="Uncertain: a stress test changes its group"))
    fig.legend(handles=h, loc="upper left", bbox_to_anchor=(0.012, 0.93), ncol=4, frameon=False)
    # the subtitle's claim about the short season must hold for every row
    assert (df.headline_max == df.headline_mask60_short).all()
    save(fig, "ranked.png")

    one_page(by, water, shapes, lims)


def one_page(by, water, shapes, lims):
    irr = {s: by[s][by[s].group == "irrigated"] for s in SEASONS}
    rho = {s: spearman(irr[s].headline, irr[s].crosscheck) for s in SEASONS}
    same = {s: int((irr[s].group_headline == irr[s].group_crosscheck).sum()) for s in SEASONS}
    rng = {s: (irr[s].headline.min(), irr[s].headline.max()) for s in SEASONS}
    cover = 100 * by["2023-24"].wheat_pixel_ha.sum() / by["2023-24"].crs_area_ha.sum()
    lay, bhk = water.loc["Layyah"], water.loc["Bhakkar"]
    others = water[(water.group == "irrigated") & ~water.index.isin(["Layyah", "Bhakkar"])].applied_to_consumed

    fig = plt.figure(figsize=(8.27, 11.69))
    L, R = 0.06, 0.94

    def para(x, y, text, width, fs=8.2, **k):
        t = "\n".join(textwrap.fill(p, width) for p in text.split("\n"))
        fig.text(x, y, t, fontsize=fs, va="top", linespacing=1.4, **k)

    fig.text(L, 0.962, "How much wheat do Punjab's districts grow per m³ of water?", fontsize=15, weight="bold")
    para(L, 0.950, f"Irrigated districts produced {rng['2022-23'][0]:.2f}–{rng['2022-23'][1]:.2f} kg of wheat per m³ of water "
         f"consumed in 2022-23 and {rng['2023-24'][0]:.2f}–{rng['2023-24'][1]:.2f} in 2023-24. A satellite-only "
         f"cross-check ranks districts differently, so treat the thirds as indicative.", 112, 9)
    map_legend(fig, 0.912, 7)
    for i, s in enumerate(SEASONS):
        ax = fig.add_axes([0.035 + 0.475 * i, 0.515, 0.465, 0.375])
        draw_map(ax, by[s], shapes, 5)
        ax.set_title(s, fontsize=9.5, loc="left", x=0.04, y=0.93)

    ax = fig.add_axes([0.105, 0.29, 0.40, 0.19])
    draw_scatter(ax, by["2023-24"], fs=6.3, **lims)
    ax.legend(loc="upper left", frameon=False, fontsize=6.5, handletextpad=0.2, borderpad=0)
    fig.text(L, 0.495, "Yield against water consumed, 2023-24", fontsize=9.5, weight="bold")

    x = 0.55
    fig.text(x, 0.495, "How far to trust the ranking", fontsize=9.5, weight="bold")
    para(x, 0.483, f"Rank agreement (Spearman) between the main result and the cross-check, irrigated districts: "
         f"{rho['2022-23']:.2f} in 2022-23 and {rho['2023-24']:.2f} in 2023-24, where 1 is full agreement. Both put a "
         f"district in the same third in {same['2022-23']} and {same['2023-24']} of 32 cases.", 54)
    fig.text(x, 0.387, "Irrigation applied vs water consumed", fontsize=9.5, weight="bold")
    para(x, 0.375, f"2023-24. Layyah: {lay.applied_mm:.0f} mm applied, {lay.aeti_mm:.0f} mm consumed ({lay.applied_to_consumed:.2f}×). "
         f"Bhakkar: {bhk.applied_mm:.0f} and {bhk.aeti_mm:.0f} mm ({bhk.applied_to_consumed:.2f}×). The other irrigated "
         f"districts range from {others.min():.2f}× to {others.max():.2f}×. Water consumed also includes rain and soil "
         f"moisture. These figures do not show why districts differ.", 54)

    fig.text(L, 0.237, "Method", fontsize=9.5, weight="bold")
    para(L, 0.225, "Main result = Crop Reporting Service (CRS) yield ÷ seasonal evapotranspiration from FAO WaPOR v3 "
         "(100 m), averaged over pixels that are at least 60% winter cereals in ESA WorldCereal 2021.\n"
         "Season: 1 November to 30 April. 37 units: Punjab's districts plus Islamabad, with recently created "
         "districts merged back. Thirds are set separately for 32 irrigated and 5 rainfed districts.\n"
         "Cross-check = yield estimated from WaPOR plant growth (NPP) ÷ the same water.\n"
         "Stress tests: 50% and 70% masks, and an 11 November to 20 April season.", 66, 7.2)
    fig.text(x, 0.237, "Limits", fontsize=9.5, weight="bold")
    para(x, 0.225, f"• The 2021 crop mask is used for both seasons and includes barley and rye. It covers {cover:.0f}% of "
         "the CRS wheat area in 2023-24, and under 40% in Rawalpindi, Jhelum, Islamabad, Gujrat, Khushab and Bhakkar.\n"
         "• CRS yields cover the whole district; water is measured only on masked pixels.\n"
         "• Only five rainfed districts, and all five change group between seasons.\n"
         "• The cross-check's above-ground share (0.70) is provisional. It affects the cross-check's level, not any "
         "ranking.\n"
         "• The irrigation data was transcribed from a stored copy of the CRS PDF. Its unirrigated total is 14 "
         "thousand acres above the PDF's. The Lahore and Chakwal entries are unclear in the source.", 62, 7.2)
    fig.text(L, 0.025, "Sources: CRS Punjab, Final Rabi Estimates 2023-24; FAO WaPOR v3 L2 AETI and NPP; "
             "ESA WorldCereal 2021 v100.", fontsize=6.8, color=MUTED)
    low = by["2023-24"].query("mask_pct_crs < 40").unit
    assert set(low) == {"Rawalpindi", "Jhelum", "Islamabad", "Gujrat", "Khushab", "Bhakkar"}
    fig.savefig(OUT / "summary.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
