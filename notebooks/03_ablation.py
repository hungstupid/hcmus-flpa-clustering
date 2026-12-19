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
app = marimo.App(width="medium", app_title="FLPA · E3 ablation")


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
        workspace = TemporaryDirectory(prefix="flpa-e3-")
        root = Path(workspace.name)
        with ZipFile(BytesIO(payload)) as archive:
            for member in archive.namelist():
                target = root / member
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(member))
    sys.path.insert(0, str(root / "src"))
    from flpa.experiments import iter_runs, load_plan, read_saved_trials, paired_summary, summarize
    from flpa.plotting import ablation_figure

    return ablation_figure, iter_runs, load_plan, read_saved_trials, mo, os, paired_summary, pd, root, summarize, workspace, browser_runtime


@app.cell
def _(mo):
    mo.md(r"""
    # E3 · Hàng đợi và quy tắc đưa lại đỉnh

    Hàng đợi FIFO có lợi gì so với LIFO? Việc lọc láng giềng cùng nhãn có giảm
    số lượt xử lý và duy trì chất lượng trong thực tế không?

    SBM có 100 khối giống nhau về kích thước, bậc kỳ vọng 10, nhiều mức mixing μ.
    Cả ba biến thể dùng cùng seed và cùng biểu diễn. So sánh FIFO và LIFO giữ
    nguyên thứ tự chèn, chỉ đổi đầu lấy đỉnh. Biến thể `flpa_all` giữ FIFO và
    đưa lại mọi láng giềng chưa xếp hàng sau mỗi thay đổi nhãn.
    [Algorithm 3 trong bài báo](https://lovro.fri.uni-lj.si/papers/flpa.pdf#page=9)
    """)
    return


@app.cell
def _(browser_runtime, mo, os, root, workspace):
    # Keep downloaded dependencies available during reactive execution.
    bundle = (type(root)(workspace.name) if workspace else root) / "results" / "e3"
    default = os.environ.get("FLPA_NOTEBOOK_MODE", "main" if (bundle / "raw.csv").is_file() else "smoke")
    choices = ["main"] if browser_runtime else ["main", "smoke", "full"]
    mode = mo.ui.dropdown(choices, value=default if default in choices else choices[0], label="Chế độ")
    mo.vstack([mode, mo.md("`main` đọc 90 lượt đã đo. `smoke` chạy ba biến thể trên một đồ thị 1.000 đỉnh.")])
    return bundle, mode


@app.cell
def _(browser_runtime, mo, mode, plan):
    _run = ("WebAssembly chỉ đọc dữ liệu đã lưu." if browser_runtime else
            "Trên CPython, chọn `full` để đo lại 90 lượt trong bộ nhớ. Có thể mất nhiều thời gian. CSV gốc được giữ nguyên.")
    _seeds = plan["seed_pairs"]
    mo.md(f"""
    **{mode.value}** · {_run}

    Có {len(_seeds)} cặp (seed đồ thị, seed thuật toán), từ `{_seeds[0]}` đến `{_seeds[-1]}`.
    Giới hạn {plan['timeout_seconds']} giây mỗi lượt. Ba lịch đều dùng mã lan truyền nhãn của nhóm.
    Các lượt hết hạn vẫn được đếm và không có điểm chất lượng.
    """)
    return


@app.cell
def _(load_plan, mo, mode, pd, root):
    plan = load_plan(root / "configs" / "e3_ablation.json", "main" if mode.value == "full" else mode.value)
    mo.vstack([
        mo.md(f"## Cấu hình\n\n**{len(plan['cases'])}** case, **{len(plan['seed_pairs'])}** cặp seed/case, "
              f"**{plan['timeout_seconds']} giây/lượt**. So sánh kết quả theo đúng từng cặp seed."),
        mo.ui.table(pd.DataFrame(plan["cases"]), selection=None, show_column_summaries=False),
    ])
    return (plan,)


@app.cell
def _(bundle, iter_runs, mode, paired_summary, pd, plan, read_saved_trials, summarize):
    if mode.value == "main":
        raw = read_saved_trials(bundle, plan)
    else:
        raw = pd.DataFrame(iter_runs(plan))
    summary = summarize(raw)
    pairs = paired_summary(raw)
    return pairs, raw, summary


@app.cell
def _(ablation_figure, mo, raw, summary):
    columns = ["mixing_mu", "algorithm", "n_ok", "completion_rate", "n_final_maximal", "runtime_seconds_mean",
               "node_visits_mean", "label_updates_mean", "nmi_mean", "ari_mean", "acc_mean", "n_predicted_clusters_mean"]
    mo.vstack([
        mo.md(f"## Công việc, chất lượng và hội tụ\n\n**{(raw.status == 'ok').sum()}/{len(raw)}** lượt hoàn thành. "
              "Mỗi nhãn cuối của đỉnh có láng giềng được kiểm tra lại ngoài timer."),
        ablation_figure(summary),
        mo.ui.table(summary[columns].round(4), page_size=9, selection=None, show_column_summaries=False),
    ])
    return


@app.cell
def _(mo, pairs):
    mo.vstack([
        mo.md("## Chênh lệch ghép cặp so với FIFO\n\nTỷ lệ thời gian > 1 nghĩa là biến thể chạy lâu hơn FIFO. "
              "Delta dương ở `node_visits` nghĩa là biến thể xử lý nhiều đỉnh hơn."),
        mo.ui.table(pairs[["mixing_mu", "algorithm", "n_paired_ok", "speedup_mean", "speedup_sd",
                           "node_visits_delta_mean", "nmi_delta_mean", "ari_delta_mean"]].round(4),
                    page_size=6, selection=None, show_column_summaries=False),
    ])
    return


@app.cell
def _(mo, mode, pd, root):
    view = None
    if mode.value == "main":
        ci = pd.read_csv(root / "results/comparison/e3_paired_ci.csv")
        view = mo.vstack([
            mo.md("## Khoảng tin cậy ghép cặp 95%\n\nKhoảng Student t theo từng chỉ số, "
                  "10 cặp và không hiệu chỉnh đa so sánh. Ở μ = 0,60, phần lớn lượt "
                  "trả một cụm nên khoảng cho chất lượng chỉ mang tính thăm dò."),
            mo.ui.table(ci[["mixing_mu", "algorithm", "measure", "mean", "ci95_low", "ci95_high"]].round(4),
                        page_size=8, selection=None, show_column_summaries=False),
        ])
    view
    return


@app.cell
def _(mo, pairs, raw):
    hard = pairs[pairs.mixing_mu == pairs.mixing_mu.max()]
    details = "\n    ".join(
        f"- `{row.algorithm}` có tỷ lệ thời gian **{row.speedup_mean:.2f}×** và ΔNMI **{row.nmi_delta_mean:+.3f}**."
        for row in hard.itertuples()
    )
    hard_trials = raw[raw.mixing_mu == raw.mixing_mu.max()]
    collapsed = ", ".join(
        f"`{variant}` **{part.n_predicted_clusters.eq(1).sum()}/{len(part)}**"
        for variant, part in hard_trials.groupby("algorithm")
    )
    mo.md(f"""
    ## Diễn giải và hạn chế

    Đối chiếu từng biến thể với FIFO ở mức mixing cao nhất trong bảng.

    {details}

    Số lượt trả một cụm ở mức này là {collapsed}.
    Giả thuyết cơ chế: LIFO ưu tiên đỉnh vừa được đưa lại, cho phép nhãn mới lan sâu trước khi
    một số đỉnh trong hoán vị ban đầu được xử lý. FIFO cho đỉnh chờ lâu hơn đi
    trước. Cả hai thứ tự có thể hội tụ đến phân hoạch maximal khác nhau.
    Biến thể enqueue-all cũng có thể thay đổi quỹ đạo khi lấy mẫu lại giữa các nhãn hoà.
    Các con số phụ thuộc vào cấu hình SBM và số cặp seed. NMI cao cần được
    đọc cùng ARI, ACC và số cụm để đánh giá hiện tượng phân mảnh hoặc gộp cụm.

    ## Tái lập

    ```bash
    python scripts/run_experiment.py configs/e3_ablation.json --profile smoke --output results/local/e3-smoke
    ```

    Đổi `smoke` thành `main` để tái đo tất cả μ. Kiểm tra CSV và SHA-256
    bằng `python scripts/verify_results.py results/local/e3-smoke`.
    """)
    return


@app.cell
def _(browser_runtime, mo, mode, pd, root):
    _extra = None
    if mode.value == "main":
        _summary = pd.read_csv(root / "results/robustness/e3/summary.csv")
        _extra = mo.vstack([
            mo.md("## Đối chứng thứ tự đỉnh ban đầu\n\nLIFO căn thứ tự đảo deque lúc khởi tạo để hai lịch có cùng thứ tự đỉnh chờ ban đầu. LIFO vẫn lấy đỉnh vừa đưa lại trước."),
            mo.ui.table(_summary.round(5), page_size=12, selection=None, show_column_summaries=False),
        ])
        if browser_runtime:
            _extra = mo.vstack([_extra, mo.md("Để chạy lại thuật toán, mở notebook bằng CPython với các thư viện trong requirements.txt.")])
    _extra
    return


if __name__ == "__main__":
    app.run()
