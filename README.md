# FLPA — Phát hiện cộng đồng bằng lan truyền nhãn nhanh

Đồ án Khai thác dữ liệu, Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM. Nhóm tái hiện nghiên cứu của Vincent A. Traag và Lovro Šubelj về phát hiện cộng đồng trên đồ thị. [Đề bài và rubric HCMUS](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/)

Bài báo *Large network community detection by fast label propagation*, *Scientific Reports*, 13, 2701 (2023), [DOI 10.1038/s41598-023-29610-z](https://doi.org/10.1038/s41598-023-29610-z). Repo lưu bản PDF nguyên vẹn từ trang của đồng tác giả. Giấy phép CC BY 4.0, © các tác giả 2023. [PDF trong repo](paper/paper.pdf) · [Nguồn PDF](https://lovro.fri.uni-lj.si/papers/flpa.pdf) · [Giấy phép](https://creativecommons.org/licenses/by/4.0/)

[Báo cáo IEEE](Report.pdf) · [Mã LaTeX](report/main.tex) · [Notebook và Molab](#notebook-và-molab) · [Giao thức](docs/EXPERIMENT_PROTOCOL.md) · [Tái lập](docs/REPRODUCIBILITY.md)

## Phân công

| Thành viên | MSSV | Vai trò | Phần việc |
|---|---|---|---|
| Nguyễn Đức Hưng | 24127174 | **TV1 · Track B** | Tự cài LPA, Retention-LPA và FLPA. Kiểm thử điều kiện dừng và maximality, đo E1, làm ablation E3 và viết phương pháp. |
| Trần Thiên Phúc | 24127506 | **TV2 · Track A** | Tái hiện Figure 4 qua E2, kiểm tra dữ liệu email-Eu-core ở E4 và viết phân tích chất lượng. |

Repo gồm hai thực nghiệm tái hiện E1/E2, ablation E3 và đánh giá trên dữ liệu mới E4. [Phân công và tích hợp](docs/CONTRIBUTIONS.md)

## Dữ liệu và mã nguồn

- [Mã Python](src/flpa/) tự cài ba thuật toán lan truyền nhãn. [Kiểm thử](tests/) và [runner](scripts/run_experiment.py) dùng chung [cấu hình](configs/).
- E1–E3 sinh dữ liệu từ seed. E4 tự tải [email-Eu-core từ SNAP](https://snap.stanford.edu/data/email-Eu-core.html), xác minh [SHA-256 của hai file gốc](data/README.md#email-eu-core) rồi tạo đồ thị đơn vô hướng. Nhãn phòng ban chỉ dùng để đánh giá.
- [Kết quả](results/) gồm CSV từng lượt, thống kê, hình và manifest. [Pilot](results/pilot/) và [đối chứng](results/robustness/) được lưu riêng.

### Vai trò của các thư viện

Nhóm cài đặt LPA, Retention-LPA và FLPA trong [algorithms.py](src/flpa/algorithms.py). Ba thuật toán dùng chung biểu diễn đồ thị của nhóm. Với FLPA, mã Python trực tiếp đếm phiếu, xử lý hòa và quản lý hàng đợi.

| Thư viện | Bước sử dụng | Phạm vi |
|---|---|---|
| NumPy, NetworkX | [Sinh đồ thị](src/flpa/data.py) | NumPy dùng để lấy mẫu cạnh SBM. NetworkX sinh đồ thị ER và BA. |
| pandas | [Tổng hợp kết quả](src/flpa/experiments.py) và [notebook](notebooks/) | Đọc CSV, lập bảng từng lượt, ghép cặp theo seed và tính thống kê sau khi chạy. |
| igraph | [Chuẩn bị đối chứng Leiden](src/flpa/baselines.py) | Chuyển đồ thị sang định dạng của Leiden trước khi đo thời gian, giữ nguyên chỉ số đỉnh và đỉnh cô lập. |
| leidenalg | [Chạy đối chứng Leiden](src/flpa/baselines.py) | Tối ưu modularity cho Leiden và khảo sát ảnh hưởng của số vòng lặp. |
| scikit-learn, SciPy | [Đánh giá phân hoạch](src/flpa/metrics.py) và [phân tích E3](scripts/ablation_intervals.py) | scikit-learn tính NMI và ARI. SciPy giải bài toán ghép nhãn cho ACC và cung cấp phân vị Student để tính khoảng tin cậy. |
| Matplotlib, marimo, W&B | [Vẽ hình](src/flpa/plotting.py), [trình bày](notebooks/) và [ghi kết quả](src/flpa/tracking.py) | Matplotlib tạo biểu đồ, marimo hiển thị từng bước thực nghiệm và W&B lưu cấu hình cùng các bảng kết quả. |

Nhóm chỉ dùng [bản C của tác giả](scripts/author_reference/) để đối chiếu trên cùng tập cạnh. Các lượt này được ghi riêng với mã backend tương ứng.

## Chạy nhanh

```bash
git clone https://github.com/hungstupid/hcmus-flpa-clustering.git
cd hcmus-flpa-clustering
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q
python scripts/run_experiment.py configs/e1_runtime.json --profile smoke --output results/local/e1-smoke
python scripts/run_experiment.py configs/e2_quality.json --profile smoke --output results/local/e2-smoke
python scripts/run_experiment.py configs/e3_ablation.json --profile smoke --output results/local/e3-smoke
python scripts/run_experiment.py configs/e4_email_eu_core.json --profile smoke --output results/local/e4-smoke
python scripts/verify_results.py results/local/e1-smoke results/local/e2-smoke results/local/e3-smoke results/local/e4-smoke
```

Dùng các phiên bản thư viện trong `requirements.txt`. `--profile main` dùng 10 lượt mỗi cấu hình, với seed đồ thị cố định ở E4. [Giao thức và định nghĩa metric](docs/EXPERIMENT_PROTOCOL.md) · [Lệnh tái lập, bản C và report](docs/REPRODUCIBILITY.md)

Để đo lại toàn bộ một thực nghiệm, chọn tệp cấu hình tương ứng và thư mục mới. Ví dụ với E3, chạy lệnh sau.

```bash
python scripts/run_experiment.py configs/e3_ablation.json --profile main --output results/local/e3-main
python scripts/verify_results.py --config configs/e3_ablation.json results/local/e3-main
```

## Kết quả

| Thực nghiệm | Phạm vi | Bằng chứng |
|---|---|---|
| E1 | ER, BA, SBM, 5 kích thước đến 100.000 đỉnh và 4 thuật toán | [Raw CSV](results/e1/raw.csv) · [Summary](results/e1/summary.csv) · [Speedup ghép cặp](results/e1/paired.csv) · [Thời gian](results/e1/figures/runtime.pdf) · [Lượt đỉnh](results/e1/figures/work.pdf) |
| E2 | SBM 100.000 đỉnh, 100 khối, 8 mức μ từ 0,1 đến 0,8 | [Raw CSV](results/e2/raw.csv) · [Mean và SD](results/e2/summary.csv) · [Figure 4](results/comparison/e2_figure4.csv) · [Biểu đồ](results/e2/figures/quality.pdf) |
| E3 | SBM 5.000 đỉnh với μ ∈ {0,30, 0,45, 0,60}, FIFO, LIFO và FIFO enqueue-all | [Raw CSV](results/e3/raw.csv) · [Summary](results/e3/summary.csv) · [Chênh lệch ghép cặp](results/e3/paired.csv) · [Biểu đồ](results/e3/figures/ablation.pdf) |
| E4 | email-Eu-core, 1.005 đỉnh, 42 phòng ban, 10 seed thuật toán | [Kiểm tra dữ liệu](results/e4/manifest.json) · [Raw CSV](results/e4/raw.csv) · [Mean và SD](results/e4/summary.csv) · [Biểu đồ](results/e4/figures/email_quality.pdf) |
| Đối chiếu E1 | Đọc xấp xỉ Figure 1 và chạy nhánh C gốc trên cùng các đồ thị | [Bảng Figure 1](results/comparison/e1_figure1.csv) · [Bảng C/Python](results/comparison/e1_author_same_graph.csv) · [Raw C](results/author/e1/raw.csv) |

E1 tái hiện một phần Figure 1 và có 600/600 lượt hoàn thành. FLPA nhanh hơn LPA ở 135/150 cặp. Trung bình tỷ lệ LPA/FLPA vượt 1 ở cả 15 cấu hình. Đối chiếu C có 54/54 lượt hoàn thành. Ở 100.000 đỉnh, trung bình tỷ lệ LPA/FLPA trên cùng cặp seed lần lượt là 1,58× trên ER, 1,30× trên BA và 1,40× trên SBM. Retention-LPA chạy nhanh hơn ở kích thước này, đồng thời tạo khoảng 27.000–31.000 cụm.

E2 hoàn thành 320/320 lượt. NMI trung bình của FLPA là 0,989 tại μ = 0,3, 0,730 tại μ = 0,4 và gần 0 tại μ = 0,5. Bảng đối chiếu Figure 4 lưu 32 điểm NMI và sai lệch.

E3 có 90/90 lượt hoàn thành và qua maximality. Ở μ = 0,60, LIFO chạy lâu gấp 4,82 lần FIFO theo trung bình tỷ lệ ghép cặp và trả một cụm trong 10/10 lượt. FIFO và enqueue-all đều trả một cụm trong 9/10 lượt. Bỏ lọc láng giềng làm tăng lượt xử lý ở cả ba mức μ. [Khoảng tin cậy theo cặp](results/comparison/e3_paired_ci.csv)

E4 hoàn thành 40/40 lượt. FLPA gộp các đỉnh có cạnh ở cả 10 lần và đạt NMI 0,033 với phòng ban. Leiden đạt NMI 0,586 và ARI 0,326 trên cùng đồ thị.

## Kiểm soát và độ nhạy

| Đối chứng | Kết quả | Chi tiết |
|---|---|---|
| E1 · Python và C cùng phiên ở 10.000 đỉnh | Ba họ đồ thị, 10 topology mỗi họ và ba thuật toán, ghép theo SHA topology và seed. | [90 cặp](results/robustness/e1_10k_backend/) · [Figure 1](results/comparison/e1_figure1.csv) |
| E1 · Giữ bậc từng đỉnh khi đổi cạnh | Đỉnh bậc cao chiếm 34,6% tổng bậc, 37,5% lượt đọc phiếu trên BA và 36,7% sau đổi cạnh. | [20 phép đo](results/robustness/e1/) |
| E2 · Cùng 10 topology tại μ = 0,40, hai seed mới | NMI 0,873 với Python và 0,885 với C. Một topology có thể đổi từ gộp cụm sang phục hồi tốt chỉ khi đổi seed. | [40 lượt](results/robustness/e2/) |
| E2 · Điều kiện dừng Leiden tại μ = 0,50 | Cố định modularity, 10 topology và seed. So hai vòng với một và năm vòng, rồi ghi riêng lượt chạy đến vòng không cải thiện. | [Một và hai vòng](results/robustness/e2_leiden_single/) · [Hai và năm vòng](results/robustness/e2_leiden_bounded/) · [Điều kiện dừng âm](results/robustness/e2_leiden_iterations/) |
| E3 · Căn cùng thứ tự đỉnh chờ ban đầu | LIFO căn thứ tự vẫn cho một cụm ở 10/10 lượt tại μ = 0,60 và xử lý 4,43 lần số lượt đỉnh của FIFO. | [90 lượt](results/robustness/e3/) |
| E4 · Cạnh tương hỗ và đối chứng cùng số cạnh | NMI FLPA trên đồ thị tương hỗ là 0,330 trên toàn mạng và 0,084 trên tập đỉnh có cạnh chung. | [120 lượt](results/robustness/e4/) · [Thành phần cụm](results/robustness/e4/composition.csv) |

## Notebook và Molab

Mở `marimo edit notebooks/01_runtime.py` hoặc chọn liên kết dưới đây. `main` kiểm tra và tái tổng hợp CSV lịch sử. Trên CPython, `smoke` chạy cấu hình nhỏ và `full` chạy toàn bộ cấu hình chính trong bộ nhớ. Dùng runner để lưu kết quả mới. WebAssembly hỗ trợ xem và tái tổng hợp dữ liệu đã lưu.

| Thực nghiệm | Notebook | Molab công khai | W&B |
|---|---|---|---|
| E1 | [01_runtime.py](notebooks/01_runtime.py) | [Xem E1](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/cdc138006fedf34056fd90b3868949e4b778b358/notebooks/01_runtime.py) · [Chạy main](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/cdc138006fedf34056fd90b3868949e4b778b358/notebooks/01_runtime.py/wasm) | [e1-main](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/fecc1ae6733b7c99) |
| E2 | [02_quality.py](notebooks/02_quality.py) | [Xem E2](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/cdc138006fedf34056fd90b3868949e4b778b358/notebooks/02_quality.py) · [Chạy main](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/cdc138006fedf34056fd90b3868949e4b778b358/notebooks/02_quality.py/wasm) | [e2-main](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/a89f2938200e611e) |
| E3 | [03_ablation.py](notebooks/03_ablation.py) | [Xem E3](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/cdc138006fedf34056fd90b3868949e4b778b358/notebooks/03_ablation.py) · [Chạy main](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/cdc138006fedf34056fd90b3868949e4b778b358/notebooks/03_ablation.py/wasm) | [e3-main](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/6544cc8094f1e038) |
| E4 | [04_email_eu_core.py](notebooks/04_email_eu_core.py) | [Xem E4](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/cdc138006fedf34056fd90b3868949e4b778b358/notebooks/04_email_eu_core.py) · [Chạy main](https://molab.marimo.io/github/hungstupid/hcmus-flpa-clustering/blob/cdc138006fedf34056fd90b3868949e4b778b358/notebooks/04_email_eu_core.py/wasm) | [e4-main](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/9c34e4fb0c568e7d) |

### Weights & Biases

[Project chung của nhóm](https://wandb.ai/tranthienphuc3306-other/hcmus-flpa-clustering) chứa 17 run nhập từ 1.785 dòng kết quả đã đo. Các run giữ cấu hình, seed, độ đo và trạng thái của từng lượt, gồm 6 lần hết giờ trong đối chứng Leiden.

- E1 · [e1-reference](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/bc310b1f35db0b43) · [e1-main](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/fecc1ae6733b7c99) · [e1-pilot](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/b338276b03a5502c) · [e1-hub_work](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/da5ad9087a83d6f0) · [e1-same_session_10k](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/466c196d6a91b50f)
- E2 · [e2-main](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/a89f2938200e611e) · [e2-pilot](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/ff261a4c39b4efe3) · [e2-seed_sensitivity](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/7342230234950454) · [e2-leiden_bounded](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/52dbc22835491745) · [e2-leiden_iterations](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/6af9db47be11111f) · [e2-leiden_single](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/9173f29345b6c45f)
- E3 · [e3-main](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/6544cc8094f1e038) · [e3-pilot](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/67540bec538d32d5) · [e3_order_control-main](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/6aebe18cea979d61)
- E4 · [e4-main](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/9c34e4fb0c568e7d) · [e4-pilot](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/2d232f87f71e19d7) · [e4-representation](https://forge.coreweave.com/wandb/tranthienphuc3306-other/hcmus-flpa-clustering/runs/e52fc0c37b64d08d)
