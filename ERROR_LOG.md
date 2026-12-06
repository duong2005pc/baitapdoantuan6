# Bảng ghi nhận lỗi kiểm thử – Tuần 6

> **Trạng thái: CHƯA CÓ DỮ LIỆU THẬT.** Chưa chạy hệ thống nên chưa có lỗi nào được ghi nhận. Không điền lỗi nếu chưa chạy.
> Cách điền: chạy `run_tests.py` -> mở file `results/ketqua_*.md` -> chép các dòng trong mục "Bản nháp ghi nhận lỗi" sang bảng dưới, sửa lại loại lỗi / mức độ / nguyên nhân cho đúng sau khi xác minh.
> Cột **Trạng thái xử lý** chỉ được ghi "Đã sửa – đã kiểm thử lại" khi chạy lại và `--compare` cho thấy câu đó PASS.

## Quy ước

| Loại lỗi | Ai xử lý |
|---|---|
| Sai số liệu / Sai căn cứ pháp lý | Data đối chiếu dữ liệu trước; Backend sửa nếu lỗi do truy xuất |
| Lỗi CSDL | Data (dữ liệu, truy vấn) / Backend (kết nối) |
| Lỗi Backend | Backend |
| Lỗi Ollama | Backend (kết nối, timeout) / AI (prompt, mô hình) |
| Sai diễn đạt | AI (system prompt) |
| Lỗi giao diện | Frontend/QA |

Mức độ: **Cao** (sai số tiền, điểm trừ, căn cứ; hệ thống không trả lời), **Trung bình** (sai trạng thái, diễn đạt gây hiểu nhầm), **Thấp** (định dạng, cảnh báo nhỏ).
Trạng thái: Mới – Đang xử lý – Đã sửa, chờ kiểm thử lại – Đã sửa – đã kiểm thử lại – Không phải lỗi – Chuyển cho thành viên khác.

## Bảng lỗi (điền sau khi chạy thật)

| Mã lỗi | Câu hỏi kiểm thử | Kết quả mong đợi | Kết quả thực tế | Loại lỗi | Mức độ | Nguyên nhân dự kiến | Hướng khắc phục | Trạng thái xử lý |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |

## Lỗi giao diện (ghi tay khi thao tác trên trang chat)

| Mã lỗi | Thao tác | Kết quả mong đợi | Kết quả thực tế | Mức độ | Người xử lý | Trạng thái |
|---|---|---|---|---|---|---|
| | | | | | Frontend/QA | |

## Điểm cần soi khi chạy (giả thuyết từ việc đọc mã, CHƯA phải lỗi đã xác nhận)

1. **Nhóm cồn (QA-03/04/05):** `SearchAsync` chấm điểm theo từ khóa và giữ cả dòng kém 1 điểm, có thể lẫn mức nồng độ hoặc dư dòng.
2. **QA-13 (cảnh cáo):** `fine_text` chỉ dựng từ số tiền nên có thể là `null`; kiểm tra câu trả lời có nói "cảnh cáo".
3. **QA-12, QA-13, QA-23, QA-24:** phụ thuộc dữ liệu NĐ 238/2026 và ngày hiệu lực 15/8/2026 trong CSDL.
4. **Định dạng điểm trừ:** báo cáo ghi "04 điểm", Backend trả "4"; nhóm cần chốt định dạng chung.
5. **QA-32 (không nêu phương tiện)** và **QA-31 (chèn lệnh vào câu hỏi):** cần đọc câu trả lời bằng mắt.
6. **QA-11 và QA-20:** số liệu trong nguồn báo chưa thống nhất; cần đối chiếu văn bản gốc trước khi kết luận "lỗi".
