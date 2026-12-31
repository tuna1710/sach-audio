# Lưu những gì đã duyệt của một cuốn, và cảnh báo dung lượng
import os, json, shutil

def ghi_json(f, d):
    with open(f + '.tmp', 'w', encoding='utf-8') as g:
        json.dump(d, g, ensure_ascii=False)
    os.replace(f + '.tmp', f)

def luu_trang_thai():
    os.makedirs(f'{SACH_DIR}/nguon', exist_ok=True)
    nguon = f'{SACH_DIR}/nguon/{os.path.basename(TEN)}'
    if not os.path.exists(nguon):
        shutil.copy(TEN, nguon + '.tmp'); os.replace(nguon + '.tmp', nguon)
    BIA.save(f'{SACH_DIR}/bia.png')
    ghi_json(f'{SACH_DIR}/chuong.json', {'chuong': CHUONG, 'ten': TEN_CHUONG})   # khoá cách chia chương
    ghi_json(f'{SACH_DIR}/trang_thai.json', {'ten_file': os.path.basename(TEN), 'tieng_viet': bool(globals().get('TIENG_VIET')), 'giu_tat_ca': GIU_TAT_CA,
        'giong': GIONG.value, 'ten_viet': TEN_VIET, 'che_do': CHE_DO, 'da_duyet': DA_DUYET, 'chon': CHON})
    hd, ten = f'{GOC}/hang_doi.txt', os.path.basename(SACH_DIR)
    ds = open(hd, encoding='utf-8').read().split('\n') if os.path.exists(hd) else []
    if ten not in ds:
        open(hd, 'w', encoding='utf-8').write('\n'.join([d for d in ds if d] + [ten]) + '\n')

def kiem_tra_cho():
    con = shutil.disk_usage(GOC).free
    if con < 1e9:
        print(f'\n!!!!! CẢNH BÁO: Drive chỉ còn {con/1e9:.2f} GB. Dung lượng từng thư mục:')
        for d in sorted(os.listdir(GOC)):
            if os.path.isdir(f'{GOC}/{d}'):
                mb = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(f'{GOC}/{d}') for f in fs) / 1e6
                print(f'      {d}: {mb:.0f} MB')
