# Điểm đối chiếu Figure 1

`figure1_reference.csv` ghi thời gian trung bình ước lượng bằng cách đọc marker hoặc điểm giao giữa đường trung bình và error bar ở Figure 1, trang in 5. Dùng PDF 360 DPI, nội suy tuyến tính theo trục tung rồi làm tròn 0,05 giây. Nên đọc chênh lệch nhỏ trên cùng thang với sai số đọc khoảng ±0,05 giây, đặc biệt ở các thời gian dưới 0,2 giây. Ô trống khi đối chiếu nghĩa là điểm bị cắt khỏi khung hoặc chưa được trích. Đã kiểm lại 21 dòng theo marker tròn LPA, vuông FLPA, tam giác Retention-LPA và đường đen Leiden. Trục tung mọi panel là giây. Ở 100.000 đỉnh, LPA và Leiden của ER và Leiden của BA vượt khung tăng kích thước. Các điểm SBM 100.000 đỉnh lấy từ panel quét μ tại μ = 0,6 vì panel tăng kích thước cắt một số điểm. [Figure 1](https://lovro.fri.uni-lj.si/papers/flpa.pdf#page=5)

## email-Eu-core

E1, E2 và E3 sinh đồ thị từ config và seed. E4 tải hai file gzip từ SNAP vào `data/cache/email-eu-core/` và kiểm SHA-256. `load_email_eu_core` bỏ vòng tự nối, gộp cạnh theo cặp vô hướng và giữ cả các đỉnh cô lập có nhãn. Xem kiểm tra số lượng và cấu hình pilot trong [bàn giao TV2](../docs/TV2_D11.md). [SNAP](https://snap.stanford.edu/data/email-Eu-core.html)
