"""Command-line table formatting for experiment results."""

from __future__ import annotations

from app.experiments import ExperimentResult


def format_results_table(results: list[ExperimentResult]) -> str:
    """Render experiment results as a fixed-width CLI table."""
    headers = [
        "Vertices",
        "Edges",
        "Density",
        "Prim Avg ms",
        "Kruskal Avg ms",
        "MST Weight",
        "MST Edges",
    ]
    rows = [
        [
            str(result.vertices),
            str(result.edges),
            result.density,
            f"{result.prim_avg_ms:.3f}",
            f"{result.kruskal_avg_ms:.3f}",
            str(result.mst_weight),
            str(result.mst_edges),
        ]
        for result in results
    ]

    widths = [len(header) for header in headers]
    for row in rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(value))

    def format_row(row: list[str]) -> str:
        """Pad each column to its computed width."""
        return " | ".join(value.ljust(widths[index]) for index, value in enumerate(row))

    output = [format_row(headers), "-+-".join("-" * width for width in widths)]
    output.extend(format_row(row) for row in rows)
    return "\n".join(output)
