# Prim's vs. Kruskal's Algorithm: A Comparative Analysis of Minimum Spanning Tree Approaches

**Algorithm Analysis**

---

## 1. Introduction

A *minimum spanning tree* (MST) of a weighted undirected graph is a spanning subgraph that connects all vertices with the minimum total edge weight and no cycles. MSTs arise in a wide range of practical applications, including network design (connecting cities with minimum cable length), cluster analysis, circuit layout, and image segmentation. Because the problem is both computationally significant and practically motivated, a rich family of efficient algorithms has been developed to solve it.

This paper compares two classical MST algorithms — **Prim's Algorithm** and **Kruskal's Algorithm** — through both theoretical complexity analysis and empirical benchmarking. Experiments were conducted across five graph sizes (50–1,000 vertices), three density levels (sparse, medium, and dense), and averaged over five independent trials per configuration using a fixed random seed for reproducibility.

---

## 2. Algorithmic Approaches

### 2.1 Prim's Algorithm

Prim's Algorithm takes a *vertex-centric* approach: it maintains a single, growing tree and extends it one edge at a time by selecting the cheapest edge that connects the current tree to an unvisited vertex. The algorithm begins at an arbitrary starting vertex and uses a min-priority queue to efficiently determine the cheapest candidate edge at each step.

At each iteration, the vertex at the top of the priority queue is extracted. If it has already been incorporated into the tree, it is skipped. Otherwise, it is marked visited, its edge weight is added to the total, and all of its unvisited neighbors are pushed onto the priority queue with their respective edge weights as priorities. The process repeats until V − 1 edges have been accepted, at which point the spanning tree is complete.

Because Prim's Algorithm operates on the adjacency structure of the graph, it is naturally suited to settings where the graph is already represented as an adjacency list and where the number of edges is large relative to the number of vertices.

### 2.2 Kruskal's Algorithm

Kruskal's Algorithm takes an *edge-centric* approach: it considers all edges globally, sorted from cheapest to most expensive, and greedily adds each edge to the MST provided it does not form a cycle with previously accepted edges.

Cycle detection is handled by a **Union-Find (Disjoint Set Union)** data structure that tracks which vertices belong to which connected component. When an edge is considered, the algorithm queries whether its two endpoints are already in the same component; if so, adding the edge would create a cycle, and it is discarded. Otherwise, the two components are merged and the edge is added. With *path compression* and *union by rank*, each Union-Find operation runs in near-constant amortized time, making the sort the dominant cost.

Because Kruskal's Algorithm works from the full edge list rather than the adjacency structure, it is naturally suited to settings where edges are provided as a list and where the graph is sparse.

---

## 3. Complexity Analysis

### 3.1 Time Complexity

| Algorithm | Time Complexity |
|-----------|-----------------|
| Prim's    | O((V + E) log V) |
| Kruskal's | O(E log E) = O(E log V) |

**Prim's Algorithm** performs one heap extraction per vertex (V extractions, each O(log V)) and one heap insertion per edge (E insertions, each O(log V)), giving O((V + E) log V) overall.

**Kruskal's Algorithm** is dominated by sorting the E edges at O(E log E). Since E ≤ V(V − 1)/2, we have log E = O(log V), so the complexity is equivalently stated as O(E log V). The Union-Find operations contribute only O(E · α(V)), where α is the inverse Ackermann function — effectively constant in practice — and do not change the overall bound.

**Density-specific behavior.** For graphs in the tested range (E = 2V, 5V, or 10V), both expressions reduce to O(V log V), predicting comparable empirical runtimes across algorithms. The distinction becomes significant only at extremes: for truly dense graphs where E ≈ V², Prim's algorithm with a Fibonacci heap achieves O(E + V log V) = O(V²), which outperforms Kruskal's O(V² log V); for truly sparse graphs where E ≈ V, both reduce to O(V log V) and the algorithms remain effectively tied.

### 3.2 Space Complexity

| Algorithm | Space Complexity |
|-----------|-----------------|
| Prim's    | O(V + E) |
| Kruskal's | O(V + E) |

Both algorithms require O(V + E) space overall. For Prim's, this comes from the adjacency list (O(V + E)), the visited array (O(V)), and the heap (O(V) in the worst case). For Kruskal's, the edge list occupies O(E) and the Union-Find arrays occupy O(V). Although the asymptotic bound is the same, Kruskal's must materialize the entire sorted edge list simultaneously, which can be a practical disadvantage for dense graphs where E grows quadratically.

---

## 4. Experimental Results

### 4.1 Benchmark Configuration

All experiments were run with a fixed random seed (42) and five trials per configuration. Each trial generates a fresh random connected graph; the reported runtime is the average across trials. Graph densities are defined as: **sparse** (E = 2V), **medium** (E = 5V), and **dense** (E = 10V).

### 4.2 Results Table

| Vertices | Edges  | Density | Prim (ms) | Kruskal (ms) | MST Edges |
|----------|--------|---------|-----------|--------------|-----------|
| 50       | 100    | sparse  | 0.058     | 0.057        | 49        |
| 50       | 250    | medium  | 0.115     | 0.107        | 49        |
| 50       | 500    | dense   | 0.136     | 0.127        | 49        |
| 100      | 200    | sparse  | 0.098     | 0.094        | 99        |
| 100      | 500    | medium  | 0.183     | 0.145        | 99        |
| 100      | 1,000  | dense   | 0.296     | 0.270        | 99        |
| 250      | 500    | sparse  | 0.232     | 0.228        | 249       |
| 250      | 1,250  | medium  | 0.549     | 0.482        | 249       |
| 250      | 2,500  | dense   | 0.831     | 0.868        | 249       |
| 500      | 1,000  | sparse  | 0.566     | 0.529        | 499       |
| 500      | 2,500  | medium  | 1.331     | 1.083        | 499       |
| 500      | 5,000  | dense   | 2.381     | 2.181        | 499       |
| 1,000    | 2,000  | sparse  | 1.420     | 1.208        | 999       |
| 1,000    | 5,000  | medium  | 3.887     | 2.814        | 999       |
| 1,000    | 10,000 | dense   | 5.034     | 4.358        | 999       |

All 15 configurations produced identical MST weights between the two algorithms, confirming correctness.

### 4.3 Runtime vs. Graph Size

![Runtime vs. Graph Size](figures/runtime_vs_size.png)

Figure 1 shows that both algorithms scale smoothly and predictably. Runtimes remain below 0.3 ms for graphs up to 100 vertices and reach approximately 5 ms at 1,000 vertices under the densest configuration — well within the O(V log V) growth envelope. The observed growth from V = 50 to V = 1,000 (a 20× increase in vertices) is approximately 37× for Prim-dense and 34× for Kruskal-dense, closely matching the theoretical O(V log V) prediction of roughly 35× for this range.

### 4.4 Head-to-Head Comparison

![Grouped Bar Chart](figures/bar_comparison.png)

Figure 2 reveals that Kruskal's Algorithm is consistently faster at medium and sparse densities across all graph sizes. The performance gap widens noticeably at larger graphs: at V = 1,000 medium, Kruskal finishes in 2.814 ms versus Prim's 3.887 ms — a 27% advantage. At sparse densities, the advantage is smaller but consistent (e.g., 15% faster at V = 1,000).

At dense, V = 250, Prim appears marginally faster (0.831 ms vs. 0.868 ms). Given the small absolute difference and that no such reversal appears at V = 500 or V = 1,000 dense, this is most likely measurement noise rather than a genuine crossover.

### 4.5 Sparse vs. Dense Scaling

![Sparse vs. Dense](figures/sparse_dense.png)

Figure 3 isolates the two extremes. In the sparse case, both algorithms track each other closely throughout the full size range, consistent with both running O(V log V) when E = 2V. In the dense case, the gap between the algorithms is larger, but Kruskal still maintains an advantage — a consequence of Python's highly optimized `sorted()` function being faster in practice than the repeated heap operations Prim's must perform.

---

## 5. Drawbacks and Areas for Improvement

### 5.1 Drawbacks of Prim's Algorithm

The binary min-heap used in this implementation performs edge relaxations in O(log V) time. A **Fibonacci heap** would reduce the decrease-key operation to O(1) amortized, lowering the total complexity to O(E + V log V) — a meaningful advantage when E ≫ V. Additionally, the heap in Prim's Algorithm is accessed in an unpredictable order determined by edge weights, resulting in poor CPU cache locality on large graphs. Finally, Prim's requires the full adjacency list to be constructed before the algorithm begins, making incremental or streaming graph processing more difficult.

### 5.2 Drawbacks of Kruskal's Algorithm

Kruskal's Algorithm must hold and sort the entire edge list before a single MST edge is selected. For a dense graph with E = O(V²) edges, this is memory-intensive regardless of how many edges ultimately enter the MST. In this implementation, Union-Find's `find()` operation uses recursive path compression, which can trigger Python's default recursion limit (1,000 frames) on pathological inputs — for example, a graph whose initial Union-Find tree is a long chain. While path compression makes this scenario unlikely in practice, an iterative implementation would eliminate the risk entirely. Lastly, because Kruskal's must process all edges even when a short MST could be found quickly, it cannot terminate early in the way that Prim's can when V − 1 edges are added.

### 5.3 Improvements

Several improvements apply to both algorithms. Replacing Python-level data structures with **NumPy arrays or C extensions** (via ctypes or Cython) would dramatically reduce the per-operation overhead imposed by the Python interpreter. For Kruskal's specifically, if edge weights are bounded integers, **radix sort** reduces the sorting step from O(E log E) to O(E), eliminating the bottleneck. For Prim's, switching from a binary heap to a **Fibonacci heap** is theoretically beneficial for dense graphs, though the constant factors of Fibonacci heaps are large enough that the practical crossover occurs only at very large graph sizes. An **adjacency matrix variant of Prim's** achieves O(V²) time and is faster than the heap variant for dense graphs where E is close to V². Finally, for very large graphs, **parallel sorting of the edge list** (Kruskal's) or **parallel relaxation of frontier edges** (Prim's) could exploit multi-core hardware, though coordination overhead limits gains on smaller instances.

---

## 6. Conclusion

Both Prim's and Kruskal's algorithms correctly and efficiently solve the Minimum Spanning Tree problem, producing identical MST weights across all 15 experimental configurations. At the sparse-to-moderate graph densities evaluated (E = 2V to 10V), both algorithms run in O(V log V) time and exhibit similar empirical growth rates. Kruskal's Algorithm holds a consistent practical advantage in this setting, attributable to Python's highly optimized sort routine and the low overhead of the Union-Find structure. At the largest tested graphs (1,000 vertices, medium density), this advantage reaches approximately 27%.

Algorithm selection should ultimately be guided by the graph's structure and operational context: Kruskal's is preferable for sparse graphs or when edges are provided as a list; Prim's is preferable when the graph is represented as an adjacency list and becomes increasingly competitive as density approaches O(V²). Both algorithms admit meaningful improvements — particularly through better priority queue implementations (Fibonacci heap for Prim's) and lower-level language backends — that would extend their practical scalability to much larger inputs.
