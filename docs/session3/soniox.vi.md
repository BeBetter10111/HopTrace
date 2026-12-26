# Session 3 · Kiểm tra nhận dạng tiếng Việt

Mục tiêu của Gate 0 là đạt tỷ lệ lỗi từ (WER) tối đa 20% trên một giờ âm thanh tiếng Việt xen tiếng Anh và sửa được tên. Nếu Soniox không đạt, so sánh thêm một nhà cung cấp trên cùng bản ghi và bản tham chiếu.

**Trạng thái ngày 26/12/2026.** Soniox trả về `organization_balance_exhausted` ở đoạn đầu. Đã tạm dừng thử nghiệm có phí. Bản nháp Whisper chạy trên máy có 849 đoạn, bao phủ 60 phút đầu. Chưa có kết quả WER hoặc xác nhận chất lượng nhận dạng người nói.

## Kiểm tra trên máy

Chạy PowerShell từ thư mục gốc của repo với Python 3.12 trở lên. Các lệnh dưới đây dùng thư viện chuẩn. Đổi đường dẫn nếu bạn lưu tệp ở nơi khác.

```powershell
$tool = '.\experiments\speech\session3.py'
$audio = '.\resOfTest\hoptrace-capture.wav'
$private = Join-Path $env:USERPROFILE 'Documents\HopTrace-Private\Session2'
$reference = Join-Path $private 'HopTrace-ban-chep.tsv'
$result = Join-Path $private 'Soniox-original.json'
python -B $tool check $audio $reference
python -B -m unittest discover -s experiments/speech -v
```

Lệnh `check` đọc 60 phút đầu, kiểm tra WAV mono PCM 16 bit ở 16 kHz và đếm số đoạn đã duyệt trong TSV. Lệnh này chỉ xử lý cục bộ. Mẫu ngày 26/12/2026 có 849 đoạn và 0 đoạn đã duyệt. Chưa có kết quả WER từ Soniox.

Để tạo bản tham chiếu, mở trang đối chiếu của Session 2, chọn WAV gốc, nghe lại từng đoạn, sửa lời và gán người nói. Chọn **Đã kiểm tra** sau khi đối chiếu rồi tải TSV. Dùng đường dẫn TSV đã duyệt cho biến `$reference`. Giữ bản này cố định trước khi xem kết quả của Soniox.
