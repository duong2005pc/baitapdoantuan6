# Backend – Tuần 6 (Nguyễn Tùng Dương): chuẩn bị kiểm thử

**Trạng thái:** đã chuẩn bị bộ kiểm thử, công cụ chạy, mẫu ghi lỗi/báo cáo. **Chưa chạy hệ thống thật** (môi trường tạo gói không có .NET, SQL Server, Ollama, dữ liệu CSDL). Không có kết quả kiểm thử nào trong gói này; mọi ô kết quả để trống cho tới khi bạn chạy.

## Thêm mới (thư mục `tests/`)
| File | Nội dung |
|---|---|
| `test_questions.json` | 33 câu: 15 câu gốc (QA-01→15, báo cáo) + 18 câu mới; mỗi câu có kỳ vọng, căn cứ, nguồn, mức đối chiếu |
| `TEST_QUESTIONS.md` | Bản đọc được của bộ câu hỏi |
| `run_tests.py` | Chạy bộ câu hỏi qua `/api/chat` hoặc `/api/chat/stream`, so sánh `fine_text`, `points_deducted`, `additional_penalty`, căn cứ, trạng thái; ghi `.md/.csv/.json`; `--compare` so trước/sau |
| `README_TESTING.md` | Hướng dẫn từng bước chạy hệ thống thật và kiểm thử |
| `ERROR_LOG.md` | Mẫu bảng ghi lỗi 9 cột + mục lỗi giao diện + các điểm cần soi |
| `TEST_REPORT.md` | Mẫu báo cáo kiểm thử (trống) |

Mã C# **không thay đổi** trong gói này (sửa lỗi Backend chỉ làm sau khi có kết quả thật).

## Kiểm tra đã làm với công cụ
`run_tests.py` được thử với một máy chủ giả cục bộ chỉ để kiểm tra logic công cụ (đọc JSON, đọc luồng NDJSON, so sánh số liệu, sinh báo cáo, `--compare`). Đây **không phải** kết quả kiểm thử hệ thống.

## Cần phối hợp
- **Frontend/QA:** gửi bảng 20 câu thử (Tuần 3) nếu muốn gộp; gửi `history` khi hỏi nối tiếp; chuyển sang `/api/chat/stream` nếu cần hiển thị stream.
- **Data:** cho biết phiên bản dữ liệu đã nạp; đối chiếu các câu dựa 1 nguồn báo (QA-11, 20, 25, 26, 27); xác nhận dữ liệu NĐ 238/2026 (QA-12, 23, 24).
- **Leader:** chốt định dạng điểm trừ ("4" hay "04 điểm") và thời gian chờ (60 s hay 180 s).
