"""Water productivity, groups, stress tests and the irrigation comparison.

Groups are thirds within irrigated and rainfed districts separately, per season.
A district is "uncertain" when any stress test moves it to a different group.
"""
from pathlib import Path

import pandas as pd

from units import NPP_TO_DRY_KG_HA, WHEAT_ABOVE_GROUND, WHEAT_HARVEST_INDEX, WHEAT_MOISTURE

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/processed"
BASE = "mask60"
STRESS = ["mask50", "mask70", "mask60_short"]
LABELS = ["top", "middle", "bottom"]
M3_PER_MAF = 1233.48e6
KEY = ["unit", "season"]
CSV_TO_UNIT = {"D.G. Khan": "Dera Ghazi Khan", "M.B. Din": "Mandi Bahauddin",
               "T.T. Singh": "Toba Tek Singh", "R.Y. Khan": "Rahim Yar Khan"}


def add_groups(df, col):
    g = df.groupby(["season", "group"])[col]
    pos = g.rank(ascending=False, method="first") - 1
    return (pos * 3 // g.transform("size")).astype(int).map(dict(enumerate(LABELS)))


def spearman(a, b):
    return a.rank().corr(b.rank())


def main():
    crs = pd.read_csv(OUT / "crs_wheat_units.csv")
    base = pd.read_csv(OUT / f"water_use_{BASE}.csv")
    df = base.merge(crs, on=KEY, validate="1:1")
    assert len(df) == 74 and df[["aeti_mm", "npp_gc_m2", "crs_yield_kg_ha"]].notna().all().all()
    df["crs_area_ha"] = df.area_000ac * 1000 / 2.47105
    df["mask_pct_crs"] = 100 * df.wheat_pixel_ha / df.crs_area_ha
    df["headline"] = df.crs_yield_kg_ha / (df.aeti_mm * 10)
    df["npp_yield_kg_ha"] = (df.npp_gc_m2 * NPP_TO_DRY_KG_HA * WHEAT_ABOVE_GROUND
                             * WHEAT_HARVEST_INDEX / (1 - WHEAT_MOISTURE))
    df["crosscheck"] = df.npp_yield_kg_ha / (df.aeti_mm * 10)
    df["group_headline"] = add_groups(df, "headline")
    df["group_crosscheck"] = add_groups(df, "crosscheck")
    for v in STRESS:
        w = pd.read_csv(OUT / f"water_use_{v}.csv")[KEY + ["aeti_mm"]].rename(columns={"aeti_mm": "a"})
        df = df.merge(w, on=KEY, validate="1:1")
        df[f"headline_{v}"] = df.crs_yield_kg_ha / (df.pop("a") * 10)
        df[f"group_{v}"] = add_groups(df, f"headline_{v}")
    vals = ["headline"] + [f"headline_{v}" for v in STRESS]
    df["headline_min"], df["headline_max"] = df[vals].min(axis=1), df[vals].max(axis=1)
    changed = pd.DataFrame({v: df[f"group_{v}"] != df.group_headline for v in STRESS})
    df["uncertain"] = changed.any(axis=1)
    df["changed_by"] = [", ".join(c for c in STRESS if r[c]) for _, r in changed.iterrows()]
    df.round(8).to_csv(OUT / "ranking.csv", index=False)

    for season, s in df.groupby("season"):
        print(f"\n=== {season} ===")
        for grp, g in s.groupby("group"):
            print(f"[{grp}] headline {g.headline.min():.2f}-{g.headline.max():.2f}, cross-check "
                  f"{g.crosscheck.min():.2f}-{g.crosscheck.max():.2f} kg/m3; Spearman {spearman(g.headline, g.crosscheck):.2f} (n={len(g)}); "
                  f"same group in both methods {(g.group_headline == g.group_crosscheck).sum()}/{len(g)}")
            for lab in LABELS:
                x = g[g.group_headline == lab].sort_values("unit")
                print(f"  {lab}:", ", ".join(n + ("*" if u else "") for n, u in zip(x.unit, x.uncertain)))
            for v in STRESS:
                print(f"    {v}: {(g[f'group_{v}'] != g.group_headline).sum()} change group")
        print("uncertain:", "; ".join(f"{u} ({c})" for u, c in zip(s.unit, s.changed_by) if c))
    p = df.pivot(index="unit", columns="season", values=["headline", "group_headline"])
    moved = p[p["group_headline"]["2022-23"] != p["group_headline"]["2023-24"]]
    print("\nCHANGE GROUP BETWEEN SEASONS\n", moved["group_headline"].to_string())
    print("\nDIRECTION 2022-23 to 2023-24: units up")
    q = df.pivot(index="unit", columns="season")
    for c in ("aeti_mm", "npp_gc_m2", "crs_yield_kg_ha", "headline", "crosscheck"):
        print(f"  {c}: {(q[c]['2023-24'] > q[c]['2022-23']).sum()}/37")
    t = df[df.season == "2023-24"].sort_values("mask_pct_crs")
    print("\nMASK AREA vs CRS AREA 2023-24 (%)\n", ", ".join(f"{u} {m:.0f}" for u, m in zip(t.unit, t.mask_pct_crs)))
    print("Punjab total %.0f%%" % (100 * t.wheat_pixel_ha.sum() / t.crs_area_ha.sum()))

    w = pd.read_csv(ROOT / "data/raw/crs_water_2023_24.csv")
    w["unit"] = w.district.replace(CSV_TO_UNIT)
    w = t.merge(w[["unit", "water_applied_maf", "note"]], on="unit", validate="1:1")
    assert len(w) == 37
    prod_kg = w.production_000t * 1e6
    w["applied_m3"] = w.water_applied_maf * M3_PER_MAF
    w["applied_mm"] = w.applied_m3 / w.crs_area_ha / 10
    w["applied_m3_kg"] = w.applied_m3 / prod_kg
    w["consumed_m3_kg"] = 1 / w.headline
    w["applied_to_consumed"] = w.applied_mm / w.aeti_mm
    cols = ["unit", "group", "aeti_mm", "applied_mm", "consumed_m3_kg", "applied_m3_kg", "applied_to_consumed", "note"]
    w[cols].round(4).to_csv(OUT / "water_applied_vs_consumed.csv", index=False)
    print("\nAPPLIED vs CONSUMED 2023-24")
    print(w[cols].sort_values("applied_to_consumed", ascending=False).round(2).to_string(index=False))
    print("Punjab applied m3/kg: %.3f" % (w.applied_m3.sum() / prod_kg.sum()))
    print("\nOkara:\n", df[df.unit == "Okara"][["season", "headline", "headline_min", "headline_max", "crosscheck", "npp_yield_kg_ha", "crs_yield_kg_ha"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
