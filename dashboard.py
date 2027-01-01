"""Linked flood exposure dashboard, Liège province. Reads the small files in app_data/."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, ctx, dcc, html

DATA = Path(__file__).parent / "app_data"
df = pd.read_csv(DATA / "municipalities.csv", dtype={"nis_code": str})
shapes = json.loads((DATA / "towns.geojson").read_text(encoding="utf-8"))
july = json.loads((DATA / "july2021.geojson").read_text(encoding="utf-8"))

MEASURES = {
    "res_low_up": "Estimated residents exposed (low hazard or higher)",
    "res_high": "Estimated residents exposed (high hazard)",
    "land_all_pct": "% of land in any hazard zone",
    "land_high_pct": "% of land in high hazard zones",
    "res_low_up_pct": "% of residents exposed (low hazard or higher)",
    "res_2021": "Estimated residents in July 2021 flooded areas",
    "outside_pct": "% of July 2021 flooded area outside mapped hazard",
}

palette_all = ["#ffffb2", "#a1dab4", "#41b6c4", "#2c7fb8", "#253494"]

# Fixed, round class limits: easier to read than quantile edges such as 21-224
BREAKS = {
    "res_low_up": [250, 500, 1000, 2000],
    "res_high": [100, 250, 500, 1000],
    "land_all_pct": [3, 6, 10, 15],
    "land_high_pct": [1, 2, 3, 5],
    "res_low_up_pct": [2, 5, 10, 20],
    "res_2021": [100, 500, 1000, 2000],
    "outside_pct": [10, 25, 40, 60],
}

def figures(sel, measure="res_low_up", overlay=False):
    label = MEASURES[measure]
    unit = "%" if measure.endswith("pct") else " residents"
    values = df[measure]
    limits = BREAKS[measure]
    cls = np.digitize(values, limits)  # 0 to 4; a value on a limit goes to the higher class
    n = len(limits) + 1
    palette = palette_all
    scale = [[x, c] for i, c in enumerate(palette) for x in (i / n, (i + 1) / n)]
    suffix = "%" if unit == "%" else ""
    ticks = ([f"under {limits[0]:,}{suffix}"]
             + [f"{low:,} to {high:,}{suffix}" for low, high in zip(limits, limits[1:])]
             + [f"{limits[-1]:,}{suffix} or more"])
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
