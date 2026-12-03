# Ma trận rubric HCMUS sau đợt sửa cuối

Mốc `8a7e4f0` được chấm 93/100 theo bảng điểm của nhóm. Cột tự chấm áp dụng cho bản PR và dựa trên bằng chứng đã kiểm. [Rubric HCMUS](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/)

| Tiêu chí | Tối đa | Mốc cũ | Tự chấm | Yêu cầu và bằng chứng đã kiểm |
|---|---:|---:|---:|---|
| A1 · Bối cảnh, động lực, đóng góp | 10 | 10 | 10 | Giải thích ứng dụng bằng ví dụ email, hạn chế của LPA, retention và Louvain, động lực từ Leiden. Tách ba loại đóng góp. [Giới thiệu](../report/sections/introduction.tex) |
| A2 · Phương pháp | 20 | 19 | 20 | Công thức đa đồ thị và rút gọn về đồ thị đơn. Pipeline, mã giả, bất biến và các trạng thái dừng. Đối chiếu clique, star, cycle theo lượt đỉnh và số mục láng giềng, có kiểm lại cận star. [Phương pháp](../report/sections/methods.tex) |
| A3 · Phân tích phê bình | 15 | 14 | 15 | Ba điểm mạnh của chính FLPA gắn với chứng minh hoặc số liệu. Phân tích gộp cụm, seed và giả định về cạnh, nhãn phòng ban. Hai câu hỏi kiểm được có biến kiểm soát và độ đo. Trích nguồn ý tưởng khởi tạo Leiden. [Phê bình](../report/sections/critical_analysis.tex) |
| B1 · Cài đặt và tái hiện | 20 | 18,5 | 20 | Figure 1 có đủ các mốc trùng, trạng thái đọc và phép đo Python/C cùng phiên ở 10.000 đỉnh. Figure 4 có 32 điểm, thêm ba đối chứng vòng Leiden tại μ = 0,50. Phiên bản paper và chi tiết dừng còn là giới hạn so sánh đã ghi. [E1](../results/comparison/e1_figure1.csv) · [E1 C/Python](../results/robustness/e1_10k_backend/) · [E2 Leiden](../results/robustness/e2_leiden_bounded/) |
| B2 · Sai lệch và ablation | 15 | 14,5 | 15 | Nêu mẫu số và tần suất gộp ở μ = 0,40, phân tích sai lệch cùng topology. E3 ghép topology, seed và thứ tự đầu. Đã tái sinh 30 topology và chạy lại 90 lượt đối chứng. [Độ nhạy E2](../results/robustness/e2/) · [E3](../results/robustness/e3/) |
| B3 · Dataset mới | 15 | 15 | 15 | Kiểm nguồn SNAP từ cache trống và cache có sẵn, tái chạy E4. Phân tích cùng số cạnh, tập đỉnh chấm chung, thành phần cụm, NMI, ARI và ACC Hungarian. [E4](../results/e4/) · [Đối chứng E4](../results/robustness/e4/) |
| Tracking và trình bày | 5 | 2 | 2 | Báo cáo IEEE 10–15 trang nội dung, bốn notebook qua Run All ở hai chế độ CPython và preview/main công khai trên Molab. 17 run đã chuẩn bị offline. Public W&B còn chờ đăng nhập và entity của nhóm, nên giữ nguyên phần điểm này. [Báo cáo](../Report.pdf) · [W&B](REPRODUCIBILITY.md#weights--biases) |
| **Tổng** | **100** | **93** | **97** | Tự chấm theo lần audit trước và bằng chứng phiên này. |

Bản nộp trên Moodle dùng một link GitHub công khai. Xem [nghiệm thu tích hợp](RUBRIC_AUDIT.md) và [chuẩn bị vấn đáp](VIVA_PREPARATION.md).
