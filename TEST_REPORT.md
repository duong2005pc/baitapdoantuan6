# Báo cáo kiểm thử Backend – Tuần 6

> **Trạng thái: MẪU – CHƯA CÓ KẾT QUẢ THẬT.** Mọi ô `__` phải được điền từ file `results/ketqua_*.md` sau khi chạy thật. Không điền số ước đoán.

- Người thực hiện: Nguyễn Tùng Dương (Backend) | Ngày chạy: __
- Môi trường: Windows __, SQL Server __ (DB `ChatbotLuatGiaoThong`), Ollama __ / model `__`, Backend commit `__`
- Dữ liệu CSDL: do Data cung cấp, phiên bản/ngày: __
- Chế độ chạy: `/api/chat` ☐  `/api/chat/stream` ☐  Giao diện (UI) ☐

## 1. Bộ kiểm thử
33 câu (`TEST_QUESTIONS.md`): 15 câu gốc + 18 câu mới. Không dùng mock; mọi phản hồi lấy từ Backend/SQL Server/Ollama thật.

## 2. Kết quả lần 1 (trước khi sửa)
| Chỉ số | Giá trị |
|---|---|
| PASS / WARN / FAIL / ERROR | __ / __ / __ / __ |
| Tỷ lệ đạt (PASS / 33) | __ % |
| Thời gian phản hồi trung bình / lớn nhất | __ s / __ s |
| Thời gian tới token đầu tiên (stream) | __ s |
| Số câu cần xem bằng mắt đã xem xong | __ / __ |

## 3. Lỗi ghi nhận
Xem `ERROR_LOG.md`. Tóm tắt theo loại: Sai số liệu __ | Sai căn cứ __ | Lỗi CSDL __ | Lỗi Backend __ | Lỗi Ollama __ | Sai diễn đạt __ | Lỗi giao diện __

## 4. Sửa lỗi (chỉ phần Backend)
| Mã lỗi | File đã sửa | Nội dung sửa |
|---|---|---|
| | | |

Lỗi thuộc Frontend / Data / AI chỉ ghi nhận và chuyển cho đúng người, không tự sửa.

## 5. Kiểm thử lại
Lệnh: `python run_tests.py --label sau-sua` rồi `python run_tests.py --compare <file trước>.json <file sau>.json`

| | Số câu | Mã câu |
|---|---|---|
| Đã hết lỗi | __ | __ |
| Còn tồn tại | __ | __ |
| Phát sinh mới (hồi quy) | __ | __ |

## 6. Kết luận và việc còn lại
__
