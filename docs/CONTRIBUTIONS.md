# Phân công và tích hợp E1–E4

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
| Plot | `flpa.plotting.runtime_figure`, `ablation_figure`, `save_figures` | Nhận DataFrame summary theo cột hiện hành. `quality_figure` và `email_quality_figure` dùng cho E2 và E4. |

`Graph.edges()` trả cạnh theo index nội bộ. `topology_sha256()` hash số đỉnh và cạnh canonical theo cùng index. Ánh xạ ID bên ngoài và thứ tự nhãn phải được ghi trong quy trình E4. Khóa ghép cặp là case, graph seed, algorithm seed và graph SHA-256. Giữ trial lỗi trong ledger và để trống metric của lượt lỗi. [Giao thức và schema](EXPERIMENT_PROTOCOL.md)

## File tích hợp và kiểm tra

- TV2 bàn giao cấu hình, notebook, CSV, manifest và hình cho [E2](../results/e2/) và [E4](../results/e4/). [Bảng E2 đối chiếu Figure 4](../results/comparison/e2_figure4.csv)
- TV1 đã chốt [báo cáo IEEE](../Report.pdf) cấp root từ LaTeX tích hợp và kiểm tra quy cách và số trang nội dung.
- README liên kết các notebook và record tracking. Khi đã xác thực, cả nhóm dùng cùng entity và project W&B công khai.

```bash
python -m pytest -q
python scripts/verify_results.py results/e{1,2,3,4} results/author/e1 results/pilot/e{1,2,3,4}
python scripts/compare_results.py --output results/local/comparison
python scripts/compare_results.py --e2 results/e2 --output results/local/comparison
python scripts/ablation_intervals.py --output results/local/comparison/e3_paired_ci.csv
python scripts/report_tables.py
(cd report && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex)
```

Bản tích hợp đã kiểm hai Track. Các đối chứng bổ sung và link Molab chạy main nằm trong README. W&B public cần xác thực. [Nghiệm thu bản tích hợp](RUBRIC_AUDIT.md) · [Biên bản TV1 trước tích hợp](TRACK_B_FINAL_AUDIT.md)
