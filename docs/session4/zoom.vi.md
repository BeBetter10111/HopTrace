# Session 4 · Xác minh quyền tham gia Zoom

**Quyết định ngày 26/12/2026.** Hoãn Zoom beta khỏi v1 theo mục 14 của đặc tả. Chưa có căn cứ bằng văn bản và luồng ủy quyền người dùng đã xác minh cho cách Vexa Hosted tham gia cuộc họp Zoom.

## Điều kiện từ Zoom

Khi ứng dụng Meeting SDK tham gia cuộc họp bên ngoài tài khoản của ứng dụng, Zoom yêu cầu gắn hoạt động với người dùng. Người dùng có thể ủy quyền qua OAuth để ứng dụng lấy mã OBF và cho bot tham gia thay mặt mình. Zoom cũng mô tả ZAK để tham gia với danh tính người dùng và RTMS để truy cập nội dung qua cơ chế do chủ trì kiểm soát. [Thông báo của Zoom](https://developers.zoom.us/changelog/meeting-sdk/requiring-authorization-for-meetings-joined-outside-of-an-apps-account/) · [Hướng dẫn OBF](https://developers.zoom.us/docs/meeting-sdk/auth/obf/)

## Đối chiếu với Vexa

Vexa 0.12.x mô tả cách tham gia bằng ứng dụng web của Zoom. Tài liệu ghi rõ phiên bản này chưa có đường tích hợp SDK gốc và OBF. Tài liệu hiện có chưa giải thích cách người dùng cấp quyền và cách bot được gắn với người đó trong luồng web. Đây là điểm chưa xác minh được cho HopTrace. [Tài liệu Zoom của Vexa](https://docs.vexa.ai/how-to/zoom-transcript-api)

## Điều kiện xem xét lại

Trước khi mở lại beta, cần tài liệu từ nhà cung cấp về phương thức được phép, quy trình cấp và thu hồi quyền, cách người dùng và chủ trì nhận biết bot, cùng kết quả kiểm tra trên tài khoản thử nghiệm. Sau khi xác minh, áp dụng điều kiện Gate 1, P0 ổn định và yêu cầu 8/10 cuộc gọi thành công của CAP-9.
