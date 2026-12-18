# Glossary

> Chủ sở hữu: BA. Nhãn mỗi mục: `Verified` / `Unverified` / `Planned` / `Deprecated` (+ `Assumption`, `Observed` nếu suy từ code). Ghi nguồn (task-id hoặc file) và `verified-at: <commit>`. Chỉ sửa phần bị ảnh hưởng, không ghi đè cả file.

## Thuật ngữ của dự án
> Từ riêng của dự án ghi ở đây. Trùng với từ mặc định bên dưới thì dòng ở đây thắng.

| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|

## Thuật ngữ IT mặc định
> Plugin để sẵn. Dự án không dùng nhóm nào thì xoá nhóm đó.

### Dữ liệu
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| record | 1 dòng dữ liệu được lưu | mặc định plugin |
| field | 1 ô thông tin của record | mặc định plugin |
| ID | Mã định danh duy nhất | mặc định plugin |
| soft delete | Xoá tạm, còn khôi phục được | mặc định plugin |
| hard delete | Xoá vĩnh viễn, không khôi phục được | mặc định plugin |
| data | Dữ liệu | mặc định plugin |
| table | Bảng dữ liệu | mặc định plugin |
| row / column | Dòng / cột của bảng | mặc định plugin |
| key / value | Tên thông tin / giá trị của nó | mặc định plugin |
| default | Giá trị có sẵn khi chưa chọn | mặc định plugin |
| null | Chưa có giá trị | mặc định plugin |
| duplicate | Bị trùng | mặc định plugin |
| format | Định dạng | mặc định plugin |
| required / optional | Bắt buộc nhập / không bắt buộc | mặc định plugin |
| validate | Kiểm dữ liệu nhập có hợp lệ không | mặc định plugin |

### File
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| file | Tệp được tải lên hệ thống | mặc định plugin |
| document | File tài liệu (PDF, Word, Excel...) | mặc định plugin |
| folder | Thư mục chứa file | mặc định plugin |
| thumbnail | Ảnh thu nhỏ của ảnh gốc | mặc định plugin |
| storage | Nơi lưu file | mặc định plugin |
| image / video | File ảnh / file video | mặc định plugin |
| PDF, CSV, Excel, zip | Các loại file thông dụng | mặc định plugin |
| attachment | File đính kèm | mặc định plugin |
| preview | Xem trước không cần tải về | mặc định plugin |
| URL | Địa chỉ web | mặc định plugin |
| link | Đường dẫn bấm để mở | mặc định plugin |
| path | Đường dẫn tới file trong storage | mặc định plugin |

### Thao tác
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| upload | Tải file lên | mặc định plugin |
| download | Tải file về | mặc định plugin |
| import | Nhập dữ liệu từ file vào | mặc định plugin |
| export | Xuất dữ liệu ra file | mặc định plugin |
| clone | Nhân bản thành 1 bản mới | mặc định plugin |
| create / update / delete | Tạo / sửa / xoá | mặc định plugin |
| save / cancel | Lưu / huỷ thao tác | mặc định plugin |
| submit | Gửi form đi | mặc định plugin |
| copy / paste | Sao chép / dán | mặc định plugin |
| undo | Hoàn tác bước vừa làm | mặc định plugin |
| restore | Khôi phục cái đã xoá | mặc định plugin |
| archive | Cất vào lưu trữ, không xoá | mặc định plugin |
| sync | Đồng bộ dữ liệu giữa 2 nơi | mặc định plugin |
| merge | Gộp nhiều cái thành 1 | mặc định plugin |
| reset | Đưa về trạng thái ban đầu | mặc định plugin |
| refresh | Tải lại để thấy dữ liệu mới | mặc định plugin |
| drag and drop | Kéo thả | mặc định plugin |

### Tài khoản và quyền
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| user | Người dùng có tài khoản | mặc định plugin |
| role | Vai trò của user | mặc định plugin |
| permission | Quyền được làm 1 việc | mặc định plugin |
| login / logout | Đăng nhập / đăng xuất | mặc định plugin |
| token | Mã xác thực của phiên đăng nhập | mặc định plugin |
| account | Tài khoản | mặc định plugin |
| admin | Người quản trị | mặc định plugin |
| guest | Người chưa đăng nhập | mặc định plugin |
| password | Mật khẩu | mặc định plugin |
| sign up | Đăng ký tài khoản | mặc định plugin |
| profile | Thông tin cá nhân của user | mặc định plugin |
| session | Phiên đăng nhập | mặc định plugin |
| OTP | Mã dùng 1 lần | mặc định plugin |
| SSO | Đăng nhập 1 lần dùng cho nhiều hệ thống | mặc định plugin |

### Màn hình
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| form | Màn nhập liệu | mặc định plugin |
| button | Nút bấm | mặc định plugin |
| popup | Hộp nổi lên trên màn hình | mặc định plugin |
| dropdown | Danh sách chọn xổ xuống | mặc định plugin |
| tab | Thẻ chuyển nội dung trong 1 màn | mặc định plugin |
| page | 1 trang của app | mặc định plugin |
| layout | Bố cục màn hình | mặc định plugin |
| header / footer | Phần đầu / phần cuối trang | mặc định plugin |
| sidebar | Cột menu bên cạnh | mặc định plugin |
| menu | Danh sách mục để chuyển trang | mặc định plugin |
| modal | Hộp phủ lên màn, phải đóng mới làm tiếp | mặc định plugin |
| tooltip | Chú thích hiện khi rê chuột | mặc định plugin |
| input | Ô nhập | mặc định plugin |
| checkbox / radio | Ô tích nhiều lựa chọn / chọn 1 | mặc định plugin |
| toggle | Nút gạt bật tắt | mặc định plugin |
| label / placeholder | Tên ô nhập / chữ gợi ý trong ô | mặc định plugin |
| icon | Biểu tượng | mặc định plugin |

### Danh sách và báo cáo
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| filter | Lọc theo điều kiện | mặc định plugin |
| search | Tìm theo từ khoá | mặc định plugin |
| sort | Sắp xếp thứ tự | mặc định plugin |
| pagination | Chia danh sách thành nhiều trang | mặc định plugin |
| dashboard | Màn tổng quan số liệu | mặc định plugin |
| list / grid | Hiển thị dạng danh sách / dạng lưới | mặc định plugin |
| item | 1 mục trong danh sách | mặc định plugin |
| detail | Màn xem chi tiết 1 mục | mặc định plugin |
| tag | Nhãn gắn để phân loại | mặc định plugin |
| category | Danh mục | mặc định plugin |
| report | Báo cáo | mặc định plugin |
| chart | Biểu đồ | mặc định plugin |
| bulk action | Thao tác trên nhiều mục cùng lúc | mặc định plugin |

### Hệ thống
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| API | Cổng để phần mềm gọi nhau | mặc định plugin |
| database | Nơi lưu dữ liệu | mặc định plugin |
| server | Máy chạy hệ thống | mặc định plugin |
| cache | Bản lưu tạm để chạy nhanh hơn | mặc định plugin |
| log | Nhật ký ghi lại việc đã xảy ra | mặc định plugin |
| backend / frontend | Phần xử lý phía sau / phần người dùng thấy | mặc định plugin |
| web / app / mobile | Bản chạy trên trình duyệt / ứng dụng / điện thoại | mặc định plugin |
| browser | Trình duyệt | mặc định plugin |
| domain | Tên miền | mặc định plugin |
| endpoint | 1 địa chỉ cụ thể của API | mặc định plugin |
| request / response | Yêu cầu gửi đi / kết quả trả về | mặc định plugin |
| webhook | Hệ thống khác tự báo khi có sự kiện | mặc định plugin |
| queue | Hàng chờ xử lý lần lượt | mặc định plugin |
| job | 1 việc chạy ngầm | mặc định plugin |
| integration | Kết nối với hệ thống khác | mặc định plugin |
| config | Cấu hình | mặc định plugin |
| timeout | Quá thời gian chờ | mặc định plugin |

### Vận hành
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| deploy | Đưa bản mới lên chạy thật | mặc định plugin |
| bug | Lỗi phần mềm | mặc định plugin |
| backup | Bản sao lưu dữ liệu | mặc định plugin |
| cron job | Việc chạy tự động theo lịch | mặc định plugin |
| release | Bản phát hành | mặc định plugin |
| version | Phiên bản | mặc định plugin |
| hotfix | Bản sửa lỗi gấp | mặc định plugin |
| rollback | Quay về bản trước | mặc định plugin |
| staging / production | Môi trường thử / môi trường chạy thật | mặc định plugin |
| migration | Chuyển đổi cấu trúc hoặc dữ liệu cũ sang mới | mặc định plugin |
| monitoring | Theo dõi hệ thống đang chạy | mặc định plugin |
| downtime | Thời gian hệ thống ngừng chạy | mặc định plugin |
| maintenance | Bảo trì | mặc định plugin |

### Trạng thái và quy trình
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| status | Trạng thái | mặc định plugin |
| draft | Bản nháp, chưa gửi | mặc định plugin |
| pending | Đang chờ xử lý | mặc định plugin |
| active / inactive | Đang dùng / ngừng dùng | mặc định plugin |
| approve / reject | Duyệt / từ chối | mặc định plugin |
| publish | Phát hành cho người khác thấy | mặc định plugin |
| workflow | Chuỗi bước xử lý 1 việc | mặc định plugin |
| deadline | Hạn chót | mặc định plugin |
| history | Lịch sử thay đổi | mặc định plugin |

### Thông báo và liên lạc
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| notification | Thông báo gửi tới user | mặc định plugin |
| email / SMS | Thư điện tử / tin nhắn điện thoại | mặc định plugin |
| push notification | Thông báo đẩy tới thiết bị | mặc định plugin |
| template | Mẫu soạn sẵn | mặc định plugin |
| comment | Bình luận | mặc định plugin |
| mention | Nhắc tên 1 user | mặc định plugin |
| reminder | Lời nhắc theo lịch | mặc định plugin |
| subscribe | Đăng ký nhận thông báo | mặc định plugin |

### Bảo mật
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| authentication | Xác minh bạn là ai | mặc định plugin |
| authorization | Kiểm bạn được làm gì | mặc định plugin |
| 2FA | Xác thực 2 bước | mặc định plugin |
| encryption | Mã hoá | mặc định plugin |
| captcha | Bài kiểm chống máy tự động | mặc định plugin |
| rate limit | Giới hạn số lần gọi trong 1 khoảng thời gian | mặc định plugin |
| expire | Hết hạn | mặc định plugin |

### Lỗi và hiệu năng
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| error / warning | Lỗi / cảnh báo | mặc định plugin |
| loading | Đang tải | mặc định plugin |
| retry | Thử lại | mặc định plugin |
| crash | Ứng dụng tự tắt do lỗi | mặc định plugin |
| performance | Tốc độ chạy | mặc định plugin |
| limit | Giới hạn | mặc định plugin |
| offline / online | Mất mạng / có mạng | mặc định plugin |

### Thanh toán
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| order | Đơn hàng | mặc định plugin |
| cart | Giỏ hàng | mặc định plugin |
| checkout | Bước thanh toán | mặc định plugin |
| payment | Khoản thanh toán | mặc định plugin |
| invoice | Hoá đơn | mặc định plugin |
| refund | Hoàn tiền | mặc định plugin |
| coupon | Mã giảm giá | mặc định plugin |
| subscription | Gói trả tiền định kỳ | mặc định plugin |

### Làm dự án
| Thuật ngữ | Nghĩa | Nguồn |
|---|---|---|
| task / ticket | Đầu việc / thẻ việc trên board | mặc định plugin |
| feature | Tính năng | mặc định plugin |
| scope | Phạm vi công việc | mặc định plugin |
| MVP | Bản tối thiểu dùng được | mặc định plugin |
| sprint | Chu kỳ làm việc ngắn | mặc định plugin |
| backlog | Danh sách việc chờ làm | mặc định plugin |
| demo | Buổi trình bày sản phẩm | mặc định plugin |
| feedback | Góp ý | mặc định plugin |
| test | Kiểm thử | mặc định plugin |
