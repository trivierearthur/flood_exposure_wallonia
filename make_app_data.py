"""Turn the raw data and results into the small files the dashboard needs (app_data/).

Run after exposure_residents.py and july2021.py.
"""
from pathlib import Path
import geopandas as gpd
import pandas as pd
from shapely.geometry import MultiPolygon

out = Path("app_data")
out.mkdir(exist_ok=True)

# Municipality shapes
sectors = gpd.read_file(next(Path("data/sectors").rglob("*.shp")))
sectors = sectors[sectors["T_PROVI_FR"].str.contains("Liège", na=False)].to_crs(31370)
towns = sectors.dissolve(by="CNIS5_2026", aggfunc="first").reset_index()
towns["geometry"] = towns.geometry.simplify(50)  # metres, keeps the map fast
towns["nis_code"] = towns["CNIS5_2026"].astype(int).astype(str)

# Flood shares and 2024 income
flood = pd.read_csv("exposure_liege.csv", dtype={"nis_code": str})
flood["res_low_up_pct"] = (100 * flood["res_low_up"] / flood["residents"]).round(1)
flood = flood.merge(pd.read_csv("july2021_liege.csv", dtype={"nis_code": str}), on="nis_code", how="left")
inc = pd.read_excel(next(Path("data/income").rglob("*.xlsx")))
needed = ["CD_YEAR", "CD_MUNTY_REFNIS", "MS_TOT_NET_TAXABLE_INC", "MS_TOT_RESIDENTS"]
if not set(needed) <= set(inc.columns):
    raise SystemExit(f"Unexpected income columns: {list(inc.columns)}")
inc = inc[inc["CD_YEAR"] == 2024].copy()
inc["nis_code"] = inc["CD_MUNTY_REFNIS"].astype(int).astype(str)
inc = inc.groupby("nis_code")[needed[2:]].sum().reset_index()
inc["income"] = inc["MS_TOT_NET_TAXABLE_INC"] / inc["MS_TOT_RESIDENTS"]

df = flood.merge(inc, on="nis_code", how="left")
df = df.merge(towns[["nis_code", "T_ARRD_FR"]], on="nis_code")
print("Municipalities without income data:", int(df["income"].isna().sum()))


df.to_csv(out / "municipalities.csv", index=False, encoding="utf-8")
towns[["nis_code", "geometry"]].to_crs(4326).to_file(out / "towns.geojson", driver="GeoJSON")

# Light copy of the July 2021 areas: no tiny patches, borders simplified (display only)
water = gpd.read_file("july2021_liege.geojson").to_crs(31370).explode(ignore_index=True)
water = water[(water.geom_type == "Polygon") & (water.area > 5000)].geometry.simplify(40)
one = MultiPolygon([g for g in water if g.geom_type == "Polygon" and not g.is_empty])
light = gpd.GeoSeries([one], crs=31370).to_crs(4326).to_json()
(out / "july2021.geojson").write_text(light, encoding="utf-8")

for f in out.iterdir():
    print(f.name, round(f.stat().st_size / 1e6, 1), "MB")
