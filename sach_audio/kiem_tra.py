# Tuỳ chọn: Gemini tìm lỗi, bạn chọn, chương trình chỉ thay đúng chỗ đã chọn
import os, re, json, time, shutil, requests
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

SACH_KT = f'{GOC}/{TEN_SACH.strip()}'
ds_sach = sorted(x for x in os.listdir(GOC) if os.path.isdir(f'{GOC}/{x}'))
assert TEN_SACH.strip() in ds_sach, f'Điền TEN_SACH là một trong: {ds_sach}'
if BUOC == 'kiem tra':
    from google.colab import userdata
    KHOA_GEMINI = userdata.get('GEMINI_API_KEY')
chon_ch = set()
for p in CHUONG_KT.replace(' ', '').split(','):
    a, _, b = p.partition('-'); chon_ch.update(range(int(a) - 1, int(b or a)))
for so in sorted(chon_ch):
    print(f'Chương {so + 1}')
    if not os.path.exists(f'{SACH_KT}/chuong_{so:02}/ban_dich.txt'):
        print('  Chưa dịch chương này'); continue
    if BUOC == 'kiem tra':
        kiem_tra(so)
    elif ap_dung(so):                         # video cũ của chương và tập liên quan cần làm lại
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
