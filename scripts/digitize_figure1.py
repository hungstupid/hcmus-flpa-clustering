#!/usr/bin/env python3
"""Read mean-curve vertices in the checked-in Figure 1 PDF with PyMuPDF."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path

import pymupdf


PDF_SHA = "da7f79cbe958d456d14c2817ddd420fbdcb02f54fe672d0be7c133ba646865ad"
# Indices in page 5's drawing order for the plot frame, the 0 and 4 s ticks
# (0 and 8 s for the mixing panel), and the four mean curves in legend order.
PANELS = (
    ("er", "ER scaling", 134, (79, 111), (22, 31, 123, 19), 4),
    ("ba", "BA scaling", 300, (245, 277), (186, 197, 289, 183), 4),
    ("sbm", "SBM scaling mu=0.6", 1129, (1074, 1106), (1017, 1026, 1118, 1014), 4),
    ("sbm", "SBM mixing n=100000 mu=0.6", 1272, (1237, 1253), (1180, 1189, 1263, 1177), 8),
)
ALGORITHMS = ("lpa", "retention_lpa", "flpa", "leiden")
SIZES = (1000, 5000, 10000, 50000, 100000)


def digitize(path):
    """Yield visible, clipped and absent Figure 1 entries at the repo's sizes."""
    if sha256(path.read_bytes()).hexdigest() != PDF_SHA:
        raise ValueError("the drawing indices refer to the pinned paper PDF")
    with pymupdf.open(path) as pdf:
        drawings = pdf[4].get_drawings()
    for dataset, panel, frame_index, ticks, curves, tick_max in PANELS:
        frame = drawings[frame_index]["rect"]
        zero, upper = (drawings[i]["rect"].y0 for i in ticks)
        if abs(frame.x0 - drawings[ticks[0]]["rect"].x1) > 0.001 or zero <= upper:
            raise ValueError(f"axis alignment differs in {panel}")
        mixing = tick_max == 8
        for size in ((100000,) if mixing else SIZES):
            for algorithm, index in zip(ALGORITHMS, curves):
                line = drawings[index]["items"]
                if not all(item[0] == "l" for item in line):
                    raise ValueError(f"expected a PDF polyline for {panel}/{algorithm}")
                y = None
                value = None
                if not mixing and size % 10000:
                    status = "absent_size"
                else:
                    vertices = [line[0][1], *(segment[2] for segment in line)]
                    if mixing:
                        # The eight vertices are mu=0.1, 0.2, ..., 0.8.
                        if len(vertices) != 8:
                            raise ValueError(f"unexpected mixing curve length for {algorithm}")
                        x = vertices[5].x
                    else:
                        x = frame.x0 + frame.width / 10 * (size / 10_000 - 0.5)
                    matches = [p for p in vertices if abs(p.x - x) < 0.002 and frame.y0 <= p.y <= frame.y1]
                    if len(matches) == 1:
                        y = matches[0].y
                        value = round(tick_max * (zero - y) / (zero - upper), 2)
                        status = "low_resolution" if value < 0.05 else "readable"
                    else:
                        status = "clipped"
                yield {
                    "dataset": dataset, "n_nodes": size, "algorithm": algorithm, "panel": panel,
                    "mean_seconds_approx": value, "read_status": status,
                    "y_pt": None if y is None else f"{y:.5f}", "y_zero_pt": f"{zero:.5f}",
                    "y_second_tick_pt": f"{upper:.5f}", "second_tick_seconds": tick_max,
                }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", type=Path, default=Path("paper/paper.pdf"))
    parser.add_argument("--output", type=Path, default=Path("data/figure1_reference.csv"))
    args = parser.parse_args()
    points = list(digitize(args.paper))
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=points[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(points)


if __name__ == "__main__":
    main()
