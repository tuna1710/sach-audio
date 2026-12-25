[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/tuna1710/sach-audio/blob/main/app.ipynb)

# Sách tiếng Anh → video đọc tiếng Việt
Dịch bằng Hy-MT2, đọc bằng VieNeu-TTS, dựng video trên Colab T4.

## Cách dùng
1. Bấm nút **Open in Colab**, chọn **Runtime → Change runtime type → T4 GPU**.
2. Chạy ô 1–4: cài đặt, tải mô hình, upload sách (EPUB, TXT, PRC, AZW3), chọn giọng.
3. Chạy ô 5 và 6, rồi sửa `bang_ten.txt` trên Drive.
4. Chạy ô 7 để nghe thử.
5. Chạy ô 8. Chế độ `co duyet` dừng sau khi dịch để bạn sửa `ban_dich.txt`, sau đó bật `DA_DUYET` và chạy lại.
6. Ô 9 ghép video, ô 10 dọn file cũ.

Kết quả nằm trong `MyDrive/sach_audio`. Bị ngắt thì chạy lại từ ô 1, phần đã xong được bỏ qua.

## Mã nguồn (`sach_audio/`)
| File | Việc |
|---|---|
| `mo_hinh.py` | llama-server, tải mô hình |
| `doc_sach.py`, `uoc_tinh.py` | đọc sách, ước tính |
| `chuan_bi.py`, `giong.py` | bìa, phông, giọng, phụ đề |
| `dich.py`, `bang_ten.py` | dịch, bảng tên |
| `video.py`, `ghep.py` | dựng và ghép video |
| `nghe_thu.py`, `tao_sach.py`, `don_rac.py` | nghe thử, tạo sách, dọn rác |

## Lưu ý
Chỉ xử lý sách bạn có quyền sử dụng. Không đăng công khai bản dịch hay bản đọc khi chưa được phép.
