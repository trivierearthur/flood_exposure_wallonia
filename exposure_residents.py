"""Estimate residents and land in flood hazard zones, per municipality (Liège province)."""

from pathlib import Path
import geopandas as gpd
import pandas as pd

sectors = gpd.read_file(next(Path("data/sectors").rglob("*.shp")))
sectors = sectors[sectors["T_PROVI_FR"].str.contains("Liège", na=False)].to_crs(31370)

pop = pd.read_csv(
    next(Path("data/population").rglob("*.txt")),
    sep="|",
    dtype=str,
    encoding="utf-8-sig",
)
pop["TOTAL"] = pop["TOTAL"].astype(int)
residents = pop.groupby("CD_SECTOR")["TOTAL"].sum()
sectors["residents"] = sectors["CS01012026"].map(residents)
print(
    "Sectors without population data:",
    int(sectors["residents"].isna().sum()),
    "of",
    len(sectors),
)
sectors["residents"] = sectors["residents"].fillna(0)

print("Loading flood map, please wait...")
flood = gpd.read_file(
    next(Path("data/flood_liege").rglob("ALEA_INOND__ALEA.shp"))
).to_crs(31370)
flood["geometry"] = flood.geometry.make_valid()
level = flood["VALEUR"].str.lower()
print(flood["VALEUR"].value_counts())
scenarios = {
    "all": level.notna(),  # every level
    "low_up": ~level.str.contains("très faible", na=True),  # without "very low"
    "high": level.str.contains("élev", na=False),
}
if not scenarios["high"].any():
    raise SystemExit("No 'high' level found: check the VALEUR values above.")

rows = []
for (code, name), town in sectors.groupby(["CNIS5_2026", "T_MUN_FR"]):
    outline = town.geometry.union_all()
    near = flood.iloc[flood.sindex.query(outline, predicate="intersects")]
    row = {
        "nis_code": str(int(code)),
        "municipality": name,
        "residents": int(town["residents"].sum()),
    }
    for key, mask in scenarios.items():
        part = gpd.clip(near[mask.loc[near.index]], outline)
        part = part[part.geom_type.isin(["Polygon", "MultiPolygon"])]
        if len(part):
            zone = part.geometry.union_all()
            share = town.geometry.intersection(zone).area / town.geometry.area
        else:
            share = town.geometry.area * 0
        row[f"land_{key}_pct"] = round(
            100 * (share * town.geometry.area).sum() / town.geometry.area.sum(), 2
        )
        row[f"res_{key}"] = int(round((share * town["residents"]).sum()))
    rows.append(row)
    print(name, "done")

result = pd.DataFrame(rows).sort_values("res_low_up", ascending=False)
result.to_csv("exposure_liege.csv", index=False, encoding="utf-8-sig")
print(result.head(10).to_string(index=False))
