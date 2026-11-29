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
**Mục đích:** 1 câu: trang này giúp ai làm việc gì.
**Ai vào:** vai trò nào, vào từ trang / nút / link nào, cần điều kiện gì.
**Thấy gì:** từng khối trên màn: dữ liệu nào, của ai, lọc, tìm, sắp xếp, phân trang, số liệu tính thế nào.
**Làm được gì:** mỗi nút / link / thao tác 1 dòng: ai thấy nút, điều kiện bấm được, có hỏi xác nhận không.
**Kiểm tra nhập:** mỗi ô nhập 1 dòng: bắt buộc, kiểu, giới hạn, đúng câu thông báo lỗi client thấy.
**Sau khi làm:** mỗi thao tác: lưu / đổi gì, trạng thái đổi ra sao, gửi email / thông báo gì cho ai.
**Đi tới:** các trang đi tới được từ đây và khi nào.
**Trường hợp đặc biệt:** rỗng, đang tải, lỗi, không có quyền, dữ liệu bị người khác đổi, bấm 2 lần.
Nguồn: `app/controllers/bookings_controller.rb:12`, `frontend/src/pages/Booking.tsx:40`
```
- Mã: `OV-` tổng quan · `ROLE-` vai trò + quyền · `F-` luồng · `PG-` trang · `DB-` dữ liệu · `ST-` trạng thái · `BR-` quy tắc · `JOB-` việc tự động + bên ngoài · `X-` chỗ chưa khớp · `Q-` câu hỏi cho client. Mã không trùng trong cả `docs/logic/` (thêm tên nhóm vào mã).
- Nhãn: `[Chắc chắn]` = đọc được rõ từ code · `[Suy đoán]` = code không nói rõ ý đồ. `X-`, `Q-` không cần nhãn.
- `PG-` đủ **8 phần** in đậm như mẫu, **mỗi trang 1 mục riêng** (không gộp 2 trang, kể cả trang tạo và trang sửa). Popup / drawer / tab có logic riêng ghi thành `#### <tên>` trong mục của trang chứa nó. Phần nào không có thì ghi "Không có", không bỏ dòng.
- `BR-` đủ 3 phần in đậm: `**Khi nào:**` (lúc nào quy tắc chạy), `**Ngoại lệ:**`, `**Ví dụ:**` (1 ví dụ bằng số / ngày thật). Công thức ghi đủ từng bước tính.
- `F-`, `ST-` bắt buộc có khối mermaid; `F-` kèm các bước đánh số (ai làm, ở trang nào). `ST-` kèm bảng: từ trạng thái nào → sang trạng thái nào, ai làm, điều kiện.
- `DB-` bắt buộc có bảng `Trường | Ý nghĩa | Bắt buộc | Giá trị cho phép`, mỗi trường 1 dòng.
- Thân mục viết cho **client**: lời nghiệp vụ, không tên bảng / hàm / biến (trừ mục `DB-` ghi tên bảng 1 lần trong backtick). Dùng được: đoạn văn, gạch đầu dòng, bảng, khối ` ```mermaid ` (skill `agent-team:diagrams`).
- Scout **không** ghi dòng `Đã kiểm:` (đọc code không phải kiểm; Lead ghi sau mục 4).
- Nguồn `file:dòng` (đường dẫn từ gốc repo) **chỉ** nằm ở dòng `Nguồn:` cuối mục. Mọi mục trừ `OV-`, `Q-` phải có.
- Sơ đồ: `F-` flowchart, `ST-` stateDiagram, `DB-` erDiagram (1 sơ đồ mỗi nhóm bảng), `JOB-` gọi bên ngoài thì sequenceDiagram.

## 3. Tổng hợp (1 Scout, model theo cờ, sau khi mục 2 xong)
Sở hữu `docs/logic/00-tong-hop.md`. Đọc mọi `docs/logic/*.md` + KB, ghi:
- `OV-`: app làm gì, cho ai, bản đồ module (flowchart).
- `ROLE-`: mỗi vai trò 1 mục + 1 mục ma trận vai trò × việc được làm (bảng, không ô trống).
- `F-`: luồng đi qua nhiều trang, từ đầu tới cuối, kèm luồng chuyển trang.
- **`docs/logic/pages.md`** (Scout này sở hữu): bảng `Route | Trang | Mã`, **mọi trang của app** lấy từ router FE / BE (kể cả trang lỗi, trang đăng nhập, trang admin), mỗi dòng 1 mã `PG-` riêng. `logic.py check` chặn khi trang trong bảng chưa có mục, mục chưa có trong bảng, hoặc 2 trang chung 1 mã.
- `X-`: **đối chiếu chéo**, mỗi chỗ lệch 1 mục: FE cho mà BE chặn (hoặc ngược lại), KB nói khác code, 2 quy tắc đá nhau, trang không vào được từ đâu, bảng / trường không ai dùng.
- `Q-`: chỗ code không nói được ý đồ (vì sao giới hạn là 3, vì sao vai trò X không được xoá), mỗi câu kèm đề xuất của team.

## 4. Kiểm thật (BẮT BUỘC, không có bước này thì không có file gửi client)
Đọc code không phải là kiểm. Mỗi mục phải có dòng `Đã kiểm:` ngay trên dòng `Nguồn:`:

| Mục | Cách kiểm được chấp nhận |
|---|---|
| `BR-`, `ST-`, `F-` | `Test tự động` hoặc `Bấm thử trên app` |
| `PG-` | `Bấm thử trên app` (trang ghi `**Làm được gì:** Không có` thì `Mở trên app` là đủ) |
| `ROLE-` | `Test tự động`, `Bấm thử trên app` hoặc `Mở trên app` |
| `JOB-` | như `BR-`, hoặc `Không kiểm được · <lý do>` (cần hệ thống thật của client: cổng thanh toán, mail...) |
| `OV-`, `DB-`, `X-`, `Q-` | không cần |

```
Đã kiểm: Test tự động · `tests/Feature/GoalTest.php:42`
Đã kiểm: Bấm thử trên app · `docs/testing/evidence/logic/PG-idp-1.png`
Đã kiểm: Không kiểm được · cần tài khoản gửi mail thật của client
```

**4a. Test tự động** (1 `agent-team:test-executor`, model theo cờ): chạy **toàn bộ** bộ test có sẵn trên DB riêng (`agent-db.sh`), trả lệnh + số pass / fail; Lead ghi `docs/logic/test-run.md` (lệnh, số pass / fail, dòng `Kết quả: PASS` hoặc `Kết quả: FAIL`; agent không ghi được `docs/logic/`). Rồi nối từng `BR-` / `ST-` / `F-` với test **khẳng định đúng quy tắc đó** (`file test:dòng`); test chỉ chạm tới mà không khẳng định thì không tính. Test fail → mục liên quan thành 1 mục `X-` (mô tả nói A, test nói B), không ghi `Test tự động`.

**4b. Bấm thử trên app** (`agent-team:test-executor`, model theo cờ, mỗi agent ≤ 8 trang, tối đa 4 agent cùng lúc): chạy app trên **bản DB sao chép** (`agent-db.sh`, không đụng dữ liệu thật), dùng Playwright có sẵn. Với mỗi trang `PG-` × mỗi vai trò:
1. Mở trang, so với **Ai vào** / **Thấy gì**.
2. Bấm **từng nút** trong **Làm được gì** (gửi, duyệt, trả về, lưu, xoá, huỷ), kể cả nhập sai để thấy thông báo ở **Kiểm tra nhập**.
3. So kết quả với **Sau khi làm** / **Đi tới** (dữ liệu đổi, trạng thái, thông báo, trang tới).
4. Chụp ảnh sau mỗi thao tác vào `docs/testing/evidence/logic/<mã>-<n>.png`.
5. Mỗi `BR-` / `ST-` / `F-` chưa có test tự động: làm đúng tình huống của quy tắc (kể cả **Ngoại lệ**) và chụp ảnh.

Agent trả bảng `Mã | Cách kiểm | Bằng chứng | Khớp / Lệch (lệch thế nào)`. Lead ghi dòng `Đã kiểm:` vào từng mục. **Lệch → sửa mục theo đúng cái app làm** + thêm 1 mục `X-`; không sửa code.

Config thiếu `APP_START_CMD` / `E2E_CMD` (không chạy được app) → **dừng**, báo user điền config. Không dựng file gửi client.

## 5. Kiểm và lặp (bắt buộc)
1. `.claude/agent-team/logic.py check`.
2. Còn `THIEU`: `logic.py todo` in `FILE` (chưa đọc → gọi lại đúng Scout của nhóm), `KIEM <mã>` (chưa kiểm thật → gọi lại test-executor mục 4). Tối đa 3 vòng.
3. Hết 3 vòng vẫn `THIEU`: không giấu, **không có file gửi client**. `build` chỉ ra `docs/logic-draft.html` (ghi "BẢN NHÁP, KHÔNG GỬI CLIENT" + danh sách thiếu) và gỡ `docs/logic-review.html` cũ.

## 6. Dựng HTML và báo cáo
- `.claude/agent-team/logic.py build --title "Logic <tên app>"` → `docs/logic-review.html` khi `check` đủ, còn thiếu thì `docs/logic-draft.html` (mở bằng double-click; sơ đồ vẽ sẵn khi máy có `mmdc`, không thì cần mạng để vẽ).
- Báo ngắn: model đã dùng, số mục theo nhóm, số `[Suy đoán]`, số `X-` / `Q-`, số file trong `skip.md`, kết quả `check`, số mục theo cách kiểm (Test tự động / Bấm thử / Mở / Không kiểm được), kết quả bộ test. Cuối cùng đúng 1 việc user làm tiếp: mở `docs/logic-review.html`, bật "Chỉ xem mục cần xác nhận", đọc thử 5 mục rồi gửi client. Chỉ có bản nháp → việc tiếp là mục thiếu đầu tiên, **không** bảo user gửi client.

## 7. `import <file.json>` (client gửi lại file "Xuất kết quả")
1. `.claude/agent-team/logic.py import <file.json>` → `docs/logic/review.md` (Mã | Mục | Kết quả | Góp ý).
2. **Đúng** → trong file `docs/logic/` đổi nhãn mục thành `[Chắc chắn]`; mục khớp 1 dòng `BR-` trong KB thì 1 Scout đổi nhãn dòng đó thành `Confirmed` (nguồn: client duyệt, ngày).
3. **Sai / Góp ý** → không sửa code. Ghi `docs/logic/review.md` mục `## Backlog`, mỗi dòng 1 lệnh: `/agent-team:task "<mã>: <client muốn gì> (<file:dòng>)"` + loại task ước lượng. Góp ý chỉ là mô tả sai (code đúng) → sửa mục trong `docs/logic/`, không vào Backlog.
4. `logic.py build` lại. Báo: số Đúng / Sai / Góp ý / Chưa duyệt, số dòng Backlog, 1 việc làm tiếp (chạy dòng Backlog đầu).
