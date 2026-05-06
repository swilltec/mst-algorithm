"""Command-line entrypoint for MST algorithm comparison experiments."""

from __future__ import annotations

import argparse
import sys

from app.experiments import run_experiments
from app.formatting import format_results_table
from app.validation import SUPPORTED_DENSITIES, GraphValidationError


def parse_arguments() -> argparse.Namespace:
    """Parse command-line options for the benchmark runner."""
    parser = argparse.ArgumentParser(
        description="Compare Prim's and Kruskal's MST algorithms."
    )
    parser.add_argument(
        "--sizes", nargs="+", type=int, default=[50, 100, 250, 500, 1000]
    )
    parser.add_argument("--densities", nargs="+", default=list(SUPPORTED_DENSITIES))
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> int:
    """Run experiments from command-line arguments and print a results table."""
    args = parse_arguments()
    try:
        results = run_experiments(
            sizes=args.sizes,
            densities=args.densities,
            trials=args.trials,
            seed=args.seed,
        )
    except GraphValidationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(format_results_table(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
