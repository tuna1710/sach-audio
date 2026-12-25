# Bố cục, sóng nhạc và dựng video
def ten_chuong(so):                           # tên chương đã dịch, nếu dòng đầu là tiêu đề
    f = f'{thu_muc(so)}/ban_dich.txt'
    if not ten_goc(CHUONG[so]) or not os.path.exists(f):
        return ''
    for d in open(f, encoding='utf-8').read().split('\n'):
        if d.strip() and not d.startswith(('>', '##', '!!')):
            return d.strip() if len(d.split()) <= 20 else ''
    return ''

def dung_video(CHUONG_SO, THOI_LUONG):
    doan = CHUONG[CHUONG_SO]
    CHU, NHAN, MO = (255, 250, 240), (255, 208, 130), (220, 212, 200)
    GIAY = True
    # Nền từ bìa, mờ nhẹ; phủ tối hơn ở nửa phải và đáy để chữ dễ đọc
    nen = ImageOps.fit(BIA, (1280, 720)).filter(ImageFilter.GaussianBlur(12))
    nen = ImageEnhance.Color(nen).enhance(1.25)
    phu = Image.new('L', (1280, 720))
    pd = ImageDraw.Draw(phu)
    for x in range(1280):
        pd.line([(x, 0), (x, 720)], fill=int(90 + 80 * min(max(x - 300, 0) / 350, 1)))
    pd.rectangle([0, 550, 1280, 720], fill=185)
    nen.paste((14, 10, 18), (0, 0), phu.filter(ImageFilter.GaussianBlur(30)))
    hop, tam, SX, SY, SW = (380, 470), (300, 290), 540, 400, 640

    bia = ImageOps.contain(BIA, hop)
    x, y = tam[0] - bia.width // 2, tam[1] - bia.height // 2
    bong = Image.new('L', nen.size, 0)
    ImageDraw.Draw(bong).rectangle([x + 6, y + 16, x + bia.width + 6, y + bia.height + 16], fill=210)
    nen.paste((0, 0, 0), (0, 0), bong.filter(ImageFilter.GaussianBlur(20)))
    nen.paste(bia, (x, y))
    ve = ImageDraw.Draw(nen)

    co = 52 if GIAY else 34
    rong, so_dong = (650, 3) if GIAY else (1000, 1)
    while True:
        tua = textwrap.wrap(ten_sach, max(10, int(rong / (co * 0.55))))
        if co <= 24 or (len(tua) <= so_dong and all(font('tua', co).getlength(d) <= rong for d in tua)):
            break
        co -= 3
    phan = f'PHẦN {CHUONG_SO + 1} / {len(CHUONG)}'
    if GIAY:
        ve.text((540, 105), phan, font=font('nho', 21), fill=NHAN)
        yy = 145
        for d in tua[:3]:
            ve.text((540, yy), d, font=font('tua', co), fill=CHU); yy += int(co * 1.3)
        ve.text((540, yy + 8), tac_gia[:50], font=font('nho', 21), fill=MO)
        tc = ten_chuong(CHUONG_SO)
        while tc and font('phu', 26).getlength(tc) > 660:
            tc = tc[:-2].rstrip('… ') + '…'
        ve.text((540, yy + 42), tc, font=font('phu', 26), fill=NHAN)
    else:
        ve.text((40, 24), phan, font=font('nho', 20), fill=NHAN)
        ve.text((640, 428), tua[0], font=font('tua', co), fill=CHU, anchor='mm')

    # Tiến độ tính theo số từ tiếng Anh
    dem = [sum(len(d.split()) for d in c) for c in CHUONG]
    truoc, tong = sum(dem[:CHUONG_SO]), sum(dem)
    tu_video = sum(len(d.split()) for d in doan)

    X0, X1, Y = 100, 1180, 694
    ve.line([(X0, Y), (X1, Y)], fill=MO, width=2)
    for k in range(len(CHUONG) + 1):
        xx = X0 + (X1 - X0) * sum(dem[:k]) / tong
        ve.line([(xx, Y - 5), (xx, Y + 5)], fill=NHAN, width=2)
    nen.save('/content/out/bia.png')
    cham = Image.new('RGBA', (80, 80), (0, 0, 0, 0))
    ImageDraw.Draw(cham).ellipse([2, 2, 77, 77], fill='black', outline=(255, 250, 240), width=10)
    cham.resize((20, 20), Image.LANCZOS).save('/content/out/cham.png')
    dau, cuoi = truoc / tong, (truoc + tu_video) / tong

    def mau(c):                                   # RGB -> màu ASS
        return f'&H00{c[2]:02X}{c[1]:02X}{c[0]:02X}'

    def tg(s):
        cs = int(round(s * 100))
        return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'

    dong = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 1280', 'PlayResY: 720', '', '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, Outline, Shadow, Alignment, MarginL, MarginR, MarginV',
        f'Style: P,Be Vietnam Pro,20,{mau(MO)},0,0,9,40,40,22', '', '[Events]',
        'Format: Layer, Start, End, Style, Text']
    for i in range(int(THOI_LUONG) + 1):
        q = min(i / THOI_LUONG, 1)
        dong.append(f'Dialogue: 0,{tg(i)},{tg(min(i+1, THOI_LUONG))},P,'
                    f'Chương còn {100*(1-q*tu_video/dem[CHUONG_SO]):.0f}%   |   '
                    f'Cả sách còn {100*(1-(truoc+q*tu_video)/tong):.0f}%')
    open('/content/out/tiendo.ass', 'w', encoding='utf-8').write('\n'.join(dong))

    # Sóng nhạc dạng cột: 24 khung/giây, làm trơn theo thời gian
    FPS, SH, COT = 24, 90, 48
    am, sr = sf.read('/content/out/chuong.wav', dtype='float32')
    am = np.pad(am, (1024, 2048))
    moc = np.geomspace(90, 7000, COT // 2 + 1) / sr * 2048
    thu_tu = np.r_[np.arange(COT // 2)[::-1], np.arange(COT // 2)]   # đối xứng hai bên
    cua_so = np.hanning(2048)

    def khung_song():
        muc = np.zeros(COT // 2)
        buoc = SW // COT
        for n in range(int(np.ceil(THOI_LUONG * FPS))):
            i = int(n * sr / FPS)
            pho = np.abs(np.fft.rfft(am[i:i + 2048] * cua_so))
            moi = np.array([pho[int(a):max(int(b), int(a) + 1)].mean() for a, b in zip(moc[:-1], moc[1:])])
            moi = np.clip((20 * np.log10(moi + 1e-6) + 10) / 45, 0, 1)
            muc += np.where(moi > muc, 0.45, 0.16) * (moi - muc)   # lên nhanh, xuống chậm
            anh = np.zeros((SH, SW, 4), np.uint8)
            for k, j in enumerate(thu_tu):
                h = int(3 + muc[j] * (SH / 2 - 4))
                anh[SH//2 - h:SH//2 + h, k*buoc + 3:(k+1)*buoc - 3] = (*NHAN, 255)
            yield anh.tobytes()

    kieu_phu = (f"FontName=Lora,FontSize=18,PrimaryColour={mau(CHU)},MarginL=30,MarginR=30,MarginV=18,"
                + 'Outline=0.9,Shadow=0.6')
    loc = (f"[0:v][3:v]overlay={SX}:{SY}[a];"
           f"[a]subtitles=tiendo.ass:fontsdir={FD},subtitles=chuong.srt:fontsdir={FD}:force_style='{kieu_phu}'[b];"
           f"[b][2:v]overlay=x='{X0}-10+{X1-X0}*({dau:.6f}+{cuoi-dau:.6f}*t/{THOI_LUONG:.3f})':y={Y}-10[v]")
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-framerate', str(FPS),
        '-i', 'bia.png', '-i', 'chuong.wav', '-i', 'cham.png',
        '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{SW}x{SH}', '-r', str(FPS), '-i', '-',
        '-filter_complex', loc, '-map', '[v]', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast',
        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-t', f'{THOI_LUONG:.3f}', 'chuong.mp4'],
        cwd='/content/out', stdin=subprocess.PIPE)
    tong_khung = int(np.ceil(THOI_LUONG * FPS))
    try:
        for i, k in enumerate(khung_song(), 1):
            p.stdin.write(k)
            if i % FPS == 0 or i == tong_khung:
                print(f'\r  Dựng video {100*i/tong_khung:.0f}%', end='')
        p.stdin.close()
    except BrokenPipeError:
        pass
    assert p.wait() == 0, 'ffmpeg lỗi, xem thông báo phía trên'
    print()

