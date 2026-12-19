"""Library Leiden adapter and isolated comparison with the paper's igraph."""

import subprocess
from importlib.metadata import version
from time import perf_counter

from .algorithms import DetectionResult
from .graph import Graph


AUTHOR_COMMIT = "b89649877e15a2a4d3ca199c9190fe3dc181c643"


def to_igraph(graph: Graph):
    """Convert the project Graph ``graph`` for the Leiden comparison.

    Return an undirected igraph.Graph with the same vertex indices, edges
    and isolates. Conversion happens before the optimiser is timed.
    """
    import igraph

    return igraph.Graph(n=graph.n_nodes, edges=list(graph.edges()), directed=False)


def run_leiden(graph, seed: int, *, n_iterations: int = 2) -> DetectionResult:
    """Optimise unweighted modularity at resolution 1 on a prepared igraph.

    ``seed`` initializes the optimiser and ``n_iterations`` is its iteration
    budget (negative to stop at the first iteration without improvement).
    Return the membership, optimiser time, status and backend version.
    """
    import leidenalg

    backend = f"leidenalg/{version('leidenalg')}+igraph/{version('igraph')}"
    start = perf_counter()
    if graph.ecount():
        partition = leidenalg.find_partition(
            graph, leidenalg.ModularityVertexPartition, seed=seed, n_iterations=n_iterations,
        )
        labels = tuple(partition.membership)
    else:
        labels = tuple(range(graph.vcount()))
    return DetectionResult(labels, perf_counter() - start, "ok", backend)


def run_author_reference(binary, graph: Graph, algorithm: str, seed: int, timeout: float) -> DetectionResult:
    """Run the reference C executable ``binary`` on the edges of ``graph``.

    Pass the requested ``algorithm`` and random ``seed`` to the executable.
    Return a DetectionResult with its reported runtime and labels in vertex
    order. If the process exceeds ``timeout`` seconds, return timeout status
    with empty labels and the time limit as the recorded duration.
    """
    edge_list = f"{graph.n_nodes} {graph.n_edges}\n" + "".join(f"{u} {v}\n" for u, v in graph.edges())
    backend = f"igraph-author/{AUTHOR_COMMIT[:10]}"
    try:
        result = subprocess.run(
            [str(binary), algorithm, str(seed)], input=edge_list, capture_output=True,
            text=True, timeout=timeout, check=True,
        )
    except subprocess.TimeoutExpired:
        return DetectionResult((), timeout, "timeout", backend)
    runtime, membership = result.stdout.splitlines()
    labels = tuple(map(int, membership.split()))
    return DetectionResult(labels, float(runtime), "ok", backend)
