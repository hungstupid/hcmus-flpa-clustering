# Ma trận rubric HCMUS

Điểm tối đa là điểm của cả nhóm. A1–B3 là ký hiệu dùng trong audit. Cột trước đánh giá trạng thái có thể chứng minh ở `db13da3`. Cột sau phản ánh kết quả kiểm tra ngày 02/12/2026. [Rubric chính thức](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/)

| Tiêu chí | Tối đa | Phạm vi và yêu cầu | File và bằng chứng | Trước → Sau | Việc còn lại |
|---|---:|---|---|---|---|
| A1 · Bối cảnh, động lực, đóng góp | 10 | Track B. Ví dụ thực tế bằng lời riêng. Ít nhất hai tiền nhiệm, gồm ý tưởng, hạn chế và tác động. Phân biệt đóng góp kỹ thuật, lý thuyết và thực nghiệm. | `report/sections/introduction.tex` giải thích mạng cộng tác, quét lại vùng ổn định của LPA, phân mảnh do retention, kết nối của Louvain và cách Leiden tạo động lực cho queue. | PASS → PASS | Bản nhóm đọc soát thuật ngữ. |
| A2 · Phương pháp | 20 | Track B. Ký hiệu, bài toán, pipeline, công thức, vai trò từng bước, kết quả lý thuyết, độ phức tạp thời gian và không gian so với tiền nhiệm. | `report/sections/methods.tex` có mô hình phiếu, thế năng, TikZ, Algorithms 1–3, ví dụ 5 trạng thái queue, bất biến và chi phí theo trace. 480 trường hợp thuật toán/ngẫu nhiên kiểm bằng đếm phiếu độc lập. | PARTIAL → PASS | Rà lại số hình/bảng sau ghép bản nhóm. |
| A3 · Phân tích phê bình | 15 | Track B và nhóm. Ít nhất ba điểm mạnh có bằng chứng, hai hạn chế, giả định dữ liệu và hai hướng mở. | `report/sections/critical_analysis.tex`, `e1_discussion.tex`, `experiments.tex`. Có chứng minh bất biến, bằng chứng chi phí, suy giảm phục hồi ở E3, giả định cạnh vô hướng, seed lồng nhau và FLPA khởi tạo Leiden. | PASS Track B → PASS Track B | TV2 nối thêm kết quả E2/E4 vào phê bình chung. |
| B1 · Cài đặt và so với paper | 20 | Track B tự cài Algorithms 1–3, chạy E1. Phạm vi cốt lõi của nhóm cần ít nhất hai thí nghiệm quan trọng, có so sánh hiệu năng chính và đối chiếu tương đối. Ít nhất ba độ đo phù hợp. | `src/flpa/`, `tests/`, `results/e1/`, `results/author/e1/`, `results/comparison/`. E1 600/600, 150 hash tái sinh, ba họ, Leiden baseline, NMI/ARI/ACC trên SBM, 21 điểm Figure 1 và 54 lượt C. | PARTIAL → PASS Track B · PARTIAL nhóm | TV2 bàn giao E2 Figure 4. |
| B2 · Sai lệch và ablation | 15 | Track B đối chiếu paper và mã tác giả. Thiết kế ít nhất một ablation mới, thay một yếu tố trong mỗi phép đối chiếu. | `results/e3/`, `e3_paired_ci.csv`, `report/sections/experiments.tex`. 90/90, toàn bộ chỉ số xác định tái lập, 24 CI thăm dò. LIFO một cụm 10/10 tại μ = 0,60, cả hai biến thể FIFO 9/10. | PARTIAL → PASS Track B | TV2 bổ sung phân tích sai lệch riêng của E2. |
| B3 · Dataset mới | 15 | Track A. Dùng dataset ngoài paper, mô tả chuẩn hoá, báo độ đo và giới hạn khái quát. | Email-Eu-core được đề xuất và nằm ngoài danh sách thực nghiệm của paper. Bundle và phân tích E4 thuộc TV2. | BLOCKED → BLOCKED nhóm | TV2 cung cấp E4, nguồn SNAP, notebook, bảng, diễn giải. |
| Tracking và chất lượng trình bày | 5 | Chung. Run All marimo theo từng thí nghiệm, link Molab và W&B công khai, README có phân công và mapping, PDF paper, báo cáo IEEE, mã và tái lập. | `README.md`, hai notebook, PDF nháp 8 trang, 5 run offline, link Molab preview mới, clean clone. | PARTIAL → PARTIAL | W&B public, Molab Run All trên Server, E2/E4, PDF nhóm. |

## Điều kiện nộp và cải tiến

- Nhóm nộp một link GitHub công khai trên Moodle, lưu PDF bài báo trong `paper/`, lưu `Report.pdf` ở root. Phần nội dung IEEE dài 10–15 trang, có abstract, năm phần nội dung chính, bài báo gốc và ít nhất năm tài liệu liên quan. Caption, tham chiếu và công thức đánh số. Tiến hành sau tích hợp E2/E4.
- README của nhóm có tên, MSSV, phân công, lệnh cài và bảng notebook → Molab → W&B cùng link project. Dữ liệu lớn, nếu có, dùng nguồn công khai như Hugging Face hoặc Kaggle. E1/E3 sinh graph từ JSON.
- Đăng ký paper và hạn nộp theo giảng viên. Vấn đáp cần giải thích được mã và báo cáo, kể cả phần được AI hỗ trợ. [Chuẩn bị vấn đáp](VIVA_PREPARATION.md)
- Kiểm tra ngẫu nhiên nhiều seed, khoảng tin cậy và audit đối chiếu C nâng chất lượng bằng chứng. Mở rộng thêm panel Figure 1 hoặc dải seed là cải tiến nghiên cứu tùy chọn.

[Bằng chứng và lệnh kiểm](TRACK_B_FINAL_AUDIT.md)
