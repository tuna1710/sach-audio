# Upload và đọc sách EPUB, TXT, PRC, AZW3
# GIU_TAT_CA: bật nếu app bỏ nhầm một phần của sách
import re, os, json, shutil, subprocess, ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
from google.colab import files

TAGS = ['p', 'h1', 'h2', 'h3', 'h4', 'li']
PHU = re.compile(r'^(table of contents|contents|copyright|title page|also by|about the publisher|'
                 r'the full project gutenberg license)\b', re.I)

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
    dau = re.compile(r'^((chapter|part|book)\s+([0-9]+|[ivxlc]+|one|two|three|four|five|six|seven|eight|nine|ten)\b|[IVXL]+\.?$)', re.I)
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

up = files.upload()
TEN = next(iter(up))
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

for i, c in enumerate(CHUONG):
    print(i + 1, f'| {so_tu(c)} từ |', (ten_goc(c) or c[0])[:70])

