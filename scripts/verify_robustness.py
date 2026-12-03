#!/usr/bin/env python3
"""Verify supplemental bundle checksums and the registered E1/E2 pair designs."""

import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from controlled_pairs import PAIR_KEYS, ROOT, write_tables


REGISTERED = {
    "e1_10k_backend": "e1_paired_10k.json",
    "e2_leiden_iterations": "e2_leiden_iterations.json",
    "e2_leiden_bounded": "e2_leiden_bounded.json",
    "e2_leiden_single": "e2_leiden_single.json",
}


def verify_registered(directory, config_name, raw, manifest):
    """Match the raw pair ledger to the registered seeds and historical hashes."""
    config = (ROOT / "configs" / config_name).read_bytes()
    plan = json.loads(config)
    if plan != manifest["plan"] or sha256(config).hexdigest() != manifest["config_sha256"]:
        raise ValueError(f"{directory}: config differs from the measured plan")
    history = pd.read_csv(ROOT / plan["historical_bundle"] / "raw.csv")
    e1 = plan["experiment_id"] == "e1"
    cases = plan["case_ids"] if e1 else [plan["case_id"]]
    methods = plan["algorithms"] if e1 else [plan["algorithm"]]
    variants = plan["implementations"] if e1 else plan["n_iterations"]
    history = history[history.case_id.isin(cases) & history.algorithm.isin(methods)]
    history_keys = set(history[PAIR_KEYS].itertuples(index=False, name=None))
    observed = set(raw[[*PAIR_KEYS, "variant"]].itertuples(index=False, name=None))
    expected = {(*key, variant) for key in history_keys for variant in variants}
    if len(raw) != len(expected) or observed != expected:
        raise ValueError(f"{directory}: missing, duplicated or unmatched trial")
    if set(raw[["graph_seed", "algorithm_seed"]].itertuples(index=False, name=None)) != set(map(tuple, plan["seed_pairs"])):
        raise ValueError(f"{directory}: seed list differs from the registered plan")
    if not raw.timeout_seconds.eq(plan["timeout_seconds"]).all():
        raise ValueError(f"{directory}: timeout differs from the registered plan")
    metrics = ["runtime_seconds"] if e1 else [plan["primary_metric"], *plan["secondary_metrics"]]
    with TemporaryDirectory() as temp:
        regen = Path(temp)
        pairs = write_tables(regen, raw, ["case_id", "algorithm"], metrics, *variants)
        if pairs != manifest["n_paired_ok"]:
            raise ValueError(f"{directory}: incorrect complete pair count")
        for filename in ("summary.csv", "paired.csv"):
            pd.testing.assert_frame_equal(pd.read_csv(directory / filename), pd.read_csv(regen / filename),
                                          check_exact=False, check_dtype=False, rtol=1e-10, atol=1e-12)


def main():
    root = ROOT / "results/robustness"
    for directory in sorted(root.iterdir()):
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        for filename, digest in manifest["sha256"].items():
            if sha256((directory / filename).read_bytes()).hexdigest() != digest:
                raise ValueError(f"{directory / filename}: SHA-256 mismatch")
        raw = pd.read_csv(directory / "raw.csv")
        counts = raw.status.value_counts().to_dict() if "status" in raw else {"ok": len(raw)}
        if counts != manifest["counts"]:
            raise ValueError(f"{directory}: status totals differ")
        if directory.name in REGISTERED:
            verify_registered(directory, REGISTERED[directory.name], raw, manifest)
        print(f"{directory.relative_to(ROOT)}: {counts}")


if __name__ == "__main__":
    main()
