# Plan - <mã thẻ>: <tên việc>

> Máy viết cho dev đọc. Chỉ ghi quyết định dev không tự đoán được. Mỗi dòng 1 quyết định. Không viết thân hàm. Không chép lại `logic.md`: dẫn số mục. Gọi theo số: "plan 2.3", "plan B-2".
> Luật viết: mỗi dòng / ô 1 việc hoặc 1 quy tắc, ≤ 15 chữ (không tính tên hàm, đường dẫn, lệnh). Viết việc phải làm, không kể diễn biến. Bỏ số liệu không làm đổi hành động, bỏ hậu quả hiển nhiên. Lý do chỉ ghi khi thiếu nó người đọc làm khác đi, ≤ 1 vế. Giữ đủ: con số, trạng thái, quyền, tên nhánh / lệnh phải chạy, mọi trường hợp đặc biệt. Cắt chữ, không cắt quy tắc.
> Quy định chung của dự án (quy chuẩn code, comment, lệnh test / lint, container, commit, điều kiện để test pass) không viết lại: chỉ ghi tên file phải theo ở dòng `Theo` mục 1. Chỉ viết ra khi task này làm khác quy định, kèm lý do. Trước khi commit, soát từng dòng: dòng đúng với mọi task khác trong repo → xoá.

## 1. Mục tiêu
- <1 câu: làm xong thì có gì>
- Logic đã chốt: `design/logic.md`
- Theo: <file quy định task này phải theo, vd `CLAUDE.md`, `docs/engineering/backend.md`; chỉ ghi tên file, không chép nội dung>

## 2. Luật đã chốt
> Chép nguyên giá trị từ `logic.md`: con số, trạng thái, quyền.

| # | Luật | Nguồn (logic.md mục) |
|---|---|---|
| 2.1 | | |

## 3. Hiện trạng / mẫu bắt chước
> Phần liên quan đang chạy thế nào, thay đổi đụng vào đâu. Việc mới: phần tương tự trong dự án để bắt chước.

- <mô tả> (`file:dòng`)

## 4. File đổi
| File | Tạo / Sửa | Lo việc gì |
|---|---|---|

## 5. Các bước
> Mỗi bước tự test được, đúng 4 dòng. Code mẫu chỉ khi thuật toán không suy ra được từ tên hàm + test.

### B-1: <tên bước>
- Sửa: <file>
- Giao diện: <tên hàm(tham số) → kiểu trả về / API / cột DB>
- Logic: <điều kiện → kết quả> (luật 2.<n>)
- Kiểm: <tên test, giá trị mong đợi> (lệnh chạy chỉ ghi khi khác lệnh test chung của dự án)

## 6. Dễ hỏng
> Trường hợp client không nhắc mà người dùng dễ gặp. Mỗi cái có test ở bước ghi trong cột cuối.

| # | Trường hợp | Mong đợi | Bước |
|---|---|---|---|
| 6.1 | | | |

## 7. Dev tự quyết
> Phần plan cố ý để ngỏ. Không có thì ghi `Không`.

-
