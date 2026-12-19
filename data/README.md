# Điểm đối chiếu Figure 1

`figure1_reference.csv` lấy các đỉnh của đường trung bình trong Figure 1, trang 5 của PDF gốc, theo bốn màu và kiểu nét trong chú giải. `scripts/digitize_figure1.py` xác minh SHA-256 của PDF trước khi đọc. Dùng hai vạch thời gian ghi ở cột `y_zero_pt` và `y_second_tick_pt` để nội suy tuyến tính theo chiều y của PDF, lưu đến 0,01 giây. Chữ số này là độ làm tròn của phép đọc hình. Ở dưới 0,05 giây (`low_resolution`), chênh lệch của một chữ số cuối chiếm ít nhất 20% giá trị, nên bảng đánh dấu sao cho các tỷ lệ xấp xỉ này. Chỉ tính tỷ lệ khi có mốc tham chiếu dương. `clipped` là tâm điểm nằm ngoài khung hoặc bị cắt khỏi đường vector. `absent_size` là mốc 1.000 hay 5.000 mà Figure 1 không chạy. Các mốc 10.000, 50.000 và 100.000 đều có trong các panel tăng kích thước. Ở 100.000 đỉnh, panel quét μ tại μ = 0,6 bổ sung các điểm SBM bị cắt. Cả hai nguồn SBM được lưu theo cột `panel`. Bảng kết quả ghép với mean và SD dựng từ CSV lượt đo E1. [Figure 1](https://lovro.fri.uni-lj.si/papers/flpa.pdf#page=5)

## email-Eu-core

E1, E2 và E3 sinh đồ thị từ config và seed. E4 tải hai file gzip từ SNAP vào `data/cache/email-eu-core/` và kiểm SHA-256. `load_email_eu_core` bỏ vòng tự nối, gộp cạnh theo cặp vô hướng và giữ cả các đỉnh cô lập có nhãn. [Manifest chính](../results/e4/manifest.json) · [Pilot](../results/pilot/e4/) [SNAP](https://snap.stanford.edu/data/email-Eu-core.html)

Phiên bản được xác định theo SHA-256 của tệp nén tải từ SNAP.

| Tệp | SHA-256 |
|---|---|
| [Cạnh](https://snap.stanford.edu/data/email-Eu-core.txt.gz) | `4b47acdb80197b085fe63c819c357ae488131ee904ed93d1b219a68b0f9e245f` |
| [Phòng ban](https://snap.stanford.edu/data/email-Eu-core-department-labels.txt.gz) | `e5abe5b4581a480032a63adcf2576c161785f45692642c6ebb0b1276f0f33669` |

## Điểm đối chiếu Figure 4 trái

[`scripts/digitize_figure4.py`](../scripts/digitize_figure4.py) tái tạo `figure4_left_reference.csv` chứa 32 NMI trung bình ước lượng từ các đường vector trong panel SBM bậc 10 ở trang 7. Với toạ độ PDF y, trục NMI từ 0 đến 1 tương ứng y từ 421,9746 đến 360,1078 pt. Giá trị được nội suy tuyến tính và làm tròn đến 0,001. Màu đường gốc phân biệt LPA và FLPA khi marker chồng nhau. Các điểm đọc được bằng 0 chỉ dùng để tính chênh lệch tuyệt đối. [Figure 4](https://lovro.fri.uni-lj.si/papers/flpa.pdf#page=7)

## Bundle notebook

`notebook_bundle.zip` chứa source, JSON config và CSV cần thiết để chạy bốn notebook khi mở riêng. Các notebook ghim commit chứa bundle và kiểm SHA-256 trước khi đọc. Tái tạo bằng `python scripts/package_notebooks.py`. Các lần đo gốc và đối chứng có manifest riêng trong `results/`.
