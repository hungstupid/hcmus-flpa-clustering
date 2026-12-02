#!/usr/bin/env python3
"""Measure FLPA vote scans by degree before and after degree-preserving rewiring."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from random import Random

import networkx as nx
import pandas as pd

from flpa import Graph, labels_are_maximal
from flpa.algorithms import _run_queue, _Work
from flpa.data import generate_graph
from flpa.experiments import environment, load_plan


ROOT = Path(__file__).resolve().parents[1]


class DegreeWork(_Work):
    """Count label-vote visits per degree outside the runtime benchmark."""

    def __init__(self):
        super().__init__(deadline=None, max_visits=1_000_000)
        self.by_degree = Counter()

    def visit(self, degree, *, check=False):
        super().visit(degree, check=check)
        self.by_degree[degree] += 1


def profile(graph, algorithm_seed):
    """Compare the highest degree decile's share of vertices, edges, and vote scans."""
    degrees = [len(neighbors) for neighbors in graph.neighbors]
    top_count = (len(degrees) + 9) // 10
    cutoff = sorted(degrees)[-top_count]
    labels = list(range(graph.n_nodes))
    work = DegreeWork()
    _run_queue(graph, labels, Random(algorithm_seed), work, lifo=False, enqueue_all=False)
    if not labels_are_maximal(graph, labels):
        raise RuntimeError("profiling stopped at a non-maximal partition")
    scans = sum(degree * visits for degree, visits in work.by_degree.items())
    high_scans = sum(degree * visits for degree, visits in work.by_degree.items() if degree >= cutoff)
    return {
        "graph_sha256": graph.topology_sha256(), "n_edges": graph.n_edges,
        "degree_cutoff": cutoff, "high_vertex_share": sum(d >= cutoff for d in degrees) / graph.n_nodes,
        "high_edge_volume_share": sum(d for d in degrees if d >= cutoff) / sum(degrees),
        "high_vote_scan_share": high_scans / scans, "vote_scans": scans,
        "all_neighbor_examinations": work.neighbor_examinations, "update_visits": work.update_visits,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    metadata = environment(ROOT)
    plan = load_plan(ROOT / "configs/e1_runtime.json", "main")
    case, = (case for case in plan["cases"] if case["dataset"] == "ba" and case["n_nodes"] == 5000)
    historical = pd.read_csv(ROOT / "results/e1/raw.csv")
    historical = historical[(historical.case_id == case["case_id"]) & (historical.algorithm == "flpa")]
    recorded_hashes = historical.set_index("graph_seed").graph_sha256.to_dict()

    rows = []
    for index, (graph_seed, algorithm_seed) in enumerate(plan["seed_pairs"]):
        original = generate_graph(case, graph_seed).graph
        if original.topology_sha256() != recorded_hashes[graph_seed]:
            raise ValueError(f"historical topology differs for seed {graph_seed}")
        control = nx.Graph()
        control.add_nodes_from(original.node_ids)
        control.add_edges_from(original.edges())
        rewiring_seed = 93001 + index
        swaps = 2 * original.n_edges
        nx.double_edge_swap(control, nswap=swaps, max_tries=10 * swaps, seed=rewiring_seed)
        rewired = Graph.from_networkx(control)
        if list(map(len, rewired.neighbors)) != list(map(len, original.neighbors)):
            raise RuntimeError("degree sequence changed in the rewiring control")
        for variant, graph in (("ba", original), ("degree_preserving", rewired)):
            rows.append({
                "variant": variant, "graph_seed": graph_seed, "algorithm_seed": algorithm_seed,
                "rewiring_seed": rewiring_seed if variant == "degree_preserving" else None,
                **profile(graph, algorithm_seed),
            })
    raw = pd.DataFrame(rows)
    numeric = ["high_vertex_share", "high_edge_volume_share", "high_vote_scan_share", "vote_scans"]
    summary = raw.groupby("variant")[numeric].agg(["mean", "std"])
    summary.columns = [f"{measure}_{stat}" for measure, stat in summary.columns]
    pairs = raw.pivot(index=["graph_seed", "algorithm_seed"], columns="variant", values=numeric)
    deltas = pd.DataFrame({
        f"{metric}_rewired_minus_ba": pairs[metric]["degree_preserving"] - pairs[metric]["ba"]
        for metric in numeric
    })
    raw.to_csv(args.output / "raw.csv", index=False)
    summary.to_csv(args.output / "summary.csv")
    deltas.to_csv(args.output / "paired.csv")
    manifest = {
        "plan": {
            "experiment_id": "e1", "profile": "hub_work", "experiment_type": "runtime",
            "case": case, "seed_pairs": plan["seed_pairs"], "rewiring_seeds": list(range(93001, 93011)),
            "swaps_per_edge": 2, "maximum_attempts_per_edge": 20,
        },
        "environment": metadata, "counts": {"ok": len(raw)},
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.output.glob("*.csv"))},
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(args.output, manifest["counts"])


if __name__ == "__main__":
    main()
