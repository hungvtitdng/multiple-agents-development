# Logic - <mã thẻ>: <tên việc>

> Máy viết cho client đọc. Chỉ logic của task: không code, không tên file / hàm / bảng / cột / API, không mã nội bộ. Giới hạn kỹ thuật viết thành hậu quả với người dùng (thời gian, chi phí, giới hạn). Mỗi dòng 1 ý. Client comment trên thẻ → máy sửa file này, không trả lời bằng comment.
> Ngôn ngữ theo `LOGIC_LANG` trong `.claude/agent-team.config` (trống = `vi`). `vi`: viết tiếng Việt, từ kỹ thuật cơ bản giữ nguyên tiếng Anh, không dịch (document, file, record, soft delete, hard delete, thumbnail, clone, log, link, upload, storage...); mỗi khái niệm dùng 1 từ trong cả file. `en`: viết cả file bằng tiếng Anh, kể cả tiêu đề mục và tên cột, giữ số mục.
> Luật viết: mỗi dòng / ô 1 việc hoặc 1 quy tắc, ≤ 15 chữ. Viết việc phải làm, không kể diễn biến. Bỏ số liệu không làm đổi hành động, bỏ hậu quả hiển nhiên. Lý do chỉ ghi khi thiếu nó người đọc làm khác đi, ≤ 1 vế. Giữ đủ: con số, trạng thái, quyền, mọi trường hợp đặc biệt. Cắt chữ, không cắt quy tắc.

## Thay đổi lần này
> Ghi đè mỗi lượt, chỉ ghi thay đổi của lượt này. Lần đầu: `Bản đầu tiên`.

- Đã xử lý đến comment: <mã / thời gian của comment cuối đã đọc>
- Mục <n>: <cũ> → <mới> (theo comment <mã>)

## Hỏi đáp
> Câu client hỏi trong comment. Trả lời là quy tắc mới → ghi thêm vào mục 4 hoặc 5.

| Client hỏi | Trả lời | Xem mục |
|---|---|---|

## 1. Tôi hiểu yêu cầu là
- Làm gì:
- Để đạt điều gì:
- Không làm:

## 2. Hiện tại đang chạy thế nào
> Lấy từ code, KB, dữ liệu đang chạy (`CONTEXT.md`), viết lại bằng lời nghiệp vụ. Code và KB nói khác nhau → hỏi ở mục 7. Việc mới: người dùng đang làm việc này bằng cách nào (làm tay, Excel, chưa làm) + phần có sẵn mà việc mới nối vào.

-

## 3. Sau khi làm sẽ chạy thế nào
> Từng bước người dùng làm gì, thấy gì. Có nhiều nhánh thì vẽ sơ đồ Mermaid. Có màn mới: dẫn link mockup.

1.

## 4. Quy tắc
> Giá trị chính xác: con số, trạng thái, ai được làm gì.

| # | Khi nào | Thì sao |
|---|---|---|
| 4.1 | | |

## 5. Trường hợp đặc biệt
| # | Trường hợp | Xử lý |
|---|---|---|
| 5.1 | | |

## 6. Ảnh hưởng tới phần đang có
> Màn, báo cáo, dữ liệu cũ nào đổi theo. Việc mới: dữ liệu, màn có sẵn nào được dùng lại. Không có thì ghi `Không`.

-

## 7. Cần client trả lời
> Chỉ hỏi câu mà trả lời khác đi thì việc phải làm khác đi, và code / KB không trả lời được. Trả lời xong → chuyển thành quy tắc ở mục 4 / 5, xoá khỏi bảng này.

| # | Câu hỏi | Đề xuất của máy | Trả lời khác thì đổi gì |
|---|---|---|---|
| 7.1 | | | |
