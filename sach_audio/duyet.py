# Chọn tập, tên sách rồi đưa cuốn này vào hàng đợi
import os, json, ipywidgets as w
from IPython.display import display
tap_kh, _ = doc_ke_hoach()
cu = json.load(open(f'{SACH_DIR}/trang_thai.json', encoding='utf-8')) if os.path.exists(f'{SACH_DIR}/trang_thai.json') else {}
ds_chon = [('Tất cả', 'tat ca')] + [
    (f"Tập {t} ({sum(phut_doc(CHUONG[i]) for i in ds):.0f} phút){' ✓ đã xong' if os.path.exists(f'{SACH_DIR}/Tap_{t:02}.mp4') else ''}", str(t))
    for t, ds in tap_kh.items()]
ai = ''
if not cu.get('ten_viet') and not globals().get('TIENG_VIET'):
    try:
        with mo_server(MODEL):
            ai = hoi('Translate this book title into Vietnamese. Output only the title:\n\n' + ten_sach, 100)
    except Exception as e:
        print('Không dịch được tên sách:', e)
ds_ten = list(dict.fromkeys(x for x in [cu.get('ten_viet'), ai, ten_sach] if x))

def cap(nhan, ds, gia_tri):                   # danh sách sổ xuống + ô gõ
    o = w.Text(value=gia_tri, description=nhan, layout=w.Layout(width='420px'))
    d = w.Dropdown(options=[('— chọn gợi ý —', '')] + ds, value='')
    d.observe(lambda e: setattr(o, 'value', e['new']) if e['new'] else None, names='value')
    return o, w.HBox([o, d])

o_chon, h1 = cap('CHON', ds_chon, cu.get('chon', 'tat ca'))
o_ten, h2 = cap('TEN_VIET', [(x, x) for x in ds_ten], ds_ten[0])
o_cd = w.Dropdown(options=['co duyet', 'tu dong'], value=cu.get('che_do', 'co duyet'), description='CHE_DO')
o_dd = w.Checkbox(value=cu.get('da_duyet', False), description='Đã sửa xong ban_dich.txt')
nut, ra = w.Button(description='✅ Duyệt, đưa vào hàng đợi', button_style='success', layout=w.Layout(width='300px')), w.Output()

def duyet(_):
    global CHON, TEN_VIET, CHE_DO, DA_DUYET
    with ra:
        ra.clear_output()
        CHON, TEN_VIET, CHE_DO, DA_DUYET = o_chon.value, o_ten.value, o_cd.value, o_dd.value
        luu_trang_thai()
        print('Đã lưu. Cuốn này đang ở trong hàng đợi:', os.path.basename(SACH_DIR))

nut.on_click(duyet)
display(w.VBox([h1, h2, o_cd, o_dd, nut, ra]))
