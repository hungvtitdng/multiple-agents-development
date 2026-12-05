# S-n: <tên màn>

> Mỗi màn 1 file `docs/product/screens/S-n.md` (copy file này): spec đầy đủ của màn, đọc 1 file là đủ để code và test.
> Logic riêng của màn viết đầy đủ ở đây. Logic dùng chung nhiều màn chỉ ghi mã (`R-n`, `F-n bước k`): `SPEC.md` tự chèn nội dung của `R-n` dưới từng màn.
> Mục nào không có thì ghi `Không có: <vì sao>`, không bỏ trống. Không rõ ý nghĩa → câu hỏi `Q-n`, không tự đoán.
> Gap-check đối chiếu: nút / link có dòng ở mục 4, ô nhập có dòng ở mục 3, mọi `R-n` và bước `F-n` của màn được dẫn tới, mọi trạng thái trong `data.md` có thao tác đổi sang, đủ 5 trạng thái màn.

## 1. Mục đích và ai vào
> 2 dòng dưới: màn giúp ai làm việc gì; vai trò nào vào, từ màn / nút nào, cần điều kiện gì (dẫn `F-n bước k` nếu bước đó chỉ là mở màn).

- Mục đích: TODO
- Ai vào: TODO

## 2. Phần tử
> **Mọi** thứ người dùng thấy hoặc bấm được (tiêu đề, label, ô nhập, nút, link, cột bảng, thẻ số liệu, thông báo, hộp xác nhận), kể cả phần chỉ hiện ở trạng thái rỗng / lỗi.
> Loại: thứ bấm được ghi `Nút` hoặc `Link`, thứ nhập / chọn ghi `Ô nhập` (kèm kiểu trong ngoặc), còn lại ghi tự do (Label, Bảng, Thẻ...).
> Dữ liệu: tên dữ liệu trong `data.md`. Quy tắc: khi nào ẩn / khoá, giá trị mặc định. R: `R-n` cần phần tử này, hoặc `N/A` (trang trí, điều hướng chung).

| Phần tử | Loại | Hiện gì / làm gì | Dữ liệu | Ai thấy | Quy tắc | R |
|---|---|---|---|---|---|---|

## 3. Kiểm tra nhập
> Mỗi `Ô nhập` ở mục 2 một dòng, ghi đúng tên phần tử. Câu báo lỗi: đúng chữ người dùng thấy.

| Ô nhập | Luật | Câu báo lỗi |
|---|---|---|

## 4. Thao tác và kết quả
> Mỗi `Nút` / `Link` ở mục 2 một dòng, ghi đúng tên phần tử. Lưu / đổi gì: dữ liệu nào, sang trạng thái nào (đúng tên trạng thái trong `data.md`).
> Báo gì: thông báo khi xong và khi lỗi (gồm nhánh "Nếu lỗi" của bước trong `flows.md`). R / F: `R-n`, và `F-n bước k` nếu thao tác là 1 bước của luồng.

| Thao tác | Bấm được khi | Lưu / đổi gì | Báo gì | Sang màn | R / F |
|---|---|---|---|---|---|

## 5. Trạng thái màn

| Trạng thái | Hiện gì |
|---|---|
| Có dữ liệu | |
| Rỗng | |
| Đang tải | |
| Lỗi | |
| Không có quyền | |

## 6. Kỹ thuật
> `frontend-dev` điền khi code xong: route, file code, API màn gọi. Trước khi code để trống.
