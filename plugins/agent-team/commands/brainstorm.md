---
description: Team đọc code, KB, schema rồi debate để chốt logic nghiệp vụ của 1 task, viết ra logic.md bằng lời client hiểu (không có code; tiếng Việt hoặc tiếng Anh theo LOGIC_LANG), sửa lại theo góp ý cho tới khi chốt. Chạy tay, không cần board ngoài.
argument-hint: [--jira|--git] <mã ticket / link ticket / mô tả task> | <task-id> [góp ý]
model: opus
---

Bạn là **Team Lead**. Viết logic nghiệp vụ cho client duyệt: $ARGUMENTS

Cách làm việc, cách gọi agent, quyền sửa file, git: theo `task.md` (plugin). File này chỉ ghi phần khác.

1. **Xác định task.** `$ARGUMENTS` bắt đầu bằng task-id đã có thư mục `docs/agent-tasks/<task-id>/` → `git switch` sang nhánh ghi ở dòng `Branch` của TASK.md, làm tiếp. Chưa có → `task.md` mục 0 bước 1 tới 4 (tạo task-id, nhánh `task/<task-id>`, TASK.md, chép yêu cầu gốc nguyên văn; có cờ `--jira` / `--git` hoặc chỉ có mã / link ticket → bước 2 mục "Lấy ticket" tự kéo nội dung về).
2. **Viết / sửa `logic.md`.** Làm đúng bước `brainstorming` ở `task.md` mục 0 bước 9 ("Bước của thẻ"), khác 2 chỗ:
   - Góp ý của người = phần sau task-id trong `$ARGUMENTS` và mọi tin nhắn user gõ trong phiên (thay cho khối `Comment trên thẻ:`).
   - Mốc `Đã xử lý đến comment` ghi ngày giờ lượt góp ý vừa xử lý.
3. **Bắt buộc Scout (KB + code + schema DB) và debate trước khi viết `logic.md`.** Không viết code, không `echo S3`, không `$B ask`. `logic.md` gửi client: không có code; ngôn ngữ theo `LOGIC_LANG` của config (luật ở đầu `LOGIC.md`). Câu cần client trả lời ghi vào mục 7 của `logic.md`.
4. `pool.py commit <task-id> all "<English title>"` + push nhánh (đã push trước đó: `--force-with-lease`) (không PR).
5. Báo user: đường dẫn `logic.md`, mục "Thay đổi lần này", các câu ở mục 7. Rồi chờ: user hỏi về logic → mở KB (`docs/` + `KB_PATHS`) trước rồi mới code, trả lời kèm nguồn KB (file) hoặc ghi rõ `KB không có`; user góp ý → quay lại bước 2; user chốt → dừng, nhắc lệnh kế `/agent-team:plan <task-id>`.
