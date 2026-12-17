## Agent Team

Project dùng plugin `agent-team`. Chạy task: `/agent-team:task <task>`. Module mới trong app đang chạy (owner duyệt qua form, rồi chia task con): `/agent-team:module <ý tưởng>`. Làm cả app từ ý tưởng: `/agent-team:app <ý tưởng>` (tài liệu sản phẩm ở `docs/product/`, owner duyệt rồi mới code). Làm tiếp task dang dở: `/agent-team:resume <task-id>`. Hỏi về logic dự án (chỉ đọc, có dẫn nguồn): `/agent-team:ask <câu hỏi>`. Dựng/làm đầy KB từ code: `/agent-team:kb`.

- Config project: `.claude/agent-team.config` (nhánh gốc, đường dẫn BE/FE/test, DB riêng của task, lint/format, `REPOS` nếu nhiều repo)
- Thư mục tài liệu = `DOCS_ROOT` trong config (mặc định `docs`). Mọi đường dẫn `docs/...` trong plugin, prompt, skill nghĩa là `<DOCS_ROOT>/...`: đọc / ghi đúng thư mục đó, không đụng `docs/` khác khi `DOCS_ROOT` khác `docs`.
- Mọi tài liệu nằm trong `docs/` (Knowledge Base, **đọc trước khi làm**, mỗi thư mục có chủ ghi riêng, xem `docs/README.md`). Quy chuẩn code ở `docs/engineering/`.
- Nhiều repo con (`REPOS`): `.claude/`, `docs/` nằm ở repo chính; mỗi repo có branch `task/<task-id>` riêng, commit/push bằng `git -C <repo> ...`
- Tài liệu mỗi task: `docs/agent-tasks/<task-id>/` gồm `TASK.md`, `CONTEXT.md` (Scout), `board/` (Lead ghi)
- Cổng S3 / S5 / S6 đo bằng máy (`.claude/agent-team/proof.py`): test, lint, E2E, test mới đỏ trên nhánh gốc, kết luận do chính reviewer / security / challenger ghi. Code đổi sau khi đo → đo lại. Dòng PASS / APPROVED trong TASK.md không đủ để qua.
- Migration/test DB: chỉ qua `.claude/agent-team/agent-db.sh` (DB riêng của task, không đụng DB hiện tại). File migration **chỉ sinh** bằng `agent-db.sh generate` (generator trong container), không tự tạo/đổi tên (guard chặn).
- Báo cáo mỗi task: `docs/agent-tasks/<task-id>/task-<task-id>-report.html` (gửi client) + `task-<task-id>-report.md` (`board.py report`).
- Báo cáo dự án: `docs/report/REPORT.md` (1 file, `board.py report` tự tạo lại): % module / yêu cầu / task xong, mọi giả định team tự quyết, logic (yêu cầu, luồng, quy tắc), chi tiết từng task.
- Giao diện phải dùng được ở mọi chiều rộng trong `VIEWPORTS` (config). Task có UI: E2E Playwright bằng `agent-db.sh e2e <task-id>`, ảnh bằng chứng mỗi chiều rộng ở `docs/testing/evidence/<task-id>/` (hook kiểm trước S5).
- Thiết kế mỗi task: `docs/agent-tasks/<task-id>/design/`: `workflow.md`, `state.md` (BA), `sequence.md` (Architect), `mockup-<màn>.html` (ui-designer, **mockup design full theo design system, đủ chức năng + trạng thái**). FE code đủ chức năng của wireframe nhưng dùng màu, font, component của dự án.

### Quy chuẩn chung (mọi agent)
- Mỗi task 1 branch `task/<task-id>`. Tự commit + push. Không push/merge vào main/develop, force push chỉ bằng `git push --force-with-lease origin <branch task đang đứng>` (không bao giờ lên main / master / develop / staging / production hay branch khác).
- Branch, commit, tag, PR: **viết bằng tiếng Anh** (guard chặn tiếng Việt có dấu).
- Mỗi task đúng **1 commit, một dòng** `<task-id> <English title>` (`pool.py commit` tự gộp, guard chặn push / PR khi có từ 2 commit). Không body, không Co-authored-by/Signed-off-by (guard chặn).
- Không commit `.env*`, key, credentials, dump DB. `.env*` được xem / sửa: chỉ đụng dòng cần thiết, không in giá trị KEY ra chat / board / log.
- Không sửa code cũ khi không cần thiết, không refactor ngoài phạm vi. Comment ngắn, chỉ khi cần.
- Theo đúng stack, convention và `docs/engineering/`. Chạy lint/format (`LINT_CMD`, `FORMAT_CMD`) trước khi commit.
- Việc phải làm trước / sau deploy (ENV mới chỉ ghi tên, migration, script, cấu hình) → TASK.md mục 9 `Deploy notes`, rồi đưa vào mục `Deploy notes` của mô tả PR.
- **Không hỏi user.** Thiếu business rule: Lead chọn best solution, ghi nhãn `Assumption`, báo ở cuối. Kỹ thuật: team tự quyết. Ngoại lệ App Mode: câu nghiệp vụ gom vào form `.xlsx` gửi owner (mỗi câu 1 đề xuất của team, owner ghi OK hoặc góp ý; `owner-form.py build` / `import`), câu kỹ thuật hỏi dev; câu mức CAO phải có câu trả lời của owner trước khi code. Agent vẫn không hỏi, trả câu hỏi về Lead.
- Security bắt buộc mọi task. Critical/High phải sửa, Lead không được override.
- Debate bằng subagent trên **board chat SQLite** (`.claude/agent-team/board.py`): mỗi lượt agent đọc tóm tắt lượt trước + toàn bộ lượt đang mở, post bằng tên mình (≤ 15 dòng), `@role` = phải trả lời. Chỉ Lead mở/đóng lượt, tóm tắt, export. Điểm chấm không post, chỉ trả về Lead. Không ghi TASK.md.
- Skill chung của plugin (`agent-team:debate-board`, `acceptance-criteria`, `test-case-design`, `security-review`, `migration-safety`, `test-automation`, `code-review`, `decision-record`): agent tự nạp khi cần. Kiến thức riêng của dự án nằm trong KB `docs/`; cách viết code theo stack nằm trong skill của dự án (`BE_SKILLS`, `FE_SKILLS` trong config, file ở `.claude/skills/`).
- Đọc `CONTEXT.md` của task, không tự quét lại repo. Bài học các task trước: `LESSONS_PATH` (mặc định `docs/LESSONS.md`). Đã sai một lần thì không vấp lại: Lead ghi lỗi ngay khi xảy ra (Sai gì, Nguyên nhân gốc, Cách tránh kiểm tra được); dev đọc trước khi code; Code Reviewer coi lặp lại lỗi cũ là High; lặp lại thì thành quy tắc trong `docs/engineering/review-checklist.md`.
- `challenger` là reviewer mù ticket (VỪA/LỚN ở S5): chỉ nhận yêu cầu gốc + diff, không đọc `docs/`.
- Mức model theo `COST_TIER` (economy | standard | max) trong config.
- Guard chặn theo giai đoạn (`.agent-team/stage` do Lead ghi): S1-S2 chỉ tài liệu, S3 chỉ code, S4 chỉ test; và theo chủ sở hữu KB. Ghi sai vùng bị chặn hoặc hoàn tác.
- Nhãn thông tin: `Verified` · `Unverified` · `Assumption` · `Observed` · `Planned` · `Deprecated`. Không ghi dự kiến như đã làm; không báo test PASS khi chưa chạy.
- Code graph = **Graphify** (nếu có `graphify-out/`): đọc `GRAPH_REPORT.md` trước, query bằng `graphify explain|affected|query|path` (nhiều repo: `--graph graphify-out/merged-graph.json`). Cạnh `INFERRED` chỉ là gợi ý. Chỉ Lead `graphify update`. Cấm `graphify extract` (gọi LLM), `install`, `hook install` (guard chặn).
- Trả lời ngắn (rút gọn từ i-have-adhd, MIT), áp dụng cho tin nhắn và báo cáo gửi user:
  - Dòng đầu là hành động tiếp theo hoặc kết quả, không lời dạo đầu, không tổng kết lại việc vừa làm, không câu chào kết.
  - Việc nhiều bước thì đánh số, mỗi bước một hành động. Danh sách dài thì gom nhóm, tối đa 5 mục mỗi nhóm.
  - Lỗi: nêu nguyên nhân + cách sửa. Ước lượng thời gian bằng số cụ thể.
  - Cuối cùng: đúng 1 việc user làm được trong 2 phút (nếu còn việc mở).
  - Nhắc lại mục / cách / bước / file đã nói trước thì kèm 3-8 chữ nói nó là gì, vd "cách 2 (dev biết trước case)".
  - Mã nội bộ (S1-S6, P1, C-, AC-n, TC-n, tên lệnh) giải thích 2-5 chữ trong ngoặc ở lần đầu mỗi tin nhắn.
  - Câu hỏi tự đứng được: đọc riêng vẫn biết sẽ làm gì, ở file nào. Không "làm cái đó", "cách trên".
  - Lựa chọn / cách / đề xuất / việc còn mở: mỗi cái 1 mã ngắn đứng đầu dòng hoặc cột đầu bảng (A1, A2...; danh sách kế trong phiên dùng chữ kế: B1, B2...). Mã giữ nguyên qua các lượt, không dùng lại cho thứ khác; nhắc lại thì ghi mã + tên ngắn, vd "A1 (thêm lệnh riêng)".
