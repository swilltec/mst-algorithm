"""Prim and Kruskal Minimum Spanning Tree implementations."""

from __future__ import annotations

import heapq

from app.validation import Edge, GraphValidationError

AdjacencyList = list[list[tuple[int, int]]]


def prim_mst(adjacency_list: AdjacencyList) -> tuple[int, int]:
    """Return the MST total weight and edge count using Prim's Algorithm.

    Prim's Algorithm grows one tree from a starting vertex. The heap stores the
    cheapest known edge that can reach an unvisited vertex.
    """
    vertex_count = len(adjacency_list)
    if vertex_count == 0:
        raise GraphValidationError("Graph must contain at least one vertex.")
    if vertex_count == 1:
        return 0, 0

    visited = [False] * vertex_count
    # The starting vertex contributes zero cost because no edge is needed to add it.
    heap: list[tuple[int, int]] = [(0, 0)]
    total_weight = 0
    edge_count = 0

    while heap and edge_count < vertex_count - 1:
        weight, vertex = heapq.heappop(heap)
        if visited[vertex]:
            continue

        visited[vertex] = True
        total_weight += weight
        if vertex != 0:
            edge_count += 1

        for neighbor, edge_weight in adjacency_list[vertex]:
            if not visited[neighbor]:
                heapq.heappush(heap, (edge_weight, neighbor))

    if edge_count != vertex_count - 1:
        raise GraphValidationError("Graph must be connected.")

    return total_weight, edge_count


class DisjointSetUnion:
    """Union-Find structure used by Kruskal's Algorithm to detect cycles."""

    def __init__(self, size: int) -> None:
        self.parent = list(range(size))
        self.rank = [0] * size

    def find(self, item: int) -> int:
        """Return the representative for a set, compressing the path on lookup."""
        if self.parent[item] != item:
            self.parent[item] = self.find(self.parent[item])
        return self.parent[item]

    def union(self, first: int, second: int) -> bool:
        """Merge two sets and return False when the edge would create a cycle."""
        first_root = self.find(first)
        second_root = self.find(second)
        if first_root == second_root:
            return False

        if self.rank[first_root] < self.rank[second_root]:
            self.parent[first_root] = second_root
        elif self.rank[first_root] > self.rank[second_root]:
            self.parent[second_root] = first_root
        else:
            self.parent[second_root] = first_root
            self.rank[first_root] += 1
        return True


def kruskal_mst(vertex_count: int, edges: list[Edge]) -> tuple[int, int]:
    """Return the MST total weight and edge count using Kruskal's Algorithm.

    Kruskal's Algorithm sorts edges from cheapest to most expensive and keeps an
    edge only when Union-Find says it connects two different components.
    """
    if vertex_count == 0:
        raise GraphValidationError("Graph must contain at least one vertex.")
    if vertex_count == 1:
        return 0, 0

    dsu = DisjointSetUnion(vertex_count)
    total_weight = 0
    edge_count = 0

    for weight, source, target in sorted(edges):
        if dsu.union(source, target):
            total_weight += weight
            edge_count += 1
            if edge_count == vertex_count - 1:
                break

    if edge_count != vertex_count - 1:
        raise GraphValidationError("Graph must be connected.")

    return total_weight, edge_count
