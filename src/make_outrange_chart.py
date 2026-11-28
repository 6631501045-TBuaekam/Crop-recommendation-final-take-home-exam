"""Draws Figure 3 of the report from results/ood_result.json.

Usage: python src/make_outrange_chart.py results/ood_result.json figures/outrange.png
"""
import sys
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

result_file, out_file = sys.argv[1], sys.argv[2]
r = json.load(open(result_file))

names = ["P", "K", "rainfall", "ph", "N", "temperature", "humidity"]
vals = [r["pct_out_by_feature"][n] for n in names]

fig, ax = plt.subplots(figsize=(6.2, 2.4), dpi=200)
bars = ax.barh(names[::-1], vals[::-1], color="#3b5b7a")
for bar, v in zip(bars, vals[::-1]):
    ax.text(v + 0.6, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8)
ax.set_xlabel(f"% of {r['n_points']:,} LDD soil points outside the training range (rainy season)", fontsize=8)
ax.set_xlim(0, 45)
ax.tick_params(labelsize=8)
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.savefig(out_file)
print("saved", out_file)
