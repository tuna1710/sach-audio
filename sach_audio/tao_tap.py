# Tạo từng tập: intro + các chương trọn vẹn + outro
import os, shutil, subprocess, textwrap, time
from datetime import datetime
from zoneinfo import ZoneInfo

def giu_ban_cu(f):
    if os.path.exists(f):
        gio = datetime.fromtimestamp(os.path.getmtime(f), ZoneInfo('Asia/Ho_Chi_Minh'))
        g, duoi = os.path.splitext(f)
        os.replace(f, f'{g}_{gio:%Y%m%d-%H%M%S}{duoi}')

def chep(nguon, dich_f):
    giu_ban_cu(dich_f)
    shutil.copy(nguon, dich_f + '.tmp'); os.replace(dich_f + '.tmp', dich_f)

def do_dai(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
        'format=duration', '-of', 'csv=p=0', f]))

def the_tieu_de(ra, lon, nho, loi_doc, toi_thieu):
    nen = ImageOps.fit(BIA, (1280, 720)).filter(ImageFilter.GaussianBlur(14))
    nen = Image.blend(nen, Image.new('RGB', nen.size, (14, 10, 18)), 0.62)
    bia = ImageOps.contain(BIA, (340, 460))
    nen.paste(bia, (250 - bia.width // 2, 360 - bia.height // 2))
    ve = ImageDraw.Draw(nen)
    y = 200
    for d in textwrap.wrap(lon, 26)[:4]:
        ve.text((480, y), d, font=font('tua', 46), fill=(255, 250, 240)); y += 64
    ve.text((480, y + 24), nho, font=font('nho', 24), fill=(255, 208, 130))
    nen.save('/content/out/the.png')
    a = np.asarray(tts.infer_batch([loi_doc], voice=GIONG.value)[0], dtype=np.float32).reshape(-1)
    n = max(len(a) + SR // 2, int(toi_thieu * SR))
    sf.write('/content/out/the.wav', np.pad(a, (0, n - len(a))), SR)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-framerate', '24', '-i', '/content/out/the.png',
        '-i', '/content/out/the.wav', '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '1', '-t', f'{n/SR:.3f}', ra], check=True)

def moc_tg(s):
    s = int(s)
    return f'{s//3600}:{s%3600//60:02}:{s%60:02}' if s >= 3600 else f'{s//60}:{s%60:02}'

def tep_chuong(so):
    return f'{thu_muc(so)}/Phan_{so+1:02}.mp4'

tap_kh, ten_kh = doc_ke_hoach()
ten_hien = TEN_VIET.strip() or ten_sach
if CHON.strip().lower() in ('', 'tat ca', 'all'):
    chon_tap = list(tap_kh)
else:
    s = set()
    for p in CHON.replace(' ', '').split(','):
        a, _, b = p.partition('-'); s.update(range(int(a), int(b or a) + 1))
    chon_tap = [t for t in tap_kh if t in s]
lam = [t for t in chon_tap if LAM_LAI or not os.path.exists(f'{SACH_DIR}/Tap_{t:02}.mp4')]
print(f'Chọn {len(chon_tap)} tập, sẽ làm {len(lam)}')

luu_trang_thai()
kiem_tra_cho()
def dich_va_bao(ds):
    t0 = time.time()
    dich(ds)
    print(f'Dịch mất {(time.time()-t0)/60:.1f} phút')

# co duyet: dịch hết trước để bạn sửa. tu dong: dịch ngay trong từng tập
if CHE_DO == 'co duyet' and not globals().get('TIENG_VIET'):
    dich_va_bao([so for t in lam for so in tap_kh[t]])
    if not DA_DUYET:
        print('Đã dịch xong. Sửa ban_dich.txt trong', SACH_DIR, '- rồi đánh dấu đã sửa ở ô 8, bấm Duyệt lại.')
        lam = []
loi = []
for t in lam:
    print(f'===== TẬP {t} =====')
    try:
        if CHE_DO != 'co duyet' or globals().get('TIENG_VIET'):
            dich_va_bao(tap_kh[t])
        for so in tap_kh[t]:
            if os.path.exists(tep_chuong(so)) and not LAM_LAI:
                continue
            print(f'  Chương {so+1}: {ten_kh[so]}')
            kiem_tra_cho()
            t0 = time.time(); giay = doc(so); t1 = time.time()
            dung_video(so, giay)
            dong = f'Chương {so+1}: âm thanh {giay/60:.1f} phút | đọc {(t1-t0)/60:.1f} | dựng video {(time.time()-t1)/60:.1f} phút'
            print('  ' + dong)
            with open(f'{SACH_DIR}/thoi_gian.txt', 'a', encoding='utf-8') as g:
                g.write(dong + '\n')
            chep('/content/out/chuong.mp4', tep_chuong(so))
        sau = [x for x in tap_kh if x > t]
        the_tieu_de('/content/out/intro.mp4', ten_hien, f'Tập {t}  ·  Giọng đọc AI',
            f'{ten_hien}. ' + (f'Tác giả {tac_gia}. ' if tac_gia else '') + f'Tập {t}.', 5)
        the_tieu_de('/content/out/outro.mp4', 'Cảm ơn bạn đã lắng nghe',
            f'Mời bạn nghe tiếp tập {sau[0]}' if sau else 'Hết sách',
            f'Hết tập {t}. ' + (f'Mời bạn nghe tiếp tập {sau[0]}. ' if sau else 'Bạn đã nghe hết cuốn sách. ')
            + 'Nếu thấy hay, hãy đăng ký kênh. Xin cảm ơn.', 15)
        phan = ['/content/out/intro.mp4'] + [tep_chuong(so) for so in tap_kh[t]] + ['/content/out/outro.mp4']
        with open('/content/out/ds.txt', 'w', encoding='utf-8') as g:
            for f in phan:
                an_toan = f.replace("'", "'\\''")
                g.write(f"file '{an_toan}'\n")
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
            '-i', '/content/out/ds.txt', '-c', 'copy', '/content/out/tap.mp4'], check=True)
        chep('/content/out/tap.mp4', f'{SACH_DIR}/Tap_{t:02}.mp4')
        giay, moc = do_dai(phan[0]), ['0:00 Giới thiệu']
        for so in tap_kh[t]:
            moc.append(f'{moc_tg(giay)} {ten_kh[so]}'); giay += do_dai(tep_chuong(so))
        mo_ta = (f'{ten_hien}' + (f' - {tac_gia}' if tac_gia else '') + f'\nTập {t}. ' + ('Giọng đọc' if globals().get('TIENG_VIET') else 'Bản dịch và giọng đọc') + ' tạo bằng AI.\n\n'
                 + '\n'.join(moc) + '\n')
        open(f'{SACH_DIR}/Tap_{t:02}.txt', 'w', encoding='utf-8').write(mo_ta)
        print(f'  Xong tập {t}: {(giay + do_dai(phan[-1]))/60:.1f} phút')
    except Exception as e:
        loi.append(t); print(f'  LỖI tập {t}: {e!r}')
print('Tập bị lỗi:', loi, '- chạy lại ô này để làm tiếp' if loi else '')
json.dump({'ten': ten_hien}, open(f'{SACH_DIR}/sach.json', 'w', encoding='utf-8'), ensure_ascii=False)
