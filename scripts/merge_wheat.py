"""Merge CRS districts to 37 units: sum area and production, then recompute yield."""
from pathlib import Path

import pandas as pd

from units import KG_HA_PER_MAUND_ACRE, KG_PER_MAUND, PDF_TO_UNIT

OUT = Path(__file__).resolve().parents[1] / "data/processed"


def main():
    c = pd.read_csv(OUT / "crs_wheat_as_printed.csv")
    d = c[c.level == "district"].copy()
    d["unit"] = d["name"].replace(PDF_TO_UNIT)
    g = d.groupby(["unit", "season"]).agg(
        parts=("name", "size"), area_000ac=("area_000ac_total", "sum"),
        production_000t=("production_000t_total", "sum"),
        printed_kg_ha=("yield_kg_ha_total", "first")).reset_index()
    g["yield_maund_ac"] = g.production_000t * 1000 / KG_PER_MAUND / g.area_000ac
    g["crs_yield_kg_ha"] = g.yield_maund_ac * KG_HA_PER_MAUND_ACRE
    single = g[g.parts == 1]
    gap = (single.crs_yield_kg_ha / single.printed_kg_ha - 1).abs().max()
    print("units:", g.unit.nunique(), "| max gap to printed yield, unmerged units: %.2f%%" % (gap * 100))
    print(g.groupby("season")[["area_000ac", "production_000t"]].sum().round(1))
    print(g[g.parts > 1].drop(columns="printed_kg_ha").round(2).to_string(index=False))
    g.drop(columns="printed_kg_ha").round(3).to_csv(OUT / "crs_wheat_units.csv", index=False)


if __name__ == "__main__":
    main()
