# Nghiệm thu Track B · 02/12/2026

Biên bản này ghi lần nghiệm thu Track B trước tích hợp. Kết quả đọc lại Figure 1 và nghiệm thu bản hiện tại nằm trong [NGHIỆM THU E1–E4](RUBRIC_AUDIT.md).

Biên bản này ghi trạng thái Track B trước khi tích hợp. Đọc [nghiệm thu E1–E4](RUBRIC_AUDIT.md) để xem trạng thái hiện tại.

**CONDITIONALLY READY FOR INTEGRATION.** Mã, dữ liệu E1/E3, notebook cục bộ
và bản nháp IEEE có thể tích hợp. Chưa nghiệm thu công bố W&B và thực thi
Run All trên Molab Server. E2, E4 và bản nộp cấp nhóm thuộc đợt tích hợp TV2.

## Nguồn và phạm vi

- Đọc toàn bộ đề bài, phần triển khai, chất lượng sản phẩm, quy tắc đăng ký, nộp Moodle và vấn đáp. Đối chiếu trực tiếp Algorithms 1–3, lập luận maximality, Methods và Figure 1 trong paper với mã và số liệu. [Đề bài HCMUS](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/) · [Paper Scientific Reports](https://www.nature.com/articles/s41598-023-29610-z)
- Mốc trước audit là `db13da3`. Mã E1/E3 lịch sử được manifest ghi tại `8d5bbb93c97fb69821c23876981a921c4ec6b6f7`. Hai main, pilot và C reference giữ nguyên raw, summary, paired, hình và manifest. Chỉ sinh thêm bảng CI E3, báo cáo và snapshot notebook.
- Cài đặt Python dùng đồ thị đơn vô hướng và giữ isolate, trong khi paper phát biểu với đa đồ thị. Hướng, trọng số và quy tắc chuẩn hoá của dữ liệu thật phải được trình bày ở E4. [Bàn giao API](CONTRIBUTIONS.md)

## Vấn đề phát hiện và cách xử lý

| Vấn đề | Sửa và bằng chứng |
|---|---|
| Verifier tin các cột nhận dạng gián tiếp qua run ID, có thể bỏ qua seed trong CSV bị sửa. Kiểm checksum chỉ duyệt các mục có sẵn và dùng `assert`. | Xác thực từng trường theo kế hoạch, thuật toán theo vị trí luân phiên, ba checksum cốt lõi, consistency của metadata topo, thời gian, điểm và bộ đếm. Thêm regression test sửa seed rồi ghi checksum hợp lệ. |
| `evaluate_partition` coi truth rỗng là vô nhãn kể cả khi đồ thị có đỉnh. | Kiểm chiều dài mọi truth được cung cấp. Giữ `None` cho trường hợp vô nhãn và hỗ trợ phân hoạch rỗng. Thêm regression test. |
| Bảng đối chiếu Figure 1 dùng inner join có thể bỏ âm thầm điểm paper thiếu lượt đối ứng. | Giữ mọi điểm paper và báo lỗi nếu thiếu kết quả hoặc thời gian tham chiếu dương. Ba bảng tái sinh khớp dữ liệu đã commit. |
| E3 nêu LIFO 10/10 một cụm nhưng trung bình số cụm che đi 9/10 lượt một cụm ở cả FIFO và enqueue-all. | Báo tần suất và hai ngoại lệ, thêm 24 khoảng tin cậy dựa trên cặp và giới hạn suy luận. |
| Báo cáo chưa hiện trạng thái queue từng bước và chưa nói rõ hệ quả có điều kiện của bất biến. | Thêm trace đường ba đỉnh, phân biệt maximality khi dừng, cận cho số đổi nhãn của retention và tối ưu cục bộ theo một đỉnh. |
| Notebook đứng riêng thiếu `src/`, config và CSV. Trạng thái Molab cũ đánh đồng preview với thực thi. | Nếu thiếu checkout, tải tài nguyên từ SHA GitHub cố định. Kiểm riêng chế độ `main` và `smoke` với file notebook đứng riêng. Xuất snapshot mới, xác minh preview ẩn danh và ghi riêng trạng thái Server. |
| Bảng marimo gọi thống kê cột trong editor và lỗi vì thiếu PyArrow. Export HTML tĩnh che lỗi callback này. | Tắt thống kê cột của widget, giữ bảng kết quả, hiển thị theo trang và CSV đã tổng hợp. |
| Chạy tracking từ CSV cũ có thể ghi đè `tracking.json` và thiếu metadata nguồn lịch sử. | Thêm `--historical`, `--entity`, `--record` và SHA raw. File record mới dùng đường dẫn riêng. Kiểm import offline. |

## Nghiệm thu thuật toán

| Kiểm | Kết quả |
|---|---|
| Algorithm 1 · LPA | Nhãn riêng, shuffle mỗi sweep, cập nhật bất đồng bộ, chọn đều nhãn cực đại kể cả nhãn hiện tại, hậu kiểm maximality với dừng sớm khi gặp đỉnh vi phạm. Bỏ sweep ở đồ thị không cạnh vì trạng thái đầu đã maximal. |
| Algorithm 2 · Retention | Giữ nhãn hiện có khi hoà và chỉ dừng bình thường sau một sweep không đổi. Với đồ thị đơn không loop, mỗi thay đổi tăng số cạnh đồng nhãn ít nhất một. Có tối đa *m* lần đổi trước khi một sweep ổn định hoàn tất. |
| Algorithm 3 · FLPA | Khởi tạo FIFO với một hoán vị. Cờ membership ngăn bản ghi trùng. Sau khi đổi nhãn, thêm các láng giềng chưa chờ có nhãn khác. Hàng đợi rỗng bảo đảm mọi nhãn bậc dương maximal. Isolate giữ nhãn riêng. |
| Bất biến và giới hạn | Chứng minh tại ranh giới giữa các lượt. Nếu láng giềng ở ngoài queue đã mang nhãn mới, phiếu của nhãn đó tăng và các đối thủ giữ nguyên hoặc giảm. Cận này nói về đầu ra khi dừng bình thường. Tie update có thể giữ nguyên thế năng, nên lập luận chưa cho cận dừng tổng quát hoặc cận thời gian tuyến tính của LPA/FLPA. |
| Kiểm thử | 480 ca ngẫu nhiên với 5 biến thể, 12 đồ thị và 8 seed. Đếm phiếu độc lập và kiểm `update_visits = n_nodes + requeues` cho queue. Ca xác định kiểm clique, star, path, cycle, isolate, disconnected, empty, tie, cờ queue, tái lập, timeout và visit limit. |
| Metrics và leakage | Ground truth nằm riêng trong `Dataset` và chỉ đi vào khâu chấm điểm. Tests kiểm hoán vị nhãn, ARI âm, Hungarian chữ nhật, mô hình null modularity, đồ thị không cạnh và alignment. Leiden dùng topology và seed. |

## E1 · Figure 1 và mã C

600/600 lượt qua verifier, gồm 450 LPA/Retention/FLPA đạt maximality và 150 lượt Leiden.
15 cấu hình × 10 cặp × 4 thuật toán, 600 run ID riêng. Tái sinh 150 topology
trùng SHA-256, thống kê cạnh, isolate và μ thực. 54/54 lượt C ghép được
với Python theo đúng case, graph seed, algorithm seed và SHA. 18 topology
tham chiếu được tái sinh. Build lại bản C từ commit ghim, chạy profile reference đủ 54/54 và xác minh mọi cột xác định trùng lần đo lịch sử. Hai pilot có 72/72 và 27/27 lượt thành công.

| Họ ở 100.000 đỉnh | LPA mean ± SD (s) | FLPA mean ± SD (s) | Mean tỷ lệ ghép cặp LPA/FLPA ± SD | Tỷ số hai mean |
|---|---:|---:|---:|---:|
| ER | 10,190 ± 4,980 | 6,435 ± 0,765 | 1,578 ± 0,686 | 1,584 |
| BA | 6,679 ± 2,780 | 5,223 ± 1,672 | 1,297 ± 0,344 | 1,279 |
| SBM | 23,648 ± 13,024 | 16,394 ± 4,953 | 1,405 ± 0,543 | 1,442 |

Tái tổng hợp độc lập bằng `csv` và `statistics` của Python khớp mean, SD mẫu,
tỷ lệ ghép, tỷ số hai mean, metrics và work counters của năm bundle. Trên SBM
100.000 đỉnh, FLPA giảm mean lượt đỉnh từ 4,32 xuống 3,28 triệu nhưng tăng mean
lượt đọc mục láng giềng từ 43,19 lên 44,95 triệu. Giữ cả hai bộ đếm để lý giải
chi phí theo bậc và lượt quét lại. ER/BA thiếu truth. SBM có NMI, ARI và ACC.

E1 là tái hiện một phần. Figure 1 dùng bậc đích 10, lưới 10.000–100.000
đỉnh, 5 họ, 4 thuật toán, thêm SBM μ = 0,1/0,3 và sweep μ. E1 dùng ER,
BA, SBM μ = 0,60 với 100 khối, năm kích thước, ba mốc trùng paper. 21
giá trị paper được kiểm theo marker và trục giây. SBM 100.000 dùng panel
sweep μ tại 0,60, nơi LPA và FLPA xấp xỉ 5,80 s và 2,70 s. Độ phân giải
đọc khoảng ±0,05 s, đặc biệt quan trọng khi thời gian tham chiếu nhỏ.
[Điểm số hoá](../data/figure1_reference.csv) · [So sánh Figure 1](../results/comparison/e1_figure1.csv)

Bài báo dùng igraph C và Dell PowerEdge M620 với Xeon E5-2697, 2.000 lượt.
Dữ liệu hiện tại đo trên Apple M1, 8 GiB, Python 3.12.15, 10 cặp cho mỗi
case. Bản C gốc trên cùng máy và topology cho tỷ số mean LPA/FLPA ở
100.000 đỉnh là 1,98, 2,50, 2,39 theo ER, BA, SBM. Tỷ số mean runtime
FLPA Python/C tương ứng là 4,49, 12,93, 18,06 trên ba cặp. So sánh
ghép cấu trúc nhưng chưa cô lập được phiên bản RNG, thứ tự cạnh,
chi phí bộ đếm, compiler, cửa sổ đo hay ngôn ngữ. Leiden C/C++ là
baseline modularity, độ phân giải 1, hai vòng, với chuyển đổi đồ thị ngoài
timer. [Giao thức](EXPERIMENT_PROTOCOL.md) · [So sánh C](../results/comparison/e1_author_same_graph.csv)

## E3 · Thiết kế và giới hạn suy luận

90/90 lượt thành công, 90/90 maximal. 30 topology tái sinh, 60 cặp biến thể
với FIFO, ba mức μ và 10 seed mỗi case. Chạy lại đủ 90 lượt, các cột
xác định khớp raw trong sai số số thực. Thay đầu lấy đỉnh cho LIFO, hoặc
bỏ lọc nhãn cho enqueue-all, giữ graph, seed, đồng hồ, dừng và metrics.
LIFO đọc đầu còn lại của hoán vị ban đầu, và thứ tự RNG phân kỳ sau đó.

| μ | LIFO/FIFO mean (CI 95%) | Enqueue-all/FIFO mean (CI 95%) | Số lượt một cụm FIFO / LIFO / enqueue-all |
|---|---:|---:|---:|
| 0,30 | 2,45 (2,35–2,56) | 1,12 (1,10–1,15) | 0 / 0 / 0 |
| 0,45 | 4,34 (4,17–4,50) | 1,05 (1,02–1,09) | 0 / 0 / 0 |
| 0,60 | 4,82 (4,17–5,47) | 1,19 (1,05–1,33) | 9 / 10 / 9 |

Ở μ = 0,60, FIFO có một ngoại lệ 115 cụm với seed `41004/51004` và
enqueue-all một ngoại lệ 125 cụm với seed `41009/51009`. Tất cả lượt
LIFO có NMI = ARI = 0 và ACC = 0,01. Mean ΔNMI LIFO − FIFO là −0,073,
CI [−0,239, 0,092]. Enqueue-all tăng số lượt xử lý trung bình ở mọi μ.
LIFO ưu tiên phần việc vừa phát sinh là một giả thuyết cơ chế, cần trace
động và kiểm soát hướng đọc hoán vị để kiểm chứng.

Khoảng Student t theo cặp trên mean các tỷ lệ và chênh lệch NMI/ARI/ACC
dùng SD mẫu và mẫu số căn bậc hai của số cặp. Chúng giả định các cặp
độc lập và mean đủ gần chuẩn. Mười cặp, vài ngoại lệ cùng nhiều phép
so sánh khiến CI chất lượng ở μ = 0,60 chỉ phù hợp diễn giải thăm dò.
[Raw E3](../results/e3/raw.csv) · [24 khoảng 95%](../results/comparison/e3_paired_ci.csv)

## Kiểm tra và lệnh nghiệm thu

Clean clone từ GitHub tại `ad3914b4b3bfb789373851f44ba0c35613525c6a`,
venv mới CPython 3.12.15, macOS arm64. Dùng các phiên bản trong
`requirements.txt`, một luồng BLAS/OpenMP. Cảnh báo pytest đến từ
Matplotlib/pyparsing và docstring của leidenalg. Trước lệnh reference, build
binary C theo hướng dẫn với `reference_dir`. [Hướng dẫn build](REPRODUCIBILITY.md#đối-chiếu-c-của-tác-giả)

```bash
python -m pip check
python -m pytest -q
python scripts/run_experiment.py configs/e1_runtime.json --profile smoke --output results/local/e1-smoke
python scripts/run_experiment.py configs/e3_ablation.json --profile smoke --output results/local/e3-smoke
python scripts/verify_results.py results/local/e1-smoke results/local/e3-smoke
python scripts/verify_results.py --config configs/e1_runtime.json --regenerate-graphs results/e1 results/author/e1
python scripts/verify_results.py --config configs/e3_ablation.json --regenerate-graphs --replay results/e3
python scripts/verify_results.py results/pilot/e1 results/pilot/e3
python scripts/run_experiment.py configs/e1_runtime.json --profile reference --author-reference "$reference_dir/cli/flpa-author-reference" --output results/local/author-e1
python scripts/verify_results.py --config configs/e1_runtime.json results/local/author-e1
python scripts/compare_results.py --output results/local/comparison
python scripts/ablation_intervals.py --output results/local/comparison/e3_paired_ci.csv
python scripts/report_tables.py
marimo export html notebooks/01_runtime.py -o /tmp/flpa-e1.html
marimo export html notebooks/03_ablation.py -o /tmp/flpa-e3.html
FLPA_NOTEBOOK_MODE=smoke marimo export html notebooks/01_runtime.py -o /tmp/flpa-e1-smoke.html
FLPA_NOTEBOOK_MODE=smoke marimo export html notebooks/03_ablation.py -o /tmp/flpa-e3-smoke.html
(cd report && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex)
```

- `pip check` không báo dependency hỏng. Pytest **77 passed**. E1 smoke **12/12** và E3 smoke **3/3** qua verifier. Cả 12 lượt E1 smoke trùng hash, số cụm, metrics và counters của các lượt E1 main tương ứng. Runtime và thời gian chuẩn bị được loại khỏi đối chiếu xác định.
- Ba bảng đối chiếu `e1_figure1.csv`, `e1_author_same_graph.csv`, `e3_paired_ci.csv` và `report/tables.tex` tái tạo khớp từng byte. Git tree của clean clone sạch sau suite. Cả bốn lần export notebook và cả bốn lần chạy từ file đứng riêng đều thành công. Sau sửa callback bảng, đã chạy lại test suite và bốn export từ clean clone `5da52fb`.
- PDF IEEE nháp **8 trang** gồm 12 mục tài liệu. Render và xem từng trang, kiểm hai cột, dấu tiếng Việt, công thức, caption, tham chiếu và hình/bảng. PDF paper gốc 11 trang, SHA-256 `da7f79cbe958d456d14c2817ddd420fbdcb02f54fe672d0be7c133ba646865ad`.
- Kiểm mẫu secret trên file tracked và file thay đổi, không tìm thấy khớp mẫu. Venv, W&B offline, cache và output chạy thử được Git bỏ qua.

## Công bố và bàn giao

- GitHub public và nhánh `feat/tv1-algorithms-benchmarks`. Commit code và CI `e8fd935`, báo cáo `e040f60`, notebook và snapshot `ad3914b`, sửa bảng tương tác `5da52fb`. [GitHub Track B](https://github.com/hungstupid/hcmus-flpa-clustering/tree/feat/tv1-algorithms-benchmarks)
- Molab Preview hiển thị notebook mới và kết quả 600/600 và 90/90 trong Chrome không đăng nhập. Server yêu cầu đăng nhập. WebAssembly trên cả hai link lỗi nạp dependency vì Pyodide đã nạp NumPy 2.4.3 còn notebook ghim 2.0.2. [Molab E1](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/5da52fb1cd1221963384488a1f81fa83dca5a65a/notebooks/01_runtime.py) · [Molab E3](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/5da52fb1cd1221963384488a1f81fa83dca5a65a/notebooks/03_ablation.py)
- W&B offline có E1 `in46iezx`, E3 `fyw36tv6`, C `gorc0xer`, pilot `0oiin4k8` và `ykbd3quh`. Đã kiểm cả ba bảng cùng 34 tệp trong năm artifact benchmark và staging. Phiên audit thiếu API key và entity đã xác thực. Dùng `wandb login`, entity nhóm và lệnh sync. Đã thử import lịch sử offline cho E1 và E3, với lần lượt 600 và 90 trial. Có thể dựng lại từ CSV nếu di chuyển checkout. [Lệnh sync và import](REPRODUCIBILITY.md#weights--biases)
- TV2 bàn giao E2 Figure 4 và sai lệch, E4 email-Eu-core và phân tích, notebook, W&B và artifact. Nhóm tích hợp abstract, kết luận, báo cáo IEEE 10–15 trang nội dung, `Report.pdf` cấp root và một link GitHub trên Moodle. [Danh sách tích hợp](CONTRIBUTIONS.md)

## Các file đã thay đổi

- Mã và kiểm thử gồm `src/flpa/metrics.py`, `src/flpa/tracking.py`, `scripts/verify_results.py`, `scripts/compare_results.py`, `scripts/ablation_intervals.py`, `tests/test_algorithms.py`, `tests/test_data_metrics.py`, `tests/test_experiments.py`.
- Dữ liệu dẫn xuất gồm `results/comparison/e3_paired_ci.csv`.
- Notebook gồm `notebooks/01_runtime.py`, `notebooks/03_ablation.py` và hai JSON đồng tên trong `notebooks/__marimo__/session/`.
- Báo cáo gồm `report/Report-draft.pdf`, `report/main.tex`, `report/sections/introduction.tex`, `methods.tex`, `e1_discussion.tex`, `experiments.tex`, `conclusion.tex`.
- Tài liệu gồm `README.md`, `data/README.md`, `docs/CONTRIBUTIONS.md`, `docs/EXPERIMENT_PROTOCOL.md`, `docs/REPRODUCIBILITY.md`, `docs/RUBRIC_AUDIT.md`, `docs/RUBRIC_MATRIX.md`, `docs/VIVA_PREPARATION.md` và biên bản này.

## Ước lượng điểm từ bằng chứng hiện tại

Rubric dùng điểm toàn nhóm. Khoảng tự đánh giá ở đây phản ánh bằng chứng
hiện có trước khi ghép TV2. Đây là ước lượng, điểm thực tế do giảng viên chấm.

| Tiêu chí | Tối đa | Khoảng ước lượng | Căn cứ |
|---|---:|---:|---|
| A1 | 10 | 9–10 | Ví dụ, tiền nhiệm, khoảng trống và các đóng góp. |
| A2 | 20 | 18–20 | Ký hiệu, pipeline, mã giả, trace, chứng minh, chi phí và kiểm thử. |
| A3 | 15 | 12–14 | Phê bình có bằng chứng E1/E3, chờ chi tiết E2/E4 cho bản nhóm. |
| B1 | 20 | 11–15 | Cài đặt và tái hiện Figure 1 theo phạm vi E1, chờ tái hiện E2. |
| B2 | 15 | 12–14 | Sai lệch Figure 1 và C, ablation và CI, còn số liệu E2. |
| B3 | 15 | 0 | E4 thuộc TV2. |
| Tracking và trình bày | 5 | 1–2 | Đã xác minh GitHub, bản nháp, marimo cục bộ và Molab preview. Chờ W&B, Server và sản phẩm nhóm. |
| **Tổng** | **100** | **63–75** | [Ma trận trước và sau](RUBRIC_MATRIX.md) |
