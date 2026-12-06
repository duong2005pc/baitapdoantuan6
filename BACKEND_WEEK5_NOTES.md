# Backend – Tuần 5 (Nguyễn Tùng Dương)

Căn cứ: báo cáo Đồ án 1, Tuần 5 – "Backend làm cho hệ thống chạy ổn định"; giao diện cần trạng thái chờ, trả lời dạng stream, lịch sử trò chuyện và thông báo lỗi (UC7: Xem trạng thái chờ và lỗi).

## 1. Thay đổi so với Tuần 4

| File | Loại | Lý do |
|---|---|---|
| `Services/ChatService.cs` | Thêm mới (cập nhật đợt 2) | Gom logic dùng chung (kiểm tra câu hỏi → phân tích → tra SQL → dựng context → đóng gói JSON) đã có trong `Program.cs` Tuần 4 để `/api/chat` và `/api/chat/stream` không viết trùng. Logic giữ nguyên. |
| `Services/ChatErrorMapper.cs` | Thêm mới | Đổi lỗi kỹ thuật thành thông báo tiếng Việt dễ hiểu + mã HTTP; chi tiết chỉ ghi log. |
| `OllamaClient.cs` | Sửa | Thêm `StreamAsync` (đọc stream của Ollama), `CheckAsync` (kiểm tra Ollama cho health). `AskAsync` giữ nguyên hành vi. |
| `Program.cs` | Sửa | Thêm `POST /api/chat/stream`, mở rộng `/api/health`, middleware bắt lỗi toàn cục, `/api/chat` dùng `ChatService` + xử lý lỗi đầy đủ. |
| `Models.cs` | Sửa | Thêm record `PreparedChat`. Các record cũ không đổi. |
| `README.md` | Sửa | Tài liệu API stream, health, bảng mã lỗi, mục kiểm thử Tuần 5. |
| `LuatGTChatBot_Nhom7_75DCTT26.http` | Sửa | Thêm request mẫu cho stream. |
| `BACKEND_WEEK5_NOTES.md` | Thêm mới | File này. |

Không xóa file nào. Không đổi `.csproj`, `.env.example`, `system_prompt_v2.md`, `QueryAnalyzer`, `PenaltyRepository`, `PenaltyFactBuilder`, `wwwroot/index.html`, CSDL. Không thêm thư viện.

## 2. API

- `POST /api/chat` – **giữ nguyên** request và JSON trả về. Khác biệt: lỗi nay luôn có JSON thân thiện (thêm 502/500), có thêm thông báo riêng khi model Ollama chưa được cài.
- `POST /api/chat/stream` – **mới**, trả NDJSON (`status` / `token` / `done` / `error`), mô tả đầy đủ trong README mục 7.
- `GET /api/health` – **mở rộng**: thêm trường `ollama`; `status` có thêm giá trị `degraded`. Trường `database` và quy tắc mã HTTP giữ nguyên nên Frontend hiện tại không bị ảnh hưởng.

## 2b. Bổ sung đợt 2 (rà soát logic/bảo mật)

- `FormatFine` (`ChatService.cs`): hiển thị `Đến X đồng` khi thiếu mức tối thiểu, `Từ X đồng` khi thiếu mức tối đa, `X - Y đồng` (gạch ngang thường) khi có đủ; không còn chuỗi `? – X`.
- CORS (`Program.cs`): đọc `FRONTEND_ORIGIN` (nhiều origin phân cách bằng dấu phẩy, tự cắt khoảng trắng và dấu `/` cuối); chỉ `AllowAnyOrigin` khi biến trống và có cảnh báo trong log.
- Hỏi nối tiếp US5 (`Models.cs`, `QueryAnalyzer.cs`, `ChatService.cs`, `Program.cs`): `ChatRequest` nhận thêm `history` (tùy chọn). Nếu câu hỏi chỉ nêu phương tiện (vd "Còn ô tô thì sao?"), `QueryAnalyzer` lấy hành vi vi phạm từ câu hỏi `user` gần nhất; không có ngữ cảnh thì trả `need_clarification`. `history` do client gửi nên bị giới hạn (role `user`, ≤10 câu, ≤500 ký tự/câu) và **không** gửi cho Ollama. Hệ quả: câu như "Xe máy bị phạt bao nhiêu?" (không nêu hành vi) nay trả `need_clarification` thay vì `refused` như Tuần 4.
- Báo cáo: Nghị định 238/2026/NĐ-CP (ký 26/6/2026, hiệu lực 15/8/2026, sửa đổi NĐ 168/2024) và Văn bản hợp nhất 55/VBHN-VPQH (23/3/2026) **là văn bản có thật**, đã đối chiếu trên cổng chinhphu.vn và thuvienphapluat.vn, nên **không xóa** khỏi báo cáo (QA-12 khớp nội dung NĐ 238 về người 16–18 tuổi). Backend không sửa file Word.

## 3. Việc cần phối hợp với thành viên khác

- **Frontend (Nguyễn Đức Tuấn):** `index.html` hiện vẫn gọi `/api/chat` (không stream) và lưu lịch sử bằng `localStorage` ở trình duyệt. Muốn hiển thị stream cần đổi sang `/api/chat/stream` theo mô tả README. Backend không sửa `wwwroot/index.html` vì thuộc phạm vi Frontend.
- **Lịch sử hội thoại:** báo cáo không yêu cầu Backend lưu lịch sử ở Tuần 5 và nhóm chưa có bảng lịch sử trong thiết kế CSDL, nên Backend không tạo bảng/API lịch sử. Nếu nhóm quyết định lưu phía server, cần thống nhất với Data (bảng) trước.
- **Câu hỏi nối tiếp (US5/UC5):** Backend đã nhận `history`, nhưng `index.html` hiện chưa gửi. Frontend cần gửi `history` (danh sách `{role, content}` của các tin trước, role `user`/`bot`) như README mục 7.
- **Thời gian chờ:** báo cáo UC7 lấy ví dụ 60 giây; `.env.example` và mặc định trong code là 180 giây, README cũ ghi 60; Frontend đặt `TIMEOUT_MS` 180000. Nhóm cần chốt một giá trị.
- **Để Tuần 8 (đã phân cho Backend):** giới hạn số lần gửi, hàng đợi / giới hạn yêu cầu đồng thời, tự động thử lại, Tuần 5 chưa làm các mục này (CORS theo `FRONTEND_ORIGIN` đã làm ở đợt 2).

## 4. Trạng thái kiểm thử

Môi trường tạo gói **không có .NET SDK, SQL Server và Ollama**, nên **chưa chạy `dotnet build`, chưa gọi API thật, chưa thử stream thật**. Đã làm: rà soát mã bằng cách đọc, kiểm tra cân bằng ngoặc, đối chiếu tên kiểu/phương thức giữa các file. Cần chạy trên máy Dương: `dotnet restore`, `dotnet build`, `dotnet run`, rồi các bước kiểm thử trong README mục 8 (đặc biệt: stream với Ollama thật, tắt Ollama, tắt SQL Server, đặt sai `OLLAMA_MODEL`). Nếu build báo lỗi, gửi nguyên văn thông báo lỗi để sửa.

## 5. Giải thích cho người học

**Vì sao cần stream?** Mô hình chạy trên CPU trả lời mất 10–30 giây. Nếu chờ xong mới gửi, người dùng nhìn màn hình trống rất lâu. Với stream, Ollama gửi từng mẩu chữ ngay khi viết ra, Backend chuyển tiếp ngay cho trình duyệt.

**Luồng của `/api/chat/stream`:**
1. Kiểm tra câu hỏi (rỗng/quá 500 ký tự → lỗi 400).
2. Gửi dòng `status: searching` → tra SQL Server (`ChatService.PrepareAsync`).
3. Nếu ngoài phạm vi / cần làm rõ / không có dữ liệu → gửi một dòng `done` rồi kết thúc, **không gọi Ollama** (giữ quy tắc "không có dữ liệu thì từ chối" của Tuần 4).
4. Còn lại → gửi `status: generating` → gọi Ollama với `stream = true` → mỗi mẩu chữ gửi một dòng `token`.
5. Hết chữ → gửi dòng `done` chứa JSON đầy đủ (mức phạt, điểm trừ, trích dẫn lấy **từ CSDL**, giống `/api/chat`).

**Vì sao lỗi giữa stream báo bằng dòng `error`?** HTTP chỉ có một mã trạng thái, gửi ngay từ đầu (200). Khi đã bắt đầu gửi chữ thì không đổi được, nên lỗi được báo bằng một dòng JSON cuối cùng.

**Vì sao tách `ChatService` và `ChatErrorMapper`?** Hai API cùng cần các bước tra cứu và cùng cần đổi lỗi thành thông báo. Viết một chỗ, dùng hai nơi → sửa một lần là đủ, ít sai sót.

**Middleware bắt lỗi toàn cục** là "lưới an toàn": nếu có lỗi nào chưa lường trước (ví dụ quên cấu hình `DB_CONNECTION_STRING`), người dùng nhận JSON `status: error` thay vì trang lỗi dài kèm chi tiết kỹ thuật.

**Khi đưa lên GitHub:** commit các file trong bảng mục 1. Kiểm tra `.env` (có mật khẩu/chuỗi kết nối thật) không nằm trong danh sách commit – `.gitignore` đã bỏ qua `.env`, `bin/`, `obj/`. Chỉ commit `.env.example`.
