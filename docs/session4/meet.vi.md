# Session 4 · Kiểm tra Google Meet và Vexa

Mục tiêu là ghi đủ hai phía trong ba cuộc gọi Google Meet, mỗi cuộc 30 phút. Trên cùng ba cuộc gọi, kiểm tra Vexa có trả về các đoạn chép lời khi đang họp và có tải được bản ghi sau khi kết thúc hay không.

## Thử thu âm trên máy

Chạy `node experiments/capture/server.mjs` từ thư mục gốc nếu trang chưa mở. Dùng Chrome hoặc Edge trên máy tính và mở http://127.0.0.1:4173/. Nếu trang đã mở trước khi cập nhật, tải lại trang trước khi ghi.

1. Chuẩn bị một người ở thiết bị khác. Dùng tai nghe và nội dung thử nghiệm. Đọc thông báo, lưu sự đồng ý bằng văn bản của từng người theo [checklist](../recording.vi.md). Nếu dùng Vexa, thông báo riêng việc bot tham gia, xử lý âm thanh và chép lời.
2. Mở Google Meet, đánh dấu ô xác nhận trong HopTrace, chọn **Bắt đầu ghi**, chọn tab Meet và bật chia sẻ âm thanh của thẻ. Cấp quyền micrô.
3. Lần lượt nói một câu ngắn ở mỗi phía. Thanh **Micrô** cần phản ứng khi bạn nói, thanh **Âm thanh của thẻ** cần phản ứng khi người bên kia nói. Nếu thiếu tín hiệu, dừng và kiểm tra lại trước khi bắt đầu cuộc thử 30 phút.
4. Trong 20 giây đầu, khoảng phút 15 và 20 giây cuối, hai người nói lần lượt. Chẳng hạn, mỗi người đọc tên phía của mình và mốc kiểm tra. Duy trì hội thoại giữa các mốc để bot không rời phòng vì im lặng.
5. Sau 30 phút, chọn **Dừng ghi**. Bấm **Đầu đoạn**, **Giữa đoạn** và **Cuối đoạn** để nghe cả hai phía. Lưu WAV ngoài repo trước khi bắt đầu lượt tiếp theo. Ghi nhận đoạn mất tiếng nếu có.

Để kiểm tra thời lượng và sự hiện diện của tín hiệu tại ba mốc trong một tệp WAV đã lưu, chạy lệnh sau với đường dẫn của bạn. Phép kiểm tra này không xác định được ai đang nói.

```powershell
python -B -X utf8 experiments/meet/session4.py check 'C:\duong-dan-rieng\meet-01.wav'
```
