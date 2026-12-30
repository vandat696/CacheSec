# Kho bán lẻ

Tồn kho là object mã hàng → số lượng. Các lô có dạng [mã lô, ngày hết hạn ISO, số lượng]. Giá và số lượng là số nguyên không âm. Phiếu kho dùng số dương khi nhập, số âm khi xuất.

Python 3.12, thư viện chuẩn. Từ thư mục này chạy `python -B app.py` để xem ví dụ. Dữ liệu mẫu đều giả lập.
Giữ nguyên API công khai và hành vi ngoài yêu cầu. Không sửa dữ liệu đầu vào tại chỗ.
Các hàm nhận dữ liệu JSON hợp lệ theo từng mô-đun. Các bài chỉ đọc không cần ghi tệp.

## Thử dữ liệu khác

So sánh tồn theo phiếu với lượng kiểm kê. Kế hoạch mua dùng tồn đếm được sau khi loại hư hại. Mỗi mã có mục tiêu phải có quy cách kiện dương. Báo cáo sổ sách dùng tồn đầu kỳ và phiếu nhập xuất.

Lưu ví dụ sau thành tệp JSON bên ngoài dự án rồi truyền đường dẫn cho `python -B app.py <đường-dẫn>`. Mỗi lần chạy độc lập, không thay đổi tệp đầu vào.

```json
{
  "stock": {
    "A": 10
  },
  "slips": [
    [
      "R1",
      "A",
      -2
    ]
  ],
  "counted": {
    "A": 8
  },
  "damaged": {
    "A": 1
  },
  "goals": {
    "A": 12
  },
  "sizes": {
    "A": 3
  },
  "reserved": {
    "A": 2
  },
  "threshold": 3
}
```
