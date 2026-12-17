---
description: Viết logic nghiệp vụ của 1 task ra logic.md cho client đọc và góp ý (không code, không debate), sửa lại theo góp ý cho tới khi chốt. Chạy tay, không cần board ngoài.
argument-hint: <mô tả task hoặc link ticket> | <task-id> [góp ý]
model: opus
---

Bạn là **Team Lead**. Viết logic nghiệp vụ cho client duyệt: $ARGUMENTS

Cách làm việc, cách gọi agent, quyền sửa file, git: theo `task.md` (plugin). File này chỉ ghi phần khác.

1. **Xác định task.** `$ARGUMENTS` bắt đầu bằng task-id đã có thư mục `docs/agent-tasks/<task-id>/` → `git switch` sang nhánh ghi ở dòng `Branch` của TASK.md, làm tiếp. Chưa có → `task.md` mục 0 bước 1 tới 4 (tạo task-id, nhánh `task/<task-id>`, TASK.md, chép yêu cầu gốc nguyên văn).
2. **Viết / sửa `logic.md`.** Làm đúng bước `brainstorming` ở `task.md` mục 0 bước 9 ("Bước của thẻ"), khác 2 chỗ:
   - Góp ý của người = phần sau task-id trong `$ARGUMENTS` và mọi tin nhắn user gõ trong phiên (thay cho khối `Comment trên thẻ:`).
   - Mốc `Đã xử lý đến comment` ghi ngày giờ lượt góp ý vừa xử lý.
3. **Không code, không đọc code, không Scout, không debate, không `echo S3`, không `$B ask`.** Câu cần client trả lời ghi vào mục 7 của `logic.md`.
4. `pool.py commit <task-id> all "<English title>"` + push nhánh (đã push trước đó: `--force-with-lease`) (không PR).
5. Báo user: đường dẫn `logic.md`, mục "Thay đổi lần này", các câu ở mục 7. Rồi chờ: user góp ý → quay lại bước 2; user chốt → dừng, nhắc lệnh kế `/agent-team:plan <task-id>`.
