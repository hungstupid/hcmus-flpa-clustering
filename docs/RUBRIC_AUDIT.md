# Nghiệm thu E1–E4 và đối chứng

Bản PR xuất phát từ `8a7e4f0`, đã chứa commit Track A `75ccff7` và Track B. **Tự chấm 97/100** theo các khoản trừ của lần chấm trước. Phần tracking/trình bày giữ 2/5 khi còn thiếu W&B công khai. [Ma trận rubric](RUBRIC_MATRIX.md) · [Rubric HCMUS](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/)

| Hạng mục | Cách kiểm và kết quả |
|---|---|
| Cài đặt | Clean clone CPython 3.12.15, `pip check` sạch, 95 bài kiểm thử qua. |
| Kết quả gốc | Verifier chấp nhận chín bundle và 1.275 lượt hoàn thành. E1 600, E2 320, E3 90, E4 40, C tham chiếu 54 và bốn pilot 171. |
| Đối chứng | Kiểm SHA-256 và trạng thái của tám bundle, 510 lượt thử. Tổng cộng 1.785 lượt có bằng chứng, trong đó 6 timeout được giữ trong raw, chỉ tổng hợp ghép cặp các lượt hoàn thành. [Verifier](../scripts/verify_robustness.py) |
| A2/A3 | Công thức đa đồ thị và phép rút gọn, quy ước lượt ghé và đọc láng giềng, giới hạn bảo đảm khi hết lượt hoặc timeout. Cận FIFO trên star đã kiểm thêm với 500 trace. Ba điểm mạnh của FLPA, hai hạn chế gắn E1–E4 và hai câu hỏi nghiên cứu có đối chứng. [Phương pháp](../report/sections/methods.tex) · [Phê bình](../report/sections/critical_analysis.tex) |
| E1 | Tái trích Figure 1 từ đường vector PDF, có điểm 10.000 đỉnh cùng các trạng thái `clipped`, `low_resolution` và `absent_size`. Bảng sai lệch tái tạo từ CSV lượt đo. 180 lượt trong cùng phiên Python/C có 90 cặp trên 30 topology đã đối chiếu với SHA lịch sử. [Điểm hình](../data/figure1_reference.csv) · [Đối chứng 10k](../results/robustness/e1_10k_backend/) |
| E2 | Tái sinh 80 topology và ghép đủ 32 điểm Figure 4. FLPA tại μ = 0,40 có NMI 0,730 với 10 lượt (2 gộp), 0,825 với 30 lượt (3 gộp) và điểm paper khoảng 0,814. Tại μ = 0,50, ba đối chứng Leiden ghép cùng topology và seed. Bản hai vòng khớp NMI lịch sử, một vòng đạt 0,190, năm vòng tăng từ 0,501 lên 0,646, và chế độ không cải thiện có 4 cặp đủ điểm. Giữ lại mọi trạng thái cùng cấu hình đã khóa trước từng phép chạy. [E2](../results/robustness/e2/) · [Báo cáo đối chứng Leiden](../report/sections/e2_quality.tex) |
| E3 | Tái sinh 30 đồ thị và chạy lại toàn bộ 90 lượt căn thứ tự, khớp các trường xác định. Ở μ = 0,60, LIFO căn thứ tự gộp 10/10 và FIFO gộp 9/10 lượt. [E3](../results/robustness/e3/) |
| E4 và TLS | Tải từ cache SNAP trống bằng kho CA hệ thống rồi đọc lại cache, kiểm SHA và chạy lại 40 lượt E4 lịch sử. Chạy lại 120 lượt đối chứng cùng số cạnh, cùng tập đỉnh chấm và so khớp cả NMI, ARI, ACC Hungarian. TLS thử với CA bổ sung và hostname sai bằng máy chủ cục bộ. [E4](../results/robustness/e4/) · [Hướng dẫn TLS](REPRODUCIBILITY.md#smoke-và-benchmark) |
| Smoke và notebook | E1 12/12, E2 8/8, E3 3/3, E4 4/4. Thực thi toàn bộ ô của bốn file đứng riêng ở `main` và `smoke` trên CPython. Kiểm cả tải ZIP trống và đọc cache, cùng preview và `main` WebAssembly trên Molab ở phiên chưa đăng nhập. [Các link Molab](../README.md#kết-quả-và-notebook) |
| Báo cáo | Build IEEE LaTeX, tái sinh bảng từ CSV và kiểm trang, hình, bảng và tham chiếu. Bản PDF đặt ở root có 12 trang nội dung và một trang gồm 13 tài liệu tham khảo. [Report.pdf](../Report.pdf) |
| W&B | 17 run gồm 5 run gốc, 8 staging từ lần trước và 4 bản import theo CSV của lần audit này. Đã kiểm W&B CLI và trang authorize. CLI trả `api_key not configured`, trang cấp khóa yêu cầu đăng nhập, và repo chưa có entity đích được xác nhận. Chờ phiên có quyền ghi và kiểm lại project, run, bảng, artifact dưới quyền xem ẩn danh. [Đồng bộ](REPRODUCIBILITY.md#weights--biases) |

Lệnh tái lập nằm trong [REPRODUCIBILITY.md](REPRODUCIBILITY.md). [Biên bản Track B trước tích hợp](TRACK_B_FINAL_AUDIT.md)
