"""Share of one municipality's area inside the Walloon flood hazard zones.

Install:  pip install geopandas pyogrio
"""

from pathlib import Path
import geopandas as gpd

# 1. Edit these paths after unzipping your downloads
SECTORS = Path("data/sectors")  # folder with the Statbel .shp (31370)
FLOOD = Path("data/flood_liege")  # folder with the Walloon .shp files
FLOOD_FILE = "ALEA_INOND__ALEA.shp"
MUNICIPALITY = "Verviers"

sectors = gpd.read_file(next(SECTORS.rglob("*.shp")))
print("Statbel columns:", list(sectors.columns))

if FLOOD_FILE is None:
    print("\nFlood layers found:")
    for f in FLOOD.rglob("*.shp"):
        info = gpd.read_file(f, rows=3)
        print(f.name, info.geom_type.unique(), list(info.columns))
    raise SystemExit("\nSet FLOOD_FILE to the hazard POLYGON layer, then rerun.")

# 2. Build the municipality outline from its statistical sectors
# Shapefiles shorten column names, so search every column for the town name
match = sectors.drop(columns="geometry").astype(str).eq(MUNICIPALITY).any(axis=1)
town = sectors[match].to_crs(31370)
if town.empty:
    raise SystemExit("Municipality not found: check the spelling of the name.")
town = town.dissolve()

# 3. Load only nearby flood polygons, then clip to the municipality
path = next(FLOOD.rglob(FLOOD_FILE))
flood = gpd.read_file(path, mask=town).to_crs(31370)
flood["geometry"] = flood.geometry.make_valid()
clipped = gpd.clip(flood, town)

# Merge overlapping polygons so no area is counted twice
flooded = clipped[clipped.geom_type.isin(["Polygon", "MultiPolygon"])]
flooded_m2 = flooded.geometry.union_all().area
share = 100 * flooded_m2 / town.geometry.area.iloc[0]
print(f"{MUNICIPALITY}: {share:.1f}% of area in a flood hazard zone")
