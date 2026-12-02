# Bàn giao Track B cho Track A

Phân vai theo các phần việc đã bàn giao trên Git. Hưng phụ trách TV1 (Track B) và Phúc phụ trách TV2 (Track A). [Danh sách thành viên](../README.md#phân-công)

| Thành viên | Phạm vi | Bằng chứng |
|---|---|---|
| TV1 · Track B | LPA, Retention-LPA, FLPA và kiểm thử. E1 về thời gian, E3 về hàng đợi. Phương pháp, độ phức tạp và thảo luận E1/E3. | `src/flpa/`, `tests/`, `configs/e1_runtime.json`, `configs/e3_ablation.json`, `results/`, `report/` |
| TV2 · Track A | E2 tái hiện Figure 4 trái. E4 phân tích dữ liệu mới email-Eu-core. | [E2](../results/e2/) · [E4](../results/e4/) · [Pilot D11](TV2_D11.md) |
| Cả nhóm | Hợp nhất báo cáo, đối chiếu README với Molab và W&B, kiểm tra bản nộp và chuẩn bị vấn đáp. | [Đề bài](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/) |

## API sử dụng trực tiếp

| Nhu cầu | API | Hợp đồng đầu vào và đầu ra |
|---|---|---|
| Dữ liệu tổng hợp | `flpa.data.generate_graph(case, graph_seed)`, `flpa.data.sbm(n_nodes, degree, blocks, mu, seed)` | Trả `Dataset(graph, truth)`. Truth SBM theo `graph.node_ids`. `graph_statistics(dataset)` trả thống kê và SHA topology. |
| Đồ thị từ file | Đọc ID và cạnh, gọi `Graph.from_edges(node_ids, edges)` | Giữ thứ tự ID và isolate, gộp cạnh lặp hoặc đối hướng. Loại hoặc xử lý self-loop theo quy tắc E4 trước khi gọi. Với NetworkX vô hướng đơn, có `Graph.from_networkx(graph)`. |
| Phát hiện | `flpa.detect_communities(graph, algorithm, seed, timeout=…, max_visits=…)` | Trả `DetectionResult` gồm nhãn theo thứ tự nội bộ, runtime, status, backend và bộ đếm nếu áp dụng. Với `leiden`, gọi trực tiếp không truyền ngân sách hoặc dùng `run_trial` để giám sát timeout tiến trình con. |
| Kiểm nhãn cuối | `flpa.labels_are_maximal(graph, labels)` | Áp dụng các thuật toán lan truyền nhãn. Với kết quả dừng do ngân sách, kiểm `status` trước khi sử dụng. |
| Chấm phân hoạch | `flpa.metrics.evaluate_partition(graph, labels, truth)` | NMI, ARI, ACC Hungarian, modularity, số cụm. Truyền `None` cho dữ liệu không nhãn. Với dictionary nhãn, tạo `tuple(truth_by_id[node] for node in graph.node_ids)`. |
| Runner | `flpa.experiments.load_plan`, `iter_runs(plan, email_dataset=…)`, `run_trial(graph, truth, algorithm, algorithm_seed, timeout)` | `iter_runs` tạo topology cho từng seed đồ thị tổng hợp. E4 dùng cùng topology đã đọc cho mọi seed. Runner xoay thứ tự thuật toán mỗi lần lặp. |
| Tracking | `flpa.tracking.track_bundle(path, mode, project, entity=…, historical=…)` | Bundle có manifest, `raw.csv`, `summary.csv`, `paired.csv` và hình tiện ích. Bảng trials giữ `run_id` và seed. |
| Plot | `flpa.plotting.runtime_figure`, `ablation_figure`, `save_figures` | Nhận DataFrame summary theo cột hiện hành. Hình E2/E4 dùng trục và nhóm phù hợp với câu hỏi thực nghiệm của TV2. |

`Graph.edges()` trả cạnh theo index nội bộ. `topology_sha256()` hash số đỉnh và cạnh canonical theo cùng index. Ánh xạ ID bên ngoài và thứ tự nhãn phải được ghi trong quy trình E4. Khóa ghép cặp là case, graph seed, algorithm seed và graph SHA-256. Giữ trial lỗi trong ledger và để trống metric của lượt lỗi. [Giao thức và schema](EXPERIMENT_PROTOCOL.md)

## File tích hợp và kiểm tra

- Thêm cấu hình E2/E4 vào `configs/`, notebook riêng vào `notebooks/`, raw/summary/paired/manifest và hình vào `results/e2/` và `results/e4/`. E2 cần bảng NMI so với Figure 4 và sai lệch. E4 cần nguồn, quy tắc chuẩn hoá, thứ tự nhãn, kết quả NMI/ARI/ACC và phân tích.
- Tích hợp LaTeX vào `report/sections/experiments.tex`, cập nhật abstract, kết luận và các đoạn phê bình dựa trên số liệu TV2. Build và xem bản nhóm, rồi đưa `Report.pdf` ở root khi đủ 10–15 trang nội dung.
- Thêm link Molab và W&B cho E2/E4 vào README. Dùng cùng project W&B của nhóm.

```bash
python -m pytest -q
python scripts/verify_results.py results/e1 results/e3 results/author/e1
python scripts/compare_results.py --output results/local/comparison
python scripts/ablation_intervals.py --output results/local/comparison/e3_paired_ci.csv
python scripts/report_tables.py
(cd report && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex)
```

Mã, thí nghiệm và bản nháp TV1 có thể tích hợp ngay. E2, E4 và bản nộp chung chờ TV2. Xác thực W&B và phiên Molab Server là các phụ thuộc bên ngoài. [Biên bản nghiệm thu](TRACK_B_FINAL_AUDIT.md)
