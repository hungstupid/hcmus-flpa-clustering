# /// script
# requires-python = ">=3.9,<3.13"
# dependencies = [
#   "marimo==0.13.15", "numpy==2.0.2", "scipy==1.13.1", "scikit-learn==1.6.1",
#   "networkx==3.2.1", "pandas==2.2.3", "matplotlib==3.9.4", "igraph==0.11.9", "leidenalg==0.10.2", "certifi==2026.11.20",
# ]
# ///

import marimo

__generated_with = "0.13.15"
app = marimo.App(width="medium", app_title="FLPA · E2 chất lượng trên SBM")


@app.cell
def _():
    import os
    import sys
    from pathlib import Path

    import marimo as mo
    import pandas as pd

    # A notebook opened on its own needs the same code and data as the checkout.
    root = Path(__file__).resolve().parent.parent
    workspace = None
    if not (root / "src/flpa/experiments.py").is_file():
        import ssl
        from io import BytesIO
        from tempfile import TemporaryDirectory
        from urllib.request import urlopen
        from zipfile import ZipFile

        import certifi

        revision = "75ccff754f9caaaf48818f21a8bf15d24b50d1a4"
        url = f"https://codeload.github.com/hungstupid/hcmus-flpa-clustering/zip/{revision}"
        prefix = f"hcmus-flpa-clustering-{revision}/"
        workspace = TemporaryDirectory(prefix="flpa-e2-")
        root = Path(workspace.name)
        wanted = {
            "configs/e2_quality.json",
            "results/e2/manifest.json",
            "results/e2/raw.csv",
            "results/pilot/e2/manifest.json",
            "results/pilot/e2/raw.csv",
            "results/comparison/e2_figure4.csv",
        }
        tls = ssl.create_default_context(cafile=certifi.where())
        with urlopen(url, timeout=30, context=tls) as response, ZipFile(BytesIO(response.read())) as archive:
            for entry in archive.namelist():
                if not entry.startswith(prefix):
                    continue
                relative = Path(entry[len(prefix):])
                if relative.as_posix() in wanted or (relative.parent == Path("src/flpa") and relative.suffix == ".py"):
                    output = root / relative
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_bytes(archive.read(entry))
    sys.path.insert(0, str(root / "src"))
    from flpa.experiments import iter_runs, load_plan, paired_summary, summarize
    from flpa.plotting import quality_figure

    return iter_runs, load_plan, mo, os, paired_summary, pd, quality_figure, root, summarize, workspace


@app.cell
def _(mo, os, root, workspace):
    data_root = type(root)(workspace.name) if workspace else root
    bundles = {"main": data_root / "results" / "e2", "pilot": data_root / "results" / "pilot" / "e2"}
    choices = [profile for profile, directory in bundles.items() if (directory / "manifest.json").is_file()]
    choices.append("smoke")
    mode = mo.ui.dropdown(choices, value=os.environ.get("FLPA_NOTEBOOK_MODE", choices[0]), label="Chế độ")
    mo.vstack([mo.md("""
    # E2 · Khôi phục cộng đồng khi tăng độ trộn

    Figure 4 (trái) đo NMI theo μ trên SBM 100.000 đỉnh, 100 khối đều và bậc
    kỳ vọng 10. Pilot dùng 10.000 đỉnh và ba cặp seed để kiểm tra pipeline
    quanh vùng chuyển tiếp. Mỗi thuật toán nhận cùng topology và seed trong
    một lượt, còn nhãn planted chỉ được dùng khi chấm điểm.
    [Traag và Šubelj, Figure 4](https://lovro.fri.uni-lj.si/papers/flpa.pdf#page=7)
    """), mode, mo.md("`main` và `pilot` đọc CSV đã đo. `smoke` chạy bốn thuật toán trên SBM 1.000 đỉnh.")])
    return bundles, mode


@app.cell
def _(bundles, iter_runs, load_plan, mode, pd, root, summarize):
    plan = load_plan(root / "configs" / "e2_quality.json", mode.value)
    if mode.value == "smoke":
        raw = pd.DataFrame(iter_runs(plan))
    else:
        raw = pd.read_csv(bundles[mode.value] / "raw.csv")
    summary = summarize(raw)
    return plan, raw, summary


@app.cell
def _(mo, pd, plan, quality_figure, raw, summary):
    columns = ["mixing_mu", "algorithm", "n_ok", "n_timeout", "n_other_failure", "mixing_mu_realized_mean",
               "nmi_mean", "nmi_sd", "ari_mean", "ari_sd", "acc_mean", "modularity_mean",
               "n_predicted_clusters_mean"]
    mo.vstack([
        mo.md(f"## Kết quả {plan['profile']}\n\n**{(raw.status == 'ok').sum()}/{len(raw)}** lượt hoàn thành. "
              "Thanh sai số là một SD mẫu khi có ít nhất hai lượt hoàn thành."),
        mo.ui.table(pd.DataFrame(plan["cases"]), selection=None, show_column_summaries=False),
        quality_figure(summary),
        mo.ui.table(summary[columns].round(4), page_size=12, selection=None, show_column_summaries=False),
    ])
    return


@app.cell
def _(mo, paired_summary, raw):
    pairs = paired_summary(raw)
    mo.vstack([
        mo.md("""
        ## Đọc kết quả

        So sánh NMI với ARI, ACC và số cụm để nhận ra phân mảnh và gộp cụm.
        Trong paper, LPA và FLPA còn khôi phục tốt đến μ = 0,3, suy giảm ở μ = 0,4
        và mất tín hiệu ở μ = 0,5. Quy mô khối, số seed và backend của pilot
        khác paper, nên dùng pilot để đánh giá giao thức trước khi đo sai lệch.
        Trong bảng dưới, delta lấy điểm của thuật toán so sánh trừ điểm FLPA
        trên cùng đồ thị và seed.
        """),
        mo.ui.table(pairs[["mixing_mu", "algorithm", "n_paired_ok", "nmi_delta_mean", "ari_delta_mean",
                           "acc_delta_mean", "n_predicted_clusters_delta_mean"]].round(4),
                    page_size=9, selection=None, show_column_summaries=False),
    ])
    return


@app.cell
def _(mo, pd, plan, root):
    comparison_path = root / "results" / "comparison" / "e2_figure4.csv"
    view = None
    if plan["profile"] == "main" and comparison_path.is_file():
        comparison = pd.read_csv(comparison_path)
        view = mo.vstack([
            mo.md("""
            ## Đối chiếu Figure 4 trái

            Các điểm paper được số hoá từ đường NMI trung bình trong PDF.
            Chênh lệch là NMI của nhóm trừ NMI paper. Nếu điểm tham chiếu làm
            tròn về 0, chỉ đọc chênh lệch tuyệt đối theo đơn vị NMI.
            """),
            mo.ui.table(comparison.round(4), page_size=12, selection=None, show_column_summaries=False),
        ])
    view
    return


if __name__ == "__main__":
    app.run()
