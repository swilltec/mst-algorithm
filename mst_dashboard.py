"""Streamlit dashboard for MST algorithm comparison."""

from __future__ import annotations

import math
from dataclasses import asdict
from textwrap import dedent

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.experiments import run_custom_graph, run_experiments
from app.graph import (infer_vertex_count_from_rows, normalize_edges,
                       read_edge_csv_rows)
from app.validation import SUPPORTED_DENSITIES, Edge, GraphValidationError

# ── Data helpers ───────────────────────────────────────────────────────────────


def _results_dataframe(results) -> pd.DataFrame:
    return pd.DataFrame([asdict(result) for result in results])


def _runtime_long_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    runtime_df = df.melt(
        id_vars=["vertices", "edges", "density"],
        value_vars=["prim_avg_ms", "kruskal_avg_ms"],
        var_name="algorithm",
        value_name="runtime_ms",
    )
    runtime_df["algorithm"] = runtime_df["algorithm"].map(
        {"prim_avg_ms": "Prim", "kruskal_avg_ms": "Kruskal"}
    )
    runtime_df["graph"] = (
        runtime_df["vertices"].astype(str) + "v / " + runtime_df["density"]
    )
    return runtime_df


# ── Styles ─────────────────────────────────────────────────────────────────────


def _inject_design_styles() -> None:
    st.markdown(
        dedent(
            """
        <style>
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"] {
            visibility: hidden;
            height: 0;
            position: fixed;
        }

        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1480px;
        }

        /* ── Hero ────────────────────────────────────────────────── */

        .app-hero {
            padding: 1.45rem 1.6rem;
            border: 1px solid rgba(148,163,184,0.14);
            border-radius: 14px;
            background:
                linear-gradient(135deg, rgba(14,165,233,0.13), rgba(99,102,241,0.09)),
                rgba(8,13,26,0.75);
            margin-bottom: 1.15rem;
            position: relative;
            overflow: hidden;
        }

        .app-hero::before {
            content: "";
            position: absolute;
            top: -50%;
            right: -8%;
            width: 480px;
            height: 480px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(14,165,233,0.07), transparent 68%);
            pointer-events: none;
        }

        .app-hero h1 {
            font-size: clamp(1.85rem, 3vw, 2.85rem);
            font-weight: 860;
            line-height: 1.06;
            margin: 0 0 0.55rem 0;
            letter-spacing: -0.015em;
        }

        .app-hero-desc {
            margin: 0 0 0.9rem 0;
            color: rgba(226,232,240,0.7);
            max-width: 830px;
            line-height: 1.58;
            font-size: 0.95rem;
        }

        .hero-badges {
            display: flex;
            gap: 0.5rem;
            flex-wrap: wrap;
        }

        .hero-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.3rem;
            padding: 0.28rem 0.72rem;
            border-radius: 20px;
            font-size: 0.78rem;
            font-weight: 700;
            border: 1px solid;
        }

        .hero-badge.mst    { color: #6ee7b7; background: rgba(16,185,129,0.1);  border-color: rgba(16,185,129,0.32); }
        .hero-badge.prim   { color: #7dd3fc; background: rgba(14,165,233,0.1);  border-color: rgba(56,189,248,0.35); }
        .hero-badge.kruskal{ color: #c4b5fd; background: rgba(168,85,247,0.1); border-color: rgba(168,85,247,0.35); }

        /* ── Section headings ────────────────────────────────────── */

        .section-kicker {
            color: #38bdf8;
            font-size: 0.72rem;
            font-weight: 800;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            margin-bottom: 0.15rem;
        }

        .section-title {
            font-size: 1.5rem;
            font-weight: 780;
            margin-bottom: 0.2rem;
        }

        .section-copy {
            color: rgba(226,232,240,0.66);
            margin-bottom: 1rem;
            max-width: 760px;
            line-height: 1.58;
        }

        /* ── Concept cards ───────────────────────────────────────── */

        .concept-card {
            border: 1px solid rgba(148,163,184,0.14);
            border-radius: 12px;
            padding: 1.1rem 1.2rem;
            background: rgba(8,14,28,0.65);
            height: 100%;
        }

        .concept-icon {
            width: 2.1rem;
            height: 2.1rem;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.85rem;
            font-weight: 800;
            margin-bottom: 0.7rem;
        }

        .concept-icon.blue   { background: rgba(14,165,233,0.2);  border: 1px solid rgba(56,189,248,0.35);  color: #7dd3fc; }
        .concept-icon.purple { background: rgba(168,85,247,0.2);  border: 1px solid rgba(168,85,247,0.35);  color: #c4b5fd; }
        .concept-icon.green  { background: rgba(16,185,129,0.2);  border: 1px solid rgba(16,185,129,0.35);  color: #6ee7b7; }

        .concept-title {
            font-size: 0.93rem;
            font-weight: 750;
            color: #f8fafc;
            margin-bottom: 0.38rem;
        }

        .concept-text {
            font-size: 0.8rem;
            color: rgba(226,232,240,0.66);
            line-height: 1.58;
        }

        /* ── Info callouts ───────────────────────────────────────── */

        .info-callout {
            display: flex;
            gap: 0.8rem;
            padding: 0.85rem 1rem;
            border: 1px solid rgba(56,189,248,0.2);
            border-left: 3px solid #38bdf8;
            border-radius: 0 8px 8px 0;
            background: rgba(14,165,233,0.06);
            margin-bottom: 0.75rem;
        }

        .info-callout.green  { border-color: rgba(16,185,129,0.2);  border-left-color: #10b981; background: rgba(16,185,129,0.06);  }
        .info-callout.purple { border-color: rgba(168,85,247,0.2);  border-left-color: #8b5cf6; background: rgba(168,85,247,0.06); }
        .info-callout.amber  { border-color: rgba(245,158,11,0.2);   border-left-color: #f59e0b; background: rgba(245,158,11,0.06);  }

        .callout-icon { font-size: 1rem; flex-shrink: 0; line-height: 1.65; }

        .callout-title { font-size: 0.86rem; font-weight: 750; color: #f8fafc; margin-bottom: 0.18rem; }

        .callout-text { font-size: 0.79rem; color: rgba(226,232,240,0.68); line-height: 1.52; }

        /* ── Metric cards ────────────────────────────────────────── */

        .metric-card {
            border: 1px solid rgba(148,163,184,0.16);
            border-left: 3px solid rgba(56,189,248,0.55);
            border-radius: 0 10px 10px 0;
            padding: 0.9rem 1rem;
            background: rgba(8,14,28,0.65);
            min-height: 88px;
        }

        .metric-card.green  { border-left-color: #10b981; }
        .metric-card.purple { border-left-color: #8b5cf6; }
        .metric-card.amber  { border-left-color: #f59e0b; }
        .metric-card.rose   { border-left-color: #f43f5e; }

        .metric-label {
            color: rgba(226,232,240,0.52);
            font-size: 0.73rem;
            font-weight: 650;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            margin-bottom: 0.28rem;
        }

        .metric-value {
            color: #f8fafc;
            font-size: 1.52rem;
            font-weight: 790;
            line-height: 1.1;
        }

        .metric-note {
            color: rgba(226,232,240,0.48);
            font-size: 0.73rem;
            margin-top: 0.28rem;
            line-height: 1.35;
        }

        /* ── Chart notes ─────────────────────────────────────────── */

        .chart-note {
            font-size: 0.77rem;
            color: rgba(226,232,240,0.5);
            margin-top: 0.35rem;
            padding: 0 0.25rem;
            line-height: 1.5;
            font-style: italic;
        }

        /* ── Misc ────────────────────────────────────────────────── */

        div.stButton > button {
            border-radius: 8px;
            min-height: 2.8rem;
            font-weight: 650;
        }

        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-color: rgba(148,163,184,0.16);
        }

        @media (max-width: 900px) {
            .block-container { padding: 1rem 0.75rem 2rem; }
        }

        </style>
        """
        ),
        unsafe_allow_html=True,
    )


# ── Navigation ─────────────────────────────────────────────────────────────────


def _sidebar_navigation(mode: str) -> str:
    choices = ["Random experiments", "Custom graph"]
    with st.sidebar:
        st.title("MST Lab")
        st.caption("Algorithm Dashboard")
        st.markdown("**Navigation**")
        selected = st.radio(
            "Choose a view",
            choices,
            index=choices.index(mode),
            key="main_navigation",
            label_visibility="collapsed",
        )
        st.divider()
        st.markdown("**Algorithm Reference**")
        st.markdown("Prim's: `O((V+E) log V)`")
        st.markdown("Kruskal's: `O(E log E)`")
    return selected


# ── Page-level UI helpers ──────────────────────────────────────────────────────


def _page_header() -> None:
    st.markdown(
        """
        <div class="app-hero">
            <h1>Minimum Spanning Tree<br>Dashboard</h1>
            <p class="app-hero-desc">
                An interactive workspace for comparing <strong>Prim's</strong> and
                <strong>Kruskal's</strong> MST algorithms. Generate random graphs at scale,
                upload a custom edge list, inspect the selected spanning tree visually,
                and capture runtime measurements for analysis.
            </p>
            <div class="hero-badges">
                <span class="hero-badge mst">&#x22C6; Minimum Spanning Tree</span>
                <span class="hero-badge prim">P &nbsp;Prim's — O((V+E) log V)</span>
                <span class="hero-badge kruskal">K &nbsp;Kruskal's — O(E log E)</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _concept_cards() -> None:
    cols = st.columns(3)
    with cols[0]:
        st.markdown(
            """
            <div class="concept-card">
                <div class="concept-icon green">T</div>
                <div class="concept-title">What is a Minimum Spanning Tree?</div>
                <div class="concept-text">
                    A <strong>spanning tree</strong> connects every vertex in a graph using exactly
                    V&nbsp;&minus;&nbsp;1 edges and no cycles. The <em>minimum</em> spanning tree
                    minimises the total edge weight — the cheapest way to keep every node reachable.
                    Applications include network cabling, road planning, cluster analysis, and
                    circuit design. Both algorithms on this dashboard are guaranteed to find the
                    globally optimal MST.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with cols[1]:
        st.markdown(
            """
            <div class="concept-card">
                <div class="concept-icon blue">P</div>
                <div class="concept-title">Prim's Algorithm</div>
                <div class="concept-text">
                    <strong>Vertex-centric.</strong> Starts at vertex 0 and grows a single tree
                    outward — always extending by the cheapest edge that reaches an unvisited vertex.
                    Uses a <strong>min-heap</strong> (priority queue) so each extension costs
                    O(log&nbsp;V). It works directly on the adjacency list and is naturally suited
                    to <strong>dense graphs</strong> where E is large relative to V.<br><br>
                    Time: O((V+E) log V) &nbsp;&middot;&nbsp; Space: O(V+E)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with cols[2]:
        st.markdown(
            """
            <div class="concept-card">
                <div class="concept-icon purple">K</div>
                <div class="concept-title">Kruskal's Algorithm</div>
                <div class="concept-text">
                    <strong>Edge-centric.</strong> Sorts all edges cheapest-first, then greedily
                    adds each edge — skipping any that would form a cycle. Cycle detection uses a
                    <strong>Union-Find (Disjoint Set Union)</strong> structure with path compression
                    and union-by-rank, making each query near-constant time. Best for
                    <strong>sparse graphs</strong> where the edge list is short.<br><br>
                    Time: O(E log E) &nbsp;&middot;&nbsp; Space: O(V+E)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _section_heading(kicker: str, title: str, copy: str) -> None:
    st.markdown(
        f"""
        <div class="section-kicker">{kicker}</div>
        <div class="section-title">{title}</div>
        <div class="section-copy">{copy}</div>
        """,
        unsafe_allow_html=True,
    )


def _metric_card(label: str, value: str, note: str = "", color: str = "") -> None:
    cls = f"metric-card {color}".strip()
    st.markdown(
        f"""
        <div class="{cls}">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _info_callout(title: str, text: str, icon: str = "ℹ", variant: str = "") -> None:
    cls = f"info-callout {variant}".strip()
    st.markdown(
        f"""
        <div class="{cls}">
            <span class="callout-icon">{icon}</span>
            <div>
                <div class="callout-title">{title}</div>
                <div class="callout-text">{text}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _chart_note(text: str) -> None:
    st.markdown(f'<div class="chart-note">{text}</div>', unsafe_allow_html=True)


# ── Utility helpers ────────────────────────────────────────────────────────────


def _density_percent(vertices: int, edges: int) -> float:
    max_edges = vertices * (vertices - 1) / 2
    return 0.0 if max_edges == 0 else (edges / max_edges) * 100


def _speedup_text(prim_ms: float, kruskal_ms: float) -> tuple[str, str]:
    if prim_ms <= kruskal_ms:
        diff = 0.0 if prim_ms == 0 else ((kruskal_ms - prim_ms) / prim_ms) * 100
        return "Prim", f"{diff:.1f}% faster"
    diff = ((prim_ms - kruskal_ms) / kruskal_ms) * 100 if kruskal_ms else 0.0
    return "Kruskal", f"{diff:.1f}% faster"


def _edge_key(edge: Edge) -> tuple[int, int]:
    _weight, source, target = edge
    return (min(source, target), max(source, target))


# ── Graph layout helpers ───────────────────────────────────────────────────────


def _circular_positions(vertex_count: int) -> dict[int, tuple[float, float]]:
    if vertex_count == 1:
        return {0: (0.0, 0.0)}
    return {
        v: (
            math.cos(2 * math.pi * v / vertex_count),
            math.sin(2 * math.pi * v / vertex_count),
        )
        for v in range(vertex_count)
    }


def _tree_positions(
    vertex_count: int, mst_edges: list[Edge]
) -> dict[int, tuple[float, float]]:
    adj: list[list[int]] = [[] for _ in range(vertex_count)]
    for _w, s, t in mst_edges:
        adj[s].append(t)
        adj[t].append(s)

    levels: list[list[int]] = []
    visited = [False] * vertex_count
    queue: list[tuple[int, int]] = [(0, 0)]
    visited[0] = True

    while queue:
        vertex, depth = queue.pop(0)
        if len(levels) <= depth:
            levels.append([])
        levels[depth].append(vertex)
        for nb in sorted(adj[vertex]):
            if not visited[nb]:
                visited[nb] = True
                queue.append((nb, depth + 1))

    positions: dict[int, tuple[float, float]] = {}
    max_depth = max(1, len(levels) - 1)
    for depth, verts in enumerate(levels):
        count = len(verts)
        for idx, v in enumerate(verts):
            x = 0.0 if count == 1 else (idx / (count - 1)) * 2 - 1
            y = -(depth / max_depth)
            positions[v] = (x, y)
    return positions


def _edge_trace(
    edges: list[Edge],
    positions: dict[int, tuple[float, float]],
    color: str,
    width: int,
    name: str,
) -> go.Scatter:
    xs: list[float | None] = []
    ys: list[float | None] = []
    for _w, s, t in edges:
        sx, sy = positions[s]
        tx, ty = positions[t]
        xs.extend([sx, tx, None])
        ys.extend([sy, ty, None])
    return go.Scatter(
        x=xs,
        y=ys,
        mode="lines",
        line={"color": color, "width": width},
        hoverinfo="skip",
        name=name,
    )


def _edge_weight_trace(
    edges: list[Edge], positions: dict[int, tuple[float, float]]
) -> go.Scatter:
    xs: list[float] = []
    ys: list[float] = []
    labels: list[str] = []
    for weight, s, t in edges:
        sx, sy = positions[s]
        tx, ty = positions[t]
        xs.append((sx + tx) / 2)
        ys.append((sy + ty) / 2)
        labels.append(str(weight))
    return go.Scatter(
        x=xs,
        y=ys,
        mode="text",
        text=labels,
        textfont={"size": 10, "color": "#f8fafc"},
        hoverinfo="skip",
        showlegend=False,
    )


def _graph_figure(
    vertex_count: int,
    edges: list[Edge],
    mst_edges: list[Edge],
    show_full_graph: bool,
    show_weights: bool,
    layout: str = "circular",
) -> go.Figure:
    positions = (
        _tree_positions(vertex_count, mst_edges)
        if layout == "tree"
        else _circular_positions(vertex_count)
    )
    mst_keys = {_edge_key(e) for e in mst_edges}
    non_mst = [e for e in edges if _edge_key(e) not in mst_keys]

    fig = go.Figure()
    if show_full_graph:
        fig.add_trace(
            _edge_trace(
                non_mst, positions, "rgba(148,163,184,0.22)", 1, "Non-MST edges"
            )
        )
    fig.add_trace(
        _edge_trace(mst_edges, positions, "#ef4444", 4, "MST edges (selected)")
    )

    node_x = [positions[v][0] for v in range(vertex_count)]
    node_y = [positions[v][1] for v in range(vertex_count)]
    fig.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            marker={
                "size": 18 if vertex_count <= 150 else 10,
                "color": "#38bdf8",
                "line": {"width": 2, "color": "#0f172a"},
            },
            text=[str(v) for v in range(vertex_count)],
            textposition="top center",
            textfont={"size": 12 if vertex_count <= 150 else 8, "color": "#f8fafc"},
            hovertemplate="Vertex %{text}<extra></extra>",
            name="Vertices",
        )
    )

    if show_weights:
        label_edges = mst_edges if not show_full_graph else edges
        fig.add_trace(_edge_weight_trace(label_edges, positions))

    fig.update_layout(
        height=900 if layout == "tree" else 850,
        margin={"l": 20, "r": 20, "t": 40, "b": 20},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=True,
        legend={
            "font": {"color": "#e2e8f0"},
            "bgcolor": "rgba(15,23,42,0.5)",
            "bordercolor": "rgba(148,163,184,0.2)",
            "borderwidth": 1,
        },
        xaxis={"visible": False},
        yaxis={"visible": False},
    )
    if layout == "circular":
        fig.update_yaxes(scaleanchor="x", scaleratio=1)
    return fig


# ── Graph visualisation ────────────────────────────────────────────────────────


def _graph_visualization_view(
    vertex_count: int, edges: list[Edge], mst_edges: list[Edge]
) -> None:
    st.subheader("Graph visualisation")

    _info_callout(
        "How to read the visualisation",
        "<strong>Red edges</strong> are the MST — the V−1 edges selected by the algorithm with minimum total weight. "
        "<strong>Grey edges</strong> (when shown) are the remaining edges that were considered but not included. "
        "The <em>Spanning Tree</em> tab uses a BFS-based hierarchical layout; "
        "the other tabs use a circular layout.",
    )

    control_columns = st.columns(2)
    with control_columns[0]:
        show_full_graph = st.checkbox(
            "Show full graph edges",
            value=len(edges) <= 150,
            help="Shows all non-MST edges in grey. Disable for dense graphs to reduce clutter.",
        )
    with control_columns[1]:
        show_weights = st.checkbox(
            "Show edge weights",
            value=len(edges) <= 80,
            help="Overlays the weight of each edge at its midpoint. Best for small graphs.",
        )

    if vertex_count > 150:
        st.info(
            "Large graph: vertex labels and edges may overlap at this scale. Disable edge weights for a cleaner view."
        )

    tabs = st.tabs(["Spanning tree", "Graph with MST", "MST circle"])
    with tabs[0]:
        st.caption(
            "Hierarchical BFS layout rooted at vertex 0. Red edges = selected MST. Each level represents one hop from the root."
        )
        with st.container(height=760, border=True):
            st.plotly_chart(
                _graph_figure(
                    vertex_count,
                    edges,
                    mst_edges,
                    show_full_graph,
                    show_weights,
                    layout="tree",
                ),
                width="stretch",
            )
    with tabs[1]:
        st.caption(
            "Circular layout of the full graph. Red = MST edges (kept). Grey = non-MST edges (discarded by the algorithm)."
        )
        with st.container(height=760, border=True):
            st.plotly_chart(
                _graph_figure(
                    vertex_count, edges, mst_edges, show_full_graph, show_weights
                ),
                width="stretch",
            )
    with tabs[2]:
        st.caption(
            "Only the V−1 MST edges shown in a circular layout. Every vertex is reachable from every other through these edges alone."
        )
        with st.container(height=760, border=True):
            st.plotly_chart(
                _graph_figure(vertex_count, mst_edges, mst_edges, True, show_weights),
                width="stretch",
            )


# ── Random experiment view ─────────────────────────────────────────────────────


def _random_experiment_view() -> None:
    _section_heading(
        "Experiment mode",
        "Random graph benchmark",
        "Generate fresh random connected graphs and compare average algorithm runtime across "
        "multiple sizes and density levels. Each configuration is run several times and averaged "
        "to reduce noise from system scheduling.",
    )

    input_panel, help_panel = st.columns([1.35, 1])
    with input_panel:
        with st.container(border=True):
            sizes_text = st.text_input(
                "Graph sizes (vertices)",
                value="50, 100, 250",
                help="Comma-separated vertex counts. Each value produces one row per density. "
                "Larger graphs take longer — start small to check responsiveness.",
            )
            densities = st.multiselect(
                "Density levels",
                options=list(SUPPORTED_DENSITIES),
                default=["sparse", "medium"],
                help="Controls how many edges the graph has relative to vertex count.",
            )
            trial_col, seed_col = st.columns(2)
            with trial_col:
                trials = st.number_input(
                    "Trials per config",
                    min_value=1,
                    max_value=20,
                    value=3,
                    step=1,
                    help="How many independent random graphs to generate per size-density pair. "
                    "Runtimes are averaged across trials.",
                )
            with seed_col:
                seed = st.number_input(
                    "Random seed",
                    min_value=0,
                    value=42,
                    step=1,
                    help="Fix the seed to reproduce the same sequence of random graphs.",
                )
            run_clicked = st.button("Run experiments", type="primary", width="stretch")

    with help_panel:
        with st.container(border=True):
            st.markdown("**What do the density levels mean?**")
            st.markdown(
                """
                | Density | Edge count | Avg. degree |
                |---------|-----------|-------------|
                | Sparse  | ≈ 2 × V   | ~4          |
                | Medium  | ≈ 5 × V   | ~10         |
                | Dense   | ≈ 10 × V  | ~20         |

                For example, a **sparse** graph with 100 vertices has ~200 edges —
                each vertex connects to ~4 others on average. These densities are
                all well below a fully connected graph (which has V(V−1)/2 edges),
                so both algorithms remain fast in this range.
                """
            )
            st.markdown("**How each graph is built**")
            st.markdown(
                """
                1. A random spanning tree is generated first (guarantees connectivity).
                2. Extra edges are added at random until the target edge count is reached.
                3. Both algorithms run on the same graph per trial.
                4. The run is rejected if the two MST weights disagree (correctness check).
                """
            )
            st.markdown("**Why average over multiple trials?**")
            st.markdown(
                "Runtimes for small graphs are in the microsecond range and vary due to "
                "OS scheduling. Averaging over 3–10 trials on different random graphs "
                "gives a stable, representative measurement."
            )

    if not run_clicked:
        return

    try:
        sizes = [int(s.strip()) for s in sizes_text.split(",") if s.strip()]
        results = run_experiments(sizes, densities, int(trials), int(seed))
        df = _results_dataframe(results)
    except ValueError:
        st.error("Graph sizes must be comma-separated integers, e.g. 50, 100, 250.")
        return
    except GraphValidationError as exc:
        st.error(str(exc))
        return

    _info_callout(
        "Correctness confirmed",
        "Prim's and Kruskal's produced identical MST weights for every configuration. "
        "Both algorithms are guaranteed to find the globally optimal spanning tree.",
        icon="✓",
        variant="green",
    )

    fastest_rows = []
    for row in df.itertuples():
        winner, note = _speedup_text(row.prim_avg_ms, row.kruskal_avg_ms)
        fastest_rows.append(f"**{row.vertices}v / {row.density}**: {winner} ({note})")

    card_cols = st.columns(4)
    with card_cols[0]:
        _metric_card("Configurations run", str(len(df)), "size × density pairs")
    with card_cols[1]:
        _metric_card(
            "Largest graph", f"{int(df['vertices'].max())}v", "vertices", color="purple"
        )
    with card_cols[2]:
        _metric_card(
            "Max edge count", f"{int(df['edges'].max()):,}", "edges", color="amber"
        )
    with card_cols[3]:
        _metric_card(
            "Trials per config", str(int(trials)), "averaged runtimes", color="green"
        )

    runtime_df = _runtime_long_dataframe(df)

    result_tabs = st.tabs(["Overview", "Runtime charts", "MST summary", "Raw data"])

    with result_tabs[0]:
        _info_callout(
            "Reading the table",
            "<strong>prim_avg_ms / kruskal_avg_ms</strong> — average wall-clock time in milliseconds across all trials. "
            "<strong>mst_weight</strong> — sum of the weights of all V−1 selected edges. "
            "<strong>mst_edges</strong> — always V−1 for a connected graph (a spanning tree on V vertices has exactly V−1 edges).",
        )
        left, right = st.columns([1.3, 1])
        with left:
            st.dataframe(
                df.rename(
                    columns={
                        "prim_avg_ms": "Prim avg (ms)",
                        "kruskal_avg_ms": "Kruskal avg (ms)",
                        "mst_weight": "MST weight",
                        "mst_edges": "MST edges",
                    }
                ),
                width="stretch",
                hide_index=True,
            )
        with right:
            with st.container(border=True):
                st.markdown("**Fastest algorithm per configuration**")
                st.markdown(
                    "Kruskal's tends to lead when E is proportional to V (all tested densities here). "
                    "The advantage grows at larger graph sizes because Python's built-in sort is "
                    "heavily optimised relative to repeated heap operations."
                )
                for item in fastest_rows:
                    st.markdown(f"- {item}")

    with result_tabs[1]:
        chart_col, growth_col = st.columns(2)
        with chart_col:
            st.plotly_chart(
                px.bar(
                    runtime_df,
                    x="graph",
                    y="runtime_ms",
                    color="algorithm",
                    barmode="group",
                    title="Runtime Comparison by Configuration",
                    labels={
                        "runtime_ms": "Avg runtime (ms)",
                        "graph": "Graph (size / density)",
                        "algorithm": "Algorithm",
                    },
                    color_discrete_map={"Prim": "#38bdf8", "Kruskal": "#a78bfa"},
                    template="plotly_dark",
                ),
                width="stretch",
            )
            _chart_note(
                "Grouped bars show Prim (blue) vs. Kruskal (purple) for each size-density combination. "
                "Taller bars = slower. Look for which algorithm is consistently shorter across all configurations."
            )
        with growth_col:
            st.plotly_chart(
                px.line(
                    runtime_df,
                    x="vertices",
                    y="runtime_ms",
                    color="algorithm",
                    line_dash="density",
                    markers=True,
                    title="Runtime Growth with Graph Size",
                    labels={
                        "vertices": "Vertices (V)",
                        "runtime_ms": "Avg runtime (ms)",
                        "algorithm": "Algorithm",
                        "density": "Density",
                    },
                    color_discrete_map={"Prim": "#38bdf8", "Kruskal": "#a78bfa"},
                    template="plotly_dark",
                ),
                width="stretch",
            )
            _chart_note(
                "Each line shows how runtime scales as the graph grows. "
                "Both algorithms follow an O(V log V) growth curve at these densities — "
                "a 20× increase in vertices should produce roughly a 30–40× increase in runtime. "
                "Steeper dashes = denser graphs (more edges to process)."
            )

    with result_tabs[2]:
        _info_callout(
            "Why is mst_edges always V − 1?",
            "A spanning tree on V vertices has exactly V−1 edges by definition — enough to connect "
            "every vertex with no cycles. Adding any edge would create a cycle; removing any edge "
            "would disconnect the graph. The MST weight decreases at higher densities because more "
            "edge candidates are available, so the algorithm can find cheaper paths.",
        )
        st.dataframe(
            df[["vertices", "edges", "density", "mst_weight", "mst_edges"]].rename(
                columns={
                    "mst_weight": "MST weight",
                    "mst_edges": "MST edges",
                }
            ),
            width="stretch",
            hide_index=True,
        )

    with result_tabs[3]:
        st.caption(
            "Full results table. All columns are as-returned by the benchmark runner."
        )
        st.dataframe(df, width="stretch", hide_index=True)


# ── Custom graph view ──────────────────────────────────────────────────────────


def _manual_edges_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"source": 0, "target": 1, "weight": 4},
            {"source": 1, "target": 2, "weight": 3},
            {"source": 0, "target": 2, "weight": 5},
        ]
    )


def _custom_graph_view() -> None:
    _section_heading(
        "Custom mode",
        "Upload or edit a graph",
        "Provide your own weighted undirected graph as a CSV or edit the table directly. "
        "The dashboard validates the graph, runs both MST algorithms, and lets you inspect "
        "the selected spanning tree visually.",
    )

    input_panel, guide_panel = st.columns([1.35, 1])
    with input_panel:
        with st.container(border=True):
            vertex_count = st.number_input(
                "Vertex count",
                min_value=1,
                max_value=5000,
                value=3,
                step=1,
                help="Total number of vertices (nodes). Vertices are labelled 0 to V−1. "
                "If the uploaded CSV references a higher label, the count is bumped automatically.",
            )
            uploaded_file = st.file_uploader(
                "Upload edge list CSV",
                type=["csv"],
                help="Required columns: source, target, weight. Each row is one undirected edge. "
                "Example: '0,1,7' means an edge between vertex 0 and vertex 1 with weight 7.",
            )

            if uploaded_file is not None:
                csv_text = uploaded_file.getvalue().decode("utf-8")
                st.caption(
                    "Uploaded CSV will be used when you click Run. Edit the table manually to override."
                )
                editable_df = pd.DataFrame(columns=["source", "target", "weight"])
            else:
                editable_df = st.data_editor(
                    _manual_edges_dataframe(),
                    num_rows="dynamic",
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "source": st.column_config.NumberColumn(
                            "source",
                            help="Starting vertex (integer ≥ 0).",
                            min_value=0,
                            step=1,
                        ),
                        "target": st.column_config.NumberColumn(
                            "target",
                            help="Ending vertex (integer ≥ 0, must differ from source).",
                            min_value=0,
                            step=1,
                        ),
                        "weight": st.column_config.NumberColumn(
                            "weight",
                            help="Edge cost — must be a positive integer.",
                            min_value=1,
                            step=1,
                        ),
                    },
                )
                csv_text = ""
            run_clicked = st.button("Run custom graph", type="primary", width="stretch")

    with guide_panel:
        with st.container(border=True):
            st.markdown("**Validation rules**")
            st.markdown(
                """
                - Columns required: `source`, `target`, `weight`.
                - Vertex labels must be integers starting at `0`.
                - Weights must be positive integers (≥ 1).
                - Self-loops are rejected (`source ≠ target`).
                - Duplicate undirected edges are rejected (0–1 and 1–0 count as the same edge).
                - The graph must be connected — every vertex must be reachable from every other.
                """
            )
            st.markdown("**CSV format example**")
            st.code("source,target,weight\n0,1,4\n1,2,3\n0,2,5", language="text")
            st.markdown("**What is an undirected edge?**")
            st.markdown(
                "An undirected edge between vertices A and B means you can travel in either direction "
                "for the same cost. You only need to list it once — the dashboard adds both directions "
                "internally for Prim's adjacency list."
            )

    if run_clicked:
        try:
            if uploaded_file is not None:
                rows = read_edge_csv_rows(csv_text)
            else:
                rows = editable_df.dropna(how="all").to_dict(orient="records")

            inferred = infer_vertex_count_from_rows(rows)
            effective = max(int(vertex_count), inferred)
            message = (
                f"Vertex count bumped to {effective} based on the largest label found in the edge list."
                if effective != int(vertex_count)
                else ""
            )
            edges = normalize_edges(effective, rows)
            result = run_custom_graph(effective, edges)
            st.session_state["custom_graph_result"] = result
            st.session_state["custom_graph_edges"] = edges
            st.session_state["custom_graph_message"] = message
        except UnicodeDecodeError:
            st.error("CSV file must be UTF-8 encoded text.")
            return
        except GraphValidationError as exc:
            st.error(str(exc))
            return

    result = st.session_state.get("custom_graph_result")
    edges = st.session_state.get("custom_graph_edges")
    message = st.session_state.get("custom_graph_message", "")
    if result is None or edges is None:
        return
    if message:
        st.info(message)

    winner, speed_note = _speedup_text(result.prim_ms, result.kruskal_ms)
    loser = "Kruskal" if winner == "Prim" else "Prim"
    density = _density_percent(result.vertices, result.edges)

    _info_callout(
        "Correctness confirmed — MST weights match",
        f"Both algorithms returned the same MST weight ({result.mst_weight:,}). "
        f"{winner}'s was {speed_note} than {loser}'s on this graph.",
        icon="✓",
        variant="green",
    )

    card_cols = st.columns(5)
    with card_cols[0]:
        _metric_card("Vertices", str(result.vertices), "total nodes in graph")
    with card_cols[1]:
        _metric_card(
            "Edges", str(result.edges), f"{density:.2f}% of max possible", color="amber"
        )
    with card_cols[2]:
        _metric_card(
            "MST weight",
            f"{result.mst_weight:,}",
            "sum of selected edge weights",
            color="green",
        )
    with card_cols[3]:
        _metric_card(
            "MST edges",
            str(result.mst_edges),
            f"= V − 1 = {result.vertices - 1}",
            color="purple",
        )
    with card_cols[4]:
        _metric_card("Fastest", winner, speed_note, color="rose")

    runtime_df = pd.DataFrame(
        [
            {"Algorithm": "Prim", "Runtime (ms)": result.prim_ms},
            {"Algorithm": "Kruskal", "Runtime (ms)": result.kruskal_ms},
        ]
    )
    mst_edges_df = pd.DataFrame(
        [{"source": s, "target": t, "weight": w} for w, s, t in result.mst_edges_list]
    )
    summary = pd.DataFrame(
        [
            {
                "vertices": result.vertices,
                "edges": result.edges,
                "density (%)": round(density, 4),
                "prim (ms)": result.prim_ms,
                "kruskal (ms)": result.kruskal_ms,
                "MST weight": result.mst_weight,
                "MST edges": result.mst_edges,
            }
        ]
    )

    result_tabs = st.tabs(["Overview", "Visualisation", "Runtime", "MST edges"])

    with result_tabs[0]:
        _info_callout(
            "Interpreting the results",
            f"The graph has <strong>{result.vertices}</strong> vertices and <strong>{result.edges}</strong> edges "
            f"({density:.2f}% of the maximum possible {result.vertices*(result.vertices-1)//2} edges). "
            f"The MST selects <strong>{result.mst_edges}</strong> of those edges (always V−1) "
            f"with total weight <strong>{result.mst_weight:,}</strong>. "
            f"<strong>{winner}</strong> finished {speed_note}.",
        )
        ov_left, ov_right = st.columns([1.25, 1])
        with ov_left:
            st.dataframe(summary, width="stretch", hide_index=True)
        with ov_right:
            with st.container(border=True):
                st.markdown("**What does MST weight represent?**")
                st.markdown(
                    f"A total weight of **{result.mst_weight:,}** means the minimum cost to connect "
                    f"all {result.vertices} vertices is {result.mst_weight:,} units. In a real network "
                    f"this might be kilometres of cable, cost of road construction, or signal latency — "
                    f"whatever the edge weight encodes. No other spanning tree of this graph achieves a lower total."
                )

    with result_tabs[1]:
        _graph_visualization_view(result.vertices, edges, result.mst_edges_list)

    with result_tabs[2]:
        bar = px.bar(
            runtime_df,
            x="Algorithm",
            y="Runtime (ms)",
            title="Algorithm Runtime Comparison",
            labels={"Runtime (ms)": "Runtime (ms)"},
            color="Algorithm",
            color_discrete_map={"Prim": "#38bdf8", "Kruskal": "#a78bfa"},
            template="plotly_dark",
        )
        bar.update_layout(showlegend=False)
        st.plotly_chart(bar, width="stretch")
        _chart_note(
            f"Single-run comparison on this specific graph. "
            f"For small graphs (< ~100 vertices) runtimes are in the microsecond range and may vary between runs. "
            f"Use the Random Experiments mode with multiple trials for statistically stable measurements."
        )

    with result_tabs[3]:
        _info_callout(
            "What is this table?",
            "These are the V−1 edges selected by Kruskal's algorithm to form the MST. "
            "Together they connect every vertex with the minimum total weight and no cycles. "
            "Each row is one undirected edge: <strong>source</strong> and <strong>target</strong> are vertex labels, "
            "<strong>weight</strong> is the cost of that edge.",
        )
        st.dataframe(
            mst_edges_df.sort_values("weight"),
            width="stretch",
            hide_index=True,
        )


# ── Entry point ────────────────────────────────────────────────────────────────


def main() -> None:
    st.set_page_config(
        page_title="MST Algorithm Dashboard",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _inject_design_styles()
    mode = _mode_from_query()
    mode = _sidebar_navigation(mode)
    _page_header()
    _concept_cards()
    st.markdown("<br>", unsafe_allow_html=True)

    if mode == "Random experiments":
        _random_experiment_view()
    else:
        _custom_graph_view()


def _mode_slug(mode: str) -> str:
    return "custom" if mode == "Custom graph" else "random"


def _mode_from_query() -> str:
    mode = st.query_params.get("mode", "random")
    return "Custom graph" if mode == "custom" else "Random experiments"


if __name__ == "__main__":
    main()
