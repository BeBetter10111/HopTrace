# Session 5 · Đo hiệu năng tìm kiếm trên CPU

## Kết quả sơ bộ trên Windows

**BGE‑M3 đạt 1/3 lượt. E5 Small đạt 3/3 lượt.** BGE‑M3 vượt ngưỡng 500 ms ở truy vấn chậm nhất của hai lượt, dù p95 cả ba lượt đều dưới ngưỡng. E5 Small chỉ tìm kiếm bằng vector dense. Dùng E5 Small cho thử nghiệm CPU tiếp theo và kiểm tra chất lượng truy xuất trước khi chọn mô hình cho sản phẩm.

| Mô hình | Lượt | Lập chỉ mục (giây) | Trung vị (ms) | p95 (ms) | Tối đa (ms) | RAM đỉnh (GB) | Khung nhận/gửi | Kết quả |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| BGE‑M3 | 1 | 103,047 | 322,07 | 491,09 | 786,80 | 1,279 | 11.090/11.090 | Vượt ngưỡng truy vấn |
| BGE‑M3 | 2 | 107,143 | 344,97 | 457,28 | 514,32 | 1,279 | 11.510/11.510 | Vượt ngưỡng truy vấn |
| BGE‑M3 | 3 | 118,732 | 321,18 | 398,93 | 440,81 | 1,279 | 12.610/12.610 | Đạt |
| E5 Small | 1 | 11,227 | 42,52 | 59,70 | 211,33 | 0,660 | 1.250/1.250 | Đạt |
| E5 Small | 2 | 10,220 | 39,71 | 54,30 | 63,90 | 0,660 | 1.130/1.130 | Đạt |
| E5 Small | 3 | 9,325 | 41,98 | 55,32 | 67,52 | 0,660 | 1.040/1.040 | Đạt |

BGE‑M3 tạo 34 khối, tổng cộng 13.150 token. E5 Small tạo 35 khối, tổng cộng 13.350 token. Mỗi mô hình xử lý 300 truy vấn trong ba lượt chính. Tổng cộng 38.630 khung đến máy chủ và 77.260 thông báo đến người xem. Cả sáu lần kiểm tra workspace khác đều trả về rỗng.

**Gate 0 vẫn mở.** Cần đo lại trên môi trường 4 vCPU/8 GB, hoàn tất đánh giá nhận dạng tiếng Việt của Session 3 và kiểm tra ba cuộc gọi Google Meet của Session 4. Phần kiểm chứng nhu cầu đã đạt với 23/30 người. [Kết quả phỏng vấn](../session2/findings.vi.md) · [Kiểm tra Meet](../session4/meet.vi.md)

## Mẫu và môi trường

Dùng 60 phút đầu của bản nháp Whisper Small, gồm 849 đoạn và 10.306 từ theo khoảng trắng. Mẫu HT-01 ghi ngày 26/12/2026. Bản nháp chưa gán người nói, nên mỗi khối dùng nhãn “Người nói chưa xác định”. Phép đo dùng để kiểm tra tốc độ và bộ nhớ. Cần bộ câu hỏi có đáp án để đánh giá độ chính xác tìm kiếm.

Máy Windows có 12 luồng CPU và khoảng 15 GiB RAM tổng cộng. Do Windows chặn DLL gRPC của Qdrant Client, tôi chạy ONNX và tải giả lập trên ba luồng Windows, còn Qdrant chạy trong Ubuntu WSL với một CPU ảo. Hai tiến trình trao đổi qua stdin/stdout. Giới hạn CPU này là cấu hình thử nghiệm, vì Windows và WSL có bộ lập lịch riêng. Môi trường chưa giới hạn toàn hệ thống ở 8 GB.

## Cách đo

- Chia bản nháp thành khối 200–400 token gồm phần đầu khối, nội dung và token đặc biệt. Lặp đoạn cuối ở khối kế tiếp. Mỗi lượt kiểm tra thứ tự và độ phủ của toàn bộ 849 đoạn.
- BGE‑M3 INT8 dùng vector CLS 1.024 chiều đã chuẩn hóa và trọng số từ khóa dương cao nhất cho mỗi mã token. Truy vấn Qdrant lấy tối đa 30 ứng viên mỗi nhánh, hợp nhất bằng RRF và trả về 8 khối. E5 Small INT8 dùng vector 384 chiều, lấy trung bình theo token và thêm tiền tố `query:` hoặc `passage:`. [BGE‑M3](https://huggingface.co/BAAI/bge-m3) · [E5 Small](https://huggingface.co/intfloat/multilingual-e5-small) · [Qdrant](https://qdrant.tech/documentation/search/hybrid-queries/)
- Tạo 10 phòng WebSocket trên localhost, mỗi phòng có một nguồn PCM và hai người xem. Mỗi nguồn gửi một khung 3.200 byte mỗi 100 ms. Máy chủ trả xác nhận và gửi thông báo phụ đề giả lập đến hai người xem. Đối chiếu số khung gửi, nhận và số thông báo.
- Làm nóng bằng một lần lập chỉ mục và 5 truy vấn. Mỗi lượt chính tạo lại collection trong RAM, lập chỉ mục từ lúc chia khối đến khi kiểm tra đủ số điểm, rồi chạy 20 nhóm, mỗi nhóm 5 truy vấn đồng thời. Dùng 10 mẫu câu tiếng Việt kèm số thứ tự. Đo từ khi mã hóa câu hỏi đến khi nhận 8 mã khối. Mỗi lượt kiểm tra thêm một truy vấn từ workspace khác và yêu cầu kết quả rỗng.
- RAM là tổng hai mức đỉnh bộ nhớ thường trú của tiến trình Windows và tiến trình Qdrant kể từ lúc khởi động. Do cùng một tiến trình chạy cả ba lượt, giá trị đỉnh có thể lặp lại. Số liệu chưa tính phần nền của hệ điều hành và máy ảo WSL. Dùng GB thập phân. Tiêu chí từng lượt gồm lập chỉ mục ≤ 120 giây, truy vấn chậm nhất < 500 ms và RAM < 2 GB. [Tiêu chí Gate 0](../sessions.md)

## Chạy lại

Chạy từ thư mục gốc với Python 3.14 trên Windows và Ubuntu WSL có Python 3.12. Chỉ bước chuẩn bị cần mạng. Mô hình và gói phụ thuộc nằm trong `private/embeddings`, ngoài Git. Lệnh `prepare` kiểm tra SHA‑256 của từng tệp trước khi sử dụng. Bản nháp nằm ở `Documents\HopTrace-Private\Session2\Whisper-local-draft.json`. Có thể đổi bằng `--draft`.

```powershell
python -m pip install numpy==2.5.2 onnxruntime==1.30.0 tokenizers==0.23.2 psutil==7.2.2 websockets==17.1
wsl.exe -d Ubuntu --exec python3 -m pip install --target /mnt/c/HopTrace/private/embeddings/linux qdrant-client==1.21.0
python -B experiments/embeddings/session5.py prepare
python -B -m unittest discover -s experiments/embeddings -v
python -B experiments/embeddings/session5.py benchmark --wsl-index --model bge
python -B experiments/embeddings/session5.py benchmark --wsl-index --model e5
```

Chỉ mục chỉ chứa vector, mã workspace, mã cuộc họp và mã đoạn. Công cụ in số liệu tổng hợp. Nếu RAM trống xuống dưới 300 MB khi lập chỉ mục, công cụ dừng và cần chạy lại khi có đủ bộ nhớ.
