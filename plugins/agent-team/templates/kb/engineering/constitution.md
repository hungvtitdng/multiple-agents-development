# Constitution: nguyên tắc không thương lượng của dự án

> Chủ sở hữu: Architect. Tối đa 10 nguyên tắc, mỗi nguyên tắc 1 câu có chữ **PHẢI** / **KHÔNG ĐƯỢC**, kiểm được bằng code hoặc tài liệu. Quy tắc chi tiết nằm ở `coding-standards.md`, `backend.md`, `frontend.md`; file này chỉ giữ điều mà vi phạm là không được giao.
>
> Dùng ở đâu: Scout chép nguyên tắc liên quan vào `CONTEXT.md` · Architect ghi `Constitution: OK` hoặc `vi phạm C-n vì ...` cho từng phương án · code-reviewer coi vi phạm `C-n` là Critical.

- Phiên bản: 0.1.0 (MAJOR = bỏ / đổi nghĩa nguyên tắc · MINOR = thêm nguyên tắc · PATCH = sửa chữ)
- Sửa đổi: chỉ khi owner đồng ý; ghi `docs/decisions/` (lý do, task-id) rồi tăng phiên bản.

| Mã | Nguyên tắc | Vì sao | Kiểm bằng |
|---|---|---|---|
| C-1 | TODO (vd: Mọi API ghi dữ liệu PHẢI kiểm quyền ở BE, không tin FE) | | |
| C-2 | TODO (vd: Mọi AC PHẢI có ít nhất 1 test tự động PASS trước khi review) | | |
| C-3 | TODO (vd: KHÔNG ĐƯỢC thêm thư viện / service mới khi stack hiện có làm được) | | |
| C-4 | TODO (vd: Thay đổi schema PHẢI có migration rollback được) | | |
| C-5 | TODO (vd: KHÔNG ĐƯỢC log hoặc trả về dữ liệu nhạy cảm) | | |
