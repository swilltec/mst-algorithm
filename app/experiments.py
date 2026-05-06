"""Experiment runners for MST algorithm comparison."""

from __future__ import annotations

import random
import time
from dataclasses import dataclass

from app.algorithms import kruskal_mst, prim_mst
from app.graph import (build_adjacency_list, density_to_edge_count,
                       generate_random_connected_graph)
from app.validation import (Edge, GraphValidationError, validate_densities,
                            validate_edges, validate_graph, validate_sizes,
                            validate_trials, validate_vertex_count)


@dataclass(frozen=True)
class ExperimentResult:
    """One averaged random experiment result for a size and density."""

    vertices: int
    edges: int
    density: str
    prim_avg_ms: float
    kruskal_avg_ms: float
    mst_weight: int
    mst_edges: int


@dataclass(frozen=True)
class SingleGraphResult:
    """Timing and MST details for one uploaded or manually entered graph."""

    vertices: int
    edges: int
    prim_ms: float
    kruskal_ms: float
    mst_weight: int
    mst_edges: int
    mst_edges_list: list[Edge]


def _time_call(function, *args) -> tuple[tuple[int, int], float]:
    """Run one algorithm call and return its result plus elapsed milliseconds."""
    start = time.perf_counter()
    result = function(*args)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return result, elapsed_ms


def _verify_matching_weights(
    prim_result: tuple[int, int], kruskal_result: tuple[int, int]
) -> None:
    """Fail fast if the two algorithms disagree on MST total weight."""
    if prim_result[0] != kruskal_result[0]:
        raise GraphValidationError(
            f"MST weight mismatch: Prim found {prim_result[0]}, Kruskal found {kruskal_result[0]}."
        )


def run_experiments(
    sizes: list[int],
    densities: list[str],
    trials: int,
    seed: int | None = None,
) -> list[ExperimentResult]:
    """Run random graph experiments and average runtime across repeated trials.

    Each trial uses the same randomly generated graph for both algorithms. The
    final MST weight is checked after every trial to catch implementation
    regressions before timing results are returned.
    """
    validate_sizes(sizes)
    validate_densities(densities)
    validate_trials(trials)

    rng = random.Random(seed)
    results: list[ExperimentResult] = []

    for vertex_count in sizes:
        for density in densities:
            edge_count = density_to_edge_count(vertex_count, density)
            prim_times: list[float] = []
            kruskal_times: list[float] = []
            final_mst_weight = 0
            final_mst_edges = 0

            for _trial in range(trials):
                adjacency_list, edges = generate_random_connected_graph(
                    vertex_count, edge_count, rng
                )
                validate_graph(vertex_count, edges, adjacency_list)

                prim_result, prim_ms = _time_call(prim_mst, adjacency_list)
                kruskal_result, kruskal_ms = _time_call(
                    kruskal_mst, vertex_count, edges
                )
                _verify_matching_weights(prim_result, kruskal_result)

                prim_times.append(prim_ms)
                kruskal_times.append(kruskal_ms)
                final_mst_weight = prim_result[0]
                final_mst_edges = prim_result[1]

            results.append(
                ExperimentResult(
                    vertices=vertex_count,
                    edges=edge_count,
                    density=density,
                    prim_avg_ms=sum(prim_times) / len(prim_times),
                    kruskal_avg_ms=sum(kruskal_times) / len(kruskal_times),
                    mst_weight=final_mst_weight,
                    mst_edges=final_mst_edges,
                )
            )

    return results


def _kruskal_mst_edges(vertex_count: int, edges: list[Edge]) -> list[Edge]:
    """Return the concrete edge set chosen by Kruskal's Algorithm."""
    from app.algorithms import DisjointSetUnion

    dsu = DisjointSetUnion(vertex_count)
    mst_edges: list[Edge] = []

    for weight, source, target in sorted(edges):
        if dsu.union(source, target):
            mst_edges.append((weight, source, target))
            if len(mst_edges) == vertex_count - 1:
                break

    return mst_edges


def run_custom_graph(vertex_count: int, edges: list[Edge]) -> SingleGraphResult:
    """Validate and time both MST algorithms on one user-provided graph."""
    validate_vertex_count(vertex_count)
    validate_edges(vertex_count, edges)
    adjacency_list = build_adjacency_list(vertex_count, edges)
    validate_graph(vertex_count, edges, adjacency_list)

    prim_result, prim_ms = _time_call(prim_mst, adjacency_list)
    kruskal_result, kruskal_ms = _time_call(kruskal_mst, vertex_count, edges)
    _verify_matching_weights(prim_result, kruskal_result)

    return SingleGraphResult(
        vertices=vertex_count,
        edges=len(edges),
        prim_ms=prim_ms,
        kruskal_ms=kruskal_ms,
        mst_weight=prim_result[0],
        mst_edges=prim_result[1],
        mst_edges_list=_kruskal_mst_edges(vertex_count, edges),
    )
