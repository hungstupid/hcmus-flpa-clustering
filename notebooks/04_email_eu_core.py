# /// script
# requires-python = ">=3.9,<3.13"
# dependencies = [
#   "marimo==0.13.15", "numpy==2.0.2", "scipy==1.13.1", "scikit-learn==1.6.1",
#   "pandas==2.2.3", "matplotlib==3.9.4", "igraph==0.11.9", "leidenalg==0.10.2", "certifi==2026.11.20",
# ]
# ///

import marimo

__generated_with = "0.13.15"
app = marimo.App(width="medium", app_title="FLPA · E4 email-Eu-core")


@app.cell
def _():
    import json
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
        workspace = TemporaryDirectory(prefix="flpa-e4-")
        root = Path(workspace.name)
        wanted = {
            "configs/e4_email_eu_core.json",
            "results/e4/manifest.json",
            "results/e4/raw.csv",
            "results/pilot/e4/manifest.json",
            "results/pilot/e4/raw.csv",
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
    from flpa.data import load_email_eu_core
    from flpa.experiments import iter_runs, load_plan, summarize
    from flpa.plotting import email_quality_figure

    return email_quality_figure, iter_runs, json, load_email_eu_core, load_plan, mo, os, pd, root, summarize, workspace


@app.cell
def _(mo, os, root, workspace):
    data_root = type(root)(workspace.name) if workspace else root
    bundles = {"main": data_root / "results" / "e4", "pilot": data_root / "results" / "pilot" / "e4"}
    choices = [profile for profile, directory in bundles.items() if (directory / "manifest.json").is_file()]
    choices.append("smoke")
    mode = mo.ui.dropdown(choices, value=os.environ.get("FLPA_NOTEBOOK_MODE", choices[0]), label="Chế độ")
    mo.vstack([mo.md("""
    # E4 · Phát hiện cộng đồng trên mạng email

    Một cạnh vô hướng biểu thị có email theo ít nhất một chiều. Bỏ self-loop,
    gộp các bản ghi liên hệ trùng cặp và giữ đầy đủ người có nhãn phòng ban,
    kể cả người cô lập. Các thuật toán chỉ nhận topology. Mạng này khác các
    mạng thực nghiệm ở Table 2 và các mạng xã hội nhỏ ở Figure 4 của bài báo.
    [Dữ liệu SNAP](https://snap.stanford.edu/data/email-Eu-core.html)
    """), mode, mo.md("`main` và `pilot` đọc CSV đã đo. `smoke` tải hoặc dùng cache SNAP và chạy một seed.")])
    return bundles, mode


@app.cell
def _(bundles, iter_runs, json, load_email_eu_core, load_plan, mode, pd, root, summarize):
    plan = load_plan(root / "configs" / "e4_email_eu_core.json", mode.value)
    if mode.value == "smoke":
        dataset, audit = load_email_eu_core(root / "data" / "cache" / "email-eu-core")
        raw = pd.DataFrame(iter_runs(plan, email_dataset=dataset))
    else:
        bundle = bundles[mode.value]
        audit = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))["dataset_audit"]
        raw = pd.read_csv(bundle / "raw.csv")
    summary = summarize(raw)
    return audit, plan, raw, summary


@app.cell
def _(audit, mo):
    mo.md(f"""
    ## Kiểm tra dữ liệu

    **{audit['n_nodes']}** người thuộc **{audit['n_communities_true']}** phòng ban.
    Từ **{audit['directed_contact_rows']}** bản ghi có hướng, bỏ
    **{audit['self_loop_rows_removed']}** self-loop và gộp **{audit['contact_rows_merged']}**
    bản ghi cùng cặp. Đồ thị đơn còn **{audit['n_edges']}** cạnh,
    **{audit['n_isolates']}** đỉnh cô lập. Tỷ lệ cạnh nối khác phòng ban là
    **{audit['mixing_mu_realized']:.1%}**.
    """)
    return


@app.cell
def _(email_quality_figure, mo, plan, raw, summary):
    columns = ["algorithm", "n_ok", "n_timeout", "n_other_failure", "nmi_mean", "nmi_sd", "ari_mean", "ari_sd",
               "acc_mean", "modularity_mean", "runtime_seconds_mean", "runtime_seconds_sd", "n_predicted_clusters_mean"]
    mo.vstack([
        mo.md(f"## Kết quả {plan['profile']}\n\n**{(raw.status == 'ok').sum()}/{len(raw)}** lượt hoàn thành. "
              "Mọi seed dùng cùng đồ thị, nên SD chỉ phản ánh biến thiên theo seed thuật toán."),
        email_quality_figure(summary),
        mo.ui.table(summary[columns].round(4), selection=None, show_column_summaries=False),
        mo.md("""
        Nhãn phòng ban là đại diện cho tổ chức hành chính. Cộng đồng trao
        đổi email có thể gộp nhiều phòng ban hoặc tách thành các nhóm nhỏ.
        NMI, ARI và ACC đo mức khớp phòng ban. Modularity Q đo mức tập trung
        cạnh trong cụm so với mô hình bảo toàn bậc, nên hai cách đánh giá có
        thể cho thứ hạng khác nhau.
        """),
    ])
    return


if __name__ == "__main__":
    app.run()
