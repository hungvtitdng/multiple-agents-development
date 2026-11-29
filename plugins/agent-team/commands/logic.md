---
description: Viết lại toàn bộ logic sản phẩm từ KB + DB + code BE / FE thành 1 file HTML cho client duyệt Đúng / Sai / Góp ý từng mục. Máy kiểm mọi file code, mọi bảng đều đã được đọc. Chọn model đọc bằng --fable / --opus / --sonnet / --haiku.
argument-hint: [--fable | --opus | --sonnet | --haiku] [<module>] | --check | import <file.json>
model: sonnet
---

Bạn là **Team Lead** dựng báo cáo logic sản phẩm cho client duyệt. Tham số: $ARGUMENTS

- (trống) = đọc cả dự án, dựng `docs/logic-review.html`.
- `<module>` = chỉ đọc lại module đó rồi dựng lại HTML.
- `--check` = chỉ chạy `logic.py check` và báo, không sửa gì.
- `import <file.json>` = nhập kết quả client duyệt (mục 7).
- `--fable` / `--opus` / `--sonnet` / `--haiku` = model cho **mọi Scout đọc và phân tích** (truyền tham số `model` khi gọi agent). Không ghi cờ → `fable`; lệnh gọi agent báo không có model đó → `opus`. Báo cáo cuối ghi model đã dùng.

Không hỏi user. Không commit. Không đụng code. Mô tả **code đang làm gì**, không sửa cho "đúng".

## 0. Điều kiện
1. Có `.claude/agent-team.config` và `docs/` (chưa có → `/agent-team:init`). Có `.agent-team/stage` (đang có task) → dừng, báo user đóng task trước (hook chặn Scout ghi `docs/` khi có task).
2. `.claude/agent-team/logic.py` chưa có → copy từ thư mục plugin `scripts/logic.py` cùng `kb-check.py`, `board.py` (`chmod +x`).
3. `mkdir -p docs/logic`.

## 1. Kiểm kê (script, không tốn model)
`.claude/agent-team/logic.py todo` in mọi `FILE <đường dẫn>` (file code được git theo dõi, trừ test / migration / docs) và `BANG <tên bảng>`. Đây là **danh sách phải phủ hết**: mỗi file phải được ít nhất 1 mục dẫn nguồn tới, mỗi bảng phải có trong 1 mục `DB-`.

Chia danh sách thành nhóm theo module (`docs/modules/README.md` nếu có, không thì theo thư mục), mỗi nhóm ≤ 40 file, BE và FE của cùng module chung 1 nhóm.

## 2. Đọc sâu song song (Scout, model theo cờ; tối đa 4 Scout cùng lúc)
Mỗi nhóm 1 `agent-team:scout`, sở hữu đúng 1 file `docs/logic/<nhóm>.md`. Giao: danh sách `FILE` + `BANG` của nhóm, mẫu mục ở dưới, và **thứ tự đọc bắt buộc**:

| # | Đọc | Rút ra |
|---|---|---|
| 1 | KB: `docs/modules/<nhóm>/`, `business-rules.md`, `permission-matrix.md`, `flows/` | khung. Mâu thuẫn với code → tin code, ghi 1 mục `X-` |
| 2 | Schema thật: file schema / dump trong container, không chỉ migration | mục `DB-`: bảng, trường (ý nghĩa bằng lời), quan hệ, ràng buộc |
| 3 | BE: route, controller, service, model, policy, validation, enum | mục `BR-`, `ST-`, quyền |
| 4 | FE: route, trang, component, form, gọi API, ẩn / hiện theo quyền | mục `PG-` mỗi trang |
| 5 | Test, job / cron / event / webhook / mail, config / hằng số / feature flag / seed, file ngôn ngữ + thông báo lỗi | ý đồ, biên, mục `JOB-`, đúng chữ client thấy trên màn hình |

Đọc **từng file** trong danh sách được giao, không lấy mẫu. File không chứa logic nghiệp vụ → trả tên + lý do cho Lead (Lead ghi `docs/logic/skip.md`, bảng `Đường dẫn | Lý do`), không tự bỏ qua.

### Mẫu mục (máy đọc, giữ đúng dạng)
```
### PG-<nhóm>-1 · Trang đặt lịch [Chắc chắn]
**Ai vào:** ...
**Thấy gì:** ...
**Làm được gì:** ...
**Kiểm tra nhập:** ...
**Trường hợp đặc biệt:** ...
Nguồn: `app/controllers/bookings_controller.rb:12`, `frontend/src/pages/Booking.tsx:40`
```
- Mã: `OV-` tổng quan · `ROLE-` vai trò + quyền · `F-` luồng · `PG-` trang · `DB-` dữ liệu · `ST-` trạng thái · `BR-` quy tắc · `JOB-` việc tự động + bên ngoài · `X-` chỗ chưa khớp · `Q-` câu hỏi cho client. Mã không trùng trong cả `docs/logic/` (thêm tên nhóm vào mã).
- Nhãn: `[Chắc chắn]` = đọc được rõ từ code · `[Suy đoán]` = code không nói rõ ý đồ. `X-`, `Q-` không cần nhãn.
- `PG-` đủ 5 phần in đậm như mẫu. **Làm được gì:** mỗi nút 1 dòng: điều kiện, kết quả, đi tới trang nào.
- Thân mục viết cho **client**: lời nghiệp vụ, không tên bảng / hàm / biến (trừ mục `DB-` ghi tên bảng 1 lần trong backtick). Dùng được: đoạn văn, gạch đầu dòng, bảng, khối ` ```mermaid ` (skill `agent-team:diagrams`).
- Nguồn `file:dòng` (đường dẫn từ gốc repo) **chỉ** nằm ở dòng `Nguồn:` cuối mục. Mọi mục trừ `OV-`, `Q-` phải có.
- Sơ đồ: `F-` flowchart, `ST-` stateDiagram, `DB-` erDiagram (1 sơ đồ mỗi nhóm bảng), `JOB-` gọi bên ngoài thì sequenceDiagram.

## 3. Tổng hợp (1 Scout, model theo cờ, sau khi mục 2 xong)
Sở hữu `docs/logic/00-tong-hop.md`. Đọc mọi `docs/logic/*.md` + KB, ghi:
- `OV-`: app làm gì, cho ai, bản đồ module (flowchart).
- `ROLE-`: mỗi vai trò 1 mục + 1 mục ma trận vai trò × việc được làm (bảng, không ô trống).
- `F-`: luồng đi qua nhiều trang, từ đầu tới cuối, kèm luồng chuyển trang.
- `X-`: **đối chiếu chéo**, mỗi chỗ lệch 1 mục: FE cho mà BE chặn (hoặc ngược lại), KB nói khác code, 2 quy tắc đá nhau, trang không vào được từ đâu, bảng / trường không ai dùng.
- `Q-`: chỗ code không nói được ý đồ (vì sao giới hạn là 3, vì sao vai trò X không được xoá), mỗi câu kèm đề xuất của team.

## 4. Đối chiếu app chạy thật (khi config có `E2E_CMD` và `APP_START_CMD`)
1 Scout (model theo cờ) chạy app, mở từng trang `PG-` theo từng vai trò bằng Playwright có sẵn: trang không mở được, nút không thấy, trang có mà chưa có mục → sửa mục hoặc thêm `X-`. Config thiếu 2 lệnh đó → bỏ qua và **ghi rõ trong báo cáo cuối**: "chưa đối chiếu với app chạy thật".

## 5. Kiểm và lặp (bắt buộc)
1. `.claude/agent-team/logic.py check`.
2. Còn `THIEU`: `logic.py todo` lấy đủ file chưa đọc, gọi lại **đúng Scout của nhóm đó** kèm lý do. Tối đa 3 vòng.
3. Hết 3 vòng vẫn `THIEU`: không giấu. HTML tự in khung "Bản này chưa soi hết code" kèm danh sách.

## 6. Dựng HTML và báo cáo
- `.claude/agent-team/logic.py build --title "Logic <tên app>"` → `docs/logic-review.html` (mở bằng double-click; sơ đồ vẽ sẵn khi máy có `mmdc`, không thì cần mạng để vẽ).
- Báo ngắn: model đã dùng, số mục theo nhóm, số `[Suy đoán]`, số `X-` / `Q-`, số file trong `skip.md`, kết quả `check`, có đối chiếu app chạy thật không. Cuối cùng đúng 1 việc user làm tiếp: mở `docs/logic-review.html`, bật "Chỉ xem mục cần xác nhận", đọc thử 5 mục rồi gửi client.

## 7. `import <file.json>` (client gửi lại file "Xuất kết quả")
1. `.claude/agent-team/logic.py import <file.json>` → `docs/logic/review.md` (Mã | Mục | Kết quả | Góp ý).
2. **Đúng** → trong file `docs/logic/` đổi nhãn mục thành `[Chắc chắn]`; mục khớp 1 dòng `BR-` trong KB thì 1 Scout đổi nhãn dòng đó thành `Confirmed` (nguồn: client duyệt, ngày).
3. **Sai / Góp ý** → không sửa code. Ghi `docs/logic/review.md` mục `## Backlog`, mỗi dòng 1 lệnh: `/agent-team:task "<mã>: <client muốn gì> (<file:dòng>)"` + loại task ước lượng. Góp ý chỉ là mô tả sai (code đúng) → sửa mục trong `docs/logic/`, không vào Backlog.
4. `logic.py build` lại. Báo: số Đúng / Sai / Góp ý / Chưa duyệt, số dòng Backlog, 1 việc làm tiếp (chạy dòng Backlog đầu).
