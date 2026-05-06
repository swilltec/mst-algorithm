"""Generate benchmark charts for the MST algorithm comparison report.

The script reruns a fixed benchmark matrix and writes PNG figures into
``docs/figures/``. It is intentionally deterministic so report images can be
regenerated before submission or after algorithm changes.
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

from app.experiments import ExperimentResult, run_experiments

SIZES = [50, 100, 250, 500, 1000]
DENSITIES = ["sparse", "medium", "dense"]
TRIALS = 5
SEED = 42
OUTPUT_DIR = Path("docs/figures")

COLORS = {
    "sparse": ("#2196F3", "#0D47A1"),
    "medium": ("#FF9800", "#E65100"),
    "dense": ("#4CAF50", "#1B5E20"),
}
LINESTYLES = {"Prim": "-", "Kruskal": "--"}
MARKERS = {"Prim": "o", "Kruskal": "s"}

ChartData = dict[str, dict[str, list[float] | list[int]]]


def _results_by_density(results: list[ExperimentResult]) -> ChartData:
    """Group benchmark results into plotting series keyed by density label."""
    data: ChartData = {
        density: {"sizes": [], "prim": [], "kruskal": []} for density in DENSITIES
    }
    for result in results:
        data[result.density]["sizes"].append(result.vertices)
        data[result.density]["prim"].append(result.prim_avg_ms)
        data[result.density]["kruskal"].append(result.kruskal_avg_ms)
    return data


def _save_runtime_line_chart(data: ChartData, output_dir: Path) -> None:
    """Save the runtime-vs-size line chart."""
    fig, ax = plt.subplots(figsize=(8, 5))
    for density in DENSITIES:
        prim_color, kruskal_color = COLORS[density]
        xs = data[density]["sizes"]
        ax.plot(
            xs,
            data[density]["prim"],
            color=prim_color,
            linestyle=LINESTYLES["Prim"],
            marker=MARKERS["Prim"],
            label=f"Prim - {density}",
        )
        ax.plot(
            xs,
            data[density]["kruskal"],
            color=kruskal_color,
            linestyle=LINESTYLES["Kruskal"],
            marker=MARKERS["Kruskal"],
            label=f"Kruskal - {density}",
        )

    ax.set_xlabel("Graph Size (vertices)", fontsize=12)
    ax.set_ylabel("Average Runtime (ms)", fontsize=12)
    ax.set_title(
        "Prim vs. Kruskal: Runtime vs. Graph Size", fontsize=13, fontweight="bold"
    )
    ax.legend(fontsize=9, ncol=2)
    ax.yaxis.set_minor_locator(ticker.AutoMinorLocator())
    ax.grid(True, which="major", linestyle="--", alpha=0.5)
    ax.grid(True, which="minor", linestyle=":", alpha=0.3)
    ax.set_xticks(SIZES)
    fig.tight_layout()
    fig.savefig(output_dir / "runtime_vs_size.png", dpi=150)
    plt.close(fig)


def _save_grouped_bar_chart(data: ChartData, output_dir: Path) -> None:
    """Save the grouped bar chart comparing algorithms by size and density."""
    x = np.arange(len(SIZES))
    width = 0.13
    offsets = np.linspace(-2.5 * width, 2.5 * width, len(DENSITIES) * 2)
    fig, ax = plt.subplots(figsize=(10, 5))

    offset_index = 0
    for density in DENSITIES:
        prim_color, kruskal_color = COLORS[density]
        ax.bar(
            x + offsets[offset_index],
            data[density]["prim"],
            width,
            color=prim_color,
            alpha=0.85,
            label=f"Prim - {density}",
        )
        ax.bar(
            x + offsets[offset_index + 1],
            data[density]["kruskal"],
            width,
            color=kruskal_color,
            alpha=0.85,
            hatch="//",
            label=f"Kruskal - {density}",
        )
        offset_index += 2

    ax.set_xlabel("Graph Size (vertices)", fontsize=12)
    ax.set_ylabel("Average Runtime (ms)", fontsize=12)
    ax.set_title(
        "Runtime Comparison: Prim vs. Kruskal by Size and Density",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(SIZES)
    ax.legend(fontsize=8, ncol=3)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    fig.tight_layout()
    fig.savefig(output_dir / "bar_comparison.png", dpi=150)
    plt.close(fig)


def _save_sparse_dense_chart(data: ChartData, output_dir: Path) -> None:
    """Save side-by-side sparse and dense scaling plots."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), sharey=False)

    for ax, density in zip(axes, ["sparse", "dense"], strict=True):
        prim_color, kruskal_color = COLORS[density]
        xs = data[density]["sizes"]
        edge_factor = 2 if density == "sparse" else 10
        ax.plot(
            xs,
            data[density]["prim"],
            color=prim_color,
            marker="o",
            linewidth=2,
            label="Prim",
        )
        ax.plot(
            xs,
            data[density]["kruskal"],
            color=kruskal_color,
            marker="s",
            linestyle="--",
            linewidth=2,
            label="Kruskal",
        )
        ax.set_title(
            f"{density.capitalize()} Graphs (E = {edge_factor}V)",
            fontsize=12,
            fontweight="bold",
        )
        ax.set_xlabel("Graph Size (vertices)", fontsize=11)
        ax.set_ylabel("Average Runtime (ms)", fontsize=11)
        ax.set_xticks(SIZES)
        ax.legend(fontsize=10)
        ax.grid(True, linestyle="--", alpha=0.5)

    fig.suptitle(
        "Scaling Behaviour: Sparse vs. Dense Graphs", fontsize=13, fontweight="bold"
    )
    fig.tight_layout()
    fig.savefig(output_dir / "sparse_dense.png", dpi=150)
    plt.close(fig)


def main() -> None:
    """Run benchmarks and regenerate all report figures."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    results = run_experiments(SIZES, DENSITIES, TRIALS, SEED)
    data = _results_by_density(results)

    _save_runtime_line_chart(data, OUTPUT_DIR)
    _save_grouped_bar_chart(data, OUTPUT_DIR)
    _save_sparse_dense_chart(data, OUTPUT_DIR)

    print(f"Saved charts to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
