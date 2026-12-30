# Sổ chi tiêu gia đình

Số tiền là số nguyên đồng. Giao dịch có id, day (YYYY-MM-DD), amount dương, kind (in/out), category, wallet và status (posted/void). Báo cáo nhận bản sao các dòng. Không dùng số thực để chia tiền.

Python 3.12, thư viện chuẩn. Từ thư mục này chạy `python -B app.py` để xem ví dụ. Dữ liệu mẫu đều giả lập.
Giữ nguyên API công khai và hành vi ngoài yêu cầu. Không sửa dữ liệu đầu vào tại chỗ.
Các hàm nhận dữ liệu JSON hợp lệ theo từng mô-đun. Các bài chỉ đọc không cần ghi tệp.

## Thử dữ liệu khác

Ngày chốt từ 1 đến 28. Kỳ tính từ ngày chốt gần nhất đến ngày xem. Hạn mức tính bằng đồng. Kết quả gồm số liệu tổng quan và bảng đối soát trong kỳ.

Lưu ví dụ sau thành tệp JSON bên ngoài dự án rồi truyền đường dẫn cho `python -B app.py <đường-dẫn>`. Mỗi lần chạy độc lập, không thay đổi tệp đầu vào.

```json
{
  "as_of": "2025-04-15",
  "cutoff": 5,
  "limit": 500000,
  "entries": [
    {
      "id": "a",
      "amount": 50000,
      "kind": "out",
      "day": "2025-04-05",
      "wallet": "cash",
      "category": "food",
      "status": "posted"
    },
    {
      "id": "b",
      "amount": 5000,
      "kind": "out",
      "day": "2025-04-15",
      "wallet": "cash",
      "category": "food",
      "status": "posted"
    }
  ]
}
```
