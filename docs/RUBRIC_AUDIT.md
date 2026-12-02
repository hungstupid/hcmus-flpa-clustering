# Nghiệm thu E1–E4 và đối chứng

Nghiệm thu lần tích hợp đầu kiểm tra nhánh của Trần Thiên Phúc tại `75ccff754f9caaaf48818f21a8bf15d24b50d1a4`, đã chứa Track B. [PR Track A](https://github.com/hungstupid/hcmus-flpa-clustering/pull/2) · [PR Track B](https://github.com/hungstupid/hcmus-flpa-clustering/pull/1) · [Rubric HCMUS](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/)

| Kiểm tra | Kết quả |
|---|---|
| Cài đặt | Môi trường riêng CPython 3.12.15, `pip check` sạch và **93 tests pass** sau khi bổ sung đối chứng. |
| Dữ liệu đã đo | Verifier chấp nhận chín bundle với tổng **1.275 lượt thành công**, gồm E1 600, E2 320, E3 90, E4 40, C tham chiếu 54 và bốn pilot 171. Các phép đo lịch sử được dùng để báo cáo wall time. Bốn bundle đối chứng thêm 270 lượt, tổng cộng 1.545 hàng bằng chứng. |
| E2 | **80 topology tái sinh khớp SHA-256**. Cả **32 NMI tham chiếu** khớp khi đọc lại toạ độ đường vector của Figure 4. CSV đối chiếu tái tạo khớp số học ở dung sai tuyệt đối `1e-14`. Ba ô SD chỉ khác ở chữ số cuối giữa lần ghi Windows và macOS. |
| E4 | Tải lại hai gzip từ SNAP, xác minh SHA-256 nguồn và audit tiền xử lý. Chạy lại **40/40** lượt và so khớp toàn bộ trường xác định. |
| Smoke | E1 **12/12**, E2 **8/8**, E3 **3/3** và E4 **4/4** qua verifier. |
| Notebook | Đã chạy cả bốn notebook dưới dạng file đứng riêng với `main` và `smoke` trên CPython. Mỗi file xác minh SHA-256 của bundle code và dữ liệu. Bảng Figure 4 được render trong notebook E2. Bốn notebook hiển thị thêm các bảng đối chứng. |
| PDF | [Report.pdf](../Report.pdf) ở root có **11 trang nội dung**, một trang tài liệu tham khảo gồm 12 mục. Bảng tái sinh khớp `report/tables.tex`. Đã build LaTeX và kiểm bố cục, caption và tham chiếu. |
| Molab | Kiểm chế độ WebAssembly trong phiên ẩn danh. E1–E4 tải bundle đã xác minh SHA-256 và tái tổng hợp CSV thành công. Smoke chạy thật trên CPython. |
| W&B | Năm run TV1 và bốn run E2/E4 có bảng trial, summary, paired, manifest và hình ở chế độ offline. Bốn run E2/E4 dựng lại từ CSV đã xác minh ở `results/local/wandb-stage` trong checkout tích hợp. Bốn bundle đối chứng có staging ở `results/local/wandb-robustness`. Cả 13 run sẵn sàng đồng bộ. `wandb login --verify` trả `api_key not configured` và trang cấp khóa yêu cầu đăng nhập. Công bố còn chờ xác thực và entity. |

Lệnh kiểm nghiệm thu nằm trong [hướng dẫn tái lập](REPRODUCIBILITY.md).
Xem [ma trận rubric](RUBRIC_MATRIX.md) và [biên bản Track B trước tích hợp](TRACK_B_FINAL_AUDIT.md) để đối chiếu bằng chứng chi tiết.

## Đối chứng sau chấm thử

| Điểm cần củng cố | Bằng chứng mới |
|---|---|
| A1/A2 | Ví dụ ứng dụng dùng thành phần cụm E4. Phân tích maximality trên clique, star và cycle. Kiểm thêm cận n+1 lượt lấy đỉnh của FLPA FIFO trên 500 lượt chạy star. |
| A3 | 20 phép đo chi phí đếm phiếu trên BA và BA đổi cạnh giữ bậc. Tái chạy khớp raw từng byte. |
| B1 | 40 lượt E2 mới tại μ = 0,40, ghép Python/C trên cùng 10 topology và hai seed thêm mỗi topology. Build lại C đúng commit và chạy lại, khớp cả 40 lượt ở các trường ngoài wall time. |
| B2 | 90 lượt E3 giữ nguyên các topology và kiểm soát thứ tự tương đối của đỉnh chờ ban đầu. Tái sinh 30 đồ thị và replay khớp toàn bộ 90 lượt. |
| B3 | 120 lượt E4, đối chứng số cạnh và chấm trên tập đỉnh có cạnh chung. Chạy lại cả 120 lượt, khớp các trường ngoài wall time. Kết quả hợp hai chiều đã đối chiếu với toàn bộ 40 lượt E4 cũ. Thành phần cụm đọc ở seed định trước 91001. |

[Phương pháp và kết quả đối chứng](../report/sections/robustness.tex) · [Dữ liệu bổ sung](../results/robustness/)
