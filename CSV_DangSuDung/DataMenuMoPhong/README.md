# Bộ dữ liệu menu mô phỏng

## Mục đích
Dùng để thực hành phân tích menu cho báo cáo cuối kỳ. Số lượng và doanh thu trong fact là mô phỏng, không phải giao dịch POS thật của KFC.

## Tệp
- Dim_Menu_MoPhong.csv: 26 món, nhóm món và giá niêm yết tham khảo.
- Fact_Menu_Thang_MoPhong.csv: dữ liệu tháng–cửa hàng–kênh–món, 114,192 dòng.

## Nguồn và phương pháp
- Tên món và giá niêm yết tham khảo lấy từ menu đặt hàng công khai của KFC Việt Nam: https://kfcvietnam.com.vn/order/delivery/new-product
- Ảnh chụp menu ngày 2026-12-14; giá có thể khác theo ngày, cửa hàng, kênh và khuyến mại.
- Doanh thu món được chia theo trọng số mô phỏng từ CSV_DangSuDung/DataPhantich/Fact_Channel.csv. Tổng doanh thu menu khớp chính xác với tổng nguồn theo từng tháng, cửa hàng và kênh.
- Trọng số thay đổi theo nhóm món, kênh, một số tháng mùa vụ và nhiễu ngẫu nhiên; seed cố định 20261214 để tái tạo cùng một bộ dữ liệu.
- Số lượng mô phỏng bằng doanh thu phân bổ chia cho giá niêm yết tham khảo rồi làm tròn. Giá bán bình quân mô phỏng bằng doanh thu phân bổ chia cho số lượng mô phỏng.
- Do nguồn không có giao dịch POS theo món, không thể kết luận món nào KFC thực sự bán chạy. Tổng doanh thu nguồn của dự án cũng là dữ liệu thực hành, không đại diện số liệu vận hành thật.

## Giới hạn
Không có mã đơn hàng, thời điểm trong ngày, giá vốn theo món hay khuyến mại theo SKU. Không dùng bộ này cho phân tích giỏ hàng, lợi nhuận thật hoặc độ co giãn giá. Combo được tính là một mã hàng riêng; không tách thành các món thành phần.

## Khóa nối
- menu_id nối Fact_Menu_Thang_MoPhong với Dim_Menu_MoPhong.
- store_id và thang có thể nối với Fact_Operation.csv.
- kenh: tai_quan, nen_tang, online_rieng.
- ty_trong_doanh_thu_kenh_mo_phong là tỷ lệ 0–1.

## Bài tập gợi ý
1. Xếp hạng món và nhóm món theo số lượng, doanh thu mô phỏng.
2. So sánh cơ cấu doanh thu theo kênh và theo quý.
3. Theo dõi biến động menu qua tháng và giải thích rằng cơ cấu là mô phỏng.
4. So giá niêm yết tham khảo với giá bán bình quân mô phỏng; không gọi phần chênh lệch là khuyến mại thật.
