# Làm tiếp cuốn đang dở: nạp lại sách và các tuỳ chọn đã lưu trên Drive
import os, json, shutil
assert os.path.exists(f'{GOC}/dang_lam.json'), 'Chưa có cuốn nào đang làm. Hãy chạy các ô 1-9 lần đầu.'
ten_thu_muc = SACH_DANG_DO.strip() or json.load(open(f'{GOC}/dang_lam.json', encoding='utf-8'))['sach']
luu = json.load(open(f'{GOC}/{ten_thu_muc}/trang_thai.json', encoding='utf-8'))
TEN_SAN = f"/content/{luu['ten_file']}"
shutil.copy(f"{GOC}/{ten_thu_muc}/nguon/{luu['ten_file']}", TEN_SAN)
GIU_TAT_CA = luu['giu_tat_ca']
print('Làm tiếp:', ten_thu_muc)
for t in ['mo_hinh', 'doc_sach', 'chuan_bi']:
    nap(t)
GIONG.value = luu['giong']
for t in ['dich', 'giong', 'video', 'ke_hoach']:
    nap(t)
TEN_VIET, CHE_DO, CHON = luu['ten_viet'], luu['che_do'], luu['chon']
DA_DUYET, LAM_LAI = DA_DUYET_MOI or luu['da_duyet'], False
tap_xong = [t for t in doc_ke_hoach()[0] if os.path.exists(f'{SACH_DIR}/Tap_{t:02}.mp4')]
chuong_xong = sum(os.path.exists(f'{thu_muc(i)}/Phan_{i+1:02}.mp4') for i in range(len(CHUONG)))
print(f'Đã xong {len(tap_xong)}/{len(doc_ke_hoach()[0])} tập, {chuong_xong}/{len(CHUONG)} chương')
nap('tao_tap')
