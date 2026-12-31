# Bố cục có mục lục: sách gì, chương nào, đến đâu, còn bao lâu
import os, re, textwrap, subprocess, hashlib
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageEnhance

def so_tu(c):
    return sum(len(d.split()) for d in c)

def tieu_de_goc(c):                       # "CHAPTER I" + dòng tên chương ngay sau nó
    if len(c[0].split()) > 12:
        return ''
    if re.match(r'(chapter|part)\b|[IVXL]+\.?$', c[0], re.I) and len(c) > 1 and len(c[1].split()) <= 10:
        return f'{c[0].rstrip(".:")}: {c[1]}'
    return c[0]

def muc_luc():                            # dịch tên chương một lần, bạn sửa được trong muc_luc.txt
    f = f'{SACH_DIR}/muc_luc.txt'
    goc = list(globals().get('TEN_CHUONG') or []) or [tieu_de_goc(c) for c in CHUONG]
    ma = '# ' + hashlib.sha1('|'.join(goc).encode()).hexdigest()
    if os.path.exists(f) and open(f, encoding='utf-8').readline().strip() != ma:
        os.replace(f, f + '.bak')             # cách chia chương đã đổi
    if not os.path.exists(f):
        ten = list(goc)
        if any(goc) and not globals().get('TIENG_VIET'):
            with mo_server(MODEL):
                for i, t in enumerate(goc):
                    if t:
                        ten[i] = hoi('Translate the following text into Vietnamese. Note that you should only '
                                     'output the translated result without any additional explanation:\n\n' + t,
                                     200).split('\n')[0]
        with open(f, 'w', encoding='utf-8') as g:
            g.write(ma + '\n' + ''.join(f'{i+1} | {t or f"Phần {i+1}"}\n' for i, t in enumerate(ten)))
    d = dict(x.split('|', 1) for x in open(f, encoding='utf-8').read().split('\n') if '|' in x)
    return [d.get(f'{i+1} ', f'Phần {i+1}').strip() for i in range(len(CHUONG))]

def ten_chuong(so):
    return muc_luc()[so]

def vua(chu, f, rong):                    # cắt bớt cho vừa một dòng
    if f.getlength(chu) <= rong:
        return chu
    while chu and f.getlength(chu + '…') > rong:
        chu = chu[:-1]
    return chu.rstrip() + '…'

def tg(s):
    cs = int(round(s * 100))
    return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'

def phut(s):
    s = int(s)
    return f'{s//3600}:{s%3600//60:02}:{s%60:02}' if s >= 3600 else f'{s//60:02}:{s%60:02}'

def dung_video(CHUONG_SO, THOI_LUONG):
    CHU, VANG, MO = (255, 250, 240), (255, 208, 130), (178, 170, 162)
    ds, n = muc_luc(), len(CHUONG)
    nen = ImageOps.fit(BIA, (1280, 720)).filter(ImageFilter.GaussianBlur(12))
    nen = Image.blend(ImageEnhance.Color(nen).enhance(1.2), Image.new('RGB', (1280, 720), (14, 10, 18)), 0.62)
    nen = nen.convert('RGBA')
    lop = Image.new('RGBA', nen.size, (0, 0, 0, 0))
    v = ImageDraw.Draw(lop)
    v.rounded_rectangle([872, 72, 1262, 528], 16, fill=(0, 0, 0, 115))     # khung mục lục
    v.rectangle([0, 548, 1280, 720], fill=(0, 0, 0, 90))                   # vùng phụ đề
    nen = Image.alpha_composite(nen, lop).convert('RGB')

    bia = ImageOps.contain(BIA, (290, 400))
    x, y = 190 - bia.width // 2, 290 - bia.height // 2
    bong = Image.new('L', nen.size, 0)
    ImageDraw.Draw(bong).rectangle([x + 8, y + 16, x + bia.width + 8, y + bia.height + 16], fill=210)
    nen.paste((0, 0, 0), (0, 0), bong.filter(ImageFilter.GaussianBlur(18)))
    nen.paste(bia, (x, y))
    ve = ImageDraw.Draw(nen)

    # Đầu trang: đang nghe sách gì
    ve.text((45, 24), 'ĐANG NGHE', font=font('nho', 17), fill=VANG)
    ten = f'{ten_sach}  ·  {tac_gia}' if tac_gia else ten_sach
    ve.text((170, 19), vua(ten, font('tua', 24), 680), font=font('tua', 24), fill=CHU)

    # Cột giữa: chương đang nghe
    ve.text((370, 105), f'CHƯƠNG {CHUONG_SO + 1} / {n}', font=font('nho', 20), fill=VANG)
    co = 40
    while True:
        dong = textwrap.wrap(ds[CHUONG_SO], int(760 / co))
        if co <= 26 or len(dong) <= 3:
            break
        co -= 3
    for i, d in enumerate(dong[:3]):
        ve.text((370, 142 + i * int(co * 1.35)), vua(d, font('tua', co), 475), font=font('tua', co), fill=CHU)
    B0, B1, BY = 374, 840, 472              # thanh tiến độ chương
    ve.line([(B0, BY), (B1, BY)], fill=MO, width=4)

    # Mục lục bên phải: chương đang nghe được tô sáng
    ve.text((896, 88), 'MỤC LỤC', font=font('nho', 18), fill=VANG)
    dau = max(0, min(CHUONG_SO - 4, n - 9))
    for hang, i in enumerate(range(dau, min(dau + 9, n))):
        yy = 126 + hang * 41
        sang = i == CHUONG_SO
        if sang:
            ve.rounded_rectangle([882, yy - 7, 1252, yy + 30], 9, fill=VANG)
        mau = (30, 20, 12) if sang else (MO if i < CHUONG_SO else CHU)
        ky = '▶' if sang else ('✓' if i < CHUONG_SO else str(i + 1))
        ve.text((894, yy), ky, font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15), fill=mau)
        ve.text((928, yy - 1), vua(ds[i], font('nho', 18), 315), font=font('nho', 18), fill=mau)
    con = n - min(dau + 9, n)
    if con:
        ve.text((928, 498), f'… còn {con} phần nữa', font=font('nho', 16), fill=MO)

    # Đáy: vị trí trong cả sách
    dem = [so_tu(c) for c in CHUONG]
    truoc, tong = sum(dem[:CHUONG_SO]), sum(dem)
    X0, X1, Y = 100, 1180, 694
    ve.line([(X0, Y), (X1, Y)], fill=MO, width=2)
    for k in range(n + 1):
        xx = X0 + (X1 - X0) * sum(dem[:k]) / tong
        ve.line([(xx, Y - 5), (xx, Y + 5)], fill=VANG, width=2)
    nen.save('/content/out/bia.png')
    cham = Image.new('RGBA', (80, 80), (0, 0, 0, 0))
    ImageDraw.Draw(cham).ellipse([2, 2, 77, 77], fill='black', outline=CHU, width=10)
    cham.resize((20, 20), Image.LANCZOS).save('/content/out/cham.png')

    # Chữ thay đổi theo thời gian
    dong = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 1280', 'PlayResY: 720', 'WrapStyle: 2', '',
        '[V4+ Styles]', 'Format: Name, Fontname, Fontsize, PrimaryColour, Outline, Shadow, Alignment',
        'Style: P,Be Vietnam Pro,21,&H00F0FAFF,0,0,7', '', '[Events]', 'Format: Layer, Start, End, Style, Text']
    tiep = ds[CHUONG_SO + 1] if CHUONG_SO + 1 < n else ''
    for i in range(int(np.ceil(THOI_LUONG))):
        a, b = tg(i), tg(min(i + 1, THOI_LUONG))
        con_lai = max(THOI_LUONG - i, 0)
        ca = 100 * (truoc + dem[CHUONG_SO] * i / THOI_LUONG) / tong
        chu = [(370, 488, 7, f'{phut(i)} / {phut(THOI_LUONG)}'),
               (845, 488, 9, f'còn {phut(con_lai)}'),
               (1240, 24, 9, f'Cả sách: đã nghe {ca:.0f}%')]
        if con_lai <= 30:
            bao = f'Sắp hết phần này · Tiếp theo: {tiep}' if tiep else 'Sắp hết sách'
            chu.append((370, 520, 7, '{\\fs17\\c&H0082D0FF&}' + vua(bao, font('nho', 17), 475)))
        dong += [f'Dialogue: 0,{a},{b},P,{{\\an{an}\\pos({px},{py})}}{t}' for px, py, an, t in chu]
    open('/content/out/tiendo.ass', 'w', encoding='utf-8').write('\n'.join(dong))

    # Sóng nhạc
    FPS, SH, SW, COT = 24, 80, 480, 48
    am, sr = sf.read('/content/out/chuong.wav', dtype='float32')
    am = np.pad(am, (1024, 2048))
    moc = np.geomspace(90, 7000, COT // 2 + 1) / sr * 2048
    thu_tu = np.r_[np.arange(COT // 2)[::-1], np.arange(COT // 2)]
    cua_so = np.hanning(2048)
    tong_khung = int(np.ceil(THOI_LUONG * FPS))

    def khung():
        muc = np.zeros(COT // 2)
        for k in range(tong_khung):
            i = int(k * sr / FPS)
            pho = np.abs(np.fft.rfft(am[i:i + 2048] * cua_so))
            moi = np.array([pho[int(p):max(int(q), int(p) + 1)].mean() for p, q in zip(moc[:-1], moc[1:])])
            moi = np.clip((20 * np.log10(moi + 1e-6) + 10) / 45, 0, 1)
            muc[:] += np.where(moi > muc, 0.45, 0.16) * (moi - muc)
            anh = np.zeros((SH, SW, 4), np.uint8)
            for c, j in enumerate(thu_tu):
                h = int(3 + muc[j] * (SH / 2 - 4))
                anh[SH//2 - h:SH//2 + h, c * 10 + 3:c * 10 + 7] = (*VANG, 255)
            yield anh.tobytes()

    sach_dau, sach_them = truoc / tong, dem[CHUONG_SO] / tong
    kieu = ("FontName=Lora,FontSize=18,PrimaryColour=&H00F0FAFF,Outline=0.9,Shadow=0.6,"
            "MarginL=30,MarginR=30,MarginV=18")
    loc = (f"[0:v][3:v]overlay=360:370[a];[2:v]split[c1][c2];"
           f"[a]subtitles=tiendo.ass:fontsdir={FD},subtitles=chuong.srt:fontsdir={FD}:force_style='{kieu}'[b];"
           f"[b][c1]overlay=x='{B0}-10+{B1-B0}*t/{THOI_LUONG:.3f}':y={BY}-10[d];"
           f"[d][c2]overlay=x='{X0}-10+{X1-X0}*({sach_dau:.6f}+{sach_them:.6f}*t/{THOI_LUONG:.3f})':y={Y}-10[v]")
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-framerate', str(FPS),
        '-i', 'bia.png', '-i', 'chuong.wav', '-i', 'cham.png',
        '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{SW}x{SH}', '-r', str(FPS), '-i', '-',
        '-filter_complex', loc, '-map', '[v]', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast',
        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-t', f'{THOI_LUONG:.3f}', 'chuong.mp4'],
        cwd='/content/out', stdin=subprocess.PIPE)
    try:
        for k, anh in enumerate(khung(), 1):
            p.stdin.write(anh)
            if k % FPS == 0 or k == tong_khung:
                print(f'\r  Dựng video {100*k/tong_khung:.0f}%', end='')
        p.stdin.close()
    except BrokenPipeError:
        pass
    assert p.wait() == 0, 'ffmpeg lỗi, xem thông báo phía trên'
    print()
