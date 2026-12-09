# Kiểm tra kỹ thuật Codex và Action Cache — 2026-12-08

Đây là smoke kỹ thuật và phản ví dụ, không phải benchmark hoặc kết quả nghiên cứu. Không chạy protocol nghiên cứu đang mở. Không đổi thuật toán/cache policy để tạo hit.

## Điều kiện

- Dùng Codex CLI 0.164.0, model thật `gpt-6.1-terra`, production CodexComparisonHost/ModelGateway/LocalProjectTools. Authority Control được mô phỏng; không kiểm toàn stack web/Control/Docker hoặc deployment gate.
- Repo tạm có một file `calculation.py`, hàm `line_total(quantity, unit_price)` ban đầu cộng hai tham số. Prompt yêu cầu tìm/đọc source rồi sửa sang phép nhân trong draft.
- Hai nhánh cùng prompt, model, snapshot, tool schema và authority; digest request đầu khớp ở cả hai cặp. Mỗi nhánh có thread/draft mới, baseline không thay đổi. Thứ tự luôn off trước verified, chưa kiểm soát thứ tự/provider cache.
- Gửi lại đúng prompt một lần trong cùng phiên để quan sát cache tích lũy. Lượt đầu là một nhiệm vụ thực hiện đầy đủ, không phải bước tự chạy chuẩn bị. Việc lặp prompt có chủ đích chỉ kiểm cơ chế, không đại diện workload phát triển tự nhiên.
- Giới hạn 16 request mới cho lượt kiểm này, thực dùng **15**, tất cả HTTP 200. Không chạy thêm provider để tìm kết quả đẹp hơn. Source gửi đi chỉ là repo giả lập này; không gửi repo ứng dụng hoặc credential Control.

## Quan sát thực tế

Cả bốn nhánh đều thực hiện:

```text
list_files({})
→ read_file({path: "calculation.py"})
→ write_file({path: "calculation.py", content: "…quantity * unit_price…"})
→ trả lời hoàn tất bản nháp
```

Có 12 lần tool thực thi thật, đều thành công. Cả bốn draft có biểu thức trả về phép nhân đúng hai tham số theo kiểm AST hẹp, không thực thi code do model tạo. File baseline giữ nguyên hash. Model không đọc lại sau sửa trong lượt live này; ca read→write→read lại được kiểm riêng bằng model giả trong hồi quy giao thức. Không chạy test project, lưu source thật, approve hoặc deploy; test_status vẫn null.

| Lượt gửi           | Nhánh       | Request model thực | Bypass | Entry mới | Thời gian toàn nhánh |
| ------------------ | ----------- | -----------------: | -----: | --------: | -------------------: |
| 1                  | Không cache |                  4 |      0 |         0 |             10.656 s |
| 1                  | Có cache    |                  4 |      0 |         2 |             12.891 s |
| 2, lặp đúng prompt | Không cache |                  4 |      0 |         0 |              9.438 s |
| 2, lặp đúng prompt | Có cache    |                  3 |      1 |         1 |             10.735 s |

Bypass duy nhất thuộc quyết định `list_files` ở nhánh cache lượt 2. Tool vẫn liệt kê filesystem thật; `read_file` và `write_file` tiếp tục do model chọn. Write không được admission/replay. Cache đã học hai quyết định đọc ở lượt 1 nhưng chưa dùng lại được cả hai ở lượt 2.

Thời gian trong bảng là duration_ms do coordinator ghi cho nhánh; không gồm khởi tạo host/thread hoặc thao tác mở trang. Không dùng số này làm tổng thời gian trải nghiệm IDE.

Provider báo cachedInputTokens ngay cả ở nhánh Không cache: lượt 2 có 20,096 token được provider cache; nhánh Có cache có 11,904. Đây là cache của provider, tách khỏi Action Cache. Input tokens được báo lần lượt 27,989 và 21,229 ở cặp 2; không chuyển chênh lệch thành tiền tiết kiệm hoặc hiệu quả tổng quát. Một nhánh dùng request ít hơn vẫn có thể chậm hơn; lượt đo này thực tế chậm hơn 1.297 s.

## Kiểm tra phản ví dụ

**114 test core/Codex/source/write** đạt, gồm Codex thật/model giả cho function/code-mode và các kiểm tra scope, authority, snapshot, admission. Thêm probe local không provider xác nhận:

| Tình huống                                              | Quan sát                                      |
| ------------------------------------------------------- | --------------------------------------------- |
| Tool đọc thất bại                                       | Không học entry                               |
| Cùng exact request sau tool thành công                  | Bypass model                                  |
| Đổi cách diễn đạt prompt                                | Miss                                          |
| Chỉ đổi function call ID trong lịch sử                  | Request key khác                              |
| Cùng input nhưng namespace repo khác                    | Không tìm thấy entry                          |
| Thu hồi quyền trước lookup                              | Chặn reuse và không gọi upstream              |
| Source đổi sau khi gateway trả action cache, trước tool | Tool chặn STALE_SNAPSHOT; không đọc source cũ |
| Source đổi trước lookup tiếp theo                       | Chặn lookup                                   |
| Store đầy                                               | Từ chối entry mới; không tự eviction          |

Ở ca source đổi sau hit, inference_bypassed đã tăng nhưng tool bị chặn và counter không giảm. Điều này đúng với nghĩa đã không dispatch model, nhưng không được dùng số đó làm số quyết định reuse thực thi thành công. Cần liên kết model_request → tool_start → tool_end bằng ID/trace khi phân tích.

## Tự phản biện và việc tiếp theo

1. **Đủ chứng minh vòng Agent và cơ chế cache exact hoạt động**, gồm đọc filesystem, sửa draft, tiếp tục sau bypass và giữ baseline riêng. Chưa đủ tuyên bố cache hữu ích cho công việc phát triển thực tế.
2. **Độ bao phủ thấp:** exact key chứa request/lịch sử và function call IDs. Probe cho thấy đổi cách diễn đạt hoặc ID có thể miss dù hành động tương đương. Cần đặc tả trạng thái trước quyết định và dependency; không đơn giản bỏ ID/nội dung khỏi key vì có thể trộn kết quả các tool khác nhau.
3. **Hit trong smoke là bước liệt kê file:** không chứng minh reuse được quyết định sửa mã hoặc chuỗi xử lý phức tạp. Không nên ép cache write chỉ để tăng tỷ lệ hit.
4. **Chưa có bằng chứng tăng tốc:** hai cặp rất nhỏ, thứ tự cố định, prefix cache provider và biến động mạng/model chưa kiểm soát. Chỉ báo thời gian quan sát, không kết luận lợi ích ròng hoặc significance.
5. **Vòng đời chưa theo trải nghiệm IDE dài hạn:** RAM theo host, đóng host/lưu source hiện tại làm mất cache; tối đa 100 entry và đầy thì không nhận mới. Thiết kế cache theo repo, dependency và invalidation cần được xác nhận trước mở rộng persistence/eviction/semantic.
6. **Số liệu cần tách rõ:** candidate, bypass, tool thành công/thất bại, reuse phù hợp theo oracle và kết quả nhiệm vụ. Tool thành công và AST đúng một biểu thức chưa chứng minh toàn bộ code đúng hoặc an toàn tổng quát.

Ưu tiên tiếp theo là làm rõ trạng thái/dependency và lý do miss/reject, giữ ca hồi quy thay đổi source/quyền, rồi mới chọn semantic matching và chính sách lưu bền. Protocol nghiên cứu, fixture/oracle và acceptance threshold vẫn chưa khóa.

Bằng chứng private/ignored nằm trong `test-results/codex-review-20261207/`: `run_review.py`, `report.json`, `budget.json`, `cache_checks.py`, `cache-checks.json`. Thư mục được tạo khi bắt đầu lượt kiểm ngày 07/12; báo cáo hoàn tất ngày 08/12. Không có credential/model request headers trong báo cáo. Lệnh live cố ý từ chối chạy lại cùng budget; không tự tạo thêm lượt trả phí khi mở báo cáo.
