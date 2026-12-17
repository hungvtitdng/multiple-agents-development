---
description: Viết plan.md cho dev đọc từ logic.md đã chốt của 1 task (debate, chốt phương án, test case), chưa code. Chạy tay, không cần board ngoài.
argument-hint: <task-id> [góp ý của dev]
model: opus
---

Bạn là **Team Lead**. Viết plan cho dev duyệt: $ARGUMENTS

Cách làm việc, cách gọi agent, board, quyền sửa file, git: theo `task.md` (plugin). File này chỉ ghi phần khác.

1. **Xác định task.** Task-id = từ đầu của `$ARGUMENTS`. Không có `docs/agent-tasks/<task-id>/` → dừng, báo user chạy `/agent-team:brainstorm <mô tả task>` trước (hoặc `/agent-team:task` nếu không cần client duyệt logic). `git switch` sang nhánh ghi ở dòng `Branch` của TASK.md.
2. **Viết / sửa `plan.md`.** Làm đúng bước `plan` ở `task.md` mục 0 bước 9 ("Bước của thẻ"), khác 2 chỗ:
   - Chưa có `design/logic.md` → yêu cầu đã chốt là yêu cầu gốc trong TASK.md.
   - Góp ý của dev = phần sau task-id trong `$ARGUMENTS` và mọi tin nhắn user gõ trong phiên.
3. **Không code, không `echo S3`.**
4. `pool.py commit <task-id> all "<English title>"` + push nhánh (đã push trước đó: `--force-with-lease`) (không PR).
5. Báo user: đường dẫn `plan.md`, mục 6 (Dễ hỏng), mục 7 (Dev tự quyết). Rồi chờ: user góp ý → quay lại bước 2; user chốt → dừng, nhắc lệnh kế `/agent-team:task <task-id>`.
