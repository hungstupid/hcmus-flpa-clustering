from itertools import combinations

import networkx as nx
import pytest

from flpa import Graph, detect_communities, labels_are_maximal
from flpa.algorithms import PYTHON_ALGORITHMS
from flpa.data import sbm


def examples():
    two_cliques = list(combinations(range(6), 2)) + list(combinations(range(6, 12), 2))
    return [
        ("clique", Graph.from_networkx(nx.complete_graph(10))),
        ("path", Graph.from_networkx(nx.path_graph(14))),
        ("star", Graph.from_networkx(nx.star_graph(14))),
        ("cycle", Graph.from_networkx(nx.cycle_graph(15))),
        ("isolates", Graph.from_edges((10, 20, 70), [])),
        ("disconnected", Graph.from_edges((10, 20, 70, 90, 120), [(10, 20), (70, 90)])),
        ("two communities", Graph.from_edges(range(12), two_cliques + [(0, 6)])),
        ("sbm", sbm(60, 7, 3, 0.4, 21).graph),
        ("empty", Graph.from_edges([], [])),
    ]


@pytest.mark.parametrize("algorithm", PYTHON_ALGORITHMS)
@pytest.mark.parametrize("name,graph", examples(), ids=[name for name, _ in examples()])
def test_termination_and_maximality(algorithm, name, graph):
    result = detect_communities(graph, algorithm, 42, max_visits=50_000)
    assert result.status == "ok"
    assert len(result.labels) == graph.n_nodes
    assert result.label_updates <= result.update_visits <= result.node_visits
    assert labels_are_maximal(graph, result.labels)
    for node, neighbors in enumerate(graph.neighbors):
        if not neighbors:
            assert result.labels[node] == node
            continue
        labels = [result.labels[neighbor] for neighbor in neighbors]
        assert labels.count(result.labels[node]) == max(labels.count(label) for label in labels)
    if name in ("clique", "star"):
        assert len(set(result.labels)) == 1
    if name == "disconnected":
        assert len(set(result.labels)) == 3


@pytest.mark.parametrize("algorithm", PYTHON_ALGORITHMS)
def test_reproducible_seed(algorithm):
    graph = sbm(120, 9, 4, 0.45, 42).graph
    first, second = (detect_communities(graph, algorithm, 77) for _ in range(2))
    assert (first.labels, first.node_visits, first.label_updates) == (
        second.labels, second.node_visits, second.label_updates,
    )


@pytest.fixture
def last_tie_rng(monkeypatch):
    class LastTie:
        def __init__(self, seed):
            pass

        def shuffle(self, order):
            pass

        def choice(self, choices):
            return choices[-1]

    monkeypatch.setattr("flpa.algorithms.Random", LastTie)


def test_lpa_flpa_draw_from_ties_while_retention_keeps_maximal_label(last_tie_rng):
    graph = Graph.from_networkx(nx.path_graph(3))
    lpa = detect_communities(graph, "lpa", 1)
    retention = detect_communities(graph, "retention_lpa", 1)
    flpa = detect_communities(graph, "flpa", 1)
    assert lpa.labels == flpa.labels == (2, 2, 2)
    assert retention.labels == (1, 1, 1)
    assert lpa.check_visits == 4
    assert retention.check_visits == flpa.check_visits == 0
    assert flpa.requeues == 1
    assert flpa.update_visits == flpa.requeues + graph.n_nodes


@pytest.mark.parametrize("algorithm", PYTHON_ALGORITHMS)
def test_limits_do_not_signal_convergence(algorithm):
    graph = Graph.from_networkx(nx.path_graph(8))
    capped = detect_communities(graph, algorithm, 5, max_visits=1)
    timed_out = detect_communities(graph, algorithm, 5, timeout=1e-12)
    assert capped.status == "visit_limit" and capped.node_visits == 1
    assert timed_out.status == "timeout"


def test_maximality_rejects_invalid_partitions():
    graph = Graph.from_networkx(nx.path_graph(3))
    assert not labels_are_maximal(graph, [0, 1, 2])
    with pytest.raises(ValueError, match="one label"):
        labels_are_maximal(graph, [0, 1])


@pytest.mark.parametrize("algorithm", PYTHON_ALGORITHMS)
def test_random_graph_invariants(algorithm):
    from collections import Counter

    for graph_seed in range(12):
        graph = Graph.from_networkx(nx.gnp_random_graph(17, graph_seed / 13, seed=graph_seed))
        for seed in range(8):
            result = detect_communities(graph, algorithm, seed, max_visits=20_000)
            assert result.status == "ok", (algorithm, graph_seed, seed)
            if algorithm.startswith("flpa"):
                assert result.update_visits == graph.n_nodes + result.requeues
            for node, neighbors in enumerate(graph.neighbors):
                votes = Counter(result.labels[neighbor] for neighbor in neighbors)
                assert votes[result.labels[node]] == max(votes.values(), default=0)


def test_lifo_and_enqueue_all_change_only_their_queue_operation(last_tie_rng):
    graph = Graph.from_networkx(nx.path_graph(3))
    fifo, lifo, enqueue_all = (
        detect_communities(graph, variant, 1)
        for variant in ("flpa", "flpa_lifo", "flpa_all")
    )
    assert fifo.labels == enqueue_all.labels == (2, 2, 2)
    assert lifo.labels == (1, 1, 1)
    assert fifo.requeues == 1
    assert enqueue_all.requeues == 2


def test_lifo_alignment_preserves_fifo_initial_visit_order(last_tie_rng):
    graph = Graph.from_networkx(nx.path_graph(3))
    original = detect_communities(graph, "flpa_lifo", 1)
    aligned = detect_communities(graph, "flpa_lifo_aligned", 1)
    fifo = detect_communities(graph, "flpa", 1)
    assert aligned.labels == fifo.labels == (2, 2, 2)
    assert original.labels == (1, 1, 1)
    assert labels_are_maximal(graph, aligned.labels)
    assert aligned.update_visits == graph.n_nodes + aligned.requeues


def test_three_vertex_star_can_require_a_third_lpa_sweep():
    graph = Graph.from_edges(range(3), [(0, 1), (0, 2)])
    result = detect_communities(graph, "lpa", 74)
    assert result.sweeps == 3 and result.labels == (0, 0, 0)
    assert (result.update_visits, result.check_visits, result.neighbor_examinations) == (9, 8, 23)


def test_star_bounds_and_adjacency_work():
    for n in range(2, 10):
        graph = Graph.from_networkx(nx.star_graph(n - 1))
        for seed in range(80):
            fifo = detect_communities(graph, "flpa", seed)
            assert n <= fifo.node_visits <= n + 1
            m = n - 1
            if fifo.requeues:
                assert fifo.neighbor_examinations == 4 * m + 1
            else:
                expected = 3 * m if fifo.labels[0] == 0 else 4 * m - 1
                assert fifo.neighbor_examinations == expected
            if n >= 4:
                assert detect_communities(graph, "lpa", seed).sweeps <= 2


def test_clique_exception_and_cycle_local_condition():
    clique = Graph.from_networkx(nx.complete_graph(3))
    runs = [detect_communities(clique, "flpa", seed) for seed in range(20)]
    assert any(run.requeues for run in runs)
    assert all(len(set(run.labels)) == 1 for run in runs)
    cycle = Graph.from_networkx(nx.cycle_graph(6))
    assert labels_are_maximal(cycle, [0, 0, 1, 1, 2, 2])
    assert not labels_are_maximal(cycle, [0, 1, 0, 1, 0, 1])


def test_all_simple_graphs_through_four_vertices():
    for n in range(1, 5):
        edges = list(combinations(range(n), 2))
        for mask in range(1 << len(edges)):
            graph = Graph.from_edges(range(n), (edge for i, edge in enumerate(edges) if mask & (1 << i)))
            for algorithm in PYTHON_ALGORITHMS:
                result = detect_communities(graph, algorithm, mask, max_visits=1000)
                assert result.status == "ok"
                assert labels_are_maximal(graph, result.labels)
                if algorithm.startswith("flpa"):
                    assert result.node_visits == n + result.requeues
