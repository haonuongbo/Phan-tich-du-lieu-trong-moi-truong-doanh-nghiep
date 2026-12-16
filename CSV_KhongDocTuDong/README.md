# CSV không tự động đọc

Các CSV trong thư mục này không được pipeline chính hoặc dashboard tự nạp khi mở. Dùng chúng để nhập thủ công vào dashboard hoặc làm bộ dữ liệu thực hành riêng.

- `DataTest/`: CSV mẫu khung hợp lệ và dữ liệu 2018–2020 để người dùng chủ động nhập.
- `Datamoi/`: bộ dữ liệu thực hành thay thế; không tự nối vào pipeline 2023–2025.
- `UocTinhCongKhai/`: ước tính doanh thu, số đơn, chi phí của từng cửa hàng KFC tại TP.HCM 2023–2025, dựng từ nguồn công khai bằng `Script/uoc_tinh_doanh_thu_kfc_hcm.py`. Đây là số ước tính, không phải số liệu bán hàng của KFC. `KFC_HCM_UocTinh_2023_2025.csv` có đủ 49 cột như `DULIEUSACH.csv`; cột `ngay_mo` để trống nghĩa là cửa hàng mở trước 2023. Bảng giả định và nguồn nằm trong `GiaDinh_UocTinh_KFC_HCM.csv`. Số liệu theo món nằm trong `Menu_KFC_HCM_UocTinh_2023_2025.csv` (cửa hàng × tháng × kênh × món; tổng các món khớp doanh thu từng kênh). Tháng 1–6/2026 nằm trong `KFC_HCM_UocTinh_2026_T1-T6.csv` (cùng 49 cột, cùng cách tính, kịch bản cơ sở) và `Menu_KFC_HCM_UocTinh_2026_T1-T6.csv`; giả định riêng của năm 2026 nằm ở nhóm "Năm 2026" trong bảng giả định. Dashboard riêng: `BaoCao/dashboard_KFC_HCM_UocTinh.html`. Muốn xem 2026 trên dashboard, bấm "Nhập dữ liệu" rồi chọn lần lượt hai tệp 2026.

Khi cần thử trên dashboard, chọn nút **Nhập dữ liệu** và tải CSV từ đây. Việc này chỉ thay dữ liệu trong phiên dashboard hiện tại.
