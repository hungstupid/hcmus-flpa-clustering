# Ma trận rubric HCMUS sau tích hợp

Điểm tối đa là điểm cả nhóm. Trạng thái đánh giá bằng chứng trong repo và các dịch vụ công bố. [Rubric chính thức](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/)

| Tiêu chí | Tối đa | Yêu cầu và bằng chứng | Trạng thái |
|---|---:|---|---|
| A1 · Bối cảnh, động lực, đóng góp | 10 | Ví dụ mạng cộng tác. Giải thích ý tưởng, hạn chế của LPA, retention, Louvain và động lực từ Leiden. Phân biệt ba loại đóng góp. [Giới thiệu](../report/sections/introduction.tex) | PASS |
| A2 · Phương pháp | 20 | Ký hiệu, quy tắc cập nhật, pipeline TikZ, mã giả Algorithms 1–3, trace queue, bất biến và chi phí. [Phương pháp](../report/sections/methods.tex) | PASS |
| A3 · Phân tích phê bình | 15 | Điểm mạnh, hạn chế và giả định dữ liệu có dẫn chứng E1–E4. Nêu hướng seed lồng nhau, khởi tạo Leiden và đánh giá chiều cạnh. [Phê bình](../report/sections/critical_analysis.tex) · [Phạm vi kết luận](../report/sections/validity.tex) | PASS |
| B1 · Cài đặt và tái hiện | 20 | Cài đặt độc lập, E1 tái hiện một phần Figure 1 và E2 tái hiện Figure 4 trái. So với paper và C, dùng NMI, ARI, ACC trên dữ liệu có nhãn. [E1](../results/e1/) · [E2](../results/e2/) | PASS |
| B2 · Sai lệch và ablation | 15 | Sai lệch Figure 1/4 và bản C. E3 kiểm lịch FIFO/LIFO và lọc láng giềng với topology ghép cặp. [Đối chiếu](../results/comparison/) · [E3](../results/e3/) | PASS |
| B3 · Dataset mới | 15 | E4 dùng email-Eu-core, chuẩn hoá có SHA, chấm bằng NMI, ARI, ACC và phân tích hạn chế của nhãn phòng ban. [E4](../results/e4/) | PASS |
| Tracking và trình bày | 5 | PDF root có 10 trang nội dung, README có roster và 4 link Molab preview. Notebook chạy cục bộ. W&B có 9 run offline sẵn để đồng bộ. | PARTIAL, chờ W&B public và kiểm Molab Server |

Bản nộp trên Moodle dùng một link GitHub công khai. Xem [nghiệm thu tích hợp](RUBRIC_AUDIT.md), [lệnh tái lập](REPRODUCIBILITY.md) và [chuẩn bị vấn đáp](VIVA_PREPARATION.md).
