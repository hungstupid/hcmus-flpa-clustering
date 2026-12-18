"""Partition statistics evaluated after stopping the algorithm timer."""

from collections import Counter
from typing import Sequence

from scipy.optimize import linear_sum_assignment
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
from sklearn.metrics.cluster import contingency_matrix

from .graph import Graph


def clustering_accuracy(truth: Sequence[int], labels: Sequence[int]) -> float:
    """Return the fraction of vertices matched by optimal one-to-one assignment.

    ``truth`` and ``labels`` are nonempty sequences of reference and predicted
    labels in the same vertex order. If the numbers of groups differ, vertices
    in unmatched groups still count in the denominator.
    """
    if not len(truth) or len(truth) != len(labels):
        raise ValueError("accuracy requires nonempty aligned label arrays")
    counts = contingency_matrix(truth, labels)
    rows, columns = linear_sum_assignment(counts, maximize=True)
    return float(counts[rows, columns].sum() / len(truth))


def modularity(graph: Graph, labels: Sequence[int]):
    """Compute Newman–Girvan modularity at resolution 1.

    ``graph`` is a simple unweighted graph and ``labels`` assigns one community
    per vertex in graph order. Return Q, or None when the graph has no edges.
    """
    if len(labels) != graph.n_nodes:
        raise ValueError("expected one label per vertex")
    if not graph.n_edges:
        return None
    degrees = Counter()
    for label, adjacency in zip(labels, graph.neighbors):
        degrees[label] += len(adjacency)
    internal_edges = sum(labels[u] == labels[v] for u, v in graph.edges())
    return internal_edges / graph.n_edges - sum(
        (degree / (2 * graph.n_edges)) ** 2 for degree in degrees.values()
    )


def evaluate_partition(graph: Graph, labels: Sequence[int], truth=None) -> dict:
    """Score predicted ``labels`` and optional reference ``truth`` in ``graph`` order.

    Return a dictionary with the predicted cluster count, modularity (None
    without edges), NMI, ARI and matched ACC. The last three entries are
    None when truth is absent or the graph has no vertices.
    """
    scores = {
        "n_predicted_clusters": len(set(labels)),
        "modularity": modularity(graph, labels),
        "nmi": None,
        "ari": None,
        "acc": None,
    }
    if truth is not None and len(truth) != graph.n_nodes:
        raise ValueError("expected one ground-truth label per vertex")
    if truth is not None and graph.n_nodes:
        scores.update(
            nmi=float(normalized_mutual_info_score(truth, labels, average_method="arithmetic")),
            ari=float(adjusted_rand_score(truth, labels)),
            acc=clustering_accuracy(truth, labels),
        )
    return scores
