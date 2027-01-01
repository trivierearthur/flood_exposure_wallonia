"""Does the server's conversion to latitude/longitude move the shapes? Uses 100 shapes per layer."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen
import geopandas as gpd
import truststore

truststore.inject_into_ssl()
URL = "https://geoservices.wallonie.be/arcgis/rest/services/EAU/ZONES_INONDEES/MapServer"

def fetch(url, params):
    with urlopen(url, urlencode(params).encode(), timeout=60) as response:
        data = json.load(response)
    if "error" in data:
        raise SystemExit(f"Server error: {data['error']}")
    return data

for layer in fetch(URL, {"f": "json"})["layers"]:
    if "inondables" in layer["name"].lower() or layer.get("subLayerIds"):
        continue
    query = f"{URL}/{layer['id']}/query"
    ids = fetch(query, {"where": "1=1", "returnIdsOnly": "true", "f": "json"})["objectIds"][:100]
    got = {}
    for crs in (31370, 4326):
        data = fetch(query, {"objectIds": ",".join(map(str, ids)), "outSR": crs,
                             "outFields": "*", "f": "geojson"})
        shapes = gpd.GeoDataFrame.from_features(data["features"], crs=crs)
        got[crs] = shapes.to_crs(31370).geometry.centroid
    if len(got[31370]) != len(got[4326]):
        print(layer["name"], ": the two answers differ in size, cannot compare")
        continue
    gap = got[31370].distance(got[4326])
    print(f"{layer['name']}: typical shift {gap.median():.1f} m, largest {gap.max():.1f} m")
