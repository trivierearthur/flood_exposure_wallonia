"""Compare the July 2021 flooded areas with the mapped hazard zones (Liège province)."""

from pathlib import Path
import geopandas as gpd
import pandas as pd

FILE = None  # set to a file name if several polygon layers are listed

files = list(Path("data/floods_2021").rglob("*.shp"))
polys = [
    f for f in files if "Polygon" in str(gpd.read_file(f, rows=1).geom_type.tolist())
]
if FILE:
    polys = [f for f in polys if f.name == FILE]
if len(polys) != 1:
    raise SystemExit(f"Set FILE to one of: {[f.name for f in polys]}")

sectors = gpd.read_file(next(Path("data/sectors").rglob("*.shp")))
sectors = sectors[sectors["T_PROVI_FR"].str.contains("Liège", na=False)].to_crs(31370)
pop = pd.read_csv(
    next(Path("data/population").rglob("*.txt")),
    sep="|",
    dtype=str,
    encoding="utf-8-sig",
)
residents = (
    pop.assign(TOTAL=pop["TOTAL"].astype(int)).groupby("CD_SECTOR")["TOTAL"].sum()
)
sectors["residents"] = sectors["CS01012026"].map(residents).fillna(0)

print("Loading maps, please wait...")


def load(path):
    g = gpd.read_file(path).to_crs(31370)
    g["geometry"] = g.geometry.make_valid()
    return g[g.geom_type.isin(["Polygon", "MultiPolygon"])]


july = load(polys[0])
hazard = load(next(Path("data/flood_liege").rglob("ALEA_INOND__ALEA.shp")))


def union_in(layer, outline):
    near = layer.iloc[layer.sindex.query(outline, predicate="intersects")]
    merged = near.geometry.union_all().intersection(outline)
    # keep polygons only (touching borders can leave lines or points)
    parts = gpd.GeoSeries([merged], crs=31370).explode()
    return parts[parts.geom_type == "Polygon"].union_all()


rows, shapes = [], []
for (code, name), town in sectors.groupby(["CNIS5_2026", "T_MUN_FR"]):
    outline = town.geometry.union_all()
    flooded = union_in(july, outline)
    outside = flooded.difference(union_in(hazard, outline)) if flooded.area else flooded
    share = town.geometry.intersection(flooded).area / town.geometry.area
    rows.append(
        {
            "nis_code": str(int(code)),
            "res_2021": int(round((share * town["residents"]).sum())),
            "flooded_2021_km2": round(flooded.area / 1e6, 3),
            "outside_pct": (
                round(100 * outside.area / flooded.area, 1) if flooded.area else 0
            ),
        }
    )
    if flooded.area:
        shapes.append(flooded)
    print(name, "done")

result = pd.DataFrame(rows)
result.to_csv("july2021_liege.csv", index=False)
gpd.GeoSeries(shapes, crs=31370).simplify(10).to_crs(4326).to_file(
    "july2021_liege.geojson", driver="GeoJSON"
)
print(result.sort_values("res_2021", ascending=False).head(10).to_string(index=False))
