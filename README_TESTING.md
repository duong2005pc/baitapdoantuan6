# Hướng dẫn chạy hệ thống thật và kiểm thử – Tuần 6

Mục tiêu: chạy 33 câu hỏi (`TEST_QUESTIONS.md`) qua **Backend thật + SQL Server thật + Ollama thật** (không mock), ghi lỗi, sửa phần Backend, rồi chạy lại để so sánh.

> Dự án dùng **SQL Server** (không phải MongoDB). Toàn bộ hướng dẫn dưới đây dùng SQL Server.

## Bước 0. Chuẩn bị (làm một lần)

| Cần có | Kiểm tra |
|---|---|
| .NET SDK 10 (dự án `net10.0`) | `dotnet --version` |
| SQL Server (Express được) đang chạy, có DB `ChatbotLuatGiaoThong` **đã nạp dữ liệu do Data cung cấp** | Mở SSMS, `SELECT COUNT(*) FROM dbo.MUC_PHAT;` > 0 |
| Ollama đã cài và đã tải model | `ollama list` thấy `qwen2.5:7b` (nếu chưa: `ollama pull qwen2.5:7b`) |
| Python 3.9+ (chỉ để chạy công cụ test) | `python --version` (tải tại python.org nếu chưa có) |

Kết quả kiểm thử chỉ có ý nghĩa khi dữ liệu trong CSDL là bản mới nhất của Data (đã gồm NĐ 238/2026). Hỏi Data bản dữ liệu hiện tại trước khi chạy.

## Bước 1. Cấu hình Backend

1. Sao chép `.env.example` thành `.env` (cùng thư mục với `Program.cs`). **Không commit `.env`.**
2. Sửa `DB_CONNECTION_STRING` đúng tên máy/instance SQL Server của bạn; `OLLAMA_MODEL` đúng tên model.
3. `FRONTEND_ORIGIN`: nếu mở giao diện từ chính Backend (`http://localhost:5203`) thì không ảnh hưởng.

## Bước 2. Build và chạy Backend

```powershell
dotnet build
dotnet run
```

- Code Tuần 5 **chưa từng được build** trong môi trường tạo gói. Nếu `dotnet build` báo lỗi, copy **nguyên văn** thông báo lỗi gửi lại để sửa trước khi kiểm thử.
- Giữ cửa sổ `dotnet run` mở: log lỗi (Ollama, SQL) hiện ở đây; ghi lại khi có lỗi.

Kiểm tra sức khỏe: mở `http://localhost:5203/api/health` – kỳ vọng `"database":"connected"` và `"ollama":"connected"`.
`ollama: model_not_found` = chưa `ollama pull`; `disconnected` = Ollama chưa chạy.

## Bước 3. Chạy bộ kiểm thử tự động (gọi API thật)

Mở cửa sổ PowerShell thứ hai:

```powershell
cd tests
python run_tests.py --label truoc-sua          # qua /api/chat
python run_tests.py --mode stream --label truoc-sua   # qua /api/chat/stream (kiểm tra streaming)
```

- Lần đầu Ollama nạp model nên câu đầu có thể chậm (vài chục giây). Cả bộ 33 câu có thể mất 6–20 phút trên CPU.
- Công cụ dừng nếu SQL Server chưa kết nối (tránh ghi lỗi giả). Chạy lại 1–2 câu: `python run_tests.py --only QA-05,QA-17`.
- Kết quả nằm ở `tests/results/ketqua_<chế độ>_<nhãn>_<giờ>.md/.csv/.json`. Mở `.md` để đọc, `.csv` mở bằng Excel.
- `PASS` = các trường tự động khớp kỳ vọng. Câu có dấu X ở cột "Xem tay" (QA-03, 27, 31, 32, 33) phải đọc câu trả lời thật bằng mắt.
- Công cụ chỉ **đọc**: không ghi, không xóa dữ liệu CSDL.

## Bước 4. Kiểm thử qua giao diện (Frontend thật)

Mở `http://localhost:5203`, thử tay và ghi vào bảng. Làm ít nhất các mục sau (đánh dấu ✓/✗, ghi ghi chú vào `ERROR_LOG.md` mục "Lỗi giao diện"):

| # | Thao tác | Kỳ vọng | Kết quả |
|---|---|---|---|
| UI-01 | Gửi QA-01, QA-02, QA-05, QA-17, QA-19, QA-23 từ ô chat | Câu trả lời, mức phạt, điểm trừ, căn cứ hiển thị khớp bảng | |
| UI-02 | Quan sát lúc chờ trả lời | Có trạng thái chờ | |
| UI-03 | Hiển thị dạng stream (chỉ khi Frontend đã chuyển sang `/api/chat/stream`; hiện `index.html` còn gọi `/api/chat`) | Chữ hiện dần | |
| UI-04 | Hỏi QA-01 rồi "Còn ô tô thì sao?" (Frontend phải gửi `history`) | Trả lời mức phạt ô tô vượt đèn đỏ | |
| UI-05 | Tạo cuộc trò chuyện mới, tải lại trang | Lịch sử lưu/mở lại đúng | |
| UI-06 | Gửi ô trống; gửi câu hơn 500 ký tự | Thông báo lỗi dễ hiểu, không treo | |
| UI-07 | Tắt Ollama (đóng ứng dụng Ollama) rồi gửi câu hỏi | Thông báo lỗi dễ hiểu (không lộ chi tiết kỹ thuật); bật lại Ollama thì dùng tiếp được | |
| UI-08 | Tắt dịch vụ SQL Server rồi mở lại trang / gửi câu hỏi | Thông báo mất kết nối CSDL dễ hiểu; bật lại thì dùng tiếp được | |
| UI-09 | Gửi QA-15 (tàu hỏa) | Từ chối an toàn | |

## Bước 5. Ghi nhận lỗi

1. Mở `results/ketqua_*.md`, mục "Bản nháp ghi nhận lỗi".
2. Với mỗi dòng: kiểm tra trong SQL Server xem dữ liệu có đúng không (bảng `MUC_PHAT`, `HANH_VI_VI_PHAM`, `DIEU_KHOAN`). Nếu dữ liệu đúng mà Backend trả sai → lỗi Backend. Nếu dữ liệu thiếu/sai → báo Data. Nếu chữ diễn đạt sai → báo AI.
3. Chép vào `ERROR_LOG.md` và chỉnh lại loại lỗi, mức độ.

## Bước 6. Gửi kết quả để sửa lỗi Backend

Gửi lại: file `.json` (hoặc `.md`) của lần chạy `truoc-sua`, đoạn log lỗi trong cửa sổ `dotnet run` (nếu có), và 3–5 dòng dữ liệu liên quan trong SQL Server cho câu bị lỗi. Chỉ sửa phần Backend (`PenaltyRepository.cs`, `QueryAnalyzer.cs`, ...); lỗi Frontend/Data/AI chuyển đúng người.

## Bước 7. Kiểm thử lại sau khi sửa

```powershell
python run_tests.py --label sau-sua
python run_tests.py --compare results\ketqua_chat_truoc-sua_<giờ>.json results\ketqua_chat_sau-sua_<giờ>.json
```

Kết quả so sánh chia thành: đã hết lỗi / còn tồn tại / **phát sinh mới (hồi quy)**. Chỉ ghi "Đã sửa" vào `ERROR_LOG.md` khi câu đó PASS ở lần sau. Điền số liệu thật vào `TEST_REPORT.md`.

## Lưu ý

- Công cụ `run_tests.py` chỉ dùng thư viện chuẩn của Python; không cần `pip install`.
- Kỳ vọng pháp lý của câu mới chủ yếu dựa nguồn thứ cấp (xem cột "Đối chiếu" trong `TEST_QUESTIONS.md`). Khi bộ test báo "sai", hãy đối chiếu văn bản gốc trước khi kết luận là lỗi của hệ thống.
- Không đưa `.env`, mật khẩu hay chuỗi kết nối thật vào báo cáo/ZIP.
