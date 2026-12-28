# Short dọc: Gemini đề xuất câu hỏi gợi mở, bạn duyệt, VieNeu đọc
import os, re, json, subprocess, textwrap, urllib.request
import numpy as np, soundfile as sf, ipywidgets as w
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from IPython.display import display, Video
from google.colab import userdata
from vieneu import Vieneu

FD, TAM, SR = '/content/fonts', '/content/short', 48000
os.makedirs(FD, exist_ok=True); os.makedirs(TAM, exist_ok=True)
GF = 'https://github.com/google/fonts/raw/main/ofl/'
for ten, url in [('PlayfairDisplay.ttf', 'playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf'),
                 ('BeVietnamPro.ttf', 'bevietnampro/BeVietnamPro-Medium.ttf')]:
    if not os.path.exists(f'{FD}/{ten}'):
        try:
            urllib.request.urlretrieve(GF + url, f'{FD}/{ten}')
        except Exception as e:
            print('Không tải được phông', ten, e)

def font(ten, c):
    f = f'{FD}/{ten}'
    if not os.path.exists(f):
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', c)
    kq = ImageFont.truetype(f, c)
    if ten.startswith('Playfair'):
        kq.set_variation_by_name('Bold')
    return kq

tts = globals().get('tts') or Vieneu()
ds_giong = [tuple(v[:2]) if isinstance(v, (tuple, list)) else (v, v) for v in tts.list_preset_voices()]
GIONG = next((v for l, v in ds_giong if 'Hải Đăng' in f'{l} {v}'), ds_giong[0][1])

def tg(s):
    cs = int(round(s * 100))
    return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'

def dung_short(sach, cau_hoi, loi_dan, ra_f):
    cta = 'Nghe trọn bộ trên kênh.'
    cau = [cau_hoi] + [c for c in re.split(r'(?<=[.!?…])\s+', loi_dan.strip()) if c] + [cta]
    am = tts.infer_batch(cau, voice=GIONG)
    lang = np.zeros(int(SR * .25), np.float32)
    phan, moc, pos = [], [], 0
    for a in am:
        a = np.asarray(a, np.float32).reshape(-1)
        moc.append((pos / SR, (pos + len(a)) / SR)); phan += [a, lang]; pos += len(a) + len(lang)
    x = np.concatenate(phan); dai = len(x) / SR
    assert dai <= 180, f'Dài {dai:.0f} giây, Shorts tối đa 180 giây. Hãy rút lời.'
    sf.write(f'{TAM}/s.wav', x, SR)
    bia = Image.open(f'{GOC}/{sach}/bia.png').convert('RGB')
    nen = ImageOps.fit(bia, (1080, 1920)).filter(ImageFilter.GaussianBlur(20))
    nen = Image.blend(nen, Image.new('RGB', nen.size, (14, 10, 18)), .62)
    ve = ImageDraw.Draw(nen)
    co = 80
    while True:
        dong = textwrap.wrap(cau_hoi, int(1600 / co))
        if co <= 44 or (len(dong) <= 4 and all(font('PlayfairDisplay.ttf', co).getlength(d) <= 940 for d in dong)):
            break
        co -= 4
    for i, d in enumerate(dong):
        ve.text((540, 190 + i * int(co * 1.3)), d, font=font('PlayfairDisplay.ttf', co), fill=(255, 208, 130), anchor='mm')
    nho = ImageOps.contain(bia, (560, 700))
    nen.paste(nho, (540 - nho.width // 2, 880 - nho.height // 2))
    nen.save(f'{TAM}/s.png')
    ass = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 1080', 'PlayResY: 1920', '', '[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, Outline, Shadow, Alignment, MarginL, MarginR, MarginV',
           'Style: P,Be Vietnam Pro,58,&H00F0FAFF,2,1,8,80,80,1420', 'Style: C,Be Vietnam Pro,62,&H0082D0FF,2,1,8,60,60,1420',
           '', '[Events]', 'Format: Layer, Start, End, Style, Text']
    for i, (c, (a, b)) in enumerate(zip(cau, moc)):
        if i:                                 # câu hỏi đã có chữ lớn ở trên
            ass.append(f"Dialogue: 0,{tg(a)},{tg(b)},{'C' if i == len(cau) - 1 else 'P'},{c}")
    open(f'{TAM}/s.ass', 'w', encoding='utf-8').write('\n'.join(ass))
    FPS, W, H, COT = 24, 720, 100, 48         # sóng nhạc mượt
    y = np.pad(x, (0, 2048)); moc_f = np.geomspace(90, 7000, COT // 2 + 1) / SR * 2048
    thu_tu = np.r_[np.arange(COT // 2)[::-1], np.arange(COT // 2)]
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-framerate', str(FPS), '-i', 's.png',
        '-i', 's.wav', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-filter_complex', f'[0:v][2:v]overlay=180:1270[a];[a]subtitles=s.ass:fontsdir={FD}[v]', '-map', '[v]',
        '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
        '-t', f'{dai:.3f}', 's.mp4'], cwd=TAM, stdin=subprocess.PIPE)
    muc = np.zeros(COT // 2)
    try:
        for k in range(int(np.ceil(dai * FPS))):
            i = int(k * SR / FPS)
            pho = np.abs(np.fft.rfft(y[i:i + 2048] * np.hanning(2048)))
            moi = np.array([pho[int(a):max(int(b), int(a) + 1)].mean() for a, b in zip(moc_f[:-1], moc_f[1:])])
            moi = np.clip((20 * np.log10(moi + 1e-6) + 10) / 45, 0, 1)
            muc += np.where(moi > muc, .45, .16) * (moi - muc)
            anh = np.zeros((H, W, 4), np.uint8)
            for c, j in enumerate(thu_tu):
                h = int(3 + muc[j] * (H / 2 - 4))
                anh[H//2 - h:H//2 + h, c * 15 + 4:c * 15 + 11] = (255, 208, 130, 255)
            p.stdin.write(anh.tobytes())
        p.stdin.close()
    except BrokenPipeError:
        pass
    assert p.wait() == 0, 'ffmpeg lỗi'
    os.makedirs(os.path.dirname(ra_f), exist_ok=True)
    subprocess.run(['cp', f'{TAM}/s.mp4', ra_f], check=True)
    json.dump({'cau_hoi': cau_hoi, 'loi_dan': loi_dan}, open(ra_f[:-4] + '.json', 'w', encoding='utf-8'), ensure_ascii=False)

ds_sach = sorted(s for s in os.listdir(GOC) if os.path.exists(f'{GOC}/{s}/bia.png'))
assert ds_sach, 'Chưa có cuốn nào có bìa (cần chạy đến ô 9)'
o_sach = w.Dropdown(options=ds_sach, description='Sách:', layout=w.Layout(width='500px'))
o_so = w.Dropdown(options=[3, 5, 8, 10], value=5, description='Số Short:')
khung, ra, o_y = w.VBox(), w.Output(), []

def de_xuat(_):
    global KHOA_GEMINI
    with ra:
        ra.clear_output()
        try:
            KHOA_GEMINI = userdata.get('GEMINI_API_KEY')
            chu, d = '', f'{GOC}/{o_sach.value}'
            for ch in sorted(x for x in os.listdir(d) if re.fullmatch(r'chuong_\d+', x)):
                f = f'{d}/{ch}/ban_dich.txt'
                if os.path.exists(f) and len(chu) < 15000:   # chỉ lấy phần đầu sách để không lộ kết
                    chu += '\n'.join(l for l in open(f, encoding='utf-8').read().split('\n') if not l.startswith(('>', '#', '!!')))
            assert chu, 'Cuốn này chưa có bản dịch'
            print('Đang hỏi Gemini...')
            kq = goi_gemini(f'Sách: {o_sach.value}. Viết {o_so.value} video ngắn tiếng Việt gợi tò mò, chỉ dựa trên đoạn dưới, '
                'không bịa, không tiết lộ kết. Trả mảng JSON {"cau_hoi": "dưới 70 ký tự", "loi_dan": "3-4 câu ngắn"}.\n\n' + chu[:15000])
            o_y.clear()
            for x in kq:
                o_y.append((w.Checkbox(description='Làm cái này', indent=False),
                            w.Text(value=x['cau_hoi'], layout=w.Layout(width='100%')),
                            w.Textarea(value=x['loi_dan'], layout=w.Layout(width='100%', height='90px'))))
            khung.children = [w.VBox(list(b)) for b in o_y]
            print('Tick câu muốn làm, sửa lời nếu cần, rồi bấm Tạo video.')
        except Exception as e:
            print('LỖI:', e)

def tao(_):
    with ra:
        ra.clear_output()
        chon = [(q.value, l.value) for c, q, l in o_y if c.value]
        if not chon:
            print('Bạn chưa tick câu nào.'); return
        d = f'{GOC}/{o_sach.value}/short'
        for q, l in chon:
            so = 1 + max([int(m[1]) for f in (os.listdir(d) if os.path.exists(d) else [])
                          for m in [re.fullmatch(r'Short_(\d+)\.mp4', f)] if m] or [0])
            try:
                dung_short(o_sach.value, q, l, f'{d}/Short_{so:02}.mp4')
                print(f'Đã tạo Short_{so:02}: {q}')
                display(Video(f'{TAM}/s.mp4', embed=True, width=270))
            except Exception as e:
                print('LỖI:', q, e)

def nut(t, f, kieu=''):
    b = w.Button(description=t, button_style=kieu, layout=w.Layout(width='220px'))
    b.on_click(f)
    return b

display(w.VBox([o_sach, o_so, nut('1. Đề xuất câu hỏi', de_xuat, 'info'), khung, nut('2. Tạo video', tao, 'success'), ra]))
