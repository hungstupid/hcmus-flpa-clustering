# Kiểm tra rubric Track B

Audit đối chiếu trực tiếp đề bài HCMUS với mã, paper, CSV, báo cáo, notebook và link của nhánh TV1. [Đề bài](https://hcmus-cs-ta.github.io/lab-book/data-mining/projects/clustering-paper/) · [Paper](https://doi.org/10.1038/s41598-023-29610-z) · [Ma trận trước và sau](RUBRIC_MATRIX.md)

| Kiểm tra | Bằng chứng | Trạng thái |
|---|---|---|
| Algorithms 1–3 | Đối chiếu từng điều kiện với `src/flpa/algorithms.py`. Trace đường ba đỉnh và 480 ca ngẫu nhiên kiểm maximality, queue, isolate và tái lập. Tests có budget, chuẩn hoá, Leiden và metrics. | PASS |
| E1 | 600/600, 150 topology tái sinh, 21 điểm Figure 1 đọc lại theo panel và đơn vị, 54/54 lượt C ghép cạnh và seed. Build lại và replay C khớp toàn bộ cột xác định. Tái hiện một phần Figure 1. | PASS phạm vi E1 |
| E3 | 90/90 và maximality cả 90. Chạy lại đủ 90 lượt và đối chiếu toàn bộ cột xác định. Số cụm ở μ = 0,60 và CI được tính từ raw CSV. | PASS |
| Kết quả và tái lập | `pip check`, pytest, smoke, hash manifest, tái tổng hợp, tái tạo ba CSV so sánh và bảng LaTeX. [Lệnh](REPRODUCIBILITY.md) | PASS trên Python 3.12.15 |
| Notebook marimo | Hai notebook × hai chế độ export thành công từ clean clone. Bản chỉ gồm file notebook tải được dependency ghim SHA và chạy cả hai chế độ cục bộ. | PASS cục bộ |
| Molab | E1/E3 hiển thị source và snapshot công khai của commit notebook mới. WebAssembly xung đột pin NumPy. Molab Server yêu cầu đăng nhập để thực thi Run All. | PARTIAL |
| Tracking W&B | 5 run offline có đủ record, bảng và artifact staged. Import lịch sử có provenance và SHA raw. URL offline là null. | PASS offline · BLOCKED public |
| PDF IEEE | Draft TV1 được build bằng latexmk và kiểm tra từng trang. Có 12 tham khảo, số phương trình, caption và liên kết tham chiếu. Bản nhóm cần E2/E4 và kiểm yêu cầu 10–15 trang nội dung. | PASS bản nháp · BLOCKED bản nhóm |
| GitHub và bài báo gốc | Repo công khai. PDF paper có DOI đúng, 11 trang và SHA-256 ghi trong biên bản. README có thành viên, MSSV và cài đặt. | PASS Track B |
| E2/E4 và nộp Moodle | Điều kiện chung cần thí nghiệm thứ hai, dữ liệu mới, nhóm tích hợp báo cáo và link. | BLOCKED nhóm |

Biên bản nghiệm thu ghi phương pháp kiểm chứng, chỉ số, hạn chế và phạm vi chấm điểm. [Track B Final Audit](TRACK_B_FINAL_AUDIT.md)
