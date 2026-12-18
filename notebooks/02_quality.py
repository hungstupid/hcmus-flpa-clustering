# /// script
# requires-python = ">=3.9,<3.13"
# dependencies = [
#   "marimo==0.13.15; sys_platform != 'emscripten'",
#   "numpy==2.0.2; sys_platform != 'emscripten'",
#   "scipy==1.13.1; sys_platform != 'emscripten'",
#   "scikit-learn==1.6.1; sys_platform != 'emscripten'",
#   "networkx==3.2.1; sys_platform != 'emscripten'",
#   "pandas==2.2.3; sys_platform != 'emscripten'",
#   "pyparsing==3.2.5; sys_platform != 'emscripten'",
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
app = marimo.App(width="medium", app_title="FLPA · E2 chất lượng trên SBM")


@app.cell
async def _():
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

        revision = "f5bd973ce69a2362d58667383d29f9bc33d1e48d"
        digest = "bff35dbc9b78e503fc98baaff8856bf2b60294ceee01aaaa077292c4b134c667"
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
        workspace = TemporaryDirectory(prefix="flpa-e2-")
        root = Path(workspace.name)
        with ZipFile(BytesIO(payload)) as archive:
            for member in archive.namelist():
                target = root / member
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(member))
    sys.path.insert(0, str(root / "src"))
    from flpa.experiments import iter_runs, load_plan, read_saved_trials, paired_summary, summarize
    from flpa.plotting import quality_figure

    return iter_runs, load_plan, read_saved_trials, mo, os, paired_summary, pd, quality_figure, root, summarize, workspace, browser_runtime


@app.cell
def _(browser_runtime, mo, os, root, workspace):
    data_root = type(root)(workspace.name) if workspace else root
    bundles = {"main": data_root / "results" / "e2", "pilot": data_root / "results" / "pilot" / "e2"}
    choices = [profile for profile, directory in bundles.items() if (directory / "manifest.json").is_file()]
    if not browser_runtime:
        choices.extend(["smoke", "full"])
    default = os.environ.get("FLPA_NOTEBOOK_MODE", choices[0])
    mode = mo.ui.dropdown(choices, value=default if default in choices else choices[0], label="Chế độ")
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
def _(browser_runtime, mo, mode, plan):
    _run = ("WebAssembly chỉ đọc dữ liệu đã lưu." if browser_runtime else
            "Trên CPython, chọn `full` để đo lại 320 lượt trong bộ nhớ. Có thể mất nhiều thời gian. CSV gốc được giữ nguyên.")
    _seeds = plan["seed_pairs"]
    mo.md(f"""
    **{mode.value}** · {_run}

    Có {len(_seeds)} cặp (seed đồ thị, seed thuật toán), từ `{_seeds[0]}` đến `{_seeds[-1]}`.
    Giới hạn {plan['timeout_seconds']} giây mỗi lượt. igraph chuyển định dạng và leidenalg chỉ chạy Leiden.
    Các lượt hết hạn vẫn được đếm và không có điểm chất lượng.
    """)
    return


@app.cell
def _(bundles, iter_runs, load_plan, read_saved_trials, mode, pd, root, summarize):
    plan = load_plan(root / "configs" / "e2_quality.json", "main" if mode.value == "full" else mode.value)
    if mode.value in ("smoke", "full"):
        raw = pd.DataFrame(iter_runs(plan))
    else:
        raw = read_saved_trials(bundles[mode.value], plan)
    summary = summarize(raw)
    return plan, raw, summary


@app.cell
def _(mo, mode, pd, plan, quality_figure, raw, summary):
    columns = ["mixing_mu", "algorithm", "n_ok", "n_timeout", "n_other_failure", "mixing_mu_realized_mean",
               "nmi_mean", "nmi_sd", "ari_mean", "ari_sd", "acc_mean", "modularity_mean",
               "n_predicted_clusters_mean"]
    mo.vstack([
        mo.md(f"## Kết quả {mode.value}\n\n**{(raw.status == 'ok').sum()}/{len(raw)}** lượt hoàn thành. "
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
def _(mo, mode, pd, root):
    comparison_path = root / "results" / "comparison" / "e2_figure4.csv"
    view = None
    if mode.value == "main" and comparison_path.is_file():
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


@app.cell
def _(browser_runtime, mo, mode, pd, root):
    _extra = None
    if mode.value == "main":
        _summary = pd.read_csv(root / "results/robustness/e2/summary.csv")
        _control = root / "results/robustness/e2_leiden_bounded"
        _single = root / "results/robustness/e2_leiden_single"
        _iterations = pd.concat([
            pd.read_csv(_single / "summary.csv").query("variant == 1"),
            pd.read_csv(_control / "summary.csv"),
        ])
        _paired = pd.concat([pd.read_csv(_single / "paired.csv").assign(iterations=1),
                             pd.read_csv(_control / "paired.csv").assign(iterations=5)])
        _convergence = pd.read_csv(root / "results/robustness/e2_leiden_iterations/summary.csv")
        _extra = mo.vstack([
            mo.md("## Độ nhạy theo seed tại μ = 0,40\n\nNMI FLPA chính là 0,730. Hai seed mới trên mỗi đồ thị cho 0,873. Trung bình 0,825 trên 30 lượt Python vẫn chỉ dùng 10 đồ thị. Bản Python và C ghép theo topology và seed số, với bộ sinh ngẫu nhiên riêng."),
            mo.ui.table(_summary.round(5), page_size=12, selection=None, show_column_summaries=False),
            mo.md("## Điều kiện dừng Leiden tại μ = 0,50\n\nCùng topology, seed và mục tiêu modularity. Delta là điểm ở số vòng trong cột `iterations` trừ điểm của hai vòng. Bảng cuối ghi riêng chế độ `-1` tới vòng không cải thiện, với giới hạn 90 giây. Chỉ 4/10 lượt hoàn thành, nên trung bình này có thể lệch do chọn mẫu."),
            mo.ui.table(_iterations.round(5), selection=None, show_column_summaries=False),
            mo.ui.table(_paired[["iterations", "graph_seed", "algorithm_seed", "nmi_control", "nmi_variant", "nmi_delta",
                                 "modularity_delta"]].round(5), selection=None, show_column_summaries=False),
            mo.ui.table(_convergence.round(5), selection=None, show_column_summaries=False),
        ])
        if browser_runtime:
            _extra = mo.vstack([_extra, mo.md("Để chạy lại thuật toán, mở notebook bằng CPython với các thư viện trong requirements.txt.")])
    _extra
    return


if __name__ == "__main__":
    app.run()
