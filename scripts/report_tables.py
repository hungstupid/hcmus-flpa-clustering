#!/usr/bin/env python3
"""Render the report's numeric tables from the verified CSV bundles."""

import re
from pathlib import Path

import pandas as pd


NAMES = {
    "flpa": "FLPA FIFO", "lpa": "LPA", "retention_lpa": "Retention-LPA", "leiden": "Leiden",
    "flpa_all": "FIFO toàn bộ", "flpa_lifo": "FLPA LIFO",
}


def number(value, digits):
    """Round displayed values without changing the source CSV precision."""
    if pd.isna(value):
        return "--"
    rounded = f"{value:.{digits}f}"
    if value != 0 and float(rounded) == 0:
        return r"$\approx 0$"
    return f"${rounded}$"


def mean_sd(mean, sd, digits=3):
    """Render a mean with its sample standard deviation."""
    if pd.isna(mean):
        return "--"
    if pd.isna(sd):
        return number(mean, digits)
    return f"${mean:.{digits}f}\\pm{sd:.{digits}f}$"


def table(name, spec, headings, rows):
    """Return a LaTeX command wrapping a formatted table."""
    body = "\n".join(" & ".join(row) + r" \\" for row in [headings, *rows])
    body = re.sub(r"(?<=\d)\.(?=\d)", "{,}", body)
    header, lines = body.split("\n", 1)
    return (
        f"\\newcommand{{\\{name}}}{{%\n\\begin{{tabular}}{{{spec}}}\n\\toprule\n"
        f"{header}\n\\midrule\n{lines}\n\\bottomrule\n\\end{{tabular}}}}\n"
    )


def tv2_tables(root: Path) -> str:
    """Render matching Figure 4 points and all four email algorithm rows."""
    figure4 = pd.read_csv(root / "results/comparison/e2_figure4.csv")
    email = pd.read_csv(root / "results/e4/summary.csv")
    e2_rows = [
        [number(row.mixing_mu, 1), NAMES[row.algorithm], number(row.paper_nmi_approx, 3),
         mean_sd(row.nmi_mean, row.nmi_sd, 4), number(row.nmi_delta, 4),
         number(row.relative_deviation_pct, 2), f"{row.n_ok}/{row.n_attempted}"]
        for row in figure4[figure4.mixing_mu.isin([0.3, 0.4, 0.5])].itertuples()
    ]
    e4_rows = [
        [NAMES[row.algorithm], mean_sd(row.nmi_mean, row.nmi_sd), mean_sd(row.ari_mean, row.ari_sd),
         mean_sd(row.acc_mean, row.acc_sd), mean_sd(row.modularity_mean, row.modularity_sd)]
        for row in email.itertuples()
    ]
    return (
        table("EtwoPaperTable", "rlrrrrc",
              [r"$\mu$", "Thuật toán", "NMI paper", "NMI nhóm", r"$\Delta$ NMI", r"$\Delta$ (\%)", "Hoàn thành"],
              e2_rows)
        + table("EfourTable", "lrrrr", ["Thuật toán", "NMI", "ARI", "ACC", "$Q$"], e4_rows)
    )


def robustness_tables(root: Path) -> str:
    """Render the controlled LIFO and email sensitivity summaries."""
    evidence = root / "results/robustness"
    order = pd.read_csv(evidence / "e3/raw.csv").assign(
        collapsed=lambda rows: rows.n_predicted_clusters.eq(1)
    )
    order = order.groupby(["mixing_mu", "algorithm"], as_index=False).agg(
        node_visits=("node_visits", "mean"), nmi=("nmi", "mean"), collapsed=("collapsed", "sum"),
    )
    labels = {**NAMES, "flpa_lifo_aligned": "LIFO cùng thứ tự"}
    order_rows = [
        [number(row.mixing_mu, 2), labels[row.algorithm], number(row.node_visits, 1),
         number(row.nmi, 3), str(row.collapsed)]
        for row in order.itertuples()
    ]

    email = pd.read_csv(evidence / "e4/summary.csv")
    email = email[email.algorithm.isin(["flpa", "leiden"])]
    names = {"union": "Hợp", "reciprocal": "Tương hỗ", "matched_union": "Lấy mẫu"}
    email_rows = [
        [names[row.representation], "FLPA" if row.algorithm == "flpa" else "Leiden", *(
            f"${getattr(row, metric + '_mean'):.{digits}f}/{getattr(row, 'active_' + metric + '_mean'):.{digits}f}$"
            for metric, digits in (("nmi", 3), ("ari", 4), ("acc", 3))
        )]
        for row in email.sort_values("representation", ascending=False, kind="stable").itertuples()
    ]
    return (
        table("EthreeOrderTable", "rlrrr",
              [r"$\mu$", "Lịch", "Lượt đỉnh", "NMI", "Một cụm"], order_rows)
        + table("EfourSensitivityTable", "llrrr",
                ["Cạnh", "Thuật toán", r"NMI/NMI$^*$", r"ARI/ARI$^*$", r"ACC/ACC$^*$"],
                email_rows)
    )


def controlled_pair_tables(root: Path) -> str:
    """Render the same-session timing and the bounded Leiden controls."""
    evidence = root / "results/robustness"
    e1 = pd.read_csv(evidence / "e1_10k_backend/summary.csv")
    backend = e1.pivot(index=["case_id", "algorithm"], columns="variant")
    e1_rows = []
    for (case, algorithm), row in backend.iterrows():
        e1_rows.append([case.split("-")[0].upper(), NAMES[algorithm],
                        *[mean_sd(row["runtime_seconds_mean", impl], row["runtime_seconds_sd", impl], 4)
                          for impl in ("author_c", "python")]])

    bounded = evidence / "e2_leiden_bounded"
    single = evidence / "e2_leiden_single"
    summary = pd.concat([
        pd.read_csv(single / "summary.csv").query("variant == 1"),
        pd.read_csv(bounded / "summary.csv"),
    ]).set_index("variant")
    metrics = ("nmi", "ari", "acc", "modularity")
    e2_rows = [
        [f"{mode} vòng", f"{summary.at[mode, 'n_ok']}/{summary.at[mode, 'n_attempted']}",
         *[mean_sd(summary.at[mode, metric + "_mean"], summary.at[mode, metric + "_sd"], 4)
           for metric in metrics]]
        for mode in (1, 2, 5)
    ]
    for mode, directory in ((1, single), (5, bounded)):
        pairs = pd.read_csv(directory / "paired.csv")
        e2_rows.append([f"{mode} trừ 2", str(len(pairs)), *[
            mean_sd(pairs[f"{metric}_delta"].mean(), pairs[f"{metric}_delta"].std(), 4) for metric in metrics
        ]])
    return (table("EoneBackendTenKTable", "llrr", ["Họ", "Thuật toán", "C (s)", "Python (s)"], e1_rows)
            + table("LeidenIterationsTable", "lcrrrr", ["Số vòng", "Lượt", "NMI", "ARI", "ACC", "$Q$"], e2_rows))


def main():
    root = Path(__file__).resolve().parents[1]
    e1 = pd.read_csv(root / "results/e1/summary.csv")
    e3 = pd.read_csv(root / "results/e3/summary.csv")
    figure1 = pd.read_csv(root / "results/comparison/e1_figure1.csv")
    author = pd.read_csv(root / "results/comparison/e1_author_same_graph.csv")
    e1_rows = [
        [row.dataset.upper(), NAMES[row.algorithm], mean_sd(row.runtime_seconds_mean, row.runtime_seconds_sd),
         number(row.node_visits_mean / row.n_nodes, 1), number(row.n_predicted_clusters_mean, 1)]
        for row in e1[e1.n_nodes == e1.n_nodes.max()].itertuples()
    ]
    e3_rows = [
        [number(row.mixing_mu, 2), NAMES[row.algorithm],
         mean_sd(row.runtime_seconds_mean, row.runtime_seconds_sd), number(row.node_visits_mean, 1),
         number(row.label_updates_mean, 0), mean_sd(row.nmi_mean, row.nmi_sd),
         mean_sd(row.ari_mean, row.ari_sd), mean_sd(row.acc_mean, row.acc_sd),
         number(row.n_predicted_clusters_mean, 1)]
        for row in e3.itertuples()
    ]
    paper_rows = []
    for (dataset, algorithm), rows in figure1[figure1.n_nodes.isin([10_000, 50_000])].groupby(
        ["dataset", "algorithm"], sort=False,
    ):
        cells = [dataset.upper(), NAMES[algorithm]]
        for row in rows.sort_values("n_nodes").itertuples():
            reference = number(row.mean_seconds_approx, 2)
            deviation = number(row.relative_deviation_pct, 0)
            if row.read_status == "low_resolution" and pd.notna(row.relative_deviation_pct):
                deviation = rf"$\approx {row.relative_deviation_pct:.0f}^{{*}}$"
            cells += [reference, mean_sd(row.runtime_seconds_mean, row.runtime_seconds_sd), deviation]
        paper_rows.append(cells)
    same_graph_rows = [
        [row.dataset.upper(), NAMES[row.algorithm], str(row.n_paired_ok),
         mean_sd(row.runtime_seconds_author_mean, row.runtime_seconds_author_sd),
         mean_sd(row.runtime_seconds_python_mean, row.runtime_seconds_python_sd),
         number(row.runtime_relative_deviation_pct, 0)]
        for row in author[author.n_nodes == 100_000].itertuples()
    ]
    latex = "% Sinh bởi scripts/report_tables.py từ CSV.\n"
    latex += table("EoneTable", "llrrr", ["Họ", "Thuật toán", "Giây", "Lượt/đỉnh", "Cụm"], e1_rows)
    latex += table("EthreeTable", "rlrrrrrrr", ["$\\mu$", "Biến thể", "Giây", "Lượt", "Đổi nhãn",
                   "NMI", "ARI", "ACC", "Cụm"], e3_rows)
    latex += table("PaperTable", "llrrrrrr", ["Họ", "Thuật toán", "Paper 10k", "Python 10k", r"$\Delta$ (\%)",
                   "Paper 50k", "Python 50k", r"$\Delta$ (\%)"], paper_rows)
    latex += table("AuthorTable", "llrrrr", ["Họ", "Thuật toán", "Cặp", "C (s)", "Python (s)", r"$\Delta$ (\%)"], same_graph_rows)
    latex += tv2_tables(root)
    latex += robustness_tables(root)
    latex += controlled_pair_tables(root)
    (root / "report/tables.tex").write_text(latex, encoding="utf-8")


if __name__ == "__main__":
    main()
