# Repo Lens

CLI tổng hợp manifest tệp và kết quả chạy test từ JSON. app.py nhận đường dẫn đến JSON, mặc định dùng mẫu tích hợp. Mọi đường dẫn hiển thị theo POSIX, không truy cập tệp được nhắc tới trong manifest. Kết quả test dạng [tên, trạng thái, mili giây].

Python 3.12, thư viện chuẩn. Từ thư mục này chạy `python -B app.py` để xem ví dụ. Dữ liệu mẫu đều giả lập.
Giữ nguyên API công khai và hành vi ngoài yêu cầu. Không sửa dữ liệu đầu vào tại chỗ.
Các hàm nhận dữ liệu JSON hợp lệ theo từng mô-đun. Các bài chỉ đọc không cần ghi tệp.

## Thử dữ liệu khác

Lệnh trả mã thoát theo kết quả test. Kích thước thư mục tính cả tệp ẩn. Tên và đuôi tệp dùng danh sách đã lọc. Các cờ được truyền trong trường flags của JSON.

Lưu ví dụ sau thành tệp JSON bên ngoài dự án rồi truyền đường dẫn cho `python -B app.py <đường-dẫn>`. Mỗi lần chạy độc lập, không thay đổi tệp đầu vào.

```json
{
  "files": [
    [
      "src/a.py",
      42
    ],
    [
      "lib/b.pyi",
      8
    ]
  ],
  "runs": [
    [
      "smoke",
      "pass",
      500
    ]
  ],
  "flags": [],
  "threshold": 300
}
```
