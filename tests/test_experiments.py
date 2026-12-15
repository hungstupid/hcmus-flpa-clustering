from pathlib import Path

import pandas as pd
import pytest

from flpa import Graph
from flpa.data import Dataset, load_email_eu_core
from flpa.experiments import RAW_COLUMNS, iter_runs, load_plan, paired_summary, run_trial, summarize


CONFIG = Path(__file__).resolve().parents[1] / "configs" / "e3_ablation.json"


def test_run_schema_pairing_and_sample_sd():
    plan = load_plan(CONFIG, "smoke")
    rows = list(iter_runs(plan))
    assert all(tuple(row) == RAW_COLUMNS for row in rows)
    assert {row["status"] for row in rows} == {"ok"}
    assert len({row["graph_sha256"] for row in rows}) == 1
    assert len({row["algorithm_seed"] for row in rows}) == 1
    assert {row["graph_seed"] for row in rows}.isdisjoint(row["algorithm_seed"] for row in rows)
    summary = summarize(pd.DataFrame(rows))
    assert summary.n_ok.eq(1).all()
    assert summary.runtime_seconds_sd.isna().all()
    assert summary.n_final_maximal.eq(1).all()
    assert paired_summary(pd.DataFrame(rows)).n_paired_ok.eq(1).all()


def test_timeout_and_failure_appear_in_summary(monkeypatch):
    real = run_trial

    def capped(graph, truth, algorithm, seed, timeout):
        if algorithm == "flpa_lifo":
            return real(graph, truth, algorithm, seed, 1e-12)
        if algorithm == "flpa_all":
            return real(graph, truth, "unavailable", seed, timeout)
        return real(graph, truth, algorithm, seed, timeout)

    monkeypatch.setattr("flpa.experiments.run_trial", capped)
    raw = pd.DataFrame(iter_runs(load_plan(CONFIG, "smoke")))
    assert raw.status.tolist() == ["ok", "timeout", "error"]
    assert raw[raw.status != "ok"].nmi.isna().all()
    summary = summarize(raw).set_index("algorithm")
    assert summary.loc["flpa_lifo", "n_timeout"] == 1
    assert summary.loc["flpa_all", "n_other_failure"] == 1
    assert summary.loc["flpa_all", "completion_rate"] == 0
    assert paired_summary(raw).n_paired_ok.eq(0).all()


def test_paired_ratio_is_distinct_from_ratio_of_means():
    plan = load_plan(CONFIG, "smoke")
    rows = list(iter_runs(plan))
    fifo, lifo, _ = rows
    first = [{**fifo, "runtime_seconds": 1}, {**lifo, "runtime_seconds": 2}]
    second = [{**fifo, "runtime_seconds": 3, "algorithm_seed": 1},
              {**lifo, "runtime_seconds": 3, "algorithm_seed": 1}]
    row = paired_summary(pd.DataFrame(first + second)).iloc[0]
    assert row.speedup_mean == pytest.approx(1.5)
    assert row.ratio_of_paired_means == pytest.approx(1.25)


def test_native_leiden_timeout_is_reported():
    graph = Graph.from_edges([10, 80], [(10, 80)])
    row = run_trial(graph, None, "leiden", 42, 1e-12)
    assert row["status"] == "timeout"
    assert "n_predicted_clusters" not in row


def test_email_pilot_reuses_topology_across_algorithm_seeds(monkeypatch):
    plan = load_plan(CONFIG.with_name("e4_email_eu_core.json"), "pilot")
    graph = Graph.from_edges(range(1005), [(8, 9)])
    truth = tuple(node % 42 for node in graph.node_ids)
    seen = []

    def trial(topology, labels, algorithm, seed, timeout):
        seen.append((topology is graph, labels is truth, seed))
        return {"status": "ok"}

    monkeypatch.setattr("flpa.experiments.run_trial", trial)
    rows = list(iter_runs(plan, email_dataset=Dataset(graph, truth)))
    assert len(rows) == 12
    assert all(same_graph and same_labels for same_graph, same_labels, _ in seen)
    assert set(seed for _, _, seed in seen) == {91001, 91002, 91003}
    assert {row["graph_seed"] for row in rows} == {0}
    assert {row["n_isolates"] for row in rows} == {1003}


def test_email_loader_rejects_corrupt_cached_input(tmp_path):
    (tmp_path / "email-Eu-core.txt.gz").write_bytes(b"corrupt download")
    with pytest.raises(ValueError, match="unexpected SHA-256"):
        load_email_eu_core(tmp_path)


def test_verifier_rejects_changed_seed_even_with_updated_checksum(tmp_path):
    import hashlib
    import json

    from scripts.verify_results import verify

    plan = load_plan(CONFIG, "smoke")
    raw = pd.DataFrame(iter_runs(plan))
    raw.to_csv(tmp_path / "raw.csv", index=False)
    summarize(raw).to_csv(tmp_path / "summary.csv", index=False)
    paired_summary(raw).to_csv(tmp_path / "paired.csv", index=False)

    def write_manifest():
        checksums = {name: hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()
                     for name in ("raw.csv", "summary.csv", "paired.csv")}
        (tmp_path / "manifest.json").write_text(json.dumps({
            "plan": plan, "sha256": checksums, "counts": {"ok": 3},
        }))

    write_manifest()
    assert verify(tmp_path, config=CONFIG) == {"ok": 3}
    raw.loc[0, "algorithm_seed"] += 10
    raw.to_csv(tmp_path / "raw.csv", index=False)
    write_manifest()
    with pytest.raises(AssertionError, match="algorithm_seed"):
        verify(tmp_path, config=CONFIG)


def test_trial_retains_membership_only_when_requested():
    from flpa import Graph
    from flpa.experiments import run_trial

    graph = Graph.from_edges([0, 1], [(0, 1)])
    assert "labels" not in run_trial(graph, None, "flpa", 123, 5)
    result = run_trial(graph, None, "flpa", 123, 5, include_labels=True)
    assert result["status"] == "ok"
    assert len(set(result["labels"])) == 1


def test_scoring_truth_does_not_change_propagation():
    graph = Graph.from_edges(range(5), [(0, 1), (2, 3)])
    first = run_trial(graph, [0, 0, 1, 1, 2], "flpa", 7, 5, include_labels=True)
    second = run_trial(graph, [0, 1, 0, 1, 2], "flpa", 7, 5, include_labels=True)
    assert first["labels"] == second["labels"]
    assert first["ari"] == 1 and second["ari"] < 1


def test_notebook_rejects_stale_plan_and_modified_raw(tmp_path):
    from shutil import copy
    from flpa.experiments import read_saved_trials

    for name in ("raw.csv", "manifest.json"):
        copy(CONFIG.parents[1] / "results/e3" / name, tmp_path)
    plan = load_plan(CONFIG, "main")
    assert len(read_saved_trials(tmp_path, plan)) == 90
    with pytest.raises(ValueError, match="plan"):
        read_saved_trials(tmp_path, load_plan(CONFIG, "pilot"))
    (tmp_path / "raw.csv").write_bytes(b"truncated")
    with pytest.raises(ValueError, match="SHA-256"):
        read_saved_trials(tmp_path, plan)
