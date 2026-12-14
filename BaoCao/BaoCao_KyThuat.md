# BÁO CÁO KỸ THUẬT

## Hệ thống phân tích doanh thu KFC TP.HCM

**Phiên bản:** 1.0\
**Ngày lập:** 13/12/2026\
**Phạm vi:** Hiện trạng mã nguồn và dữ liệu trong dự án

## Tóm tắt

Dự án hiện có một pipeline xử lý dữ liệu theo lô và dashboard HTML chạy trong trình duyệt. Python chuẩn hóa hai tệp CSV, kiểm tra chất lượng, tạo một bảng dữ liệu sạch, các bảng dimension/fact và KPI; dashboard dùng dữ liệu JSON nhúng trong HTML để lọc, xem biểu đồ, nhập và xuất CSV.

Đây là nguyên mẫu cục bộ hỗ trợ phân tích và trình diễn. Hệ thống chưa kết nối POS/ERP của KFC, chưa có máy chủ API hay cơ sở dữ liệu tập trung. Doanh thu cửa hàng là dữ liệu thực hành/mô phỏng; phân tích món ăn và khu vực được phân bổ từ cấu hình, không phải dữ liệu POS hoặc bằng chứng về sở thích thực tế.

## 1. Mục tiêu và bài toán

Quy trình phân tích từ các tệp rời rạc dễ phát sinh sai khác về mã cửa hàng, thời gian, đơn vị và cách tính KPI. Dashboard này chuẩn hóa quy trình để người dùng có thể xem cùng một bộ chỉ số theo năm, kỳ, cửa hàng và khu vực.

Các câu hỏi hệ thống hướng tới:

- Doanh thu thay đổi ra sao theo tháng, quý và năm?
- Cửa hàng nào đóng góp doanh thu cao hoặc có chỉ số cần rà soát?
- Doanh thu, số đơn và giá trị đơn trung bình thay đổi thế nào theo kênh?
- Món và khu vực nào có phần doanh thu phân bổ cao trong kịch bản hiện tại?

Dashboard hỗ trợ người phân tích nhận diện xu hướng để điều tra tiếp. Dự án chưa đo lường được dashboard có làm tăng doanh thu thực tế hay không.

## 2. Kiến trúc đang triển khai

Sơ đồ này thể hiện các khối có trong dự án. Cơ sở dữ liệu tập trung, API server, crawler doanh thu và Machine Learning chưa được triển khai.

```
flowchart LR
    subgraph INPUT["Nguồn tệp"]
        STORE["CSV_DangSuDung/DataGoc/Cua Hang.csv<br/>Danh mục cửa hàng"]
        SALES["CSV_DangSuDung/DataGoc/Doanh Thu.csv<br/>Vận hành cửa hàng-tháng"]
        CONFIG["Script/gia_dinh_menu_khu_vuc.json<br/>Cấu hình phân bổ"]
    end

    subgraph PYTHON["Tiến trình Python chạy theo lô"]
        MAIN["Script/Main.py"]
        PIPE["pipeline.py"]
        CLEAN["cleaning.py<br/>Pandas · NumPy · re · datetime"]
        ANALYZE["Tạo fact, dimension, KPI<br/>và dữ liệu dashboard"]
        MAIN --> PIPE --> CLEAN --> ANALYZE
    end

    subgraph DISK["Đầu ra trên ổ đĩa"]
        CLEANCSV["CSV_DangSuDung/DataSach/DULIEUSACH.csv"]
        MART["CSV_DangSuDung/DataPhantich/<br/>Dim · Fact · KPI"]
        AUDIT["BaoCao/<br/>Nhật ký · dòng bị loại · manifest"]
        HTML["BaoCao/dashboard.html<br/>JSON được nhúng trong HTML"]
    end

    BROWSER["Trình duyệt<br/>HTML · CSS · JavaScript · SVG<br/>Lọc · biểu đồ · nhập/xuất CSV"]
    PBI["Power BI Desktop<br/>Power Query M · DAX<br/>Có mã và hướng dẫn, chưa có PBIX đã kiểm chứng"]

    STORE --> CLEAN
    SALES --> CLEAN
    CONFIG --> ANALYZE
    ANALYZE --> CLEANCSV
    ANALYZE --> MART
    ANALYZE --> AUDIT
    ANALYZE --> HTML
    HTML --> BROWSER
    MART --> PBI
```

### Luồng xử lý

1. Pipeline chọn đúng một tệp cho vai trò danh mục cửa hàng và một tệp cho vai trò vận hành.
2. cleaning.py đọc CSV vào bộ nhớ của tiến trình Python, chuẩn hóa và kiểm tra dữ liệu.
3. pipeline.py tính trường dẫn xuất, tạo bảng sạch, dimension/fact, KPI, nhật ký và manifest.
4. presentation.py đọc DULIEUSACH.csv cho các trang Tổng quan, Cửa hàng và Chi phí & lợi nhuận; đọc hai CSV trong DataMenuMoPhong cho trang Menu, rồi nhúng JSON vào BaoCao/dashboard.html.
5. Trình duyệt đọc HTML và JSON cục bộ. Dashboard không tự cập nhật khi CSV trên ổ đĩa thay đổi; cần chạy lại pipeline để tạo đầu ra mới.

## 3. Nguồn dữ liệu và phạm vi

| Nguồn hiện có | Cách dùng | Giới hạn |
| --- | --- | --- |
| CSV_DangSuDung/DataGoc/Cua Hang.csv | Danh mục và thuộc tính cửa hàng. Script cũng hỗ trợ tên chuẩn 02\_KFC\_TPHCM\_cua\_hang\_mo\_phong.csv. | Dữ liệu thực hành; không phải danh mục cửa hàng nội bộ đã xác minh. |
| CSV_DangSuDung/DataGoc/Doanh Thu.csv | Dữ liệu vận hành theo cửa hàng-tháng. Script cũng hỗ trợ tên chuẩn DULIEUTHO.csv. | Không phải giao dịch POS đã xác nhận. |
| Script/gia\_dinh\_menu\_khu\_vuc.json | Cấu hình trọng số món và nhãn khu vực/loại vị trí để tạo phân tích mở rộng. | Món, số lượng và vị trí được gán theo cấu hình; không suy ra từ doanh thu POS. |
| CSV_KhongDocTuDong/DataTest/Data\_2018\_2020.csv | Bộ dữ liệu thử khả năng nhập của dashboard. | Không tự động đi vào pipeline chính 2023–2025. |

Pipeline dừng nếu đồng thời có nhiều tệp cho cùng một vai trò để tránh tự chọn sai nguồn. Manifest gần nhất ghi nhận hai tên tệp đang dùng là Cua Hang.csv và Doanh Thu.csv.

## 4. Làm sạch và kiểm soát chất lượng

Script/cleaning.py giữ nội dung gốc và số dòng CSV để truy vết. Các bước chính:

1. Kiểm tra cột bắt buộc, header trùng, dòng rỗng, mã cửa hàng, phạm vi TP.HCM, ngày và giá trị số.
2. Chuẩn hóa mã cửa hàng, tên thành phố, ngày, số tiền và tỷ lệ.
3. Phục hồi số đơn hoặc AOV chỉ khi có đủ doanh thu và thành phần còn lại trong cùng dòng.
4. Loại bản ghi trùng hoàn toàn sau chuẩn hóa. Nếu khóa trùng có nội dung mâu thuẫn, pipeline báo lỗi thay vì tự chọn một bản ghi.
5. Kiểm tra quan hệ cửa hàng-tháng và độ phủ từ tháng mở cửa; thiếu hoặc thừa khóa làm lượt chạy dừng.
6. Tính lại doanh thu theo kênh, tổng doanh thu, chi phí, lợi nhuận vận hành mô hình và KPI từ các trường cơ sở.

Các kết quả kiểm soát được ghi ra:

- BaoCao/nhat\_ky\_lam\_sach.csv: trường cũ/mới, quy tắc và dòng nguồn.
- BaoCao/dong\_bi\_loai.csv: bản ghi bị loại và lý do.
- BaoCao/chat\_luong\_du\_lieu.json: trạng thái lượt chạy, số dòng và đối chiếu.
- CSV_DangSuDung/DataPhantich/manifest.json: thời điểm tạo, tên nguồn, SHA-256 và số dòng đầu ra.

Khi nguồn lỗi hoặc thiếu cột, pipeline ghi trạng thái LOI và không xuất bộ phân tích mới. Các tệp đầu ra của lần trước có thể vẫn còn trên ổ đĩa; vì vậy phải xem trạng thái chất lượng trước khi dùng chúng.

## 5. Mô hình dữ liệu và KPI

CSV_DangSuDung/DataSach/DULIEUSACH.csv là bảng sạch thống nhất với độ hạt một cửa hàng trong một tháng. CSV_DangSuDung/DataPhantich chứa các bảng phục vụ phân tích và Power BI.

| Bảng | Độ hạt | Vai trò |
| --- | --- | --- |
| Dim\_Store, Dim\_Date, Dim\_Menu | Cửa hàng, ngày, món | Thuộc tính để lọc và nhóm. |
| Fact\_Operation | Cửa hàng-tháng | Doanh thu, số đơn, chi phí và lợi nhuận vận hành mô hình. |
| Fact\_Channel | Cửa hàng-tháng-kênh | So sánh tại quán, nền tảng và online riêng. |
| Fact\_Menu | Cửa hàng-tháng-kênh-món | Doanh thu phân bổ và số lượng ước tính; không phải giao dịch POS. |
| KPI\_\*.csv | Tháng, quý, năm, cửa hàng, món, khu vực | Tổng hợp phục vụ biểu đồ và so sánh. |

Doanh thu tổng bằng tổng doanh thu các kênh. AOV được tính từ tổng doanh thu chia tổng đơn; biên lợi nhuận tính từ tổng lợi nhuận chia tổng doanh thu. YoY chỉ được tính khi hai kỳ so sánh đủ tháng. Các bảng fact có độ hạt khác nhau, không nối trực tiếp các fact để cộng doanh thu vì có thể nhân đôi giá trị.

## 6. Chức năng dashboard và nhập dữ liệu

Dashboard cung cấp các mục tổng quan, cửa hàng, chi phí/lợi nhuận và các bảng phân tích món/khu vực. Bộ lọc theo năm, kỳ, cửa hàng, khu vực, loại vị trí và ô tìm kiếm giúp thu hẹp phạm vi; lựa chọn phụ thuộc vào dữ liệu còn lại sau lọc. Người dùng có thể xuất CSV theo dữ liệu đang xem.

Nhập CSV chạy ở phía trình duyệt. Các cột bắt buộc là thời gian, cửa hàng, doanh thu và số đơn; lợi nhuận, khu vực, loại vị trí là tùy chọn. Ngày/số không hợp lệ, giá trị âm không được chấp nhận hoặc cửa hàng-tháng bị trùng trong file sẽ khiến toàn bộ file bị từ chối và hiển thị thông báo lỗi. Khi file hợp lệ, dữ liệu được ghép theo khóa cửa hàng-tháng; bản ghi mới thay bản cũ nếu trùng khóa và được thêm nếu khóa chưa có.

Nhập CSV không ghi ngược vào CSV_DangSuDung/DataGoc, CSV_DangSuDung/DataSach hay máy chủ. Dashboard tạo bản HTML có JSON nhúng trong phiên trình duyệt. Nếu file không có cột lợi nhuận, mã hiện tại mặc định lợi nhuận bằng 12% doanh thu; đây là giá trị suy ra của chức năng nhập, không phải lợi nhuận doanh nghiệp đã xác minh.

## 7. Công nghệ đang sử dụng

| Công nghệ | Vị trí | Mục đích |
| --- | --- | --- |
| Python 3 | Script/Main.py, pipeline.py, cleaning.py, menu\_area.py, presentation.py | Điều phối ETL theo lô, tính toán và xuất đầu ra. |
| Pandas, NumPy | Pipeline và làm sạch | Đọc/biến đổi bảng, kiểm tra và tính KPI. |
| re, datetime, pathlib | Làm sạch và xử lý thời gian/đường dẫn | Chuẩn hóa dữ liệu và kiểm tra điều kiện. |
| hashlib, json | Manifest | Tạo mã băm nguồn và ghi metadata lượt chạy. |
| CSV, JSON | CSV_DangSuDung/DataGoc, CSV_DangSuDung/DataSach, CSV_DangSuDung/DataPhantich, cấu hình | Lưu nguồn, kết quả và cấu hình trên ổ đĩa; không có CSDL tập trung. |
| HTML, CSS, JavaScript, SVG | BaoCao/dashboard.html | Giao diện, biểu đồ, bộ lọc và nhập/xuất CSV phía trình duyệt. |
| Power Query M, DAX | PowerBI/ | Mã và hướng dẫn nạp CSV, định nghĩa measure; chưa có PBIX đã kiểm chứng. |

requests/BeautifulSoup chưa được dùng để thu thập doanh thu. SQLite, API server và Machine Learning chưa nằm trong pipeline hiện tại.

## 8. Vận hành và kết quả ghi nhận

Sau khi môi trường Python dự án được thiết lập, chạy Run.ps1 để gọi Script/Main.py. Trước khi dùng đầu ra, kiểm tra chat\_luong\_du\_lieu.json có trạng thái DAT, thời gian nguồn, số dòng và hash trong manifest.

Manifest hiện có được tạo ngày **09/11/2026** và ghi nhận:

| Đầu ra của lượt chạy đó | Số lượng |
| --- | ---: |
| Cửa hàng | 50 |
| Fact\_Operation | 1.464 dòng |
| Fact\_Channel | 4.392 dòng |
| Fact\_Menu | 35.136 dòng |
| Dữ liệu tháng / KPI năm | 36 kỳ tháng / 3 năm |

### Cảnh báo đồng bộ nguồn

Tệp CSV_DangSuDung/DataGoc/Doanh Thu.csv đã thay đổi sau manifest gần nhất: SHA-256 hiện tại bắt đầu bằng D47DBEFCC4AA, còn manifest lưu F3533A864E7D. Vì vậy, các tệp sạch, KPI và dashboard hiện có **chưa được xác nhận là kết quả của nguồn đang có trong CSV_DangSuDung/DataGoc**. Hãy chạy lại pipeline, kiểm tra trạng thái chất lượng và manifest mới trước khi trình bày số KPI như dữ liệu cập nhật.

Manifest hiện ghi hash nguồn nhưng chưa lưu chuỗi snapshot và chưa tự phân loại bản ghi thêm/sửa/xóa hoặc xác định người sửa. Các tệp đầu ra cũng được ghi lần lượt, không được công bố theo một giao dịch nguyên tử.

## 9. Giới hạn và hướng hoàn thiện

| Giới hạn hiện tại | Hướng hoàn thiện | Bằng chứng cần có |
| --- | --- | --- |
| Nguồn doanh thu là dữ liệu thực hành/mô phỏng. | Thay bằng dữ liệu POS/ERP được doanh nghiệp cấp quyền; lưu nguồn, kỳ, đơn vị và phiên bản. | Đối chiếu tổng với báo cáo vận hành có thẩm quyền. |
| Menu và vị trí được phân bổ từ cấu hình. | Bổ sung giao dịch theo SKU và danh mục cửa hàng/địa chỉ có hiệu lực theo thời gian. | Đối chiếu doanh thu món với POS và kiểm tra ánh xạ cửa hàng. |
| Nhập CSV chỉ chạy trong trình duyệt, chưa lưu tập trung. | Chỉ thêm API, phân quyền và CSDL khi có nhu cầu nhiều người dùng. | Kiểm tra nhật ký, phân quyền và khôi phục sau lỗi. |
| Chưa có dữ liệu đánh giá sao hoặc mã khách hàng. | Chỉ bổ sung khi có nguồn phản hồi/khách hàng hợp lệ và được phép dùng. | Định nghĩa thang điểm, cỡ mẫu, kỳ đánh giá và quy tắc ẩn danh. |
| Chưa có mô hình dự báo. | Nếu cần, so sánh mô hình với baseline theo thời gian trên dữ liệu đủ dài. | Báo cáo MAE/RMSE và đánh giá trên các mốc thời gian không dùng để huấn luyện. |

## Kết luận

Dự án đã có nguyên mẫu xử lý theo lô từ CSV đến bảng sạch, dimension/fact, KPI và dashboard tương tác. Đây là kết quả kỹ thuật có thể trình bày: quy tắc làm sạch, kiểm tra dữ liệu, mô hình phân tích và chức năng lọc/xem/xuất. Hệ thống hiện hỗ trợ ra quyết định từ dữ liệu đầu vào; chưa chứng minh tác động làm tăng doanh thu thực tế. Trước khi trình bày số liệu mới nhất, cần chạy lại pipeline vì hash nguồn vận hành không khớp manifest hiện có.
