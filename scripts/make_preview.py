"""Render docs/data_preview.png from the real marts in data/marts (monochrome, matplotlib)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
MARTS = REPO / "data" / "marts"
OUT = REPO / "docs" / "data_preview.png"


def main() -> None:
    brand = pd.read_csv(MARTS / "mart_brand_share.csv")
    cpu = pd.read_csv(MARTS / "mart_cpu_share.csv")

    latest = brand["snapshot_date"].max()
    brand = brand[brand["snapshot_date"] == latest].sort_values("listings")
    cpu = cpu[cpu["snapshot_date"] == cpu["snapshot_date"].max()]
    pivot = cpu.pivot_table(index="segment", columns="cpu_vendor", values="listings", aggfunc="sum").fillna(0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1.3, 1]})
    fig.suptitle("Data preview (from data/marts, generated with matplotlib)", fontsize=11, color="#222222")

    ax1.barh(brand["brand"], brand["listings"], color="#4A4A4A")
    ax1.set_title(f"Listings by brand ({latest})", fontsize=9, loc="left")
    ax1.set_xlabel("Listings", fontsize=8)

    shades = {"AMD": "#B5B5B5", "Intel": "#222222"}
    width = 0.38
    xs = range(len(pivot.index))
    for i, vendor in enumerate(pivot.columns):
        ax2.bar(
            [x + (i - (len(pivot.columns) - 1) / 2) * width for x in xs],
            pivot[vendor],
            width,
            label=vendor,
            color=shades.get(vendor, "#7A7A7A"),
        )
    ax2.set_xticks(list(xs))
    ax2.set_xticklabels(pivot.index)
    ax2.set_title("Intel vs AMD listings by segment", fontsize=9, loc="left")
    ax2.set_ylabel("Listings", fontsize=8)
    ax2.legend(frameon=False, fontsize=8)

    for ax in (ax1, ax2):
        ax.tick_params(labelsize=8, colors="#4A4A4A")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color("#9A9A9A")

    fig.tight_layout(rect=(0, 0, 1, 0.94))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=130)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
