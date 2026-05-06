"""Graph construction, generation, and CSV parsing helpers."""

from __future__ import annotations

import csv
import io
import random

from app.validation import (Edge, GraphValidationError, validate_edge_count,
                            validate_edges, validate_vertex_count)

AdjacencyList = list[list[tuple[int, int]]]


def density_to_edge_count(vertex_count: int, density: str) -> int:
    """Convert a classroom density label into a practical edge count."""
    validate_vertex_count(vertex_count)
    max_edges = vertex_count * (vertex_count - 1) // 2
    min_edges = max(0, vertex_count - 1)

    if density == "sparse":
        target = 2 * vertex_count
    elif density == "medium":
        target = 5 * vertex_count
    elif density == "dense":
        target = 10 * vertex_count
    else:
        raise GraphValidationError("Density must be one of: sparse, medium, dense.")

    return min(max(target, min_edges), max_edges)


def build_adjacency_list(vertex_count: int, edges: list[Edge]) -> AdjacencyList:
    """Build the undirected adjacency list used by Prim's Algorithm."""
    validate_vertex_count(vertex_count)
    adjacency_list: AdjacencyList = [[] for _ in range(vertex_count)]
    for weight, source, target in edges:
        adjacency_list[source].append((target, weight))
        adjacency_list[target].append((source, weight))
    return adjacency_list


def generate_random_connected_graph(
    vertex_count: int,
    edge_count: int,
    rng: random.Random,
    min_weight: int = 1,
    max_weight: int = 100,
) -> tuple[AdjacencyList, list[Edge]]:
    """Generate one connected weighted graph in both MST-friendly formats.

    A random spanning tree is created first so the graph is connected. Extra
    edges are then added until the requested edge count is reached.
    """
    validate_edge_count(vertex_count, edge_count)
    if min_weight < 1 or max_weight < min_weight:
        raise GraphValidationError(
            "Weight range must use positive integers with min_weight <= max_weight."
        )

    edges: list[Edge] = []
    used_pairs: set[tuple[int, int]] = set()

    for vertex in range(1, vertex_count):
        parent = rng.randrange(vertex)
        pair = (min(vertex, parent), max(vertex, parent))
        weight = rng.randint(min_weight, max_weight)
        edges.append((weight, vertex, parent))
        used_pairs.add(pair)

    while len(edges) < edge_count:
        source = rng.randrange(vertex_count)
        target = rng.randrange(vertex_count)
        if source == target:
            continue
        pair = (min(source, target), max(source, target))
        if pair in used_pairs:
            continue
        weight = rng.randint(min_weight, max_weight)
        edges.append((weight, source, target))
        used_pairs.add(pair)

    adjacency_list = build_adjacency_list(vertex_count, edges)
    return adjacency_list, edges


def normalize_edges(vertex_count: int, rows: list[dict[str, object]]) -> list[Edge]:
    """Convert UI or CSV rows into validated internal edge tuples."""
    edges: list[Edge] = []
    required_columns = ("source", "target", "weight")

    for row_number, row in enumerate(rows, start=1):
        missing = [column for column in required_columns if column not in row]
        if missing:
            raise GraphValidationError(
                f"Row {row_number} is missing column: {', '.join(missing)}."
            )
        try:
            source = int(str(row["source"]).strip())
            target = int(str(row["target"]).strip())
            weight = int(str(row["weight"]).strip())
        except (TypeError, ValueError) as exc:
            raise GraphValidationError(
                f"Row {row_number} contains a non-integer value."
            ) from exc
        edges.append((weight, source, target))

    validate_edges(vertex_count, edges)
    return edges


def infer_vertex_count_from_rows(rows: list[dict[str, object]]) -> int:
    """Return the minimum vertex count implied by the largest label in the rows."""
    highest_vertex = -1
    for row_number, row in enumerate(rows, start=1):
        try:
            source = int(str(row["source"]).strip())
            target = int(str(row["target"]).strip())
        except (KeyError, TypeError, ValueError) as exc:
            raise GraphValidationError(
                f"Row {row_number} contains a non-integer vertex label."
            ) from exc
        highest_vertex = max(highest_vertex, source, target)
    return max(1, highest_vertex + 1)


def read_edge_csv_rows(csv_text: str) -> list[dict[str, object]]:
    """Read edge-list CSV text and return rows with normalized column names."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise GraphValidationError("CSV file must include a header row.")

    columns = {column.strip().lower(): column for column in reader.fieldnames}
    required_columns = ("source", "target", "weight")
    missing = [column for column in required_columns if column not in columns]
    if missing:
        raise GraphValidationError(
            f"CSV is missing required columns: {', '.join(missing)}."
        )

    rows: list[dict[str, object]] = []
    for row in reader:
        rows.append(
            {
                "source": row[columns["source"]],
                "target": row[columns["target"]],
                "weight": row[columns["weight"]],
            }
        )

    return rows


def parse_edge_csv(vertex_count: int, csv_text: str) -> list[Edge]:
    """Parse and validate an edge-list CSV for a known vertex count."""
    validate_vertex_count(vertex_count)
    return normalize_edges(vertex_count, read_edge_csv_rows(csv_text))
