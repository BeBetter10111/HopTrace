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

## Dùng bản nháp cục bộ khi chưa có ngân sách

Tệp `Whisper-local-draft.json` trong thư mục riêng của Session 2 chứa lời nói và mốc thời gian từ bản nháp Whisper Small. Dùng tệp này để thử đọc và xử lý bản chép lời. Lệnh dưới đây tạo một bản mới từ TSV gốc chưa duyệt nếu cần. Lệnh không gọi API và không ghi đè tệp đã có.

```powershell
python -B $tool local-draft $reference (Join-Path $private 'Whisper-local-draft.json')
```

Mỗi mục trong `tokens` là một đoạn chép lời, với thời gian tính bằng mili giây. Bản nháp hiện chưa có nhãn người nói. Vì bản tham chiếu đang được xây dựng từ chính bản nháp này, công cụ chặn việc dùng nó để tự chấm WER. Để đo chất lượng, cần đối chiếu lời nói với bản ghi gốc rồi so sánh với kết quả nhận dạng độc lập.

## Gửi mẫu cho Soniox

Chỉ chạy khi tất cả người tham gia đã đồng ý cho Soniox xử lý bản ghi và bạn đã xác nhận gói trả phí. Tạo khóa dự án trong [Soniox Console](https://console.soniox.com/) với quyền xử lý tệp và quản lý tác vụ chép lời. [Hướng dẫn xác thực](https://docs.soniox.com/guides/authentication)

Từ `C:\HopTrace`, chạy lệnh sau. Kiểm tra đường dẫn bản ghi rồi nhập `SONIOX` để xác nhận. Nếu phiên hiện tại chưa có `SONIOX_API_KEY`, nhập khóa tại dòng nhắc ẩn. Script dùng khóa trong phiên chạy và khôi phục biến môi trường khi kết thúc.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run-soniox.ps1
```

Nếu bạn đã đặt `SONIOX_API_KEY` và khai báo các biến ở phần kiểm tra, bạn cũng có thể chạy trực tiếp bằng Python.

```powershell
python -B $tool transcribe $audio $result --confirm-soniox
```

Thử nghiệm dùng `stt-async-v6` với gợi ý tiếng Việt và tiếng Anh, nhận dạng ngôn ngữ và tách người nói. Công cụ gửi đúng 60 phút đầu tới API tệp, lưu kết quả ngoài repo và yêu cầu xóa cả tác vụ lẫn tệp trên Soniox. Nếu công cụ báo lỗi xóa, kiểm tra các mã được báo trong Soniox Console. [Quy trình xử lý tệp](https://docs.soniox.com/stt/async/async-transcription) · [Chính sách lưu trữ](https://docs.soniox.com/security-and-privacy)

Nếu có FFmpeg trong PATH hoặc trong thư mục ShareX trên Windows, công cụ nén mẫu sang FLAC không mất dữ liệu trong bộ nhớ trước khi gửi. Nếu thiếu FFmpeg, công cụ gửi WAV. Mã băm luôn tính trên WAV gốc của 60 phút đầu.

## Khi tác vụ thất bại

Khi gặp lỗi `10054` trong lúc tải tệp, kiểm tra khóa và kết nối trước khi gửi lại. Lệnh sau kiểm tra quyền đọc danh sách tệp và tác vụ, tải một giây im lặng tổng hợp rồi xóa tệp thử. Lệnh không đọc bản phỏng vấn và không tạo tác vụ chép lời.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run-soniox.ps1 -Diagnose
```

Nếu gặp HTTP 401, kiểm tra khóa dự án và vùng của dự án. Nếu gặp HTTP 403, kiểm tra quyền **Write** cho cả **Files** và **Speech-to-text, async**. Nếu thấy `synthetic_file_deleted: true`, thao tác tải và xóa tệp nhỏ đã thành công. [Quyền của khóa API](https://docs.soniox.com/guides/authentication/api-key-permissions)

Tệp có trạng thái `failed` ghi mã `error_type` để tra nguyên nhân. Khi mất kết nối, tệp `pending` ghi bước bị gián đoạn. Nếu đã có mã tác vụ, `-Retry` tiếp tục lấy kết quả cũ. Nếu chưa có mã, kiểm tra Soniox Console trước khi chạy lại vì lần gửi mới có thể phát sinh phí. Script kiểm tra mã băm của âm thanh và bảo vệ bản chép lời đã hoàn tất. [Mã lỗi Soniox](https://docs.soniox.com/api-reference/errors)

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run-soniox.ps1 -Retry
```

Nếu kết nối liên tục bị ngắt ở bước `file upload`, dùng chế độ chia nhỏ. Với mẫu hiện tại, 12 đoạn FLAC dài 5 phút có dung lượng từ 4,36 đến 4,71 MB mỗi đoạn. Lệnh sau tiếp tục từ tệp trạng thái cũ. Khi bị gián đoạn, dùng lại đúng lệnh này để bỏ qua các đoạn đã hoàn tất.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run-soniox.ps1 -Retry -Split
```

Chế độ này tạo tối đa 12 tác vụ cho một lượt hoàn chỉnh và ghép văn bản theo thứ tự thời gian. Mỗi tác vụ nhận dạng người nói riêng. Nhãn `01:1` và `02:1` có thể chỉ hai người khác nhau. Khi báo cáo WER, ghi rõ mẫu đã chia đoạn vì ngữ cảnh ở ranh giới có thể ảnh hưởng đến kết quả. [Thông tin về nhận dạng người nói](https://docs.soniox.com/stt/concepts/speaker-diarization)

## Đo WER

```powershell
python -B $tool score $reference $result
```

WER bằng tổng số lần thay, thêm và xóa tối thiểu chia cho số từ trong bản tham chiếu. Công cụ chuẩn hóa Unicode, bỏ khác biệt chữ hoa và dấu câu, giữ dấu tiếng Việt và đếm từng đơn vị chữ hoặc số. Ví dụ, “đã chốt API” có ba đơn vị. Ngưỡng 20% dùng số lỗi gốc trước khi làm tròn.

Đặt mỗi khoảng không nghe rõ trên một dòng riêng với lời nói `[không rõ]`. Công cụ loại khoảng đó khỏi cả hai bản theo điểm giữa của từng token Soniox và báo tổng số giây đã loại. Nếu các khoảng này chồng lên lời rõ, cần tách lại dòng trước khi đo. Luôn ghi số từ, số lỗi, số giây bị loại và phiên bản mô hình cùng kết quả.

## Sửa tên

Tạo tệp `edits.json` trong thư mục riêng. Ví dụ dưới đây dùng tên giả. Dùng nhãn người nói thực tế từ trường `speaker` của token. Có thể bỏ một trong hai nhóm khi chỉ cần sửa tên hoặc đổi nhãn.

```json
{
  "speakers": {"1": "S1", "2": "S2"},
  "names": {"Nguyễn An": "Nguyễn Ân"}
}
```

```powershell
python -B $tool correct $result (Join-Path $private 'edits.json') (Join-Path $private 'Soniox-corrected.json')
```

Kiểm tra tên mới trong bản sao và đối chiếu nhãn người nói với bản ghi. Mỗi tên trong `names` được thay ở mọi lần xuất hiện khớp nguyên tên. WER dùng bản gốc trước khi sửa. Bản sao chứa văn bản đã sửa và bảng đổi nhãn để kiểm tra thủ công.
