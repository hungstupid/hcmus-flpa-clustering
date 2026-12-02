#!/usr/bin/env python3
"""Estimate pointwise paired 95% t intervals from the historical E3 ledger."""

import argparse
from math import sqrt
from pathlib import Path

import pandas as pd
from scipy.stats import t


def intervals(raw: pd.DataFrame) -> pd.DataFrame:
    """Calculate intervals on trial ratios and variant-minus-FIFO quality scores."""
    keys = ["case_id", "mixing_mu", "graph_seed", "algorithm_seed", "graph_sha256"]
    fifo = raw[raw.algorithm == "flpa"]
    variants = raw[raw.algorithm != "flpa"]
    matched = variants.merge(fifo, on=keys, suffixes=("_variant", "_fifo"), validate="many_to_one")
    if len(matched) != len(variants):
        raise ValueError("E3 variant trial without a matching FIFO trial")
    complete = matched[(matched.status_variant == "ok") & (matched.status_fifo == "ok")]
    rows = []
    for (case_id, mu, algorithm), part in complete.groupby(["case_id", "mixing_mu", "algorithm_variant"]):
        if not (part.runtime_seconds_fifo.gt(0) & part.runtime_seconds_variant.gt(0)).all():
            raise ValueError("paired runtimes must be positive")
        samples = {"runtime_ratio": part.runtime_seconds_variant / part.runtime_seconds_fifo}
        for metric in ("nmi", "ari", "acc"):
            samples[f"{metric}_delta"] = part[f"{metric}_variant"] - part[f"{metric}_fifo"]
        for measure, values in samples.items():
            values = values.dropna()
            n = len(values)
            center = values.mean()
            half_width = t.ppf(0.975, n - 1) * values.std(ddof=1) / sqrt(n) if n > 1 else None
            rows.append({
                "case_id": case_id, "mixing_mu": mu, "algorithm": algorithm, "measure": measure,
                "n_pairs": n, "mean": center, "ci95_low": center - half_width if n > 1 else None,
                "ci95_high": center + half_width if n > 1 else None,
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("results/e3/raw.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/comparison/e3_paired_ci.csv"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    intervals(pd.read_csv(args.raw)).to_csv(args.output, index=False)
