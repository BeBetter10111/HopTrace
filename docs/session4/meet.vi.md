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

## Thử Vexa trên cùng cuộc gọi

Vexa công bố tín dụng dùng thử cho tài khoản mới. Kiểm tra số dư thực tế và cấu hình nạp tiền trước khi chạy. Nếu chưa có tín dụng, tiếp tục phần thu âm cục bộ. [Bảng giá Vexa](https://vexa.ai/pricing)

1. Đăng nhập [Vexa](https://vexa.ai/signin) và lấy khóa API từ trang tài khoản. Chạy lệnh sau trong PowerShell. Khóa được nhập ẩn khi chưa có biến `VEXA_API_KEY`.

   ```powershell
   python -B -X utf8 experiments/meet/session4.py run
   ```

2. Nhập liên kết Meet và tên chủ trì. Đối chiếu mã phòng và tên chủ trì với cuộc gọi đang mở. Chỉ nhập `MEET` khi mọi người đã đồng ý và bạn đã xác nhận chi phí. Nhấn Enter để hủy trước khi gọi bot.
3. Cho **HopTrace Recorder** vào phòng. Bắt đầu thu âm trong trình duyệt khi bot vào. Công cụ kiểm tra phụ đề mỗi hai giây và đếm các đoạn nhận khi bot đang hoạt động. Bản tạm và bản xác nhận của cùng đoạn chỉ được tính một lần. [Tài liệu Google Meet của Vexa](https://docs.vexa.ai/how-to/google-meet-transcript-api)
4. Nhấn Ctrl+C để yêu cầu bot rời sớm. Sau 30 phút hoạt động, công cụ tự yêu cầu bot rời phòng. Khi hoàn tất, công cụ tải bản ghi theo mã cuộc họp Vexa vào `Documents\HopTrace-Private\Session4` và ghi số đoạn đã nhận. Kiểm tra tệp phát được và có đủ hai phía. [Cách tải bản ghi](https://docs.vexa.ai/how-to/recordings)
5. Nếu bản ghi chưa sẵn sàng, dùng lệnh dưới đây với mã số Vexa được in trong terminal. Lệnh chỉ tải lại bản ghi và không gọi bot mới.

   ```powershell
   python -B -X utf8 experiments/meet/session4.py download 12345
   ```

## Kết quả

Chrome và Edge đã qua kiểm tra hai tín hiệu giả lập và các nút tua. Bộ xử lý PCM và bộ xuất WAV đã chạy ba lượt mô phỏng 30 phút trên Node. Mỗi lượt tạo đúng 28.800.000 mẫu và tệp WAV dài 57.600.044 byte. Bốn bài kiểm thử Vexa dùng phản hồi giả lập, gồm xác nhận đoạn, tải đúng bản ghi và dừng bot khi lỗi. Các kiểm tra này chưa xác nhận cuộc gọi thật.

| Cuộc gọi | Trình duyệt | Thời lượng | Cả hai phía ở ba mốc | Đoạn nhận trực tiếp | Bản ghi Vexa phát được |
| --- | --- | --- | --- | --- | --- |
| 1 | — | — | Chờ thử | — | — |
| 2 | — | — | Chờ thử | — | — |
| 3 | — | — | Chờ thử | — | — |

Lưu kết quả thực tế trong bản sao riêng. Nếu bất kỳ cuộc nào mất một phía, sửa phần thu trước. Nếu Vexa thiếu phụ đề trực tiếp hoặc bản ghi ở bất kỳ cuộc nào, tiếp tục dùng thu âm tab và hoãn bot.
