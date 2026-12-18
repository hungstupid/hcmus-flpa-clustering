# Tái lập trên clean clone

## Môi trường

Dùng các phiên bản thư viện trong `requirements.txt`. Benchmark TV1 dùng Python 3.12.15 trên macOS. Benchmark TV2 dùng Python 3.11.7 trên Windows. Venv, file W&B và cache dữ liệu nằm ngoài Git. Có thể chạy tests, đo số liệu, thực thi notebook và build báo cáo cục bộ.

```bash
git clone https://github.com/hungstupid/hcmus-flpa-clustering.git
cd hcmus-flpa-clustering
# Khi kiểm tra PR 3 trước khi hợp nhất
git fetch origin pull/3/head && git switch --detach FETCH_HEAD
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q
```

Trên môi trường hạn chế ghi cache, đặt `XDG_CACHE_HOME`, `XDG_CONFIG_HOME` và `MPLCONFIGDIR` tới thư mục tạm có quyền ghi. `marimo export html` khởi chạy kernel local, có thể cần cấp quyền loopback.

## Smoke và benchmark

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python scripts/run_experiment.py configs/e1_runtime.json --profile smoke --output results/local/e1-smoke
python scripts/run_experiment.py configs/e2_quality.json --profile smoke --output results/local/e2-smoke
python scripts/run_experiment.py configs/e3_ablation.json --profile smoke --output results/local/e3-smoke
python scripts/run_experiment.py configs/e4_email_eu_core.json --profile smoke --output results/local/e4-smoke
python scripts/verify_results.py results/local/e{1,2,3,4}-smoke
python scripts/verify_results.py --config configs/e1_runtime.json --regenerate-graphs results/e1 results/author/e1
python scripts/verify_results.py --config configs/e3_ablation.json --regenerate-graphs --replay results/e3
python scripts/verify_results.py results/pilot/e{1,2,3,4}
```

Benchmark chính E2 chạy 320 lượt trên SBM 100.000 đỉnh. E4 chạy 40 lượt trên một đồ thị email-Eu-core. E4 tự tải hai file SNAP khi cache trống. `--email-cache` ở runner và verifier trỏ tới thư mục lưu hai file gốc. CPython từ 3.10 dùng kho CA hệ thống qua truststore, còn Python 3.9 dùng context mặc định của `ssl`. Đặt `FLPA_CA_BUNDLE=/duong/dan/ca.pem` để bổ sung CA trong môi trường có proxy hoặc CA nội bộ. HTTPS luôn xác minh hostname và chuỗi chứng chỉ. Cả lần tải và lần đọc cache đều kiểm SHA-256.

```bash
python scripts/run_experiment.py configs/e1_runtime.json --profile main --output results/local/e1-main
python scripts/run_experiment.py configs/e3_ablation.json --profile main --output results/local/e3-main
python scripts/run_experiment.py configs/e2_quality.json --profile main --output results/local/e2-main
python scripts/run_experiment.py configs/e4_email_eu_core.json --profile main --output results/local/e4-main
python scripts/verify_results.py --config configs/e2_quality.json --regenerate-graphs results/e2
python scripts/verify_results.py --config configs/e4_email_eu_core.json --regenerate-graphs --replay results/e4
python scripts/compare_results.py --e2 results/e2 --output results/local/comparison
```

Mỗi đường dẫn đầu ra cho runner cần là thư mục mới. Đổi profile sang `pilot` hoặc `main` và đổi đường dẫn đầu ra để tăng kích thước. Benchmark chính E1 có 600 lượt trên ba họ, gồm graph 100.000 đỉnh. E3 có 90 lượt và nhẹ hơn. Hash graph, metrics và bộ đếm cần tái lập trong cùng môi trường. Wall time và SD thay đổi theo máy, nhiệt và tải nền. Cùng thuật toán, dùng một seed cho nhiều graph giữ cặp so sánh giữa họ. Để ước lượng phương sai theo từng nguồn ngẫu nhiên cần thiết kế lồng nhau.

### Đối chiếu C của tác giả

Dùng CMake, compiler C/C++, Bison và Flex. Các tuỳ chọn của bản legacy tắt GraphML và GLPK vì bài này chỉ gọi label propagation. Cho phép warning từ header C cũ trên compiler mới. Mã nguồn tác giả ở ngoài repo đồ án.

```bash
export CMAKE_POLICY_VERSION_MINIMUM=3.5  # CMake 4 và bản igraph cũ
reference_dir=$(mktemp -d)
git clone --branch flpa https://github.com/vtraag/igraph.git "$reference_dir/igraph"
git -C "$reference_dir/igraph" checkout b89649877e15a2a4d3ca199c9190fe3dc181c643
cmake -S "$reference_dir/igraph" -B "$reference_dir/build" \
  -DCMAKE_BUILD_TYPE=Release -DIGRAPH_WARNINGS_AS_ERRORS=OFF -DBUILD_TESTING=OFF \
  -DIGRAPH_GLPK_SUPPORT=OFF -DIGRAPH_GRAPHML_SUPPORT=OFF -DIGRAPH_USE_INTERNAL_GMP=ON \
  -DIGRAPH_USE_INTERNAL_ARPACK=ON -DIGRAPH_USE_INTERNAL_BLAS=ON -DIGRAPH_USE_INTERNAL_LAPACK=ON
cmake --build "$reference_dir/build" --parallel 4
cmake --install "$reference_dir/build" --prefix "$reference_dir/prefix"
cmake -S scripts/author_reference -B "$reference_dir/cli" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$reference_dir/prefix"
cmake --build "$reference_dir/cli"
python scripts/run_experiment.py configs/e1_runtime.json --profile reference \
  --author-reference "$reference_dir/cli/flpa-author-reference" --output results/local/author-e1
python scripts/verify_results.py results/local/author-e1
python scripts/compare_results.py --reference results/local/author-e1 --output results/local/comparison
```

Các dòng đối chiếu dùng những topology và seed đầu cùng E1. Clone nhánh đầy đủ để CMake xác định phiên bản qua lịch sử tag. Wrapper kiểm phiên bản git nhúng trong thư viện. Phương pháp đọc Figure 1 nằm trong [data/README.md](../data/README.md).

## Đối chứng và độ nhạy

Các đối chứng ghi vào `results/robustness/` và giữ riêng các lần đo gốc. Chạy lại vào thư mục mới. Dùng binary igraph C đã build ở phần trên cho E2.

```bash
python scripts/e1_hub_work.py --output results/local/e1-hub-work
python scripts/controlled_pairs.py configs/e1_paired_10k.json --author-reference "$reference_dir/cli/flpa-author-reference" --output results/local/e1-paired-10k
python scripts/controlled_pairs.py configs/e2_leiden_iterations.json --output results/local/e2-leiden-iterations
python scripts/controlled_pairs.py configs/e2_leiden_bounded.json --output results/local/e2-leiden-bounded
python scripts/controlled_pairs.py configs/e2_leiden_single.json --output results/local/e2-leiden-single
python scripts/verify_robustness.py
python scripts/e2_seed_sensitivity.py --author-reference "$reference_dir/cli/flpa-author-reference" --output results/local/e2-seed-sensitivity
python scripts/run_experiment.py configs/e3_order_control.json --profile main --output results/local/e3-order-control
python scripts/verify_results.py --config configs/e3_order_control.json --regenerate-graphs --replay results/local/e3-order-control
python scripts/e4_representation.py --output results/local/e4-representation
```

E1 lấy cùng 10 topology BA lịch sử và giữ nguyên bậc từng đỉnh khi đổi cạnh. E2 dùng hai seed mới trên mỗi topology tại μ = 0,40, với Python và C. Các cấu hình Leiden tại μ = 0,50 giữ singleton, modularity, topology và seed, chỉ thay số vòng. `-1` dừng ở vòng không cải thiện và vẫn chịu giới hạn 90 giây. Đối chứng năm vòng khóa cấu hình trước khi chạy, sau khi thấy nhánh `-1` tiến gần giới hạn. So sánh một vòng được khóa trước khi chạy do API C công bố thực hiện một vòng tối ưu mỗi lần gọi. Figure 4 chưa ghi số lần gọi. Các bundle lưu cả lượt timeout và phép ghép cho các cặp hoàn thành. Thời gian Leiden của đối chứng dùng để theo dõi giới hạn, còn kết luận chính dùng NMI và các độ đo chất lượng. E3 giữ cùng thứ tự tương đối cho các đỉnh chờ từ đầu. Kết luận đối chứng dùng bộ đếm, do các lần đo bổ sung có thể chạy đồng thời. E4 so sánh đồ thị hợp, đồ thị tương hỗ và 10 đồ thị lấy mẫu có số cạnh bằng đồ thị tương hỗ. Cột `active_*` chấm trên cùng tập đỉnh bậc dương trong hai đối chứng của từng cặp. [API Leiden của igraph C](https://github.com/vtraag/igraph/blob/b89649877e15a2a4d3ca199c9190fe3dc181c643/src/community/leiden.c#L986-L1050) · [leidenalg 0.10.2](https://github.com/vtraag/leidenalg/blob/0.10.2/src/leidenalg/functions.py)

## Notebook marimo và Molab

```bash
marimo edit notebooks/01_runtime.py
marimo edit notebooks/02_quality.py
marimo edit notebooks/03_ablation.py
marimo edit notebooks/04_email_eu_core.py
```

Trong editor dùng **Run All**. `main` đọc raw của lần đo đã lưu và tái tổng hợp bảng và hình. Chọn `smoke` để chạy thuật toán từ đầu trên cấu hình nhỏ. Trên CPython, `full` dùng cấu hình chính và chạy trong bộ nhớ. Các bảng đối chiếu lịch sử chỉ hiện ở `main`. Có thể đặt `FLPA_NOTEBOOK_MODE=full` khi export. Dùng runner nếu cần lưu một bundle mới. Kiểm tra chạy tất cả ô ở terminal qua export HTML. `FLPA_NOTEBOOK_MODE=smoke` buộc chạy toàn bộ ô theo chế độ smoke.

```bash
marimo export html notebooks/01_runtime.py -o /tmp/flpa-e1.html
marimo export html notebooks/02_quality.py -o /tmp/flpa-e2.html
marimo export html notebooks/03_ablation.py -o /tmp/flpa-e3.html
marimo export html notebooks/04_email_eu_core.py -o /tmp/flpa-e4.html
FLPA_NOTEBOOK_MODE=smoke marimo export html notebooks/01_runtime.py -o /tmp/flpa-e1-smoke.html
FLPA_NOTEBOOK_MODE=smoke marimo export html notebooks/02_quality.py -o /tmp/flpa-e2-smoke.html
FLPA_NOTEBOOK_MODE=smoke marimo export html notebooks/03_ablation.py -o /tmp/flpa-e3-smoke.html
FLPA_NOTEBOOK_MODE=smoke marimo export html notebooks/04_email_eu_core.py -o /tmp/flpa-e4-smoke.html
```

Molab hiển thị code và output từ snapshot trong `notebooks/__marimo__/session/`.
Để tạo lại snapshot dành cho preview, dùng marimo 0.25.2 trong môi trường
xuất riêng có các dependency tính toán và chạy `marimo export session --force-overwrite --no-sandbox` với từng file.
Khi mở từng file notebook riêng lẻ, ô đầu tải code, config và CSV cần thiết
từ bundle ZIP ghim cả commit GitHub và SHA-256. CPython lưu ZIP theo SHA tại `~/.cache/flpa/notebooks` hoặc đường dẫn `FLPA_NOTEBOOK_CACHE`. Cache trống tải qua HTTPS với cùng quy tắc CA như SNAP. Mỗi lần đọc xác minh ZIP trước khi giải nén. Xoá riêng tệp ZIP hỏng nếu muốn tải lại bản đã ghim. Đã kiểm tra cả bốn notebook ở `main` và
`smoke` trên CPython 3.12. Molab có link preview và link **Chạy main** bằng WebAssembly trong README.
WebAssembly dùng các gói của Pyodide để tái tổng hợp CSV. Chế độ `smoke`
với dependency benchmark ghim phiên bản chạy trên CPython. Với lần cập nhật
bundle, dùng `python scripts/package_notebooks.py`, push bundle, rồi cập nhật
commit và digest trong các notebook trước khi xuất session snapshot. [Tài liệu Molab](https://docs.marimo.io/guides/molab/)

## Weights & Biases

Năm run gốc của TV1 gồm E1/E3 chính, E1/E3 pilot và E1 C. Đã dựng thêm bốn run offline E2/E4 từ CSV đã kiểm để sync cùng project, gồm hai main và hai pilot. Bốn run đối chứng trước có staging ở `results/local/wandb-robustness`. Bốn run của lần audit này có staging ở `results/local/wandb-final-audit`. Các run dựng lại có provenance `historical_csv_import`. Mỗi run có bảng `trials`, `summary`
và `paired`. Bảng trial giữ runtime, metrics, trạng thái, seed, backend
và SHA topology. Artifact giữ manifest, CSV và hình. Giữ nguyên các file
trong `wandb/data/artifacts/staging/` khi đồng bộ.

17 run chứa 1.785 dòng trials, gồm sáu timeout trong đối chứng Leiden. Đối chứng E1 đo số lượt đọc tại đỉnh bậc cao chỉ có bộ đếm công việc. Không suy diễn thời gian cho phép đo này. Trước khi sync, kiểm tra project đích theo ID và tên run, rồi so SHA-256 của raw.csv trong artifact. Năm run ban đầu chưa có hash trong config. Bỏ qua run đã có và đối chiếu nội dung nếu trùng tên. Kiểm tra metadata của từng staging trước khi công khai. Nếu có tên máy, đường dẫn cá nhân hoặc đối số nhạy cảm, giữ bản gốc riêng và chỉ nhập CSV đã xác minh sau khi kiểm tra cấu hình thu thập metadata. Các thư mục staging không nằm trong Git.

Đăng nhập trên máy có run cũ bằng `wandb login` và chọn entity được nhóm
cấp quyền ghi. Điền entity đã chọn vào `WANDB_ENTITY` trước khi chạy.

```bash
: "${WANDB_ENTITY:?Cần đặt entity đã xác nhận}"
wandb sync --entity "$WANDB_ENTITY" --project hcmus-flpa-clustering \
  wandb/offline-run-*-in46iezx wandb/offline-run-*-fyw36tv6 \
  wandb/offline-run-*-gorc0xer wandb/offline-run-*-0oiin4k8 wandb/offline-run-*-ykbd3quh
```

Với bốn bản import E2/E4 và tám bản đối chứng, dùng checkout tích hợp đã
tạo staging. Mỗi staging có thư mục `data` và `cache` riêng.

```bash
for stage in "$PWD/results/local/wandb-"{stage,robustness,final-audit}; do
  WANDB_DATA_DIR="$stage/data" WANDB_CACHE_DIR="$stage/cache" \
    wandb sync --entity "$WANDB_ENTITY" --project hcmus-flpa-clustering "$stage"/wandb/offline-run-* || break
done
```

Nếu bản clone thiếu file offline hoặc artifact staging, xác minh ledger và
import dữ liệu lịch sử. `--historical` ghi rõ nguồn đo cũ trong config.
Lệnh lưu URL được W&B trả về ở thư mục riêng khi online. Dùng một thư mục
mới mỗi lần tạo bản ghi.

```bash
tracking_dir=$(mktemp -d)
for bundle in results/e1 results/e2 results/e3 results/e4 results/author/e1 results/pilot/e{1,2,3,4}; do
  python scripts/verify_results.py "$bundle" || break
  name=${bundle#results/}
  python -m flpa.tracking "$bundle" --historical --mode online --entity "$WANDB_ENTITY" \
    --record "$tracking_dir/${name//\//-}.json" || break
done
```

Chạy thêm vòng lặp dưới đây cho các đối chứng nếu staging chưa có.

```bash
python scripts/verify_robustness.py
for exp in e1 e2 e3 e4 e1_10k_backend e2_leiden_iterations e2_leiden_bounded e2_leiden_single; do
  python -m flpa.tracking "results/robustness/$exp" --historical --mode online --entity "$WANDB_ENTITY" \
    --record "$tracking_dir/$exp-robustness.json" || break
done
```

Có thể dùng `--mode offline` để kiểm staging mà chưa đăng nhập. Trước khi gửi lại, đối chiếu run ID gốc trong project đã xác nhận. Import online kiểm trùng `raw_csv_sha256` trong project đích và dùng ID ổn định cho lần tạo đầu. Giữ nguyên run gốc khi đã có trên project. Sau khi
sync hoặc import, đặt visibility Public trong W&B, mở project và run bằng
phiên chưa đăng nhập, kiểm bảng và artifact, rồi cập nhật README. [Tài liệu W&B Sync](https://docs.wandb.ai/models/ref/cli/wandb-sync)

## Build báo cáo IEEE

Dùng PyMuPDF trong môi trường trích hình riêng. Công cụ chỉ đọc PDF đã ghim SHA, còn bảng report được tái tạo bằng requirements chính.

```bash
uv run --no-project --with pymupdf==2.2 python scripts/digitize_figure1.py --output /tmp/flpa-figure1.csv
cmp data/figure1_reference.csv /tmp/flpa-figure1.csv
uv run --no-project --with pymupdf==2.2 python scripts/digitize_figure4.py --output /tmp/flpa-figure4.csv
cmp data/figure4_left_reference.csv /tmp/flpa-figure4.csv
python scripts/compare_results.py --output results/local/comparison
python scripts/compare_results.py --e2 results/e2 --output results/local/comparison
python scripts/ablation_intervals.py --output results/local/comparison/e3_paired_ci.csv
python - <<'PY_COMPARE'
from pathlib import Path
import pandas as pd

for name in ('e1_figure1', 'e1_author_same_graph', 'e2_figure4', 'e3_paired_ci'):
    filename = f'{name}.csv'
    saved = pd.read_csv(Path('results/comparison') / filename)
    regenerated = pd.read_csv(Path('results/local/comparison') / filename)
    pd.testing.assert_frame_equal(saved, regenerated, check_exact=False, rtol=1e-12, atol=1e-14)
PY_COMPARE
python scripts/report_tables.py
(cd report && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex)
cp report/build/main.pdf Report.pdf
```

TeX Live cần `IEEEtran`, `vntex`, `algpseudocode`, TikZ và BibTeX. Nội dung chính kết thúc ở cột trái trang 13, tài liệu tham khảo bắt đầu ở cột phải. Với CSV tổng hợp sinh lại trên các nền tảng khác nhau, so giá trị số theo dung sai trên để chấp nhận sai khác ở chữ số cuối. Giữ đối chiếu SHA-256 chính xác cho nguồn đã ghim và mọi tệp trong manifest. Khi chạy lại benchmark, tách thời gian đo khỏi các cột xác định.
