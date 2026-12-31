# Upload và đọc sách EPUB, TXT, PRC, AZW3
# GIU_TAT_CA: bật nếu app bỏ nhầm một phần của sách
import re, os, json, shutil, subprocess, ebooklib
from urllib.parse import unquote
from ebooklib import epub
from bs4 import BeautifulSoup
from google.colab import files

TAGS = ['p', 'h1', 'h2', 'h3', 'h4', 'li']
PHU = re.compile(r'^(table of contents|contents|copyright|title page|also by|about the publisher|'
                 r'(the )?(full )?project gutenberg\S* license|mục lục|lời bản quyền|bản quyền)\b', re.I)

def so_tu(c):
    return sum(len(d.split()) for d in c)

def la_trang_phu(c):
    dau = ' '.join(c[:3])
    return bool(PHU.match(c[0])) or (so_tu(c) < 800 and bool(re.search(r'all rights reserved|\bISBN\b', ' '.join(c), re.I))) \
        or 'table of contents' in dau.lower()

def doc_epub(path):
    book = epub.read_epub(path)
    chuong = []
    for idref, _ in book.spine:
        item = book.get_item_with_id(idref)
        if item is None or item.get_type() != ebooklib.ITEM_DOCUMENT:
            continue
        soup = BeautifulSoup(item.get_content(), 'html.parser')
        body = soup.body or soup
        doan = [e.get_text(' ') for e in body.find_all(TAGS) if not e.find_parent(TAGS)]
        if sum(len(d.split()) for d in doan) < 100:
            doan = body.get_text('\n').split('\n')
        chuong.append([' '.join(d.split()) for d in doan if d.strip()])
    return chuong

def muc_luc_epub(book):
    """(tên file, neo) -> tên mục, theo mục lục của sách"""
    kq = {}
    def di(ds):
        for x in ds:
            con = []
            if isinstance(x, (tuple, list)):
                x, con = x
            href = getattr(x, 'href', '') or ''
            if href and x.title:
                f, _, neo = unquote(href).partition('#')
                kq.setdefault((f.split('/')[-1], neo), ' '.join(x.title.split()))
            di(con)
    di(book.toc)
    return kq

def chia_theo_muc_luc(book):
    ml = muc_luc_epub(book)
    phan = [['', []]]                         # [tên, các đoạn]
    def mo(ten):
        phan.append([ten, []])
    for idref, _ in book.spine:
        item = book.get_item_with_id(idref)
        if item is None or item.get_type() != ebooklib.ITEM_DOCUMENT:
            continue
        ten_file = item.get_name().split('/')[-1]
        soup = BeautifulSoup(item.get_content(), 'html.parser')
        body = soup.body or soup
        if (ten_file, '') in ml:
            mo(ml[(ten_file, '')])
        for e in body.find_all(True):
            if e.find_parent(TAGS):
                continue
            neo = [e.get('id'), e.get('name')]
            if e.name in TAGS:                # neo có thể nằm bên trong tiêu đề
                neo += [c.get(k) for c in e.find_all(True) for k in ('id', 'name')]
            for x in neo:
                if x and (ten_file, x) in ml:
                    mo(ml.pop((ten_file, x)))
            if e.name in TAGS:
                d = ' '.join(e.get_text(' ').split())
                if d:
                    phan[-1][1].append(d)
    # bỏ trang phụ, rồi gộp mục quá ngắn vào mục sau (không làm mất chữ)
    ten_ra, chuong, cho_ten, cho = [], [], '', []
    for ten, c in phan:
        if not c:
            cho_ten = cho_ten or ten
            continue
        if not GIU_TAT_CA and (PHU.match(ten) or la_trang_phu(c)):
            print('Bỏ qua:', ten or c[0][:60]); continue
        cho_ten, cho = cho_ten or ten, cho + c
        if so_tu(cho) >= 100:
            chuong.append(cho); ten_ra.append(cho_ten); cho_ten, cho = '', []
    if cho and chuong:
        chuong[-1] += cho
    return chuong, ten_ra

def doc_txt(path):
    raw = open(path, 'rb').read()
    for ma in (['utf-16'] if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else ['utf-8-sig', 'cp1252', 'latin-1']):
        try:
            text = raw.decode(ma); break
        except UnicodeDecodeError:
            pass
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = re.split(r'\*\*\* ?START OF.*?\*\*\*', text)[-1]
    text = re.split(r'\*\*\* ?END OF', text)[0]
    doan = [' '.join(d.split()) for d in re.split(r'\n\s*\n', text) if d.strip()]
    dau = re.compile(r'^((chapter|part|book)\s+([0-9]+|[ivxlc]+|one|two|three|four|five|six|seven|eight|nine|ten)\b|[IVXL]+\.?$|(chương|phần|hồi|quyển)\s+([0-9]+|[ivxlc]+|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\b)', re.I)
    chuong, hien = [], []
    for d in doan:
        if dau.match(d) and len(d.split()) <= 12 and hien:
            chuong.append(hien); hien = []
        hien.append(d)
    chuong.append(hien)
    if len(chuong) == 1:                      # không thấy tiêu đề: cắt mỗi khoảng 3000 từ
        chuong, hien = [], []
        for d in doan:
            hien.append(d)
            if so_tu(hien) >= 3000:
                chuong.append(hien); hien = []
        if hien:
            chuong.append(hien)
    return chuong

if globals().get('TEN_SAN'):                  # ô Tiếp tục: dùng file đã lưu, không hỏi upload
    TEN = TEN_SAN
else:
    TEN = next(iter(files.upload()))
goc_ten, duoi = os.path.splitext(TEN)
duoi = duoi.lower()
if duoi in ('.prc', '.azw3', '.mobi'):
    if not shutil.which('ebook-convert'):
        print('Đang cài Calibre, mất vài phút...')
        subprocess.run('apt-get -qq update && apt-get -qq install -y calibre > /dev/null', shell=True, check=True)
    r = subprocess.run(['ebook-convert', TEN, goc_ten + '.epub'], capture_output=True, text=True,
                       env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'})
    assert r.returncode == 0, 'Không chuyển được file (có thể bị khoá DRM):\n' + (r.stdout + r.stderr)[-800:]
    TEN, duoi = goc_ten + '.epub', '.epub'
assert duoi in ('.epub', '.txt'), 'Chỉ hỗ trợ EPUB, TXT, PRC, AZW3, MOBI'
tho = doc_epub(TEN) if duoi == '.epub' else doc_txt(TEN)

CHUONG, TEN_CHUONG = [], []
if duoi == '.epub':
    CHUONG, TEN_CHUONG = chia_theo_muc_luc(epub.read_epub(TEN))
if len(CHUONG) < 2:                           # không có mục lục dùng được
    TEN_CHUONG = []
    CHUONG = []
    for c in tho:
        if so_tu(c) < 100:
            continue
        if not GIU_TAT_CA and la_trang_phu(c):
            print('Bỏ qua:', c[0][:60]); continue
        CHUONG.append(c)
assert CHUONG, 'Không đọc được chương nào (file có DRM hoặc chỉ có ảnh?)'

def ten_goc(c):
    return c[0] if len(c[0].split()) <= 12 else ''

# Chương dài hơn khoảng 2 giờ đọc (18000 từ) được tách ở cuối đoạn văn
moi, ten_moi = [], []
for i, c in enumerate(CHUONG):
    ten = (TEN_CHUONG[i] if TEN_CHUONG else ten_goc(c)) or f'Phần {i+1}'
    if so_tu(c) <= (24000 if globals().get('TIENG_VIET') else 18000):   # tiếng Việt đếm theo âm tiết
        moi.append(c); ten_moi.append(ten); continue
    so_khuc = so_tu(c) // 12000 + 1
    dich_den_tu, khuc, ds = so_tu(c) / so_khuc, [], []
    for d in c:
        khuc.append(d)
        if so_tu(khuc) >= dich_den_tu and len(ds) < so_khuc - 1:
            ds.append(khuc); khuc = []
    ds += [khuc] if khuc else []
    moi += ds; ten_moi += [f'{ten} (phần {k}/{len(ds)})' for k in range(1, len(ds) + 1)]
CHUONG, TEN_CHUONG = moi, ten_moi

for i, c in enumerate(CHUONG):
    ten_hien = (TEN_CHUONG[i] if TEN_CHUONG else ten_goc(c)) or c[0]
    print(i + 1, f'| {so_tu(c)} từ |', ten_hien[:70])

