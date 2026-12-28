# Session 5 · Đo hiệu năng tìm kiếm trên CPU

## Mẫu và môi trường

Dùng 60 phút đầu của bản nháp Whisper Small, gồm 849 đoạn và 10.306 từ theo khoảng trắng. Mẫu HT-01 ghi ngày 26/12/2026. Bản nháp chưa gán người nói, nên mỗi khối dùng nhãn “Người nói chưa xác định”. Phép đo dùng để kiểm tra tốc độ và bộ nhớ. Cần bộ câu hỏi có đáp án để đánh giá độ chính xác tìm kiếm.

Máy Windows có 12 luồng CPU và khoảng 15 GiB RAM tổng cộng. Do Windows chặn DLL gRPC của Qdrant Client, tôi chạy ONNX và tải giả lập trên ba luồng Windows, còn Qdrant chạy trong Ubuntu WSL với một CPU ảo. Hai tiến trình trao đổi qua stdin/stdout. Giới hạn CPU này là cấu hình thử nghiệm, vì Windows và WSL có bộ lập lịch riêng. Môi trường chưa giới hạn toàn hệ thống ở 8 GB.
