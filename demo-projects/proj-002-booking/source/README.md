# Lịch đặt phòng

Một ngày làm việc dùng phút nguyên từ 0 đến 1440. Mỗi lượt đặt là [mã, phòng, bắt đầu, kết thúc, trạng thái]. Trạng thái gồm held, paid, cancelled. Khoảng thời gian có đầu, không gồm mốc kết thúc. Giá là số nguyên đồng.

Python 3.12, thư viện chuẩn. Từ thư mục này chạy `python -B app.py` để xem ví dụ. Dữ liệu mẫu đều giả lập.
Giữ nguyên API công khai và hành vi ngoài yêu cầu. Không sửa dữ liệu đầu vào tại chỗ.
Các hàm nhận dữ liệu JSON hợp lệ theo từng mô-đun. Các bài chỉ đọc không cần ghi tệp.

## Thử dữ liệu khác

Đầu vào là danh sách lượt đặt và yêu cầu báo giá trong ngày. Giờ kết thúc lớn hơn giờ bắt đầu. Báo giá giả định vẫn được tính nếu phòng bận. Mốc nhắc trước 30 phút. Các lựa chọn giờ là khung giờ mở cửa trước khi trừ lịch bận.

Lưu ví dụ sau thành tệp JSON bên ngoài dự án rồi truyền đường dẫn cho `python -B app.py <đường-dẫn>`. Mỗi lần chạy độc lập, không thay đổi tệp đầu vào.

```json
{
  "room": "A",
  "start": 540,
  "end": 600,
  "guests": 5,
  "hourly": 250000,
  "notice": 15,
  "rows": [
    [
      "R1",
      "A",
      480,
      540,
      "paid"
    ],
    [
      "R2",
      "B",
      530,
      650,
      "held"
    ]
  ]
}
```
