# Làm lần lượt các cuốn đã duyệt, mỗi cuốn có bộ biến riêng
import os, json, shutil
MA = globals().get('MA', '/content/sach-audio/sach_audio')
TAM = globals().get('TAM', '/content')

def chay_trong(ns, ten):
    f = f'{MA}/{ten}.py'
    exec(compile(open(f, encoding='utf-8').read(), f, 'exec'), ns)

hd = f'{GOC}/hang_doi.txt'
ds = [d.strip() for d in open(hd, encoding='utf-8').read().split('\n')] if os.path.exists(hd) else []
for d in sorted(os.listdir(GOC)):             # cuốn làm bằng bản trước cũng được nhận
    if d not in ds and os.path.exists(f'{GOC}/{d}/trang_thai.json'):
        ds.append(d)
ds = [d for d in ds if d and os.path.exists(f'{GOC}/{d}/trang_thai.json')]   # thư mục đã xoá thì bỏ
assert ds, 'Hàng đợi trống. Hãy chuẩn bị một cuốn bằng ô 1-9.'

def tien_do(d):
    kh, tap = f'{GOC}/{d}/ke_hoach.txt', set()
    if os.path.exists(kh):
        for l in open(kh, encoding='utf-8').read().split('\n'):
            if l.split('|')[0].strip().isdigit():
                tap.add(int(l.split('|')[0]))
    return f'{sum(os.path.exists(f"{GOC}/{d}/Tap_{t:02}.mp4") for t in tap)}/{len(tap)} tập đã xong'

print('Hàng đợi:')
for i, d in enumerate(ds, 1):
    print(f'  {i}. {d} ({tien_do(d)})')
chon_sach = str(globals().get('CHON_SACH', '')).strip()
if chon_sach:                                 # số thứ tự hoặc tên, theo đúng thứ tự đã ghi
    loc = []
    for p in ([chon_sach] if chon_sach in ds else [x.strip() for x in chon_sach.split(',') if x.strip()]):
        if p.isdigit() and 0 < int(p) <= len(ds):
            loc.append(ds[int(p) - 1])
        else:
            assert p in ds, f'Không có cuốn "{p}" trong hàng đợi'
            loc.append(p)
    ds = list(dict.fromkeys(loc))
chung = {'GOC': GOC, 'LINK_LLAMA': LINK_LLAMA}
chay_trong(chung, 'mo_hinh')
ket_qua = []
for so_tt, ten in enumerate(ds, 1):
    print(f'\n########## {so_tt}/{len(ds)}: {ten}')
    ns = dict(chung)
    ns['nap'] = lambda t, ns=ns: chay_trong(ns, t)
    try:
        cfg = json.load(open(f'{GOC}/{ten}/trang_thai.json', encoding='utf-8'))
        nguon = f"{TAM}/{cfg['ten_file']}"
        shutil.copy(f"{GOC}/{ten}/nguon/{cfg['ten_file']}", nguon)
        ns.update(TEN_SAN=nguon, TIENG_VIET=cfg.get('tieng_viet', False), GIU_TAT_CA=cfg['giu_tat_ca'])
        chay_trong(ns, 'doc_sach')
        if os.path.exists(f'{GOC}/{ten}/chuong.json'):       # dùng đúng cách chia đã duyệt
            khoa_c = json.load(open(f'{GOC}/{ten}/chuong.json', encoding='utf-8'))
            ns['CHUONG'], ns['TEN_CHUONG'] = khoa_c['chuong'], khoa_c['ten']
        chay_trong(ns, 'chuan_bi')
        ns['GIONG'].value = cfg['giong']
        chung['tts'] = ns['tts']
        for t in ['dich', 'giong', 'video', 'ke_hoach', 'luu']:
            chay_trong(ns, t)
        ns.update(TEN_VIET=cfg['ten_viet'], CHE_DO=cfg['che_do'], CHON=cfg['chon'],
                  DA_DUYET=cfg['da_duyet'], LAM_LAI=False)
        chay_trong(ns, 'tao_tap')
        tap = ns['chon_tap']
        xong = sum(os.path.exists(f'{GOC}/{ten}/Tap_{t:02}.mp4') for t in tap)
        cho = not cfg.get('tieng_viet') and cfg['che_do'] == 'co duyet' and not cfg['da_duyet'] and xong < len(tap)
        ket_qua.append((ten, f'{xong}/{len(tap)} tập' + (' - chờ bạn duyệt bản dịch' if cho else ' - có lỗi' if ns['loi'] else '')))
    except Exception as e:
        ket_qua.append((ten, f'LỖI: {e!r}'))
        print(ket_qua[-1][1])
print('\n===== HÀNG ĐỢI =====')
for i, (ten, tt) in enumerate(ket_qua, 1):
    print(f'{i}. {ten}: {tt}')
