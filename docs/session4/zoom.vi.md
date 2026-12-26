# Session 4 · Xác minh quyền tham gia Zoom

**Quyết định ngày 26/12/2026.** Hoãn Zoom beta khỏi v1 theo mục 14 của đặc tả. Chưa có căn cứ bằng văn bản và luồng ủy quyền người dùng đã xác minh cho cách Vexa Hosted tham gia cuộc họp Zoom.

## Điều kiện từ Zoom

Khi ứng dụng Meeting SDK tham gia cuộc họp bên ngoài tài khoản của ứng dụng, Zoom yêu cầu gắn hoạt động với người dùng. Người dùng có thể ủy quyền qua OAuth để ứng dụng lấy mã OBF và cho bot tham gia thay mặt mình. Zoom cũng mô tả ZAK để tham gia với danh tính người dùng và RTMS để truy cập nội dung qua cơ chế do chủ trì kiểm soát. [Thông báo của Zoom](https://developers.zoom.us/changelog/meeting-sdk/requiring-authorization-for-meetings-joined-outside-of-an-apps-account/) · [Hướng dẫn OBF](https://developers.zoom.us/docs/meeting-sdk/auth/obf/)
