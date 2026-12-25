# Chọn và xoá file cũ
import os, re, ipywidgets as w
from IPython.display import display
GOC = '/content/drive/MyDrive/sach_audio'
# Chỉ liệt kê video, phụ đề, âm thanh và file tạm. Không đụng tới bản dịch, bảng tên, bìa, llama-server.
DUOI = ('.mp4', '.srt', '.wav', '.bak', '.tmp')
BAN_CU = re.compile(r'_\d{8}-\d{6}\.|\.bak$|\.tmp$')

ra, khung = w.Output(), w.VBox()
o = {}

def quet(_=None):
    o.clear()
    for d, _, fs in os.walk(GOC):
        for f in sorted(fs):
            if f.lower().endswith(DUOI):
                p = os.path.join(d, f)
                mb = os.path.getsize(p) / 1e6
                o[p] = (w.Checkbox(description=f'{os.path.relpath(p, GOC)}  ({mb:.1f} MB)', indent=False,
                                   layout=w.Layout(width='100%')), mb)
    khung.children = [c for c, _ in o.values()]
    xac_nhan.value = False

def chon_ban_cu(_):
    for p, (c, _) in o.items():
        c.value = bool(BAN_CU.search(os.path.basename(p)))

def bo_chon(_):
    for c, _ in o.values():
        c.value = False

def xoa(_):
    with ra:
        ra.clear_output()
        chon = [(p, mb) for p, (c, mb) in o.items() if c.value]
        if not chon:
            print('Bạn chưa chọn file nào.'); return
        if not xac_nhan.value:
            print(f'Sắp xoá {len(chon)} file ({sum(m for _, m in chon):.1f} MB). Tick "Tôi chắc chắn" rồi bấm Xoá lại.'); return
        for p, _ in chon:
            os.remove(p); print('Đã xoá', os.path.relpath(p, GOC))
        quet()

xac_nhan = w.Checkbox(description='Tôi chắc chắn', indent=False)
nut = []
for ten, ham in [('Chọn bản cũ', chon_ban_cu), ('Bỏ chọn', bo_chon), ('Quét lại', quet), ('Xoá file đã chọn', xoa)]:
    b = w.Button(description=ten, button_style='danger' if ham is xoa else '')
    b.on_click(ham); nut.append(b)
quet()
display(w.VBox([w.HBox(nut[:3]), khung, xac_nhan, nut[3], ra]))
if not o:
    print('Không có file nào để dọn.')

