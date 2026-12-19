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
app = marimo.App(width="medium", app_title="FLPA · E1 runtime")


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

        revision = "16ea45a15ce220ed6e77ea1583f0273afa67125b"
        digest = "7a850e22ea4d7172ba1cf95ff031f418a6cf7f4405d914ab46fbffb426b29068"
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
        workspace = TemporaryDirectory(prefix="flpa-e1-")
        root = Path(workspace.name)
        with ZipFile(BytesIO(payload)) as archive:
            for member in archive.namelist():
                target = root / member
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(member))
    sys.path.insert(0, str(root / "src"))
    from flpa.experiments import iter_runs, load_plan, read_saved_trials, paired_summary, summarize
    from flpa.plotting import runtime_figure

    return iter_runs, load_plan, read_saved_trials, mo, os, paired_summary, pd, root, runtime_figure, summarize, workspace, browser_runtime


@app.cell
def _(mo):
    mo.md(r"""
    # E1 · Thời gian lan truyền nhãn trên đồ thị synthetic

    FLPA tiết kiệm bao nhiêu công việc khi số đỉnh tăng? Tiết kiệm công việc có
    chuyển thành ít thời gian hơn Retention-LPA trên mọi cấu trúc không?

    ER chọn mỗi cạnh với xác suất như nhau. BA sinh các hub bằng đính kèm ưu tiên.
    SBM có 100 khối cùng kích thước và μ = 0,6, tức 60% cạnh kỳ vọng nối khác khối.
    Bậc trung bình đích là 10. Mỗi cặp seed dùng đúng cùng tập đỉnh và cạnh
    cho LPA, Retention-LPA, FLPA FIFO và Leiden modularity.
    [Giao thức](https://github.com/hungstupid/hcmus-flpa-clustering/tree/main/docs)
    · [Traag và Šubelj, Figure 1](https://lovro.fri.uni-lj.si/papers/flpa.pdf#page=5)
    """)
    return


@app.cell
def _(browser_runtime, mo, os, root, workspace):
    # Keep downloaded dependencies available during reactive execution.
    bundle = (type(root)(workspace.name) if workspace else root) / "results" / "e1"
    default = os.environ.get("FLPA_NOTEBOOK_MODE", "main" if (bundle / "raw.csv").is_file() else "smoke")
    choices = ["main"] if browser_runtime else ["main", "smoke", "full"]
    mode = mo.ui.dropdown(choices, value=default if default in choices else choices[0], label="Chế độ")
    mo.vstack([mode, mo.md("`main` đọc 600 lượt đã đo. `smoke` sinh lại ba đồ thị 1.000 đỉnh và chạy thật bốn thuật toán.")])
    return bundle, mode


@app.cell
def _(browser_runtime, mo, mode, plan):
    _run = ("WebAssembly chỉ đọc dữ liệu đã lưu." if browser_runtime else
            "Trên CPython, chọn `full` để đo lại 600 lượt trong bộ nhớ. Có thể mất nhiều thời gian. CSV gốc được giữ nguyên.")
    _seeds = plan["seed_pairs"]
    mo.md(f"""
    **{mode.value}** · {_run}

    Có {len(_seeds)} cặp (seed đồ thị, seed thuật toán), từ `{_seeds[0]}` đến `{_seeds[-1]}`.
    Giới hạn {plan['timeout_seconds']} giây mỗi lượt. igraph chuyển định dạng và leidenalg chỉ chạy Leiden.
    Các lượt hết hạn vẫn được đếm và không có điểm chất lượng.
    """)
    return


@app.cell
def _(load_plan, mo, mode, pd, root):
    plan = load_plan(root / "configs" / "e1_runtime.json", "main" if mode.value == "full" else mode.value)
    mo.vstack([
        mo.md(f"## Cấu hình\n\n**{len(plan['cases'])}** case, **{len(plan['seed_pairs'])}** cặp seed/case. "
              f"Giới hạn **{plan['timeout_seconds']} giây/lượt**. Thời gian tạo đồ thị và chấm điểm được đo ngoài timer thuật toán."),
        mo.ui.table(pd.DataFrame(plan["cases"]), page_size=5, selection=None, show_column_summaries=False),
    ])
    return (plan,)


@app.cell
def _(bundle, iter_runs, mode, paired_summary, pd, plan, read_saved_trials, summarize):
    if mode.value == "main":
        raw = read_saved_trials(bundle, plan)
    else:
        raw = pd.DataFrame(iter_runs(plan))
    summary = summarize(raw)
    ratios = paired_summary(raw)
    return ratios, raw, summary


@app.cell
def _(mo, raw, summary):
    columns = ["dataset", "n_nodes", "algorithm", "n_ok", "n_timeout", "n_other_failure",
               "runtime_seconds_mean", "runtime_seconds_sd", "node_visits_mean", "label_updates_mean",
               "n_predicted_clusters_mean"]
    mo.vstack([
        mo.md(f"## Kết quả đã đo\n\n**{(raw.status == 'ok').sum()}/{len(raw)}** lượt hoàn thành. "
              "Khoảng biến thiên trong hình là ± một SD mẫu. Ô trống thể hiện chỉ số chưa áp dụng hoặc thiếu mẫu."),
        mo.ui.table(summary[columns].round(5), page_size=12, selection=None, show_column_summaries=False),
    ])
    return


@app.cell
def _(mo, runtime_figure, summary):
    mo.vstack([runtime_figure(summary), runtime_figure(summary, metric="node_visits")])
    return


@app.cell
def _(mo, ratios):
    mo.vstack([
        mo.md("## Tỷ lệ ghép cặp\n\nMỗi tỷ lệ chia thời gian của phương pháp so sánh cho FLPA FIFO "
              "trên cùng đồ thị và seed. Giá trị lớn hơn 1 nghiêng về FIFO."),
        mo.ui.table(ratios[["dataset", "n_nodes", "algorithm", "n_paired_ok", "speedup_mean", "speedup_sd",
                            "ratio_of_paired_means"]].round(4), page_size=9, selection=None, show_column_summaries=False),
    ])
    return


@app.cell
def _(mo, mode, pd, root):
    comparison = root / "results" / "comparison"
    paper_path = comparison / "e1_figure1.csv"
    author_path = comparison / "e1_author_same_graph.csv"
    if mode.value == "main" and paper_path.exists() and author_path.exists():
        paper = pd.read_csv(paper_path)
        paper = paper.loc[paper.n_nodes.ge(10_000), [
            "dataset", "n_nodes", "algorithm", "panel", "mean_seconds_approx", "read_status",
            "runtime_seconds_mean", "runtime_seconds_sd", "relative_deviation_pct",
        ]]
        same_graph = pd.read_csv(author_path)
        view = mo.vstack([
            mo.md("## Đối chiếu với Figure 1 và mã C gốc\n\nĐọc đường vector ở 10.000, 50.000 và 100.000 đỉnh, làm tròn 0,01 giây. "
                  "FLPA nhanh hơn LPA ở 135/150 cặp. Trung bình tỷ lệ vượt 1 ở cả 15 cấu hình. Với `low_resolution`, mốc gốc dưới 0,05 giây nên tỷ lệ phần trăm rất nhạy với sai số làm tròn. Điểm bị cắt (`clipped`) được để trống."),
            mo.ui.table(paper.sort_values('n_nodes', kind='stable').round(4), page_size=12,
                        selection=None, show_column_summaries=False),
            mo.ui.table(same_graph[["dataset", "n_nodes", "algorithm", "n_paired_ok", "runtime_seconds_author_mean",
                                    "runtime_seconds_python_mean", "runtime_relative_deviation_pct"]].round(4),
                        page_size=6, selection=None, show_column_summaries=False),
        ])
    else:
        view = mo.md("Chọn `main` để xem bảng đối chiếu Figure 1 và mã C gốc trên các cấu hình lớn.")
    view
    return


@app.cell
def _(mo, ratios, summary):
    largest = int(summary.n_nodes.max())
    top = ratios[(ratios.n_nodes == largest) & (ratios.algorithm == "lpa")]
    numbers = ", ".join(f"{row.dataset.upper()} **{row.speedup_mean:.2f}×**" for row in top.itertuples())
    mo.md(f"""
    ## Diễn giải và hạn chế

    Ở *n* = {largest:,}, trung bình tỷ lệ LPA/FLPA là {numbers}.
    Đọc thêm số cụm để nhận ra khi Retention-LPA dừng sớm ở một phân hoạch mịn.
    Mỗi lượt kiểm tra maximality của LPA cũng phải đọc láng giềng. Một lượt
    đưa lại đỉnh vào hàng đợi của FLPA có chi phí riêng, thể hiện qua chênh lệch
    giữa lượt đỉnh và thời gian.

    Figure 1 dùng igraph C, 2.000 lần lặp và thêm các họ đồ thị khác. Các con số
    Python chịu ảnh hưởng của chi phí dict, RNG, thứ tự cạnh và phần cứng. Leiden
    có backend C/C++ và tối ưu mục tiêu khác. Kết quả ER và BA không có nhãn thật.

    ## Tái lập

    Sau khi cài `requirements.txt`, chạy phần smoke ngay trong notebook hoặc
    dùng lệnh sau. Đổi `smoke` thành `main` để chạy lại toàn bộ. Giữ kết quả mới
    trong thư mục riêng và kiểm tra bằng `scripts/verify_results.py`.

    ```bash
    python scripts/run_experiment.py configs/e1_runtime.json --profile smoke --output results/local/e1-smoke
    ```
    """)
    return


@app.cell
def _(browser_runtime, mo, mode, pd, root):
    _extra = None
    if mode.value == "main":
        _summary = pd.read_csv(root / "results/robustness/e1/summary.csv")
        _backend = pd.read_csv(root / "results/robustness/e1_10k_backend/summary.csv")
        _extra = mo.vstack([
            mo.md("## Chi phí tại các đỉnh bậc cao\n\nGiữ bậc của từng đỉnh trong đối chứng đổi cạnh. Tỷ trọng quét phiếu đo công việc, còn tỷ trọng tổng bậc là mốc nếu mỗi đỉnh được ghé ngang nhau."),
            mo.ui.table(_summary.round(5), page_size=12, selection=None, show_column_summaries=False),
            mo.md("## Đối chiếu Python và C tại 10.000 đỉnh\n\nHai backend chạy trong cùng phiên, ghép cạnh và seed số. Mỗi backend có RNG riêng."),
            mo.ui.table(_backend.round(5), page_size=12, selection=None, show_column_summaries=False),
        ])
        if browser_runtime:
            _extra = mo.vstack([_extra, mo.md("Để chạy lại thuật toán, mở notebook bằng CPython với các thư viện trong requirements.txt.")])
    _extra
    return


if __name__ == "__main__":
    app.run()
