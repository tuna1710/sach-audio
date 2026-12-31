[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/tuna1710/sach-audio/blob/main/app.ipynb)

# Sách tiếng Anh → video đọc tiếng Việt
Dịch bằng Hy-MT2, đọc bằng VieNeu-TTS, dựng video trên Colab T4.

## Cách dùng
1. **Open in Colab**, chọn T4 GPU, chạy ô 1–5 (cài đặt, mô hình, upload sách, bìa, giọng).
2. Ô 6 bảng tên, ô 7 nghe thử.
3. Ô 8 đề xuất chia tập (30 phút–2 giờ, kết thúc ở cuối chương). Sửa `ke_hoach.txt` nếu cần.
4. Ô 9 tạo tập có intro, outro và mốc chương. Ô 10 dọn rác, ô 11 đăng YouTube.

Kết quả: `Tap_01.mp4` và `Tap_01.txt` trong `MyDrive/sach_audio/<tên sách>`.

## Hàng đợi
Duyệt mỗi cuốn ở ô 8. Sau đó chỉ chạy ô **▶ CHẠY TIẾP** (thứ tự trong `hang_doi.txt`).

## Kiểm tra bằng Gemini (tuỳ chọn)
Ô 12: chọn sách, tick chương, bấm kiểm tra, rồi tick lỗi muốn sửa. Cần khoá `GEMINI_API_KEY` trong Colab Secrets.

## Sách tiếng Việt
Tick `TIENG_VIET` ở ô 3 (bỏ qua ô 2). App đọc nguyên văn, không dịch.

## Lưu ý
Chỉ xử lý sách bạn có quyền sử dụng. Không đăng công khai bản dịch hay bản đọc khi chưa được phép.
