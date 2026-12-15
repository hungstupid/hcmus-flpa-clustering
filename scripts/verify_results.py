#!/usr/bin/env python3
"""Check benchmark checksums, trial identities, graph pairing and aggregates."""

import argparse
import hashlib
import json
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

from flpa.algorithms import PYTHON_ALGORITHMS
from flpa.data import generate_graph, graph_statistics, load_email_eu_core
from flpa.experiments import RAW_COLUMNS, iter_runs, load_plan, paired_summary, run_id, summarize


def require(condition, message):
    """Raise even when Python is invoked with optimization enabled."""
    if not condition:
        raise ValueError(message)


def verify(directory: Path, *, config=None, regenerate_graphs=False, replay=False, email_cache=None) -> dict:
    """Verify saved evidence, optionally against the config and regenerated trials."""
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    digests = manifest["sha256"]
    require({"raw.csv", "summary.csv", "paired.csv"} <= digests.keys(), "missing CSV checksums")
    for name, digest in digests.items():
        path = (directory / name).resolve()
        require(directory.resolve() in path.parents, f"invalid artifact path: {name}")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f"checksum mismatch: {name}")

    plan = manifest["plan"]
    if config is not None:
        recorded = {key: value for key, value in plan.items() if key != "author_commit"}
        require(recorded == load_plan(config, plan["profile"]), "manifest differs from configuration")

    raw = pd.read_csv(directory / "raw.csv")
    require(tuple(raw.columns) == RAW_COLUMNS, "unexpected CSV schema")
    expected = []
    for case in plan["cases"]:
        for repeat, (graph_seed, seed) in enumerate(plan["seed_pairs"]):
            algorithms = plan["algorithms"]
            offset = repeat % len(algorithms)
            order = algorithms[offset:] + algorithms[:offset]
            for position, algorithm in enumerate(order):
                expected.append({
                    "run_id": run_id(plan, case, algorithm, graph_seed, seed),
                    "experiment_id": plan["experiment_id"], "experiment_type": plan["experiment_type"],
                    "profile": plan["profile"], "case_id": case["case_id"], "dataset": case["dataset"],
                    "algorithm": algorithm, "order_position": position, "graph_seed": graph_seed,
                    "algorithm_seed": seed, "n_nodes": case["n_nodes"],
                    "n_communities_true": case["n_communities"], "target_average_degree": case["average_degree"],
                    "mixing_mu": case["mixing_mu"], "timeout_seconds": plan["timeout_seconds"],
                })
    identity = pd.DataFrame(expected).set_index("run_id").sort_index()
    optional_numbers = ["n_communities_true", "target_average_degree", "mixing_mu"]
    identity[optional_numbers] = identity[optional_numbers].astype(float)
    require(raw.run_id.is_unique, "duplicate trial IDs")
    pd.testing.assert_frame_equal(
        raw.set_index("run_id").sort_index()[identity.columns], identity, check_dtype=False,
    )
    require(raw.graph_sha256.str.fullmatch(r"[0-9a-f]{64}").fillna(False).all(), "invalid graph hashes")
    topology = ["graph_sha256", "n_edges", "n_isolates", "average_degree", "mixing_mu_realized",
                "graph_preparation_seconds"]
    require(raw.groupby(["case_id", "graph_seed"])[topology].nunique(dropna=False).eq(1).all().all(),
            "inconsistent paired topology metadata")
    require(raw.average_degree.sub(2 * raw.n_edges / raw.n_nodes).abs().lt(1e-10).all(),
            "average degree differs from edge count")
    email = raw[raw.dataset == "email_eu_core"]
    email_dataset = None
    if not email.empty:
        audit = manifest["dataset_audit"]
        for key in ("graph_sha256", "n_nodes", "n_edges", "n_isolates", "n_communities_true"):
            require(email[key].eq(audit[key]).all(), f"email-Eu-core audit mismatch for {key}")
        require(email.graph_preparation_seconds.isna().all(), "fixed graph preparation timed per trial")
        if regenerate_graphs or replay:
            cache = email_cache or Path(__file__).resolve().parents[1] / "data" / "cache" / "email-eu-core"
            email_dataset, actual_audit = load_email_eu_core(cache)
            require(actual_audit == audit, "regenerated email-Eu-core audit differs")

    require(raw.status.isin(["ok", "timeout", "visit_limit", "invariant_failed", "error"]).all(),
            "unknown trial status")
    successful = raw[raw.status == "ok"]
    failed = raw[raw.status != "ok"]
    supervised = successful[successful.n_communities_true.notna()]
    require((successful.runtime_seconds.gt(0) & successful.runtime_seconds.lt(successful.timeout_seconds)).all(),
            "invalid measured runtime")
    require(successful.n_predicted_clusters.between(1, successful.n_nodes).all(), "invalid cluster counts")
    require(successful[successful.algorithm.isin(PYTHON_ALGORITHMS)].final_maximality.eq(True).all(),
            "maximality check missing or failed")
    require(failed[["acc", "nmi", "ari", "modularity", "n_predicted_clusters"]].isna().all().all(),
            "failed run scored")
    for metric, lower in (("acc", 0), ("nmi", 0), ("ari", -1)):
        require(supervised[metric].between(lower, 1).all(), f"invalid or missing {metric}")
    modularity = successful.modularity
    require(modularity[successful.n_edges.gt(0)].between(-1, 1).all(), "invalid modularity")
    require(modularity[successful.n_edges.eq(0)].isna().all(), "edgeless graph has modularity")
    require(successful[successful.n_communities_true.isna()][["acc", "nmi", "ari"]].isna().all().all(),
            "unlabeled trial has external metrics")

    counters = ["node_visits", "update_visits", "check_visits", "label_updates",
                "neighbor_examinations", "sweeps", "requeues"]
    python = successful[successful.backend == "python"]
    native = successful[successful.backend != "python"]
    require(native[counters].isna().all().all(), "native backend has Python work counters")
    require(python[counters[:5]].notna().all().all(), "missing successful Python counters")
    work = python[counters].stack()
    require((work.ge(0) & work.mod(1).eq(0)).all(), "invalid work counters")
    require(python.node_visits.eq(python.update_visits + python.check_visits).all()
            and python.label_updates.le(python.update_visits).all(), "inconsistent work counters")
    queue = python[python.algorithm.str.startswith("flpa")]
    sweeps = python[~python.algorithm.str.startswith("flpa")]
    require(queue.check_visits.eq(0).all() and queue.sweeps.isna().all()
            and queue.update_visits.eq(queue.n_nodes + queue.requeues).all(), "inconsistent queue counters")
    require(sweeps.requeues.isna().all() and sweeps.update_visits.eq(sweeps.n_nodes * sweeps.sweeps).all(),
            "inconsistent sweep counters")
    require(raw.status.value_counts().to_dict() == manifest["counts"], "count mismatch")
    for filename, calculated in [("summary.csv", summarize(raw)), ("paired.csv", paired_summary(raw))]:
        saved = pd.read_csv(directory / filename)
        pd.testing.assert_frame_equal(saved, calculated, check_dtype=False, check_exact=False,
                                      rtol=1e-12, atol=1e-14)

    evidence = dict(manifest["counts"])
    if regenerate_graphs:
        cases = {case["case_id"]: case for case in plan["cases"]}
        graphs = raw.drop_duplicates(["case_id", "graph_seed"])
        for row in graphs.itertuples():
            dataset = email_dataset if row.dataset == "email_eu_core" else generate_graph(cases[row.case_id], row.graph_seed)
            stats = graph_statistics(dataset)
            for key, value in stats.items():
                saved = getattr(row, key)
                matches = pd.isna(saved) if value is None else saved == value
                if isinstance(value, float):
                    matches = np.isclose(saved, value, rtol=0, atol=1e-12)
                require(matches, f"{row.case_id}/{row.graph_seed}: regenerated {key} differs")
        evidence["regenerated_graphs"] = len(graphs)
    if replay:
        require("author_commit" not in plan, "replay is only supported for the Python experiment runner")
        replay_csv = pd.DataFrame(iter_runs(plan, email_dataset=email_dataset)).to_csv(index=False)
        rerun = pd.read_csv(StringIO(replay_csv)).set_index("run_id").sort_index()
        columns = raw.columns.difference(["run_id", "runtime_seconds", "graph_preparation_seconds"])
        pd.testing.assert_frame_equal(
            raw.set_index("run_id").sort_index()[columns], rerun[columns],
            check_dtype=False, check_exact=False, rtol=1e-12, atol=1e-14,
        )
        evidence["replayed_trials"] = len(rerun)
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", type=Path, nargs="+")
    parser.add_argument("--config", type=Path, help="compare each manifest with its configured profile")
    parser.add_argument("--regenerate-graphs", action="store_true", help="regenerate every saved graph fingerprint")
    parser.add_argument("--replay", action="store_true", help="rerun algorithms and check deterministic columns")
    parser.add_argument("--email-cache", type=Path, help="path to the SNAP files for E4 regeneration or replay")
    args = parser.parse_args()
    for directory in args.directories:
        evidence = verify(directory, config=args.config, regenerate_graphs=args.regenerate_graphs,
                          replay=args.replay, email_cache=args.email_cache)
        print(f"{directory}: {evidence}")


if __name__ == "__main__":
    main()
