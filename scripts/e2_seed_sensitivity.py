#!/usr/bin/env python3
"""Probe Figure 4's transition on the original E2 topologies and new seeds."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import pandas as pd

from flpa.baselines import AUTHOR_COMMIT
from flpa.data import generate_graph, graph_statistics
from flpa.experiments import environment, load_plan, run_trial


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author-reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    binary = args.author_reference.resolve()
    commit = subprocess.check_output([binary, "--commit"], text=True, timeout=5).strip()
    if commit != AUTHOR_COMMIT:
        parser.error(f"expected igraph author commit {AUTHOR_COMMIT}")

    plan = load_plan(ROOT / "configs/e2_quality.json", "main")
    case, = (case for case in plan["cases"] if case["mixing_mu"] == 0.4)
    historical = pd.read_csv(ROOT / "results/e2/raw.csv")
    historical = historical[(historical.case_id == case["case_id"]) & (historical.algorithm == "flpa")]
    historical = historical.set_index("graph_seed")

    args.output.mkdir(parents=True, exist_ok=False)
    metadata = environment(ROOT)
    rows = []
    for index, (graph_seed, original_seed) in enumerate(plan["seed_pairs"]):
        dataset = generate_graph(case, graph_seed)
        stats = graph_statistics(dataset)
        old = historical.loc[graph_seed]
        if stats["graph_sha256"] != old.graph_sha256 or int(old.algorithm_seed) != original_seed:
            raise ValueError(f"E2 topology or seed mismatch at {graph_seed}")
        for offset in range(2):
            seed = 72001 + 2 * index + offset
            backends = (("python", None), ("author_c", binary))
            if offset:
                backends = backends[::-1]
            for implementation, reference in backends:
                result = run_trial(dataset.graph, dataset.truth, "flpa", seed, plan["timeout_seconds"],
                                   reference=reference)
                rows.append({
                    "graph_seed": graph_seed, "algorithm_seed": seed, "implementation": implementation,
                    **stats, **result,
                })
                print(f"g{graph_seed} a{seed} {implementation}: {result['status']}", flush=True)
        pd.DataFrame(rows).to_csv(args.output / "raw.csv", index=False)
    raw = pd.DataFrame(rows)
    valid = raw[raw.status == "ok"].copy()
    valid["one_nonisolated_cluster"] = valid.n_predicted_clusters.eq(valid.n_isolates + 1)
    summary = valid.groupby("implementation", as_index=False).agg(
        n_ok=("status", "size"), nmi_mean=("nmi", "mean"), nmi_sd=("nmi", "std"),
        ari_mean=("ari", "mean"), acc_mean=("acc", "mean"),
        one_nonisolated_cluster=("one_nonisolated_cluster", "sum"),
    )
    columns = ["nmi", "ari", "acc", "one_nonisolated_cluster"]
    pairs = valid.pivot(index=["graph_seed", "algorithm_seed", "graph_sha256"], columns="implementation",
                        values=columns)
    pairs.columns = [f"{metric}_{backend}" for metric, backend in pairs.columns]
    pairs = pairs.dropna()
    summary.to_csv(args.output / "summary.csv", index=False)
    pairs.to_csv(args.output / "paired.csv")
    manifest = {
        "plan": {
            "experiment_id": "e2", "profile": "seed_sensitivity", "experiment_type": "quality",
            "case": case, "author_commit": commit, "timeout_seconds": plan["timeout_seconds"],
            "graph_seeds": list(map(int, historical.index)), "algorithm_seeds": list(range(72001, 72021)),
        },
        "environment": metadata, "counts": raw.status.value_counts().to_dict(),
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.output.glob("*.csv"))},
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
