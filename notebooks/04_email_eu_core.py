# /// script
# requires-python = ">=3.9,<3.13"
# dependencies = [
#   "marimo==0.13.15; sys_platform != 'emscripten'",
#   "numpy==2.0.2; sys_platform != 'emscripten'",
#   "scipy==1.13.1; sys_platform != 'emscripten'",
#   "scikit-learn==1.6.1; sys_platform != 'emscripten'",
#   "pandas==2.2.3; sys_platform != 'emscripten'",
#   "matplotlib==3.9.4; sys_platform != 'emscripten'",
#   "igraph==0.11.9; sys_platform != 'emscripten'",
#   "leidenalg==0.10.2; sys_platform != 'emscripten'",
#   "truststore==0.10.5; sys_platform != 'emscripten' and python_version >= '3.10'",
#   "numpy; sys_platform == 'emscripten'",
#   "scipy; sys_platform == 'emscripten'",
#   "scikit-learn; sys_platform == 'emscripten'",
#   "pandas; sys_platform == 'emscripten'",
#   "matplotlib; sys_platform == 'emscripten'",
# ]
# ///

import marimo

__generated_with = "0.13.15"
app = marimo.App(width="medium", app_title="FLPA · E4 email-Eu-core")


@app.cell
async def _():
    import json
    import os
    import sys
    from pathlib import Path

    import marimo as mo
    import pandas as pd

    browser_runtime = sys.platform == "emscripten"
    root = Path(__file__).resolve().parent.parent
    workspace = None
    if not (root / "src/flpa/experiments.py").is_file():
        from hashlib import sha256
        from io import BytesIO
        from tempfile import NamedTemporaryFile, TemporaryDirectory
        from zipfile import ZipFile

        revision = "914235f3cd10295de69abea167ce84132a9b3558"
        digest = "96955819174942bcd32c2059e38322aa6a71fadc7d9abce26e5e0f453f50fb85"
        url = f"https://raw.githubusercontent.com/hungstupid/hcmus-flpa-clustering/{revision}/data/notebook_bundle.zip"
        cache = None
        if not browser_runtime:
            default_cache = Path.home() / ".cache/flpa/notebooks"
            cache = Path(os.environ.get("FLPA_NOTEBOOK_CACHE", default_cache)) / f"{digest}.zip"
        cached = cache is not None and cache.is_file()
        if cached:
            payload = cache.read_bytes()
        elif browser_runtime:
            from pyodide.http import pyfetch

            response = await pyfetch(url)
            if not response.ok:
                raise RuntimeError(f"Notebook bundle download failed: HTTP {response.status}")
            payload = await response.bytes()
        else:
            import ssl
            from urllib.request import urlopen

            if sys.version_info >= (3, 10):
                from truststore import SSLContext

                tls = SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            else:
                tls = ssl.create_default_context()
            if ca_bundle := os.environ.get("FLPA_CA_BUNDLE"):
                tls.load_verify_locations(cafile=ca_bundle)
            with urlopen(url, timeout=30, context=tls) as response:
                payload = response.read()
        if sha256(payload).hexdigest() != digest:
            raise RuntimeError("Notebook bundle checksum mismatch")
        if cache is not None and not cached:
            cache.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=cache.parent, delete=False) as staging:
                staging.write(payload)
            temporary = Path(staging.name)
            try:
                temporary.replace(cache)
            finally:
                temporary.unlink(missing_ok=True)
        workspace = TemporaryDirectory(prefix="flpa-e4-")
        root = Path(workspace.name)
        with ZipFile(BytesIO(payload)) as archive:
            for member in archive.namelist():
                target = root / member
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(member))
    sys.path.insert(0, str(root / "src"))
    from flpa.data import load_email_eu_core
    from flpa.experiments import iter_runs, load_plan, summarize
    from flpa.plotting import email_quality_figure

    return email_quality_figure, iter_runs, json, load_email_eu_core, load_plan, mo, os, pd, root, summarize, workspace, browser_runtime


@app.cell
def _(browser_runtime, mo, os, root, workspace):
    data_root = type(root)(workspace.name) if workspace else root
    bundles = {"main": data_root / "results" / "e4", "pilot": data_root / "results" / "pilot" / "e4"}
    choices = [profile for profile, directory in bundles.items() if (directory / "manifest.json").is_file()]
    if not browser_runtime:
        choices.append("smoke")
    default = os.environ.get("FLPA_NOTEBOOK_MODE", choices[0])
    mode = mo.ui.dropdown(choices, value=default if default in choices else choices[0], label="Chế độ")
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


@app.cell
def _(browser_runtime, mo, mode, pd, root):
    _extra = None
    if mode.value == "main":
        _summary = pd.read_csv(root / "results/robustness/e4/summary.csv")
        _extra = mo.vstack([
            mo.md("## Độ nhạy với cách chọn cạnh\n\nĐồ thị hai chiều và mẫu ngẫu nhiên của đồ thị hợp có cùng số cạnh. Các cột active chấm trên cùng tập đỉnh có cạnh ở cả hai đối chứng."),
            mo.ui.table(_summary.round(5), page_size=12, selection=None, show_column_summaries=False),
        ])
        if browser_runtime:
            _extra = mo.vstack([_extra, mo.md("Bản trình duyệt tái tổng hợp CSV. Chạy smoke bằng CPython hoặc Molab Server.")])
    _extra
    return


if __name__ == "__main__":
    app.run()
