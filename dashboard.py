"""Linked flood exposure dashboard, Liège province."""
from pathlib import Path
import json
import geopandas as gpd
import pandas as pd
import plotly.graph_objects as go
from shapely.geometry import MultiPolygon
from dash import Dash, Input, Output, ctx, dcc, html

# Municipality shapes
sectors = gpd.read_file(next(Path("data/sectors").rglob("*.shp")))
sectors = sectors[sectors["T_PROVI_FR"].str.contains("Liège", na=False)].to_crs(31370)
towns = sectors.dissolve(by="CNIS5_2026", aggfunc="first").reset_index()
towns["geometry"] = towns.geometry.simplify(50)  # metres, keeps the map fast
towns["nis_code"] = towns["CNIS5_2026"].astype(int).astype(str)

# Flood shares and 2024 income
flood = pd.read_csv("exposure_liege.csv", dtype={"nis_code": str})
MEASURES = {
    "res_low_up": "Estimated residents exposed (low hazard or higher)",
    "res_high": "Estimated residents exposed (high hazard)",
    "land_all_pct": "% of land in any hazard zone",
    "land_high_pct": "% of land in high hazard zones",
    "res_low_up_pct": "% of residents exposed (low hazard or higher)",
    "res_2021": "Estimated residents in July 2021 flooded areas",
    "outside_pct": "% of July 2021 flooded area outside mapped hazard",
}
flood["res_low_up_pct"] = (100 * flood["res_low_up"] / flood["residents"]).round(1)
july = None
if Path("july2021_liege.csv").exists() and Path("july2021_liege.geojson").exists():
    flood = flood.merge(pd.read_csv("july2021_liege.csv", dtype={"nis_code": str}), on="nis_code", how="left")
    light = Path("july2021_light.geojson")
    if not light.exists():  # prepared once, then reused
        print("Preparing the pink layer (first time only)...", flush=True)
        water = gpd.read_file("july2021_liege.geojson").to_crs(31370).explode(ignore_index=True)
        water = water[(water.geom_type == "Polygon") & (water.area > 5000)]  # drop tiny patches
        water = water.geometry.simplify(40)  # display only
        # group the patches into one shape without merging them again (that step is slow)
        one = MultiPolygon([g for g in water if g.geom_type == "Polygon" and not g.is_empty])
        light.write_text(gpd.GeoSeries([one], crs=31370).to_crs(4326).to_json(), encoding="utf-8")
    july = json.loads(light.read_text(encoding="utf-8"))
    print("July 2021 layer ready", flush=True)
else:  # July 2021 data not there yet: hide those views
    del MEASURES["res_2021"], MEASURES["outside_pct"]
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

palette_all = ["#ffffb2", "#a1dab4", "#41b6c4", "#2c7fb8", "#253494"]
shapes = json.loads(towns[["nis_code", "geometry"]].to_crs(4326).to_json())

def figures(sel, measure="res_low_up", overlay=False):
    label = MEASURES[measure]
    unit = "%" if measure.endswith("pct") else " residents"
    values = df[measure]
    # Quantile classes: about the same number of municipalities in each
    cls, edges = pd.qcut(values, 5, labels=False, retbins=True, duplicates="drop")
    n = len(edges) - 1
    palette = palette_all[:n]
    scale = [[x, c] for i, c in enumerate(palette) for x in (i / n, (i + 1) / n)]
    ticks = [f"{edges[i]:,.1f}–{edges[i+1]:,.1f}" for i in range(n)]
    hit = df["nis_code"] == sel
    base = [palette[int(c)] for c in cls]  # same class colors in every chart
    colors = ["#e31a1c" if h else c for h, c in zip(hit, base)]
    sizes = [16 if h else 8 for h in hit]

    mp = go.Figure(go.Choroplethmap(
        geojson=shapes, featureidkey="properties.nis_code", locations=df["nis_code"],
        z=cls, zmin=-0.5, zmax=n - 0.5, colorscale=scale,
        marker_line_width=[4 if h else 0.5 for h in hit],
        marker_line_color=["#e31a1c" if h else "#555" for h in hit],
        colorbar=dict(tickvals=list(range(n)), ticktext=ticks),
        text=df["municipality"] + ": " + values.map("{:,}".format) + unit,
        hoverinfo="text"))
    mp.update_layout(map_style="carto-positron", map_zoom=8, map_center=dict(lat=50.5, lon=5.7),
                     title=label)
    if overlay and july:
        mp.add_trace(go.Choroplethmap(
            geojson=july, locations=[july["features"][0]["id"]], z=[1], showscale=False,
            colorscale=[[0, "#e7298a"], [1, "#e7298a"]], marker_line_width=1,
            marker_line_color="#e7298a", hoverinfo="skip"))

    top = df[df["nis_code"].isin(df.nlargest(20, measure)["nis_code"]) | hit]
    top = top.sort_values(measure)
    bar = go.Figure(go.Bar(
        x=top[measure], y=top["municipality"], orientation="h", customdata=top["nis_code"],
        marker_color=[colors[i] for i in df.index.get_indexer(top.index)],
        marker_line=dict(color="#555", width=0.5)))
    bar.update_layout(title="Top 20 (plus your selection)", xaxis_title=label)

    def dots(x, title, xtitle, ytitle=None, y=None):
        fig = go.Figure(go.Scatter(
            x=x, y=values if y is None else y, mode="markers",
            customdata=df["nis_code"], text=df["municipality"],
            marker=dict(color=colors, size=sizes, line=dict(color="#555", width=0.8))))
        fig.update_layout(title=title, xaxis_title=xtitle, yaxis_title=ytitle or unit.strip())
        return fig

    scatter = dots(df["income"], "Exposure and income", "Taxable income per resident, 2024 (€)")
    strip = dots(df["T_ARRD_FR"], "Exposure by district", "Arrondissement")
    return mp, bar, scatter, strip

app = Dash(__name__)
ids = ["map", "bar", "scatter", "strip"]
app.layout = html.Div([
    html.H2("Flood exposure in Liège province"),
    html.P("Click a municipality in any chart. Resident figures are estimates that assume "
           "people are spread evenly within each statistical sector."),
    dcc.Dropdown(id="measure", clearable=False, value="res_low_up",
                 options=[{"label": v, "value": k} for k, v in MEASURES.items()]),
    dcc.Checklist(id="overlay", value=[],
                  options=[{"label": " Show July 2021 flooded areas on the map (pink)", "value": "on"}]),
    html.Div([dcc.Graph(id=i, style={"height": "520px"}) for i in ids],
             style={"display": "grid", "gridTemplateColumns": "1fr 1fr"}),
    dcc.Store(id="sel"),
])

@app.callback(Output("sel", "data"), [Input(i, "clickData") for i in ids], prevent_initial_call=True)
def select(*_):
    point = ctx.triggered[0]["value"]["points"][0]
    return str(point["location"] if ctx.triggered_id == "map" else point["customdata"])

@app.callback([Output(i, "figure") for i in ids], Input("sel", "data"), Input("measure", "value"), Input("overlay", "value"))
def update(sel, measure, overlay):
    figs = figures(sel, measure, bool(overlay))
    for f in figs:
        f.update_layout(uirevision="keep")  # keeps your zoom after a click
    return figs

if __name__ == "__main__":
    app.run(debug=False)
