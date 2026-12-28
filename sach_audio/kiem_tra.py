# Tuỳ chọn: Gemini tìm lỗi, bạn chọn, chương trình chỉ thay đúng chỗ đã chọn
import os, re, json, time, shutil, requests
import ipywidgets as w
from IPython.display import display
from google.colab import userdata
from datetime import datetime

def doc_khoi(noi_dung):                       # số khối -> (dòng tiếng Anh, chỉ số dòng tiếng Việt)
    dong, khoi, so = noi_dung.split('\n'), {}, None
    for i, d in enumerate(dong):
        m = re.match(r'## Khối (\d+)', d)
        if m:
            so = int(m[1]); khoi[so] = ([], [])
        elif so and d.startswith('> '):
            khoi[so][0].append(d[2:])
        elif so and d.strip() and not d.startswith(('##', '!!')):
            khoi[so][1].append(i)
    return dong, khoi

def doi_ten(f, dau):
    if os.path.exists(f):
        g, duoi = os.path.splitext(f)
        os.replace(f, f'{g}_{dau}{duoi}')

def goi_gemini(noi_dung):
    for lan in range(5):
        r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{MO_HINH}:generateContent',
            headers={'x-goog-api-key': KHOA_GEMINI}, timeout=600,
            json={'contents': [{'parts': [{'text': noi_dung}]}],
                  'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.2}})
        if r.status_code not in (429, 500, 503):
            break
        print('  Gemini bận hoặc hết lượt, thử lại sau 60 giây...'); time.sleep(60)
    if r.status_code == 404 and MO_HINH != 'gemini-3.8-flash':
        print('  Không có model này, dùng gemini-3.8-flash')
        globals()['MO_HINH'] = 'gemini-3.8-flash'
        return goi_gemini(noi_dung)
    assert r.status_code == 200, f'Gemini báo lỗi {r.status_code}: {r.text[:300]}'
    tl = ''.join(p.get('text', '') for p in r.json()['candidates'][0]['content']['parts'])
    return json.loads(tl[tl.index('['):tl.rindex(']') + 1])

def kiem_tra(so):
    d = f'{SACH_KT}/chuong_{so:02}'
    dong, khoi = doc_khoi(open(f'{d}/ban_dich.txt', encoding='utf-8').read())
    bang = open(f'{SACH_KT}/bang_ten.txt', encoding='utf-8').read() if os.path.exists(f'{SACH_KT}/bang_ten.txt') else ''
    ds = sorted(khoi)
    loi = []
    for a in range(0, len(ds), 10):
        phan = '\n\n'.join(f'[KHỐI {k}]\nEN: ' + '\n'.join(khoi[k][0]) + '\nVI:\n' + '\n'.join(dong[i] for i in khoi[k][1])
                           for k in ds[a:a + 10])
        loi += goi_gemini('Bạn là biên tập viên sách dịch Anh-Việt. Tìm lỗi thật sự trong bản dịch: sai nghĩa, thiếu câu, '
            'sót tiếng Anh, tên riêng hoặc xưng hô không nhất quán. Không sửa chỉ vì sở thích văn phong. '
            'Trả về mảng JSON, mỗi lỗi: {"khoi": số, "loai": "...", "en": "câu tiếng Anh", "cu": "đoạn VI chép NGUYÊN VĂN, '
            'nằm trên một dòng, đủ dài để chỉ xuất hiện một lần", "moi": "đoạn thay thế", "ly_do": "..."}. '
            'Không có lỗi thì trả [].\n\nBẢNG TÊN:\n' + bang + '\n\n' + phan)
        print(f'\r  Đã kiểm tra {min(a + 10, len(ds))}/{len(ds)} khối', end='')
    f = f'{d}/bao_cao.txt'
    doi_ten(f, datetime.now().strftime('%Y%m%d-%H%M%S'))
    mot = lambda x: ' '.join(str(x).split())
    with open(f, 'w', encoding='utf-8') as g:
        g.write('# Đánh x vào [ ] của lỗi muốn sửa (thành [x]), lưu file, rồi chạy bước "ap dung".\n')
        for n, x in enumerate(loi, 1):
            g.write(f"\n[ ] #{n} | Khối {x.get('khoi')} | {mot(x.get('loai', ''))}\nEN: {mot(x.get('en', ''))}\n"
                    f"CŨ: {str(x.get('cu', '')).strip()}\nMỚI: {mot(x.get('moi', ''))}\nLÝ DO: {mot(x.get('ly_do', ''))}\n")
    print(f'\n  {len(loi)} lỗi nghi ngờ, xem {f}')

def ap_dung(so):
    d = f'{SACH_KT}/chuong_{so:02}'
    bc = f'{d}/bao_cao.txt'
    if not os.path.exists(bc):
        print('  Chưa có báo cáo'); return False
    bao_cao = open(bc, encoding='utf-8').read()
    chon = list(re.finditer(r'^\[\s*[xX]\s*\] #(\d+) \| Khối (\d+) .*\nEN: .*\nCŨ: (.*)\nMỚI: (.*)$', bao_cao, re.M))
    if not chon:
        print('  Không có lỗi nào được đánh x'); return False
    f = f'{d}/ban_dich.txt'
    dong, khoi = doc_khoi(open(f, encoding='utf-8').read())
    da_sua = []
    for m in chon:
        so_loi, k, cu, moi = m[1], int(m[2]), m[3].strip(), m[4].strip()
        dem = [(i, dong[i].count(cu)) for i in khoi.get(k, ([], []))[1] if cu and cu in dong[i]]
        if sum(c for _, c in dem) != 1:
            print(f'  #{so_loi}: KHÔNG sửa ({"không tìm thấy" if not dem else "xuất hiện nhiều lần"}), hãy sửa tay')
            continue
        dong[dem[0][0]] = dong[dem[0][0]].replace(cu, moi); da_sua.append(so_loi)
    if not da_sua:
        return False
    shutil.copy(f, f"{f}.{datetime.now():%Y%m%d-%H%M%S}.bak")
    open(f, 'w', encoding='utf-8').write('\n'.join(dong))
    for n in da_sua:
        bao_cao = re.sub(rf'^\[\s*[xX]\s*\] #{n} \|', f'[đã sửa] #{n} |', bao_cao, flags=re.M)
    open(bc, 'w', encoding='utf-8').write(bao_cao)
    print(f'  Đã sửa {len(da_sua)} chỗ')
    return True

def sau_sua(so):                              # video cũ của chương và tập liên quan cần làm lại
    dau = datetime.now().strftime('%Y%m%d-%H%M%S')
    for duoi in ('mp4', 'srt'):
        doi_ten(f'{SACH_KT}/chuong_{so:02}/Phan_{so+1:02}.{duoi}', dau)
    kh = f'{SACH_KT}/ke_hoach.txt'
    if os.path.exists(kh):
        for l in open(kh, encoding='utf-8').read().split('\n'):
            o = [x.strip() for x in l.split('|')]
            if len(o) > 2 and o[0].isdigit() and o[1] == str(so + 1):
                for duoi in ('mp4', 'txt'):
                    doi_ten(f'{SACH_KT}/Tap_{int(o[0]):02}.{duoi}', dau)

def co_ban_dich(s):
    d = f'{GOC}/{s}'
    return sorted(int(x[7:]) for x in os.listdir(d)
                  if re.fullmatch(r'chuong_\d+', x) and os.path.exists(f'{d}/{x}/ban_dich.txt'))

MAU = r'^\[([^\]]*)\] #(\d+) \| (.*)\nEN: (.*)\nCŨ: (.*)\nMỚI: (.*)\nLÝ DO: (.*)$'
ds_sach = sorted(s for s in os.listdir(GOC) if os.path.isdir(f'{GOC}/{s}') and co_ban_dich(s))
assert ds_sach, 'Chưa có cuốn nào đã dịch'
o_sach = w.Dropdown(options=ds_sach, description='Sách:', layout=w.Layout(width='500px'))
khung_ch, khung_loi, ra = w.VBox(), w.VBox(), w.Output()
o_ch, o_loi = {}, {}

def hien(*_):
    global SACH_KT
    SACH_KT = f'{GOC}/{o_sach.value}'
    f = f'{SACH_KT}/muc_luc.txt'
    ten = dict(l.split('|', 1) for l in open(f, encoding='utf-8').read().split('\n') if '|' in l) if os.path.exists(f) else {}
    o_ch.clear()
    for so in co_ban_dich(o_sach.value):
        da = ' (đã có báo cáo)' if os.path.exists(f'{SACH_KT}/chuong_{so:02}/bao_cao.txt') else ''
        o_ch[so] = w.Checkbox(description=f"{so+1}. {ten.get(f'{so+1} ', '').strip()}{da}", indent=False,
                              layout=w.Layout(width='100%'))
    khung_ch.children = list(o_ch.values())
    hien_loi()

def hien_loi(*_):                             # mỗi lỗi một ô tick
    o_loi.clear()
    dong = []
    for so, c in o_ch.items():
        f = f'{SACH_KT}/chuong_{so:02}/bao_cao.txt'
        if not c.value or not os.path.exists(f):
            continue
        for m in re.finditer(MAU, open(f, encoding='utf-8').read(), re.M):
            if m[1].strip() == 'đã sửa':
                continue
            o = w.Checkbox(description=f'Chương {so+1} #{m[2]}: {m[3]}', indent=False, layout=w.Layout(width='100%'))
            o_loi[(so, m[2])] = o
            chu = [x.replace('<', '&lt;') for x in (m[4], m[5], m[6], m[7])]
            dong += [o, w.HTML('<div style="margin:0 0 10px 28px">EN: {}<br>Cũ: {}<br><b>Mới: {}</b><br><i>{}</i></div>'.format(*chu))]
    khung_loi.children = dong

def bam_kiem(_):
    global KHOA_GEMINI
    with ra:
        ra.clear_output()
        chon = [so for so, c in o_ch.items() if c.value]
        if not chon:
            print('Bạn chưa tick chương nào.'); return
        KHOA_GEMINI = userdata.get('GEMINI_API_KEY')
        for so in chon:
            print(f'Chương {so+1}')
            try:
                kiem_tra(so)
            except Exception as e:
                print('  LỖI:', e)
    hien_loi()

def bam_sua(_):
    with ra:
        ra.clear_output()
        chon = {}
        for (so, n), c in o_loi.items():
            if c.value:
                chon.setdefault(so, []).append(n)
        if not chon:
            print('Bạn chưa tick lỗi nào.'); return
        for so, ds in chon.items():
            f = f'{SACH_KT}/chuong_{so:02}/bao_cao.txt'
            bc = open(f, encoding='utf-8').read()
            bc = re.sub(r'^\[[xX]\]', '[ ]', bc, flags=re.M)      # chỉ sửa đúng những ô đang tick
            for n in ds:
                bc = re.sub(rf'^\[\s*\] #{n} \|', f'[x] #{n} |', bc, flags=re.M)
            open(f, 'w', encoding='utf-8').write(bc)
            print(f'Chương {so+1}')
            if ap_dung(so):
                sau_sua(so)
    hien_loi()

def nut(ten, ham, kieu=''):
    b = w.Button(description=ten, button_style=kieu, layout=w.Layout(width='240px'))
    b.on_click(ham)
    return b

o_sach.observe(hien, names='value')
hien()
display(w.VBox([o_sach, khung_ch, w.HBox([nut('1. Kiểm tra chương đã tick', bam_kiem, 'info'), nut('Xem lỗi đã có', hien_loi)]),
                khung_loi, nut('2. Sửa các lỗi đã tick', bam_sua, 'success'), ra]))
