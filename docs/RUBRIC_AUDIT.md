# Nghiệm thu E1–E4

Bản tích hợp kiểm tra nhánh của Trần Thiên Phúc tại `75ccff754f9caaaf48818f21a8bf15d24b50d1a4`, đã chứa Track B. [PR Track A](https://github.com/hungstupid/hcmus-flpa-clustering/pull/2) · [PR Track B](https://github.com/hungstupid/hcmus-flpa-clustering/pull/1) · [Rubric HCMUS](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/)

| Kiểm tra | Kết quả |
|---|---|
| Cài đặt | Môi trường riêng CPython 3.12.15, `pip check` sạch và **79 tests pass**. |
| Dữ liệu đã đo | Verifier chấp nhận chín bundle với tổng **1.275 lượt thành công**, gồm E1 600, E2 320, E3 90, E4 40, C tham chiếu 54 và bốn pilot 171. Các phép đo lịch sử được dùng để báo cáo wall time. |
| E2 | **80 topology tái sinh khớp SHA-256**. Cả **32 NMI tham chiếu** khớp khi đọc lại toạ độ đường vector của Figure 4. CSV đối chiếu tái tạo khớp số học ở dung sai tuyệt đối `1e-14`. Ba ô SD chỉ khác ở chữ số cuối giữa lần ghi Windows và macOS. |
| E4 | Tải lại hai gzip từ SNAP, xác minh SHA-256 nguồn và audit tiền xử lý. Chạy lại **40/40** lượt và so khớp toàn bộ trường xác định. |
| Smoke | E1 **12/12**, E2 **8/8**, E3 **3/3** và E4 **4/4** qua verifier. |
| Notebook | Cả bốn notebook chạy đến cuối với `main` và `smoke`. E2/E4 có thêm cơ chế tải repo theo SHA khi mở file riêng và đã kiểm tra cả hai chế độ trên file đứng riêng. Bảng Figure 4 được render trong notebook E2. |
| PDF | [Report.pdf](../Report.pdf) ở root có **10 trang nội dung**, một trang tài liệu tham khảo gồm 12 mục. Bảng tái sinh khớp `report/tables.tex`. Đã build LaTeX và kiểm bố cục, caption và tham chiếu. |
| Molab | Kiểm code và snapshot E1–E4 ở chế độ preview ẩn danh. Thực thi Server cần xác thực. |
| W&B | Năm run TV1 và bốn run E2/E4 có bảng trial, summary, paired, manifest và hình ở chế độ offline. Bốn run E2/E4 dựng lại từ CSV đã xác minh ở `results/local/wandb-stage` trong checkout tích hợp. Công bố còn chờ xác thực và entity. |

Lệnh kiểm nghiệm thu nằm trong [hướng dẫn tái lập](REPRODUCIBILITY.md).
Xem [ma trận rubric](RUBRIC_MATRIX.md) và [biên bản Track B trước tích hợp](TRACK_B_FINAL_AUDIT.md) để đối chiếu bằng chứng chi tiết.
