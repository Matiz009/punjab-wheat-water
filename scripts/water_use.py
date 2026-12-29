"""Seasonal AETI, NPP and wheat pixel area per boundary district, on the WaPOR 100 m grid.

Usage: water_use.py [--variants mask60 mask50 mask70 mask60_short] [--only NAME ...]
"""
import argparse
import calendar
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ee
import pandas as pd
import shapefile

from units import BOUNDARY_TO_UNIT, RAINFED

ROOT = Path(__file__).resolve().parents[1]
ZIP = ROOT / "data/raw/pak_admin_boundaries.shp.zip"
OUT = ROOT / "data/processed"
WAPOR = "projects/UNFAO/wapor/v3/"
BANDS = {"aeti": "L2-AETI-D", "npp": "L2-NPP-D"}
UNITS = {"aeti": "mm/day", "npp": "gC/m²/day"}
# window: season -> (start, end exclusive, dekads, days)
WINDOWS = {
    "full": {"2022-23": ("2022-11-01", "2023-05-01", 18, 181), "2023-24": ("2023-11-01", "2024-05-01", 18, 182)},
    "short": {"2022-23": ("2022-11-11", "2023-04-21", 16, 161), "2023-24": ("2023-11-11", "2024-04-21", 16, 162)},
}
SEASONS = list(WINDOWS["full"])
VARIANTS = {"mask60": (60, "full"), "mask50": (50, "full"), "mask70": (70, "full"), "mask60_short": (60, "short")}


def dekad_days(index):
    """Calendar days from an index such as WAPOR-3_L2-NPP-D_2022-11-D3."""
    year, month, dekad = index.split("_")[-1].split("-")
    if dekad in ("D1", "D2"):
        return 10
    return calendar.monthrange(int(year), int(month))[1] - 20


def seasonal(var, season, window="full"):
    """Seasonal total in mm or gC/m2; pixels missing any dekad are masked."""
    start, end, dekads, expected = WINDOWS[window][season]
    col = ee.ImageCollection(WAPOR + BANDS[var]).filterDate(start, end)
    meta = col.reduceColumns(ee.Reducer.toList(4), ["system:index", "scale", "offset", "measureUnit"]).get("list").getInfo()
    days = [dekad_days(m[0]) for m in meta]
    if len(meta) != dekads or sum(days) != expected or {m[3] for m in meta} != {UNITS[var]}:
        raise SystemExit(f"{var} {season}: {len(meta)} images, {sum(days)} days, units {set(m[3] for m in meta)}")
    print(f"{var} {season} {window}: {dekads} dekads, {sum(days)} days, scale {set(m[1] for m in meta)}, offset {set(m[2] for m in meta)}")
    images = [ee.Image(f"{WAPOR}{BANDS[var]}/{i}").multiply(s).add(o).multiply(n).toDouble()
              for (i, s, o, _), n in zip(meta, days)]
    ic = ee.ImageCollection(images)
    return ic.sum().updateMask(ic.count().eq(dekads))


def wheat_share(proj):
    """Winter cereal share of each WaPOR pixel. Masked WorldCereal pixels are non-cropland: 0."""
    wc = (ee.ImageCollection("ESA/WorldCereal/2021/MODELS/v100")
          .filter(ee.Filter.eq("product", "wintercereals")).select("classification"))
    native = wc.first().projection()
    return (wc.mosaic().eq(100).unmask(0).setDefaultProjection(native)
            .reduceResolution(ee.Reducer.mean(), maxPixels=512).reproject(proj))


def districts():
    with shapefile.Reader(f"{ZIP}/pak_admin3.shp") as r:
        return sorted(((x.record["adm3_name"], x.shape.__geo_interface__) for x in r.shapeRecords()
                       if x.record["adm1_name"] in ("Punjab", "Islamabad")), key=lambda t: t[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", choices=list(VARIANTS), default=["mask60"])
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    if not os.environ.get("EE_PROJECT"):
        sys.exit("Set EE_PROJECT to your Earth Engine project ID.")
    ee.Initialize(project=os.environ["EE_PROJECT"])

    proj = ee.ImageCollection(WAPOR + BANDS["aeti"]).filterDate("2022-11-01", "2022-11-02").first().projection()
    info = proj.getInfo()
    share = wheat_share(proj)
    area = ee.Image.pixelArea()
    totals = {(w, season, var): seasonal(var, season, w)
              for w in sorted({VARIANTS[v][1] for v in args.variants}) for season in SEASONS for var in BANDS}
    bands = [share.multiply(area).rename("cereal_m2")]
    for v in args.variants:
        threshold, window = VARIANTS[v]
        wheat = share.gte(threshold / 100)
        bands.append(wheat.multiply(area).rename(f"{v}_mask_m2"))
        for season in SEASONS:
            for var in BANDS:
                total = totals[window, season, var].updateMask(wheat)
                bands += [total.multiply(area).rename(f"{v}_{var}_{season}"),
                          area.updateMask(total.mask()).rename(f"{v}_{var}_m2_{season}")]
    stack = ee.Image.cat(bands)

    def run(item):
        name, geo = item
        t = time.time()
        res = stack.reduceRegion(ee.Reducer.sum(), ee.Geometry(geo, None, False), crs=info["crs"],
                                 crsTransform=info["transform"], maxPixels=1e10, tileScale=2).getInfo()
        print(f"  {name} {time.time() - t:.0f}s", flush=True)
        return {"district": name, **{k: v or 0 for k, v in res.items()}}

    items = [d for d in districts() if not args.only or d[0] in args.only]
    with ThreadPoolExecutor(24) as pool:
        raw = pd.DataFrame(pool.map(run, items))
    raw["unit"] = raw.district.replace(BOUNDARY_TO_UNIT)
    g = raw.drop(columns="district").groupby("unit").sum()
    for v in args.variants:
        report(g, v, bool(args.only))


def report(g, v, partial):
    rows = []
    for season in SEASONS:
        for unit, r in g.iterrows():
            row = {"unit": unit, "season": season, "group": "rainfed" if unit in RAINFED else "irrigated",
                   "wheat_pixel_ha": r[f"{v}_mask_m2"] / 1e4, "cereal_10m_ha": r["cereal_m2"] / 1e4}
            for var, col in (("aeti", "aeti_mm"), ("npp", "npp_gc_m2")):
                valid = r[f"{v}_{var}_m2_{season}"]
                row[col] = r[f"{v}_{var}_{season}"] / valid if valid else None
                row[f"{var}_valid_pct"] = 100 * valid / r[f"{v}_mask_m2"] if valid else None
            rows.append(row)
    df = pd.DataFrame(rows)
    print(f"\n== {v} ==  units: {df.unit.nunique()}")
    if partial:
        print(df.round(2).to_string(index=False))
        return
    df.round(3).to_csv(OUT / f"water_use_{v}.csv", index=False)
    print("min valid %:", df.aeti_valid_pct.min().round(3), df.npp_valid_pct.min().round(3))
    print("under 5,000 ha:", df[df.wheat_pixel_ha < 5000].unit.unique().tolist())
    out = df[(df.group == "irrigated") & ~df.aeti_mm.between(250, 500)]
    print("irrigated outside 250-500 mm:", list(zip(out.unit, out.season, out.aeti_mm.round(0))))


if __name__ == "__main__":
    main()
