# Gemini rà bảng tên, mục lục và soạn nội dung YouTube. Bạn tick mới áp dụng
def doc_file(f):
    return open(f, encoding='utf-8').read() if os.path.exists(f) else ''

def luu_cu(f):
    if os.path.exists(f):
        shutil.copy(f, f'{f}.{datetime.now():%Y%m%d-%H%M%S}.bak')

def giay(t):
    s = 0
    for x in t.split(':'):
        s = s * 60 + float(x.replace(',', '.'))
    return s

def moc(s):
    s = int(s)
    return f'{s//3600}:{s%3600//60:02}:{s%60:02}' if s >= 3600 else f'{s//60}:{s%60:02}'

ds_sach = sorted(s for s in os.listdir(GOC) if os.path.isdir(f'{GOC}/{s}'))
o_sach = w.Dropdown(options=ds_sach, description='Sách:', layout=w.Layout(width='500px'))
khung, ra, cho = w.VBox(), w.Output(), {'loai': None, 'o': []}

def thu_muc_s():
    return f'{GOC}/{o_sach.value}'

def hien_de_xuat(loai, ds):                   # ds: (khoá, dòng cũ, dòng mới, lý do)
    cho['loai'] = loai
    cho['o'] = [(w.Checkbox(description=f'{cu}  →  {moi}  ({ly})', indent=False, layout=w.Layout(width='100%')), k, moi)
                for k, cu, moi, ly in ds]
    khung.children = [c for c, _, _ in cho['o']]
    print(f'{len(ds)} đề xuất. Tick cái đúng rồi bấm "Áp dụng".')

def ra_bang(_):
    dong = doc_file(f'{thu_muc_s()}/bang_ten.txt').split('\n')
    assert any(dong), 'Cuốn này chưa có bang_ten.txt'
    kq = goi_gemini('Sách: ' + o_sach.value + '. Rà bảng tên dùng để dịch Anh-Việt. Mỗi dòng: Tên gốc | Viết trong bản dịch | '
        'Xưng hô | Cách đọc. Chỉ nêu dòng sai (không phải tên riêng thì "moi" để rỗng để xoá). Trả mảng JSON '
        '{"dong": số dòng, "moi": "cả dòng mới", "ly_do": "..."}.\n' + '\n'.join(f'{i}: {d}' for i, d in enumerate(dong)))
    hien_de_xuat('bang', [(x['dong'], dong[x['dong']], x.get('moi', ''), x.get('ly_do', '')) for x in kq
                          if 0 <= x['dong'] < len(dong) and not dong[x['dong']].startswith('#')])

def ra_muc_luc(_):
    ten = {int(l.split('|')[0]): l.split('|', 1)[1].strip() for l in doc_file(f'{thu_muc_s()}/muc_luc.txt').split('\n')
           if l.split('|')[0].strip().isdigit()}
    assert ten, 'Cuốn này chưa có muc_luc.txt'
    goc = json.loads(doc_file(f'{thu_muc_s()}/chuong.json') or '{"chuong": []}')['chuong']
    dau = lambda i: ' / '.join(goc[i-1][:3])[:200] if i <= len(goc) else ''
    kq = goi_gemini('Sách: ' + o_sach.value + '. Rà tên chương tiếng Việt, đối chiếu phần mở đầu tiếng Anh. Chỉ nêu tên sai '
        'hoặc ngượng. Trả mảng JSON {"so": số, "moi": "tên mới", "ly_do": "..."}.\n'
        + '\n'.join(f'{i}: {t} || {dau(i)}' for i, t in ten.items()))
    hien_de_xuat('ml', [(x['so'], ten[x['so']], x['moi'].replace('|', '-'), x.get('ly_do', '')) for x in kq if x['so'] in ten])

def ap(_):
    chon = {k: moi for c, k, moi in cho['o'] if c.value}
    if not chon:
        print('Bạn chưa tick đề xuất nào.'); return
    d = thu_muc_s()
    if cho['loai'] == 'bang':
        f = f'{d}/bang_ten.txt'
        dong = doc_file(f).split('\n'); luu_cu(f)
        open(f, 'w', encoding='utf-8').write('\n'.join(chon.get(i, x) for i, x in enumerate(dong) if chon.get(i, x) != ''))
        print('Đã sửa bảng tên. Các khối có tên này sẽ được dịch lại ở lần chạy sau.')
    else:                                     # sửa cả muc_luc.txt và ke_hoach.txt
        for ten_f, cot in [('muc_luc.txt', 0), ('ke_hoach.txt', 1)]:
            f, moi_ds = f'{d}/{ten_f}', []
            if not os.path.exists(f):
                continue
            luu_cu(f)
            for l in doc_file(f).split('\n'):
                o = [x.strip() for x in l.split('|')]
                if len(o) > cot + 1 and o[cot].isdigit() and int(o[cot]) in chon:
                    o[cot + 1] = chon[int(o[cot])]; l = ' | '.join(o)
                moi_ds.append(l)
            open(f, 'w', encoding='utf-8').write('\n'.join(moi_ds))
        print('Đã sửa mục lục. Video đã dựng chỉ đổi khi làm lại.')
    khung.children = []

def soan_youtube(_):
    d = thu_muc_s()
    taps = sorted(f for f in os.listdir(d) if re.fullmatch(r'Tap_\d+\.txt', f))
    assert taps, 'Chưa có tập nào hoàn thành (Tap_XX.txt)'
    kh = [[x.strip() for x in l.split('|')] for l in doc_file(f'{d}/ke_hoach.txt').split('\n')]
    for f in taps:
        so_tap = int(f[4:-4])
        dau_chuong = [(giay(m[1]), m[2]) for m in re.finditer(r'^(\d[\d:]*) (.+)$', doc_file(f'{d}/{f}'), re.M)][1:]
        chuong = [int(o[1]) - 1 for o in kh if len(o) > 2 and o[0].isdigit() and int(o[0]) == so_tap]
        diem = []                             # mốc thật lấy từ phụ đề, Gemini chỉ được chọn
        for (t0, ten), so in zip(dau_chuong, chuong):
            srt = re.findall(r'(\d\d:\d\d:\d\d,\d+) --> .*\n(.*)', doc_file(f'{d}/chuong_{so:02}/Phan_{so+1:02}.srt'))
            diem.append((t0, f'[CHƯƠNG: {ten}]'))
            diem += [(t0 + giay(t), c[:90]) for t, c in srt[12::12]]
        kq = goi_gemini('Soạn nội dung YouTube tiếng Việt cho sách nói "' + o_sach.value + f'" tập {so_tap}. Trả mảng JSON đúng '
            '1 phần tử: {"tieu_de": "dưới 90 ký tự", "mo_ta": "3-5 câu, không bịa", "phan_doan": [{"i": số mốc, "ten": '
            '"tên đoạn ngắn"}]}. Chọn mỗi 5-10 phút một đoạn, gồm mọi mốc CHƯƠNG.\n'
            + '\n'.join(f'{i}: {c}' for i, (_, c) in enumerate(diem)))[0]
        chon, truoc = ['0:00 Giới thiệu'], 0
        for p in sorted(kq['phan_doan'], key=lambda p: p['i']):
            if 0 <= p['i'] < len(diem) and diem[p['i']][0] >= truoc + 10:
                truoc = diem[p['i']][0]
                chon.append(f"{moc(truoc)} {p['ten']}")
        ra_f = f'{d}/Tap_{so_tap:02}_youtube.txt'
        luu_cu(ra_f)
        open(ra_f, 'w', encoding='utf-8').write(f"{kq['tieu_de']}\n{kq['mo_ta']}\n\nBản dịch và giọng đọc tạo bằng AI.\n\n"
                                              + '\n'.join(chon) + '\n')
        print(f'Tập {so_tap}: {kq["tieu_de"]}  →  {ra_f}')

def nut(ten, ham, can_khoa=True):
    def bam(_):
        global KHOA_GEMINI
        with ra:
            ra.clear_output()
            try:
                if can_khoa:
                    KHOA_GEMINI = userdata.get('GEMINI_API_KEY')
                    print('Đang xử lý...')
                ham(_)
            except Exception as e:
                print('LỖI:', e)
    b = w.Button(description=ten, layout=w.Layout(width='230px'))
    b.on_click(bam)
    return b

display(w.VBox([o_sach, w.HBox([nut('Rà bảng tên', ra_bang), nut('Rà mục lục', ra_muc_luc), nut('Soạn nội dung YouTube', soan_youtube)]),
                khung, nut('Áp dụng đề xuất đã tick', ap, False), ra]))
