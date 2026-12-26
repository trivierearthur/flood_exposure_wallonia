"""Download the July 2021 flooded areas around Liège province from the SPW map server."""

import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
import geopandas as gpd
import pandas as pd

URL = (
    "https://geoservices.wallonie.be/arcgis/rest/services/EAU/ZONES_INONDEES/MapServer"
)


def fetch(url, params):
    with urlopen(url, urlencode(params).encode(), timeout=180) as response:
        data = json.load(response)
    if "error" in data:
        raise SystemExit(f"Server error: {data['error']}")
    return data


sectors = gpd.read_file(next(Path("data/sectors").rglob("*.shp")))
sectors = sectors[sectors["T_PROVI_FR"].str.contains("Liège", na=False)]
box = ",".join(str(int(v)) for v in sectors.to_crs(31370).total_bounds)

parts = []
for layer in fetch(URL, {"f": "json"})["layers"]:
    # "inondables" is the modelled flood zone, not what was flooded in 2021
    if "inondables" in layer["name"].lower() or layer.get("subLayerIds"):
        continue
    offset = 0
    while True:
        data = fetch(
            f"{URL}/{layer['id']}/query",
            {
                "where": "1=1",
                "geometry": box,
                "geometryType": "esriGeometryEnvelope",
                "inSR": 31370,
                "outSR": 4326,
                "outFields": "",
                "resultOffset": offset,
                "resultRecordCount": 500,
                "f": "geojson",
            },
        )
        found = data.get("features", [])
        if not found:
            break
        parts.append(gpd.GeoDataFrame.from_features(found, crs=4326)[["geometry"]])
        offset += len(found)
        print(f"{layer['name']}: {offset} shapes")

if not parts:
    raise SystemExit("Nothing downloaded.")
july = pd.concat(parts, ignore_index=True).to_crs(31370)
july = july[july.geom_type.isin(["Polygon", "MultiPolygon"])]
folder = Path("data/floods_2021")
folder.mkdir(parents=True, exist_ok=True)
july.to_file(folder / "july2021.shp")
print(f"Saved {len(july)} shapes to {folder}")
