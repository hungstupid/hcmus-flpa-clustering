#!/usr/bin/env python3
"""Run the predeclared E1 10k backend pairs or the E2 Leiden stopping control."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import pandas as pd

from flpa.baselines import AUTHOR_COMMIT
from flpa.data import generate_graph, graph_statistics
from flpa.experiments import environment, load_plan, run_trial


ROOT = Path(__file__).resolve().parents[1]
PAIR_KEYS = ["case_id", "algorithm", "graph_seed", "algorithm_seed", "graph_sha256"]


def collect(plan, binary):
    """Yield two fresh rows for each historical topology, algorithm and seed pair."""
    base = load_plan(ROOT / plan["base_config"], "main")
    historical = pd.read_csv(ROOT / plan["historical_bundle"] / "raw.csv")
    historical = historical.set_index(["case_id", "algorithm", "graph_seed", "algorithm_seed"])
    e1 = plan["experiment_id"] == "e1"
    cases = plan["case_ids"] if e1 else [plan["case_id"]]
    algorithms = plan["algorithms"] if e1 else [plan["algorithm"]]
    variants = plan["implementations"] if e1 else plan["n_iterations"]
    for case_number, case_id in enumerate(cases):
        case, = (case for case in base["cases"] if case["case_id"] == case_id)
        for index, (graph_seed, seed) in enumerate(plan["seed_pairs"]):
            dataset = generate_graph(case, graph_seed)
            stats = graph_statistics(dataset)
            shift = index % len(algorithms)
            for offset, algorithm in enumerate(algorithms[shift:] + algorithms[:shift]):
                old = historical.loc[(case_id, algorithm, graph_seed, seed)]
                if old.status != "ok" or stats["graph_sha256"] != old.graph_sha256:
                    raise ValueError(f"historical trial or graph mismatch at {case_id}/{graph_seed}/{algorithm}")
                order = variants[::-1] if (case_number + index + offset) % 2 else variants
                for position, variant in enumerate(order):
                    options = {"reference": binary if variant == "author_c" else None} if e1 else {
                        "leiden_iterations": variant,
                    }
                    result = run_trial(dataset.graph, dataset.truth, algorithm, seed, plan["timeout_seconds"], **options)
                    yield {
                        "case_id": case_id, "dataset": case["dataset"], "mixing_mu": case["mixing_mu"],
                        "algorithm": algorithm, "graph_seed": graph_seed, "algorithm_seed": seed,
                        "variant": variant, "order_position": position, "timeout_seconds": plan["timeout_seconds"],
                        **stats, **result,
                    }
            print(f"{case_id} graph seed {graph_seed}", flush=True)


def write_tables(output, raw, group_fields, metrics, control, variant):
    """Write sample SDs and signed per-pair differences for completed runs."""
    raw.to_csv(output / "raw.csv", index=False)
    attempted = raw.groupby([*group_fields, "variant"]).size().rename("n_attempted")
    valid = raw[raw.status == "ok"]
    group = valid.groupby([*group_fields, "variant"])
    stats = group[metrics].agg(["mean", "std"])
    stats.columns = [f"{metric}_{'sd' if stat == 'std' else stat}" for metric, stat in stats.columns]
    table = attempted.to_frame().join(group.size().rename("n_ok")).join(stats)
    table["n_ok"] = table.n_ok.fillna(0).astype(int)
    wide = valid.pivot(index=PAIR_KEYS, columns="variant", values=metrics).reindex(
        columns=pd.MultiIndex.from_product([metrics, [control, variant]])
    ).dropna()
    paired = pd.DataFrame({
        f"{metric}_delta": wide[metric][variant] - wide[metric][control]
        for metric in metrics
    })
    for metric in metrics:
        paired[f"{metric}_control"] = wide[metric][control]
        paired[f"{metric}_variant"] = wide[metric][variant]
    if "runtime_seconds" in metrics:
        paired["python_over_c"] = wide["runtime_seconds"]["python"] / wide["runtime_seconds"]["author_c"]
    table.to_csv(output / "summary.csv")
    paired.to_csv(output / "paired.csv")
    return len(paired)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--author-reference", type=Path)
    args = parser.parse_args()
    contents = args.config.read_bytes()
    plan = json.loads(contents)
    e1 = plan["experiment_id"] == "e1"
    if e1:
        if args.author_reference is None:
            parser.error("the E1 comparison requires --author-reference")
        commit = subprocess.check_output([args.author_reference.resolve(), "--commit"], text=True, timeout=5).strip()
        if commit != AUTHOR_COMMIT or commit != plan["author_commit"]:
            parser.error(f"expected author reference commit {AUTHOR_COMMIT}")
    metadata = environment(ROOT)
    if e1 and set(metadata["thread_environment"].values()) != {str(plan["thread_count"])}:
        parser.error("set OPENBLAS_NUM_THREADS and OMP_NUM_THREADS to the configured thread_count")
    args.output.mkdir(parents=True, exist_ok=False)
    raw = pd.DataFrame(collect(plan, args.author_reference))
    if e1:
        pairs = write_tables(args.output, raw, ["case_id", "algorithm"], ["runtime_seconds"], "python", "author_c")
    else:
        pairs = write_tables(args.output, raw, ["case_id", "algorithm"],
                             [plan["primary_metric"], *plan["secondary_metrics"]], *plan["n_iterations"])
    manifest = {
        "plan": plan, "config_sha256": sha256(contents).hexdigest(), "environment": metadata,
        "counts": raw.status.value_counts().to_dict(), "n_paired_ok": pairs,
        "sha256": {file.name: sha256(file.read_bytes()).hexdigest() for file in sorted(args.output.glob("*.csv"))},
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(args.output, manifest["counts"], "matched pairs", pairs, flush=True)


if __name__ == "__main__":
    main()
