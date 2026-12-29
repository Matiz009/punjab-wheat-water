"""Print admin 2 and admin 3 lists and name mismatches between the three inputs."""
import csv
from pathlib import Path

import pandas as pd
import shapefile

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
ZIP = RAW / "pak_admin_boundaries.shp.zip"


def units(level):
    with shapefile.Reader(f"{ZIP}/pak_admin{level}.shp") as r:
        recs = [x.as_dict() for x in r.records()]
    return sorted(x[f"adm{level}_name"] for x in recs if x["adm1_name"] in ("Punjab", "Islamabad"))


def main():
    a2, a3 = units(2), units(3)
    crs = pd.read_csv(ROOT / "data/processed/crs_wheat_as_printed.csv")
    pdf = sorted(crs.loc[crs.level == "district", "name"].unique())
    with open(RAW / "crs_water_2023_24.csv", encoding="utf-8-sig") as f:
        water = sorted(r["district"] for r in csv.DictReader(f))
    print(f"admin 2 ({len(a2)}):", ", ".join(a2))
    print(f"admin 3 ({len(a3)}):", ", ".join(a3))
    for label, names in (("Rabi PDF", pdf), ("water CSV", water)):
        print(f"\n{label} ({len(names)}) vs admin 3")
        print("  only in", label + ":", ", ".join(sorted(set(names) - set(a3))))
        print("  only in admin 3:", ", ".join(sorted(set(a3) - set(names))))
    print("\nRabi PDF vs water CSV")
    print("  only in PDF:", ", ".join(sorted(set(pdf) - set(water))))
    print("  only in CSV:", ", ".join(sorted(set(water) - set(pdf))))


if __name__ == "__main__":
    main()
