from pathlib import Path
import numpy as np
import pandas as pd

csv_path = next(Path(__file__).parent.rglob("municipalities.csv"))
df = pd.read_csv(csv_path)
df["res_2021_pct"] = (100 * df["res_2021"] / df["residents"]).round(1)

print("=== 1. INCOME EXTREMES & OUTLIERS (ALL 84 MUNICIPALITIES) ===")
print("Lowest income (bottom 5):")
print(
    df.nsmallest(5, "income")[
        ["municipality", "income", "res_low_up_pct", "res_2021_pct", "res_2021"]
    ].to_string(index=False)
)

print("\nHighest income (top 5):")
print(
    df.nlargest(5, "income")[
        ["municipality", "income", "res_low_up_pct", "res_2021_pct", "res_2021"]
    ].to_string(index=False)
)

print("\nHighest 2021 flooded % (top 8):")
print(
    df.nlargest(8, "res_2021_pct")[
        ["municipality", "income", "res_low_up_pct", "res_2021_pct", "res_2021"]
    ].to_string(index=False)
)

print("\nHighest mapped low+ % (top 8):")
print(
    df.nlargest(8, "res_low_up_pct")[
        ["municipality", "income", "res_low_up_pct", "res_2021_pct", "res_low_up"]
    ].to_string(index=False)
)

# Exact Fisher-Jenks natural breaks (5 classes) in pure Python/NumPy
vals = np.sort(df["res_low_up"].values)
n = len(vals)
k = 5
mat1 = np.zeros((n + 1, k + 1), dtype=int)
mat2 = np.full((n + 1, k + 1), np.inf)
mat1[1, 1:] = 1
mat2[1, 1:] = 0.0

for l in range(2, n + 1):
    s1 = s2 = w = 0.0
    for m in range(1, l + 1):
        i3 = l - m + 1
        val = float(vals[i3 - 1])
        s2 += val * val
        s1 += val
        w += 1.0
        v = s2 - (s1 * s1) / w
        if i3 > 1:
            for j in range(2, k + 1):
                if mat2[l, j] >= (v + mat2[i3 - 1, j - 1]):
                    mat1[l, j] = i3
                    mat2[l, j] = v + mat2[i3 - 1, j - 1]
    mat1[l, 1] = 1
    mat2[l, 1] = v

breaks = [vals[0]]
idx = n
for j in range(k, 1, -1):
    id_val = mat1[idx, j] - 1
    breaks.append(vals[id_val - 1])
    idx = mat1[idx, j] - 1
breaks.append(vals[-1])
breaks = sorted(breaks)

df["q_cls"], q_edges = pd.qcut(df["res_low_up"], 5, labels=False, retbins=True)
df["fj_cls"] = pd.cut(
    df["res_low_up"], bins=[-np.inf] + breaks[1:-1] + [np.inf], labels=False
)

print("\n=== 2. QUANTILES VS FISHER-JENKS (res_low_up) ===")
print("Quantile edges:", [round(x, 1) for x in q_edges])
print("Fisher-Jenks upper bounds:", breaks[1:])
print("Quantile counts per class:", df["q_cls"].value_counts().sort_index().to_dict())
print(
    "Fisher-Jenks counts per class:", df["fj_cls"].value_counts().sort_index().to_dict()
)

changed = df[df["q_cls"] != df["fj_cls"]].sort_values("res_low_up", ascending=False)
print(f"\nMunicipalities changing class ({len(changed)} of {len(df)}):")
print(changed[["municipality", "res_low_up", "q_cls", "fj_cls"]].to_string(index=False))
