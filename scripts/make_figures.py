import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
s = json.load(open("results/summary.json"))
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8))
years = s["by_source_year"]
axes[0].bar(list(years), [v["pct"] for v in years.values()], color="#4466aa")
for i, v in enumerate(years.values()):
    axes[0].text(i, v["pct"] + 1, f"{v['conflict']}/{v['eligible']}", ha="center", fontsize=7)
axes[0].set_ylabel("conflict projects (%) "); axes[0].set_xlabel("source version year")
axes[0].set_ylim(0, 62); axes[0].set_title("By source year", fontsize=9)
loaders = {k: v for k, v in s["by_single_common_loader_only"].items() if v["eligible"] >= 20}
axes[1].bar(list(loaders), [v["pct"] for v in loaders.values()], color="#aa6644")
for i, v in enumerate(loaders.values()):
    axes[1].text(i, v["pct"] + 1, f"{v['conflict']}/{v['eligible']}", ha="center", fontsize=7)
axes[1].set_xlabel("single common loader only"); axes[1].set_ylim(0, 62)
axes[1].set_title("By loader", fontsize=9)
fig.tight_layout(); fig.savefig("figures/fig1.pdf"); fig.savefig("figures/fig1.png", dpi=150)
print("ok")
