# Ma trận rubric HCMUS sau tích hợp

Điểm tối đa là điểm cả nhóm. Trạng thái đánh giá bằng chứng trong repo và các dịch vụ công bố. [Rubric chính thức](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/)

| Tiêu chí | Tối đa | Yêu cầu và bằng chứng | Trạng thái |
|---|---:|---|---|
| A1 · Bối cảnh, động lực, đóng góp | 10 | Ví dụ mạng cộng tác. Giải thích ý tưởng, hạn chế của LPA, retention, Louvain và động lực từ Leiden. Phân biệt ba loại đóng góp. [Giới thiệu](../report/sections/introduction.tex) | PASS |
| A2 · Phương pháp | 20 | Ký hiệu, quy tắc cập nhật, pipeline TikZ, mã giả Algorithms 1–3, trace queue, bất biến, chi phí và phân tích clique, star, cycle. [Phương pháp](../report/sections/methods.tex) | PASS |
| A3 · Phân tích phê bình | 15 | Điểm mạnh, hạn chế và giả định dữ liệu có dẫn chứng E1–E4. Kiểm chi phí theo bậc với đồ thị giữ nguyên bậc của từng đỉnh. Nêu hướng seed lồng nhau, khởi tạo Leiden và đánh giá chiều cạnh. [Phê bình](../report/sections/critical_analysis.tex) · [Phạm vi kết luận](../report/sections/validity.tex) | PASS |
| B1 · Cài đặt và tái hiện | 20 | Cài đặt độc lập, E1 tái hiện một phần Figure 1 và E2 tái hiện Figure 4 trái. So với paper và C. Đối chứng E2 giữ 10 topology, thay seed và so trực tiếp Python/C tại μ = 0,40. [E1](../results/e1/) · [E2](../results/e2/) | PASS |
| B2 · Sai lệch và ablation | 15 | Sai lệch Figure 1/4 và bản C. E3 ghép topology và căn thứ tự đỉnh ban đầu trong đối chứng FIFO/LIFO. [Đối chiếu](../results/comparison/) · [E3](../results/e3/) | PASS |
| B3 · Dataset mới | 15 | E4 dùng email-Eu-core, chuẩn hoá có SHA, chấm bằng NMI, ARI, ACC và phân tích thành phần cụm và ảnh hưởng của cạnh tương hỗ, mật độ và đỉnh cô lập. [E4](../results/e4/) | PASS |
| Tracking và trình bày | 5 | PDF root có 11 trang nội dung, README có roster và 4 link Molab preview. Notebook chạy cục bộ và tái tổng hợp trên Molab WebAssembly. W&B có 13 run offline sẵn để đồng bộ. | PARTIAL, chờ W&B public |

Bản nộp trên Moodle dùng một link GitHub công khai. Xem [nghiệm thu tích hợp](RUBRIC_AUDIT.md), [lệnh tái lập](REPRODUCIBILITY.md) và [chuẩn bị vấn đáp](VIVA_PREPARATION.md).
