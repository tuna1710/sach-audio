# Tạo các phần đã chọn, làm tiếp khi bị ngắt
from datetime import datetime
from zoneinfo import ZoneInfo
# "co duyet": dừng sau khi dịch. Sửa các file ban_dich.txt, bật DA_DUYET rồi chạy lại.
# CHON: "tat ca", "1,2,3", "4-6" hoặc "1-3,7" (số theo danh sách ở ô 3)
# LAM_LAI: bật để làm lại video đã có (khi đổi giọng, bìa...). Bản dịch vẫn được giữ.

def doc_chon(s):
    if s.strip().lower() in ('', 'tat ca', 'tất cả', 'all'):
        return list(range(len(CHUONG)))
    kq = set()
    for p in s.replace(' ', '').split(','):
        a, _, b = p.partition('-')
        kq.update(range(int(a) - 1, int(b or a)))
    assert kq and min(kq) >= 0 and max(kq) < len(CHUONG), f'Chương hợp lệ: 1-{len(CHUONG)}'
    return sorted(kq)

def dich_den(so):
    return f'{thu_muc(so)}/Phan_{so+1:02}.mp4'

def giu_ban_cu(f):                            # đổi tên bản cũ kèm ngày giờ tạo (giờ Việt Nam)
    if os.path.exists(f):
        gio_tao = datetime.fromtimestamp(os.path.getmtime(f), ZoneInfo('Asia/Ho_Chi_Minh'))
        goc_f, duoi_f = os.path.splitext(f)
        os.replace(f, f'{goc_f}_{gio_tao:%Y%m%d-%H%M%S}{duoi_f}')

chon = doc_chon(CHON)
lam = [so for so in chon if LAM_LAI or not os.path.exists(dich_den(so))]
print(f'Chọn {len(chon)} phần, đã có {len(chon)-len(lam)}, sẽ làm {len(lam)}')
def ghi_toc(khoa_td, tu, giay):
    d = json.load(open(TD)) if os.path.exists(TD) else {}
    if giay > 30:                             # bỏ qua lần đo quá ngắn (đã có sẵn)
        d[khoa_td] = tu / giay
        json.dump(d, open(TD, 'w'))

moi_dich = [so for so in lam if not doc_cache(so)]
t1 = time.time()
dich(lam)
if moi_dich and len(moi_dich) == len(lam):
    ghi_toc('dich', sum(so_tu(CHUONG[so]) for so in lam), time.time() - t1)
if CHE_DO == 'co duyet' and not DA_DUYET:
    print('Đã dịch xong. Sửa ban_dich.txt trong', SACH_DIR, '- rồi bật DA_DUYET và chạy lại ô này.')
    lam = []
loi = []
for n, so in enumerate(lam, 1):
    print(f'== Phần {so+1} ({n}/{len(lam)}) ==')
    try:
        t0 = time.time()
        giay = doc(so)
        dung_video(so, giay)
        shutil.copy('/content/out/chuong.mp4', dich_den(so) + '.tmp')
        giu_ban_cu(dich_den(so))
        giu_ban_cu(f'{thu_muc(so)}/Phan_{so+1:02}.srt')
        os.replace(dich_den(so) + '.tmp', dich_den(so))   # chỉ có tên .mp4 khi đã chép xong
        shutil.copy('/content/out/chuong.srt', f'{thu_muc(so)}/Phan_{so+1:02}.srt')
        ghi_toc('lam', so_tu(CHUONG[so]), time.time() - t0)
        print(f'  Xong: {giay/60:.1f} phút âm thanh, mất {(time.time()-t0)/60:.1f} phút')
    except Exception as e:
        loi.append(so + 1); print(f'  LỖI phần {so+1}: {e!r}')
print('Phần bị lỗi:', loi, '- chạy lại ô này để làm tiếp' if loi else '')
print('Video nằm trong', SACH_DIR)

