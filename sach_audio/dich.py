# Dịch bằng llama-server, bảng tên, file duyệt
import json, time, hashlib, shutil, subprocess, requests
import numpy as np, soundfile as sf
SR, NGHI = 48000, 0.3
URL = 'http://127.0.0.1:8911'

def chia_khoi(ds, toi_da=250):
    khoi, hien, n = [], [], 0
    for d in ds:
        # cắt đoạn quá dài theo câu
        for c in (re.split(r'(?<=[.!?])\s+', d) if len(d.split()) > toi_da else [d]):
            w = len(c.split())
            if hien and n + w > toi_da:
                khoi.append('\n'.join(hien)); hien, n = [], 0
            hien.append(c); n += w
    if hien:
        khoi.append('\n'.join(hien))
    return khoi

def khoa(k):
    return hashlib.sha1(k.encode()).hexdigest()

def thu_muc(so):
    d = f'{SACH_DIR}/chuong_{so:02}'
    os.makedirs(d, exist_ok=True)
    return d

def doc_cache(so):
    f = f'{thu_muc(so)}/dich.json'
    kho = f'{SACH_DIR}/kho_dich.json'         # bản dịch gom từ cách chia chương cũ
    cu = json.load(open(kho, encoding='utf-8')) if os.path.exists(kho) else {}
    return {**cu, **(json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {})}

import contextlib, collections

@contextlib.contextmanager
def mo_server(model, ctx=4096):
    log = open('/content/llama.log', 'w')
    sv = subprocess.Popen([BIN, '-m', model, '-ngl', '99', '-c', str(ctx), '-np', '1', '--cache-ram', '0',
                           '--host', '127.0.0.1', '--port', '8911'], stdout=log, stderr=log)
    try:
        for _ in range(300):
            assert sv.poll() is None, 'llama-server lỗi, xem /content/llama.log'
            try:
                if requests.get(URL + '/health', timeout=2).ok:
                    break
            except requests.RequestException:
                pass
            time.sleep(2)
        yield
    finally:
        sv.terminate(); sv.wait()

def hoi(noi_dung, toi_da=2048):
    r = requests.post(URL + '/v1/chat/completions', timeout=900, json={
        'messages': [{'role': 'user', 'content': noi_dung}], 'temperature': 0.3, 'max_tokens': toi_da})
    r.raise_for_status()
    c = r.json()['choices'][0]
    assert c['finish_reason'] != 'length', 'Câu trả lời của mô hình bị cắt'
    return c['message']['content'].strip()

# Bảng tên: Tên gốc | Viết trong bản dịch | Ghi chú xưng hô | Cách đọc
BANG = f'{SACH_DIR}/bang_ten.txt'
def doc_bang():
    if not os.path.exists(BANG):
        return []
    kq = []
    for dong in open(BANG, encoding='utf-8'):
        if '|' in dong and not dong.startswith('#'):
            o = [x.strip() for x in dong.split('|')] + ['', '', '']
            if o[0]:
                kq.append(o[:4])
    return kq

def co_ten(ten, text):
    return re.search(rf'\b{re.escape(ten)}\b', text)

def loi_nhac(k):
    dung = [r for r in doc_bang() if co_ten(r[0], k)]
    p = ''
    if dung:
        p = 'Refer to the following translations:\n' + ''.join(
            f'"{g}" is translated as "{d or g}"' + (f' ({x})' if x else '') + '\n' for g, d, x, _ in dung) + '\n'
    return (p + 'Translate the following text into Vietnamese. Note that you should only output '
            'the translated result without any additional explanation:\n\n' + k)

def nghi_ngo(en, vi):
    loi = []
    if len(vi.split()) < 0.7 * len(en.split()):
        loi.append('ngắn bất thường, có thể thiếu câu')
    if len(re.findall(r'\b(the|and|was|with|that|of)\b', vi, re.I)) >= 2:
        loi.append('còn sót tiếng Anh')
    for g, d, _, _ in doc_bang():
        if co_ten(g, en) and (d or g).lower() not in vi.lower():
            loi.append(f'không thấy "{d or g}"')
    return loi

def xuat(so, cache):                          # file để người duyệt sửa
    khoi = chia_khoi(CHUONG[so])
    ma = khoa(''.join(loi_nhac(k) for k in khoi))
    f = f'{thu_muc(so)}/ban_dich.txt'
    if os.path.exists(f):
        if ma in open(f, encoding='utf-8').readline():
            return 0                          # giữ nguyên phần bạn đã sửa
        shutil.copy(f, f + '.bak')
    ra, dem = [f'## mã {ma} | Chỉ sửa các dòng tiếng Việt. Dòng bắt đầu bằng >, ##, !! không được đọc.'], 0
    for i, k in enumerate(khoi, 1):
        vi = cache[khoa(loi_nhac(k))]
        ra.append(f'\n## Khối {i}')
        for l in nghi_ngo(k, vi):
            ra.append('!! ' + l); dem += 1
        ra += ['> ' + d for d in k.split('\n')] + [vi]
    open(f, 'w', encoding='utf-8').write('\n'.join(ra))
    return dem

def dich(ds_chuong):
    if globals().get('TIENG_VIET'):                  # sách tiếng Việt: lấy nguyên văn, không dịch
        for so in ds_chuong:
            ma = khoa('\n'.join(CHUONG[so]))
            f = f'{thu_muc(so)}/ban_dich.txt'
            if os.path.exists(f):
                if ma in open(f, encoding='utf-8').readline():
                    continue                          # giữ phần bạn đã sửa
                shutil.copy(f, f + '.bak')
            open(f, 'w', encoding='utf-8').write('\n'.join([f'## mã {ma} | Sách tiếng Việt, sửa trực tiếp nếu cần.'] + CHUONG[so]))
        return
    can = [so for so in ds_chuong
           if any(khoa(loi_nhac(k)) not in doc_cache(so) for k in chia_khoi(CHUONG[so]))]
    if can:
        with mo_server(MODEL):
            for n, so in enumerate(can, 1):
                cache, khoi = doc_cache(so), chia_khoi(CHUONG[so])
                for i, k in enumerate(khoi, 1):
                    p = loi_nhac(k)
                    if khoa(p) not in cache:
                        cache[khoa(p)] = hoi(p)
                        with open(f'{thu_muc(so)}/dich.json.tmp', 'w', encoding='utf-8') as g:
                            json.dump(cache, g, ensure_ascii=False)
                        os.replace(f'{thu_muc(so)}/dich.json.tmp', f'{thu_muc(so)}/dich.json')
                    print(f'\rDịch chương {so+1} ({n}/{len(can)}): {100*i/len(khoi):.0f}%   ', end='')
        print()
    for so in ds_chuong:
        dem = xuat(so, doc_cache(so))
        if dem:
            print(f'Phần {so+1}: {dem} chỗ đáng ngờ, tìm "!!" trong {thu_muc(so)}/ban_dich.txt')

