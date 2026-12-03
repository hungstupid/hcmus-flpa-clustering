#!/usr/bin/env python3
"""Package the verified data and source needed by standalone Molab notebooks."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/notebook_bundle.zip")
    args = parser.parse_args()
    results = ROOT / "results"
    paths = set((ROOT / "src/flpa").glob("*.py"))
    paths.update((ROOT / "configs").glob("*.json"))
    paths.update((results / "comparison").glob("*.csv"))
    for experiment in ("e1", "e2", "e3", "e4"):
        bundle = results / experiment
        paths.update([bundle / "raw.csv", bundle / "manifest.json", results / "robustness" / experiment / "summary.csv"])
    for experiment in ("e2", "e4"):
        pilot = results / "pilot" / experiment
        paths.update([pilot / "raw.csv", pilot / "manifest.json"])
    paths.add(results / "robustness/e4/composition.csv")
    paths.add(results / "robustness/e1_10k_backend/summary.csv")
    paths.add(results / "robustness/e2_leiden_iterations/summary.csv")
    for profile in ("bounded", "single"):
        paths.update(results / f"robustness/e2_leiden_{profile}" / file for file in ("summary.csv", "paired.csv"))
    with ZipFile(args.output, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(paths):
            entry = ZipInfo(path.relative_to(ROOT).as_posix())
            archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    main()
