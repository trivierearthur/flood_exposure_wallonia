"""Static figures and the missing statistics for the paper, from app_data/.

Install:  pip install matplotlib mapclassify
"""

from pathlib import Path
import geopandas as gpd
import mapclassify
import matplotlib.pyplot as plt
import pandas as pd

DATA, OUT = Path("app_data"), Path("figures")
OUT.mkdir(exist_ok=True)
df = pd.read_csv(DATA / "municipalities.csv", dtype={"nis_code": str})
towns = gpd.read_file(DATA / "towns.geojson").merge(df, on="nis_code").to_crs(31370)
water = gpd.read_file(DATA / "july2021.geojson").to_crs(31370)
towns["res_2021_pct"] = 100 * towns["res_2021"] / towns["residents"]
style = dict(cmap="YlGnBu", edgecolor="grey", linewidth=0.3, legend=True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight")
    plt.close(fig)


def maps(columns, titles, name, schemes=("Quantiles", "Quantiles")):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    for ax, col, title, scheme in zip(axes, columns, titles, schemes):
        towns.plot(
            column=col,
            scheme=scheme,
            k=5,
            ax=ax,
            **style,
            legend_kwds=dict(loc="lower left", fontsize=6, fmt="{:.1f}"),
        )
        ax.set_title(title, fontsize=10)
        ax.axis("off")
    save(fig, name)


maps(
    ["res_low_up_pct", "outside_pct"],
    [
        "Residents in mapped hazard zones (%)",
        "2021 flooded area outside mapped zones (%)",
    ],
    "fig1_maps.png",
)
maps(
    ["res_low_up", "res_low_up"],
    ["Quantiles", "Fisher-Jenks"],
    "fig4_classes.png",
    ("Quantiles", "FisherJenks"),
)

# Mapped zones against 2021, ten municipalities with most residents flooded
top = df.nlargest(10, "res_2021").sort_values("res_2021")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hlines(top["municipality"], top["res_low_up"], top["res_2021"], color="grey")
ax.scatter(
    top["res_low_up"],
    top["municipality"],
    color="#41b6c4",
    label="Mapped zones (low or higher)",
)
ax.scatter(
    top["res_2021"],
    top["municipality"],
    color="#253494",
    label="July 2021 flooded areas",
)
ax.set_xlabel("Estimated residents")
ax.legend()
save(fig, "fig2_mapped_vs_2021.png")

# Exposure and income
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.scatter(df["income"], df["res_low_up_pct"], color="#2c7fb8")
for row in df.nlargest(5, "res_low_up_pct").itertuples():
    ax.annotate(row.municipality, (row.income, row.res_low_up_pct), fontsize=8)
ax.set_xlabel("Taxable income per resident, 2024 (€)")
ax.set_ylabel("Residents in mapped zones (%)")
save(fig, "fig3_income.png")

# Close-up of Verviers with the 2021 flood
town = towns[towns["municipality"] == "Verviers"]
x0, y0, x1, y1 = town.total_bounds
fig, ax = plt.subplots(figsize=(7, 6))
towns.boundary.plot(ax=ax, color="grey", linewidth=0.5)
water.plot(ax=ax, color="#e7298a")
town.boundary.plot(ax=ax, color="black", linewidth=1.5)
ax.set_xlim(x0 - 500, x1 + 500)
ax.set_ylim(y0 - 500, y1 + 500)
ax.set_title("Verviers: areas flooded in July 2021")
ax.axis("off")
save(fig, "fig5_verviers.png")

print("\nSpearman rank correlation with income (-1 to 1):")
for col in ["res_low_up_pct", "res_2021_pct"]:
    values = towns[col]
    print(f"  {col}: {values.rank().corr(towns['income'].rank()):.2f}")

q = mapclassify.Quantiles(towns["res_low_up"], k=5).yb
fj = mapclassify.FisherJenks(towns["res_low_up"], k=5).yb
print(
    f"\nMunicipalities changing class (quantiles vs Fisher-Jenks): {(q != fj).sum()} of {len(towns)}"
)
print(
    "Municipalities per Fisher-Jenks class:", [int((fj == i).sum()) for i in range(5)]
)
print("Figures saved in", OUT)
