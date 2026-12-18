#!/usr/bin/env python3
"""Compare E1 or E2 with the published figures and track comparable trials."""

import argparse
from pathlib import Path

import pandas as pd


def compare(python_results: Path, author_results: Path, paper_values: Path, output: Path) -> None:
    """Write an approximate paper comparison and measured same-graph backend comparison."""
    output.mkdir(parents=True, exist_ok=True)
    keys = ["dataset", "n_nodes", "algorithm"]
    ours = pd.read_csv(python_results / "raw.csv")
    aggregate = ours[ours.status.eq("ok")].groupby(keys, as_index=False).agg(
        n_ok=("runtime_seconds", "count"), runtime_seconds_mean=("runtime_seconds", "mean"),
        runtime_seconds_sd=("runtime_seconds", "std"),
    )
    digitized = pd.read_csv(paper_values).merge(aggregate, on=keys, how="left", validate="many_to_one")
    reference = digitized.mean_seconds_approx
    readable = digitized.read_status.eq("readable")
    if not reference[readable].gt(0).all() or not digitized.n_ok.gt(0).all():
        raise ValueError("each readable point needs a positive reference and completed Python trials")
    # Preserve the resolution flag so readers can identify sensitive percentages.
    usable = reference.where(readable | (digitized.read_status.eq("low_resolution") & reference.gt(0)))
    digitized["relative_deviation_pct"] = 100 * (
        digitized.runtime_seconds_mean / usable - 1
    )
    digitized.to_csv(output / "e1_figure1.csv", index=False)

    reference = pd.read_csv(author_results / "raw.csv")
    pairing = keys + ["case_id", "graph_seed", "algorithm_seed", "graph_sha256"]
    paired = reference.merge(ours, on=pairing, suffixes=("_author", "_python"), validate="one_to_one")
    if len(paired) != len(reference):
        raise ValueError("author trials do not match Python topology and seed")
    rows = []
    for group_key, group in paired.groupby(keys, sort=True):
        completed = group[(group.status_python == "ok") & (group.status_author == "ok")]
        row = dict(zip(keys, group_key))
        row.update(n_pairs=len(group), n_paired_ok=len(completed))
        for metric in ("runtime_seconds", "n_predicted_clusters", "nmi", "ari", "acc"):
            author = completed[f"{metric}_author"]
            python = completed[f"{metric}_python"]
            row[f"{metric}_author_mean"] = author.mean()
            row[f"{metric}_python_mean"] = python.mean()
            row[f"{metric}_author_sd"] = author.std(ddof=1)
            row[f"{metric}_python_sd"] = python.std(ddof=1)
            row[f"{metric}_delta_mean"] = (python - author).mean()
        row["runtime_relative_deviation_pct"] = 100 * (
            row["runtime_seconds_python_mean"] / row["runtime_seconds_author_mean"] - 1
        )
        rows.append(row)
    pd.DataFrame(rows).to_csv(output / "e1_author_same_graph.csv", index=False)


def compare_e2(results: Path, paper_values: Path, output: Path) -> None:
    """Join the E2 main sweep to all Figure 4 points and write signed deviations."""
    keys = ["mixing_mu", "algorithm"]
    summary = pd.read_csv(results / "summary.csv")
    expected_size = summary.n_nodes.eq(100_000) & summary.target_average_degree.eq(10)
    if not (summary.dataset.eq("sbm") & expected_size).all():
        raise ValueError("Figure 4 comparison requires the main SBM at 100,000 nodes and degree 10")
    summary = summary[keys + ["n_attempted", "n_ok", "nmi_mean", "nmi_sd"]]
    comparison = pd.read_csv(paper_values).merge(summary, on=keys, how="outer", indicator=True, validate="one_to_one")
    if not comparison["_merge"].eq("both").all():
        raise ValueError("Figure 4 points and benchmark cases differ")
    comparison = comparison.drop(columns="_merge").sort_values(keys)
    reference = comparison.paper_nmi_approx
    comparison["nmi_delta"] = comparison.nmi_mean - reference
    comparison["relative_deviation_pct"] = 100 * comparison.nmi_delta / reference.where(reference > 0)
    output.mkdir(parents=True, exist_ok=True)
    comparison.to_csv(output / "e2_figure4.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", type=Path, default=Path("results/e1"))
    parser.add_argument("--reference", type=Path, default=Path("results/author/e1"))
    parser.add_argument("--paper", type=Path, default=Path("data/figure1_reference.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/comparison"))
    parser.add_argument("--e2", type=Path, help="compare only this E2 bundle against Figure 4")
    parser.add_argument("--paper-figure4", type=Path, default=Path("data/figure4_left_reference.csv"))
    args = parser.parse_args()
    if args.e2 is not None:
        compare_e2(args.e2, args.paper_figure4, args.output)
    else:
        compare(args.python, args.reference, args.paper, args.output)
