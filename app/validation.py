"""Validation helpers for graph inputs and experiment settings."""

from __future__ import annotations

from collections import deque

Edge = tuple[int, int, int]
AdjacencyList = list[list[tuple[int, int]]]

SUPPORTED_DENSITIES = ("sparse", "medium", "dense")


class GraphValidationError(ValueError):
    """Raised for expected graph or experiment input validation problems."""


def validate_positive_integer(value: int, name: str) -> None:
    """Require a value to be a positive integer and raise a user-facing error."""
    if not isinstance(value, int) or value < 1:
        raise GraphValidationError(f"{name} must be a positive integer.")


def validate_vertex_count(vertex_count: int) -> None:
    """Validate the number of vertices in a graph."""
    validate_positive_integer(vertex_count, "Vertex count")


def validate_sizes(sizes: list[int]) -> None:
    """Validate the experiment graph-size list."""
    if not sizes:
        raise GraphValidationError("At least one graph size is required.")
    for size in sizes:
        validate_positive_integer(size, "Graph size")


def validate_trials(trials: int) -> None:
    """Validate how many trials should be averaged per experiment setting."""
    validate_positive_integer(trials, "Trials")


def validate_densities(densities: list[str]) -> None:
    """Validate density labels accepted by the random graph generator."""
    if not densities:
        raise GraphValidationError("At least one density is required.")
    invalid = [density for density in densities if density not in SUPPORTED_DENSITIES]
    if invalid:
        allowed = ", ".join(SUPPORTED_DENSITIES)
        raise GraphValidationError(
            f"Unsupported density: {', '.join(invalid)}. Use: {allowed}."
        )


def max_edges_for_vertices(vertex_count: int) -> int:
    """Return the number of edges in a complete undirected graph."""
    validate_vertex_count(vertex_count)
    return vertex_count * (vertex_count - 1) // 2


def validate_edge_count(vertex_count: int, edge_count: int) -> None:
    """Validate an edge count for a connected simple undirected graph."""
    validate_vertex_count(vertex_count)
    validate_positive_integer(edge_count, "Edge count")
    minimum_edges = max(0, vertex_count - 1)
    maximum_edges = max_edges_for_vertices(vertex_count)
    if edge_count < minimum_edges or edge_count > maximum_edges:
        raise GraphValidationError(
            f"Edge count must be between {minimum_edges} and {maximum_edges} for {vertex_count} vertices."
        )


def validate_edges(vertex_count: int, edges: list[Edge]) -> None:
    """Validate edge shape, labels, weights, self-loops, and duplicates."""
    validate_vertex_count(vertex_count)
    seen_pairs: set[tuple[int, int]] = set()

    for index, edge in enumerate(edges, start=1):
        if len(edge) != 3:
            raise GraphValidationError(
                f"Edge {index} must have source, target, and weight."
            )

        weight, source, target = edge
        if (
            not isinstance(source, int)
            or not isinstance(target, int)
            or not isinstance(weight, int)
        ):
            raise GraphValidationError(f"Edge {index} values must be integers.")
        if source == target:
            raise GraphValidationError(f"Edge {index} is a self-loop.")
        if source < 0 or source >= vertex_count or target < 0 or target >= vertex_count:
            raise GraphValidationError(
                f"Edge {index} has a vertex outside the valid range 0 to {vertex_count - 1}."
            )
        if weight <= 0:
            raise GraphValidationError(f"Edge {index} weight must be positive.")

        pair = (min(source, target), max(source, target))
        if pair in seen_pairs:
            raise GraphValidationError(
                f"Duplicate undirected edge found between {pair[0]} and {pair[1]}."
            )
        seen_pairs.add(pair)


def validate_connected(vertex_count: int, adjacency_list: AdjacencyList) -> None:
    """Use breadth-first search to confirm every vertex is reachable."""
    validate_vertex_count(vertex_count)
    if len(adjacency_list) != vertex_count:
        raise GraphValidationError("Adjacency list length must match vertex count.")
    if vertex_count == 1:
        return

    visited = [False] * vertex_count
    queue: deque[int] = deque([0])
    visited[0] = True

    while queue:
        vertex = queue.popleft()
        for neighbor, _weight in adjacency_list[vertex]:
            if not visited[neighbor]:
                visited[neighbor] = True
                queue.append(neighbor)

    if not all(visited):
        raise GraphValidationError("Graph must be connected.")


def validate_graph(
    vertex_count: int, edges: list[Edge], adjacency_list: AdjacencyList
) -> None:
    """Validate both edge-list and adjacency-list views of the same graph."""
    validate_edges(vertex_count, edges)
    validate_connected(vertex_count, adjacency_list)
