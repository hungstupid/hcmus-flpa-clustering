"""Sparse synthetic and empirical graphs with separate evaluation labels."""

import gzip
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Optional, Tuple
from urllib.request import urlopen

import numpy as np

from .graph import Graph
from .https import download_context


EMAIL_EU_CORE_URL = "https://snap.stanford.edu/data/"
EMAIL_EU_CORE_FILES = {
    "email-Eu-core.txt.gz": "4b47acdb80197b085fe63c819c357ae488131ee904ed93d1b219a68b0f9e245f",
    "email-Eu-core-department-labels.txt.gz": "e5abe5b4581a480032a63adcf2576c161785f45692642c6ebb0b1276f0f33669",
}


@dataclass(frozen=True)
class Dataset:
    """Common clustering topology and optional truth in the same node order."""

    graph: Graph
    truth: Optional[Tuple[int, ...]] = None


def _snap_file(cache: Path, filename: str, expected: str) -> bytes:
    """Read filename from cache or SNAP and return the compressed bytes.

    Reject a SHA-256 mismatch against expected with ValueError. Only
    verified downloads are atomically installed in cache.
    """
    path = cache / filename
    if path.is_file():
        content = path.read_bytes()
        if sha256(content).hexdigest() == expected:
            return content
        raise ValueError(f"unexpected SHA-256 for cached SNAP file: {path}")
    with urlopen(EMAIL_EU_CORE_URL + filename, timeout=30, context=download_context()) as response:
        content = response.read()
    if sha256(content).hexdigest() != expected:
        raise ValueError(f"unexpected SHA-256 for SNAP download: {filename}")
    cache.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=cache, delete=False) as temporary:
        temporary.write(content)
    staged = Path(temporary.name)
    try:
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)
    return content


def load_email_eu_core(cache: Path) -> Tuple[Dataset, dict]:
    """Load the pinned SNAP files and return the simple graph and preprocessing audit.

    ``cache`` holds the original gzip files, downloaded on cache miss. An
    undirected edge represents contact in either direction. Keep all labeled
    vertices and align one department label per vertex for evaluation only.
    """
    edge_file, label_file = EMAIL_EU_CORE_FILES
    contacts = [tuple(map(int, line.split())) for line in gzip.decompress(
        _snap_file(cache, edge_file, EMAIL_EU_CORE_FILES[edge_file])).splitlines() if line.strip()]
    label_rows = [tuple(map(int, line.split())) for line in gzip.decompress(
        _snap_file(cache, label_file, EMAIL_EU_CORE_FILES[label_file])).splitlines() if line.strip()]
    departments = dict(label_rows)
    if len(label_rows) != 1005 or set(departments) != set(range(1005)) or set(departments.values()) != set(range(42)):
        raise ValueError("SNAP department file must cover 1,005 distinct nodes in 42 departments")
    if len(contacts) != 25571 or any(u not in departments or v not in departments for u, v in contacts):
        raise ValueError("SNAP contact file must contain 25,571 rows with labeled endpoints")
    nonloops = [(u, v) for u, v in contacts if u != v]
    nodes = sorted(departments)
    graph = Graph.from_edges(nodes, nonloops)
    dataset = Dataset(graph, tuple(departments[node] for node in graph.node_ids))
    audit = {
        "source": EMAIL_EU_CORE_URL + "email-Eu-core.html",
        "source_sha256": EMAIL_EU_CORE_FILES,
        "directed_contact_rows": len(contacts),
        "self_loop_rows_removed": len(contacts) - len(nonloops),
        "contact_rows_merged": len(nonloops) - graph.n_edges,
        **graph_statistics(dataset),
    }
    return dataset, audit


def sbm(n_nodes: int, degree: float, blocks: int, mu: float, seed: int) -> Dataset:
    """Sample an exact Bernoulli SBM with equal-size blocks and no self-loops.

    Split ``n_nodes`` evenly across ``blocks``. Each vertex has expected degree
    ``degree``, of which a fraction ``mu`` is expected outside its own block.
    ``seed`` controls the edge draws. Return a Dataset with the undirected
    graph and the planted block label for each vertex in graph order.

    For each block pair draw a binomial edge count, then uniformly sample
    distinct edge ranks conditional on that count. This avoids a dense matrix.
    """
    if not 0 < blocks <= n_nodes or n_nodes % blocks:
        raise ValueError("SBM requires a positive number of equal-size blocks")
    if not 0 <= mu <= 1 or not 0 <= degree <= n_nodes - 1:
        raise ValueError("invalid SBM mixing parameter or expected degree")

    size = n_nodes // blocks
    within_degree, between_degree = (1 - mu) * degree, mu * degree
    if within_degree > size - 1 or between_degree > n_nodes - size:
        raise ValueError("requested degree and mixing imply an edge probability above 1")
    p_in = within_degree / (size - 1) if size > 1 else 0.0
    p_out = between_degree / (n_nodes - size) if blocks > 1 else 0.0

    rng = np.random.default_rng(seed)
    starts = np.arange(size, dtype=np.int64)
    starts = starts * (2 * size - starts - 1) // 2

    def edges():
        for a in range(blocks):
            for b in range(a, blocks):
                within = a == b
                candidates = size * (size - 1) // 2 if within else size * size
                count = rng.binomial(candidates, p_in if within else p_out)
                if count == 0:
                    continue
                ranks = rng.choice(candidates, count, replace=False, shuffle=False)
                if within:
                    left = np.searchsorted(starts, ranks, side="right") - 1
                    right = left + 1 + ranks - starts[left]
                else:
                    left, right = np.divmod(ranks, size)
                yield from zip((left + a * size).tolist(), (right + b * size).tolist())

    graph = Graph.from_edges(range(n_nodes), edges())
    return Dataset(graph, tuple(node // size for node in range(n_nodes)))


def generate_graph(config: dict, seed: int) -> Dataset:
    """Generate a synthetic graph with topology controlled by ``seed``.

    Read ``dataset`` (er, ba or sbm), ``n_nodes`` and target ``average_degree``
    from ``config``. SBM also requires ``n_communities`` and ``mixing_mu``.
    Return a Dataset with the graph and, for SBM only, planted block labels
    in vertex order. The clustering algorithm uses a separate seed.
    """
    name = config["dataset"]
    size = config["n_nodes"]
    degree = config["average_degree"]
    if size < 2 or not 0 <= degree <= size - 1:
        raise ValueError("invalid graph size or expected degree")
    if name == "sbm":
        return sbm(size, degree, config["n_communities"], config["mixing_mu"], seed)

    import networkx as nx

    if name == "er":
        generated = nx.fast_gnp_random_graph(size, degree / (size - 1), seed=seed)
    elif name == "ba":
        m = int(degree / 2 + 0.5)
        if m < 1:
            raise ValueError("BA requires at least one attachment per new node")
        generated = nx.barabasi_albert_graph(size, m, seed=seed)
    else:
        raise ValueError(f"unknown dataset: {name}")
    return Dataset(Graph.from_edges(range(size), generated.edges))


def graph_statistics(dataset: Dataset) -> dict:
    """Summarise the graph and optional reference labels in ``dataset``.

    Return vertex, edge, isolate and reference group counts, mean degree,
    the fraction of edges crossing reference groups and the topology SHA-256.
    Group count and mixing are None without labels. Mixing is also undefined
    without edges, as is mean degree without vertices.
    """
    graph, truth = dataset.graph, dataset.truth
    mu = None
    if truth is not None and graph.n_edges:
        mu = sum(truth[u] != truth[v] for u, v in graph.edges()) / graph.n_edges
    return {
        "n_nodes": graph.n_nodes,
        "n_edges": graph.n_edges,
        "n_isolates": sum(not adjacency for adjacency in graph.neighbors),
        "n_communities_true": len(set(truth)) if truth is not None else None,
        "average_degree": 2 * graph.n_edges / graph.n_nodes if graph.n_nodes else None,
        "mixing_mu_realized": mu,
        "graph_sha256": graph.topology_sha256(),
    }
