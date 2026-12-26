"""Flood hazard share for every municipality in Liège province."""

from pathlib import Path
import geopandas as gpd
import pandas as pd

sectors = gpd.read_file(next(Path("data/sectors").rglob("*.shp")))
sectors = sectors[sectors["T_PROVI_FR"].str.contains("Liège", na=False)]
towns = sectors.to_crs(31370).dissolve(by=["CNIS5_2026", "T_MUN_FR"]).reset_index()
print(f"{len(towns)} municipalities found")

print("Loading flood map, please wait...")
path = next(Path("data/flood_liege").rglob("ALEA_INOND__ALEA.shp"))
flood = gpd.read_file(path).to_crs(31370)
flood["geometry"] = flood.geometry.make_valid()

rows = []
for town in towns.itertuples():
    clipped = gpd.clip(flood, town.geometry)
    polygons = clipped[clipped.geom_type.isin(["Polygon", "MultiPolygon"])]
    area = polygons.geometry.union_all().area if len(polygons) else 0
    rows.append(
        {
            "nis_code": town.CNIS5_2026,
            "municipality": town.T_MUN_FR,
            "flood_share_pct": round(100 * area / town.geometry.area, 2),
        }
    )
    print(town.T_MUN_FR, "done")

result = pd.DataFrame(rows).sort_values("flood_share_pct", ascending=False)
result.to_csv("flood_share_liege.csv", index=False, encoding="utf-8-sig")
print(result.head(10).to_string(index=False))
