#!/usr/bin/env python3
"""Compare email graph representations and explain selected partitions."""

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from random import Random

import pandas as pd

from flpa import Graph, detect_communities
from flpa.data import Dataset, graph_statistics, load_email_eu_core
from flpa.experiments import environment, load_plan, run_trial


ROOT = Path(__file__).resolve().parents[1]


def reciprocal_edges(graph, contact_path):
    """Filter the canonical union to edges seen in both directions."""
    with gzip.open(contact_path, "rt", encoding="ascii") as file:
        directed = {tuple(map(int, row.split())) for row in file if row.strip()}
    return [(u, v) for u, v in graph.edges() if (u, v) in directed and (v, u) in directed]


def composition(dataset, seed):
    """Describe the two largest clusters at the first prespecified E4 seed."""
    rows = []
    for algorithm in ("flpa", "leiden"):
        prediction = detect_communities(dataset.graph, algorithm, seed).labels
        groups = {}
        for node, label in enumerate(prediction):
            groups.setdefault(label, []).append(node)
        largest = sorted(groups.values(), key=lambda nodes: (-len(nodes), nodes[0]))[:2]
        for rank, nodes in enumerate(largest, start=1):
            counts = Counter(dataset.truth[node] for node in nodes)
            for department, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
                rows.append({
                    "algorithm": algorithm, "algorithm_seed": seed, "cluster_rank": rank,
                    "cluster_size": len(nodes), "department": department, "department_members": count,
                })
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--email-cache", type=Path, default=ROOT / "data/cache/email-eu-core")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    metadata = environment(ROOT)
    plan = load_plan(ROOT / "configs/e4_email_eu_core.json", "main")
    dataset, dataset_audit = load_email_eu_core(args.email_cache)
    graph = dataset.graph
    base_edges = list(graph.edges())
    contact_file = "email-Eu-core.txt.gz"
    mutual = reciprocal_edges(graph, args.email_cache / contact_file)
    reciprocal = Graph.from_edges(graph.node_ids, mutual)
    rows = []
    for index, (_, seed) in enumerate(plan["seed_pairs"]):
        sampling_seed = 92001 + index
        sampled = Random(sampling_seed).sample(base_edges, len(mutual))
        matched = Graph.from_edges(graph.node_ids, sampled)
        variants = [
            ("union", graph, None), ("reciprocal", reciprocal, None), ("matched_union", matched, sampling_seed),
        ]
        shift = index % len(variants)
        for representation, topology, graph_seed in variants[shift:] + variants[:shift]:
            stats = graph_statistics(Dataset(topology, dataset.truth))
            shift = index % len(plan["algorithms"])
            algorithms = plan["algorithms"][shift:] + plan["algorithms"][:shift]
            for algorithm in algorithms:
                outcome = run_trial(topology, dataset.truth, algorithm, seed, plan["timeout_seconds"])
                rows.append({
                    "representation": representation, "sampling_seed": graph_seed, "algorithm_seed": seed,
                    "algorithm": algorithm, **stats, **outcome,
                })
    raw = pd.DataFrame(rows)
    valid = raw[raw.status == "ok"]
    summary = valid.groupby(["representation", "algorithm"], as_index=False).agg(
        n_ok=("status", "size"), n_edges=("n_edges", "mean"), isolates_mean=("n_isolates", "mean"),
        nmi_mean=("nmi", "mean"), nmi_sd=("nmi", "std"), ari_mean=("ari", "mean"), acc_mean=("acc", "mean"),
        modularity_mean=("modularity", "mean"), clusters_mean=("n_predicted_clusters", "mean"),
    )
    metrics = ["nmi", "ari", "acc"]
    pairs = valid.pivot(index=["algorithm_seed", "algorithm"], columns="representation", values=metrics).dropna()
    deltas = pd.DataFrame({
        f"{metric}_{other}_minus_reciprocal": pairs[metric][other] - pairs[metric]["reciprocal"]
        for metric in metrics for other in ("union", "matched_union")
    })

    raw.to_csv(args.output / "raw.csv", index=False)
    summary.to_csv(args.output / "summary.csv", index=False)
    deltas.to_csv(args.output / "paired.csv")
    composition(dataset, plan["seed_pairs"][0][1]).to_csv(args.output / "composition.csv", index=False)
    manifest = {
        "plan": {
            "experiment_id": "e4", "profile": "representation", "experiment_type": "email_quality",
            "variants": ["union", "reciprocal", "matched_union"], "matched_edges": len(mutual),
            "sampling_seeds": list(range(92001, 92011)), "seed_pairs": plan["seed_pairs"],
            "algorithms": plan["algorithms"], "timeout_seconds": plan["timeout_seconds"],
        },
        "dataset_audit": dataset_audit, "environment": metadata,
        "counts": raw.status.value_counts().to_dict(),
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.output.glob("*.csv"))},
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(args.output, manifest["counts"])


if __name__ == "__main__":
    main()
