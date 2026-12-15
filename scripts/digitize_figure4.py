#!/usr/bin/env python3
"""Extract the 32 NMI means from the left panel of Figure 4 in the pinned PDF."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path

import pymupdf

from digitize_figure1 import PDF_SHA


def digitize(path):
    """Read eight points per curve in increasing mixing order on page seven."""
    if sha256(path.read_bytes()).hexdigest() != PDF_SHA:
        raise ValueError("curve indices require the pinned paper PDF")
    with pymupdf.open(path) as pdf:
        drawings = pdf[6].get_drawings()
    zero, one = 421.9746, 360.1078
    curves = {"flpa": 131, "leiden": 19, "lpa": 22, "retention_lpa": 31}
    for algorithm, index in curves.items():
        line = drawings[index]["items"]
        if len(line) != 7 or not all(s[0] == "l" and s[1].x < s[2].x for s in line):
            raise ValueError(f"unexpected Figure 4 curve for {algorithm}")
        points = [line[0][1], *(s[2] for s in line)]
        for i, point in enumerate(points, 1):
            yield i / 10, algorithm, round((zero - point.y) / (zero - one), 3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", type=Path, default=Path("paper/paper.pdf"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = sorted(digitize(args.paper))
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["mixing_mu", "algorithm", "paper_nmi_approx"])
        writer.writerows(rows)
