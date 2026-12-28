# Session 5 · Đo hiệu năng tìm kiếm trên CPU

## Mẫu và môi trường

Dùng 60 phút đầu của bản nháp Whisper Small, gồm 849 đoạn và 10.306 từ theo khoảng trắng. Mẫu HT-01 ghi ngày 26/12/2026. Bản nháp chưa gán người nói, nên mỗi khối dùng nhãn “Người nói chưa xác định”. Phép đo dùng để kiểm tra tốc độ và bộ nhớ. Cần bộ câu hỏi có đáp án để đánh giá độ chính xác tìm kiếm.

Máy Windows có 12 luồng CPU và khoảng 15 GiB RAM tổng cộng. Do Windows chặn DLL gRPC của Qdrant Client, tôi chạy ONNX và tải giả lập trên ba luồng Windows, còn Qdrant chạy trong Ubuntu WSL với một CPU ảo. Hai tiến trình trao đổi qua stdin/stdout. Giới hạn CPU này là cấu hình thử nghiệm, vì Windows và WSL có bộ lập lịch riêng. Môi trường chưa giới hạn toàn hệ thống ở 8 GB.

## Cách đo

- Chia bản nháp thành khối 200–400 token gồm phần đầu khối, nội dung và token đặc biệt. Lặp đoạn cuối ở khối kế tiếp. Mỗi lượt kiểm tra thứ tự và độ phủ của toàn bộ 849 đoạn.
- BGE‑M3 INT8 dùng vector CLS 1.024 chiều đã chuẩn hóa và trọng số từ khóa dương cao nhất cho mỗi mã token. Truy vấn Qdrant lấy tối đa 30 ứng viên mỗi nhánh, hợp nhất bằng RRF và trả về 8 khối. E5 Small INT8 dùng vector 384 chiều, lấy trung bình theo token và thêm tiền tố `query:` hoặc `passage:`. [BGE‑M3](https://huggingface.co/BAAI/bge-m3) · [E5 Small](https://huggingface.co/intfloat/multilingual-e5-small) · [Qdrant](https://qdrant.tech/documentation/search/hybrid-queries/)
- Tạo 10 phòng WebSocket trên localhost, mỗi phòng có một nguồn PCM và hai người xem. Mỗi nguồn gửi một khung 3.200 byte mỗi 100 ms. Máy chủ trả xác nhận và gửi thông báo phụ đề giả lập đến hai người xem. Đối chiếu số khung gửi, nhận và số thông báo.
- Làm nóng bằng một lần lập chỉ mục và 5 truy vấn. Mỗi lượt chính tạo lại collection trong RAM, lập chỉ mục từ lúc chia khối đến khi kiểm tra đủ số điểm, rồi chạy 20 nhóm, mỗi nhóm 5 truy vấn đồng thời. Dùng 10 mẫu câu tiếng Việt kèm số thứ tự. Đo từ khi mã hóa câu hỏi đến khi nhận 8 mã khối. Mỗi lượt kiểm tra thêm một truy vấn từ workspace khác và yêu cầu kết quả rỗng.
- RAM là tổng hai mức đỉnh bộ nhớ thường trú của tiến trình Windows và tiến trình Qdrant kể từ lúc khởi động. Do cùng một tiến trình chạy cả ba lượt, giá trị đỉnh có thể lặp lại. Số liệu chưa tính phần nền của hệ điều hành và máy ảo WSL. Dùng GB thập phân. Tiêu chí từng lượt gồm lập chỉ mục ≤ 120 giây, truy vấn chậm nhất < 500 ms và RAM < 2 GB. [Tiêu chí Gate 0](../sessions.md)
