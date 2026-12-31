# Kế hoạch chia tập: app đề xuất, bạn duyệt và sửa trong ke_hoach.txt
import os, hashlib
KH = f'{SACH_DIR}/ke_hoach.txt'

def phut_doc(c):
    return so_tu(c) / (200 if globals().get('TIENG_VIET') else 150)

def chia_tap():
    tap, hien, cong = [], [], 0
    for i, c in enumerate(CHUONG):
        p = phut_doc(c)
        if hien and cong + p > 120:
            tap.append(hien); hien, cong = [], 0
        hien.append(i); cong += p
        if cong >= 60:
            tap.append(hien); hien, cong = [], 0
    if hien:
        tong_cuoi = sum(phut_doc(CHUONG[i]) for i in hien)
        if tap and tong_cuoi < 30 and tong_cuoi + sum(phut_doc(CHUONG[i]) for i in tap[-1]) <= 120:
            tap[-1] += hien
        else:
            tap.append(hien)
    if sum(map(phut_doc, CHUONG)) <= 120:
        tap = [list(range(len(CHUONG)))]
    return tap

ma_kh = '# mã ' + hashlib.sha1(str([so_tu(c) for c in CHUONG]).encode()).hexdigest()
if os.path.exists(KH) and open(KH, encoding='utf-8').readline().strip() != ma_kh:
    os.replace(KH, KH + '.bak')
if not os.path.exists(KH):
    ten_ds = muc_luc()
    with open(KH, 'w', encoding='utf-8') as g:
        g.write(ma_kh + '\n# TẬP | CHƯƠNG | TÊN HIỂN THỊ | SỐ PHÚT (ước tính)\n'
                '# Sửa số tập để gộp hoặc tách, sửa tên, đổi số tập thành - để bỏ qua.\n')
        for t, ds in enumerate(chia_tap(), 1):
            for i in ds:
                g.write(f'{t} | {i+1} | {ten_ds[i]} | {phut_doc(CHUONG[i]):.0f}\n')

def doc_ke_hoach():
    tap, ten = {}, {}
    for d in open(KH, encoding='utf-8').read().split('\n'):
        o = [x.strip() for x in d.split('|')]
        if d.startswith('#') or len(o) < 3:
            continue
        so = int(o[1]) - 1
        ten[so] = o[2]
        if o[0] != '-':
            tap.setdefault(int(o[0]), []).append(so)
    return dict(sorted(tap.items())), ten

# đưa tên đã sửa vào mục lục của video
tap_kh, ten_kh = doc_ke_hoach()
ds_ten = muc_luc()
dau_ml = open(f'{SACH_DIR}/muc_luc.txt', encoding='utf-8').readline()
with open(f'{SACH_DIR}/muc_luc.txt', 'w', encoding='utf-8') as g:
    g.write(dau_ml + ''.join(f'{i+1} | {ten_kh.get(i, t)}\n' for i, t in enumerate(ds_ten)))

for t, ds in tap_kh.items():
    print(f'Tập {t}: {sum(phut_doc(CHUONG[i]) for i in ds):.0f} phút')
    for i in ds:
        print(f'    {i+1}. {ten_kh[i]}')
print('\nSửa file này nếu cần, rồi chạy lại ô này để xem lại:', KH)
