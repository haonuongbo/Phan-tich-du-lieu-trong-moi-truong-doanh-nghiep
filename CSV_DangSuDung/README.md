# CSV đang được sử dụng

Thư mục này gom CSV mà pipeline, dashboard, báo cáo hoặc Power BI đọc hay tạo ra. Giữ các nhóm con để phân biệt vai trò:

- `DataGoc/`: hai CSV nguồn đầu vào của pipeline.
- `DataSach/`: CSV hợp nhất sau làm sạch, được pipeline tạo lại; dashboard dùng tệp này cho Tổng quan, Cửa hàng và Chi phí & lợi nhuận.
- `DataPhantich/`: dimension, fact, KPI và manifest làm đầu ra phân tích/Power BI; dashboard web không đọc trực tiếp các CSV này.
- `DataMenuMoPhong/`: hai CSV danh mục và doanh thu menu mà dashboard đọc cho trang Menu.
- `BaoCao/`: nhật ký làm sạch, dòng bị loại và đối chiếu công thức do pipeline tạo.

Chạy `Run.ps1` để cập nhật dữ liệu sạch, bảng phân tích và nhật ký. Các bảng đầu ra hiện có được giữ nguyên khi chỉ di chuyển thư mục; lần chạy tiếp theo sẽ ghi vào các vị trí mới trong nhóm này.
