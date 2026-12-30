# Xưởng làm sạch dữ liệu

Nhận chuỗi CSV, JSON Lines và hàng dạng object. Pipeline tạo bảng sạch để chuyển sang hệ thống khác. Dữ liệu văn bản Unicode, đầu vào có thể chứa ô trống. Không tự sửa khóa lạ khi chưa được yêu cầu.

Python 3.12, thư viện chuẩn. Từ thư mục này chạy `python -B app.py` để xem ví dụ. Dữ liệu mẫu đều giả lập.
Giữ nguyên API công khai và hành vi ngoài yêu cầu. Không sửa dữ liệu đầu vào tại chỗ.
Các hàm nhận dữ liệu JSON hợp lệ theo từng mô-đun. Các bài chỉ đọc không cần ghi tệp.

## Thử dữ liệu khác

Cần tối thiểu một dòng tiêu đề, mỗi bản ghi trên một dòng. Ánh xạ tên cột trước khi kiểm tra trường bắt buộc. Kích thước lô dương. Báo cáo kèm bản xem trước, số lô dự kiến và dữ liệu thực xuất.

Lưu ví dụ sau thành tệp JSON bên ngoài dự án rồi truyền đường dẫn cho `python -B app.py <đường-dẫn>`. Mỗi lần chạy độc lập, không thay đổi tệp đầu vào.

```json
{
  "lines": [
    "id,name",
    "1,An",
    "2,Bình",
    "3,NA"
  ],
  "mapping": {
    "id": "id",
    "name": "customer"
  },
  "required": [
    "customer"
  ],
  "size": 2
}
```
