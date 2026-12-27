# Bìa, phông chữ và giọng đọc
import io, os, textwrap, ebooklib, ipywidgets as w
from ebooklib import epub
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageEnhance
from IPython.display import display, Audio
from google.colab import files
from vieneu import Vieneu
SACH_DIR = f'{GOC}/{os.path.splitext(os.path.basename(TEN))[0]}'
os.makedirs(SACH_DIR, exist_ok=True)
os.makedirs('/content/out', exist_ok=True)

if TEN.lower().endswith('.txt'):              # TXT không có bìa, tác giả
    sach = epub.EpubBook()
else:
    sach = epub.read_epub(TEN)

def tim_bia():
    anh = list(sach.get_items_of_type(ebooklib.ITEM_COVER))
    for _, a in sach.get_metadata('OPF', 'cover'):
        it = sach.get_item_with_id(a.get('content'))
        if it: anh.append(it)
    anh += [i for i in sach.get_items_of_type(ebooklib.ITEM_IMAGE)
            if 'cover' in (i.get_name() + str(i.get_id())).lower()]
    for it in anh:
        try:
            return Image.open(io.BytesIO(it.get_content())).convert('RGB')
        except Exception:
            pass

# Phông Google Fonts có đủ dấu tiếng Việt
import urllib.request
FD = '/content/fonts'; os.makedirs(FD, exist_ok=True)
GF = 'https://github.com/google/fonts/raw/main/ofl/'
PHONG = {'tua': ('PlayfairDisplay.ttf', 'playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf'),
         'phu': ('Lora.ttf', 'lora/Lora%5Bwght%5D.ttf'),
         'nho': ('BeVietnamPro.ttf', 'bevietnampro/BeVietnamPro-Medium.ttf')}
for ten, url in PHONG.values():
    f = f'{FD}/{ten}'
    if not os.path.exists(f):
        try:
            urllib.request.urlretrieve(GF + url, f + '.tmp'); os.replace(f + '.tmp', f)
        except Exception as e:
            print('Không tải được phông', ten, '- dùng DejaVu:', e)

def font(loai, c):
    f = f'{FD}/{PHONG[loai][0]}'
    if not os.path.exists(f):
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', c)
    kq = ImageFont.truetype(f, c)
    if loai == 'tua':
        kq.set_variation_by_name('Bold')
    return kq

md = sach.get_metadata('DC', 'title')
ten_sach = md[0][0] if md else os.path.splitext(os.path.basename(TEN))[0]
tac_gia = sach.get_metadata('DC', 'creator')
tac_gia = tac_gia[0][0] if tac_gia else ''

BIA_LUU = os.path.join(SACH_DIR, 'bia.png')   # dùng chung cho mọi chương
bia = Image.open(BIA_LUU).convert('RGB') if os.path.exists(BIA_LUU) else tim_bia()
if bia is None:
    print('Sách không có bìa. Hãy chọn ảnh bìa (JPG/PNG), hoặc bấm "Cancel upload" để tự tạo.')
    tai = files.upload()
    if tai:
        bia = Image.open(io.BytesIO(next(iter(tai.values())))).convert('RGB')
        bia.save(BIA_LUU)
if bia is None:                       # không upload: tự vẽ
    bia = Image.new('RGB', (240, 350), (120, 60, 40))
    ImageDraw.Draw(bia).multiline_text((120, 175), textwrap.fill(ten_sach, 12),
        font=font('tua', 30), fill='white', anchor='mm', align='center')

BIA = bia
tts = globals().get('tts') or Vieneu()   # dùng chung cho cả hàng đợi
try:
    ds = [tuple(v[:2]) if isinstance(v, (tuple, list)) else (v, v) for v in tts.list_preset_voices()]
except Exception as e:
    print('Không lấy được danh sách giọng:', e); ds = [('Hải Đăng', 'Hải Đăng')]
GIONG = w.Dropdown(options=ds, description='Giọng đọc:')
GIONG.value = next((v for l, v in ds if 'Thanh Bình' in f'{l} {v}'), ds[0][1])   # giọng mặc định
nut, ra = w.Button(description='Nghe thử'), w.Output()

def nghe(_):
    with ra:
        ra.clear_output()
        a = tts.infer_batch(['Xin chào, đây là giọng sẽ đọc cuốn sách của bạn.'], voice=GIONG.value)[0]
        display(Audio(a, rate=48000, autoplay=True))

nut.on_click(nghe)
display(w.HBox([GIONG, nut]), ra)

