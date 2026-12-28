# Đăng YouTube: chọn sách và tập bằng ô tick, riêng tư, mỗi sách một playlist
# THU_MUC_SACH: tên thư mục trong MyDrive/sach_audio (để trống để xem danh sách)
# CHON_PHAN: "tat ca", "3", "1-4" hoặc "1,3,5"
import os, re, json, io
from urllib.parse import urlparse, parse_qs
from google.colab import drive, files
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from PIL import Image

drive.mount('/content/drive')
YT_GOC = '/content/drive/MyDrive/sach_audio'
YT_TOKEN = '/content/drive/MyDrive/youtube_token.json'   # KHÔNG chia sẻ file này
QUYEN = ['https://www.googleapis.com/auth/youtube']

def dang_nhap():
    if os.path.exists(YT_TOKEN):
        c = Credentials.from_authorized_user_file(YT_TOKEN, QUYEN)
        try:
            if not c.valid:
                c.refresh(Request())
            return c
        except Exception as e:
            print('Token cũ hết hạn, đăng nhập lại:', e)
    print('Chọn file client_secret .json (loại Desktop app)')
    cau_hinh = json.loads(next(iter(files.upload().values())))
    assert 'installed' in cau_hinh, 'OAuth client phải là loại "Desktop app"'
    flow = Flow.from_client_config(cau_hinh, QUYEN, redirect_uri='http://localhost')
    url, _ = flow.authorization_url(access_type='offline', prompt='consent')
    print('1. Mở link này, chọn kênh và cho phép:\n', url)
    print('2. Trình duyệt sẽ báo không mở được trang localhost. Đó là bình thường.')
    tra = input('3. Dán toàn bộ địa chỉ trên thanh trình duyệt vào đây: ').strip()
    flow.fetch_token(code=parse_qs(urlparse(tra).query)['code'][0])
    open(YT_TOKEN, 'w').write(flow.credentials.to_json())
    return flow.credentials

import ipywidgets as w
from IPython.display import display

def cac_tap(sach):                            # số tập -> đường dẫn (bỏ bản cũ)
    d = f'{YT_GOC}/{sach}'
    return {int(m[1]): f'{d}/{f}' for f in os.listdir(d) for m in [re.fullmatch(r'Tap_(\d+)\.mp4', f)] if m}

ds_sach = sorted(s for s in os.listdir(YT_GOC) if os.path.isdir(f'{YT_GOC}/{s}') and cac_tap(s))
assert ds_sach, 'Chưa có cuốn nào có video Tap_XX.mp4'
yt = build('youtube', 'v3', credentials=dang_nhap())     # đăng nhập trước khi hiện danh sách

def dang(THU_MUC_SACH, chon_so):
    thu_muc_sach = f'{YT_GOC}/{THU_MUC_SACH}'
    video = cac_tap(THU_MUC_SACH)
    SO_TAY = f'{thu_muc_sach}/da_dang.json'       # ghi lại để không đăng trùng
    so = json.load(open(SO_TAY)) if os.path.exists(SO_TAY) else {'playlist': None, 'video': {}, 'trong_ds': []}

    def luu():
        json.dump(so, open(SO_TAY, 'w'), indent=1)

    ten_sach = THU_MUC_SACH
    if os.path.exists(f'{thu_muc_sach}/sach.json'):
        ten_sach = json.load(open(f'{thu_muc_sach}/sach.json', encoding='utf-8'))['ten']
    ten_sach = re.sub(r'[<>_]', ' ', ten_sach).strip()[:80]
    if not so['playlist']:
        so['playlist'] = yt.playlists().insert(part='snippet,status', body={
            'snippet': {'title': ten_sach}, 'status': {'privacyStatus': 'private'}}).execute()['id']
        luu()

    anh = None
    if os.path.exists(f'{thu_muc_sach}/bia.png'):
        nen = Image.new('RGB', (1280, 720), (20, 20, 28))
        bia = Image.open(f'{thu_muc_sach}/bia.png').convert('RGB')
        bia.thumbnail((1280, 720))
        nen.paste(bia, ((1280 - bia.width) // 2, (720 - bia.height) // 2))
        nen.save('/content/thumb.jpg', quality=85); anh = '/content/thumb.jpg'

    def mo_ta(n):
        f = video[n][:-4] + '.txt'
        d = open(f, encoding='utf-8').read() if os.path.exists(f) else f'{ten_sach}, tập {n}. Giọng đọc tạo bằng AI.'
        return d.replace('<', '').replace('>', '')[:4900]

    def soan(n):                              # ưu tiên bản Gemini soạn (bạn sửa được)
        f = video[n][:-4] + '_youtube.txt'
        if os.path.exists(f):
            tieu_de, _, than = open(f, encoding='utf-8').read().partition('\n')
            return tieu_de.replace('<', '').replace('>', '')[:100], than.replace('<', '').replace('>', '')[:4900]
        return f'{ten_sach} - Tập {n}', mo_ta(n)

    for n in chon_so:
        k = str(n)
        try:
            if k not in so['video']:
                tai = yt.videos().insert(part='snippet,status', body={
                    'snippet': {'title': soan(n)[0], 'categoryId': '27', 'description': soan(n)[1]},
                    'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False,
                               'containsSyntheticMedia': True}},
                    media_body=MediaFileUpload(video[n], chunksize=16 * 1024 * 1024, resumable=True))
                kq = None
                while kq is None:
                    tien, kq = tai.next_chunk(num_retries=5)
                    if tien:
                        print(f'\rTập {n}: {tien.progress()*100:.0f}%', end='')
                so['video'][k] = kq['id']; luu()
                print(f'\rTập {n}: đã đăng https://youtu.be/{kq["id"]}')
                if anh:
                    try:
                        yt.thumbnails().set(videoId=kq['id'], media_body=MediaFileUpload(anh)).execute()
                    except Exception as e:
                        print('  Không đặt được thumbnail (kênh đã xác minh chưa?):', str(e)[:150])
            if k not in so['trong_ds']:
                yt.playlistItems().insert(part='snippet', body={'snippet': {
                    'playlistId': so['playlist'],
                    'resourceId': {'kind': 'youtube#video', 'videoId': so['video'][k]}}}).execute()
                so['trong_ds'].append(k); luu()
            print(f'Tập {n}: đã ở trong playlist')
        except Exception as e:
            print(f'\nLỖI tập {n}: {e}')
            if 'quota' in str(e).lower():
                print('Hết hạn mức trong ngày, chạy lại vào hôm sau.'); break
    print('Playlist:', 'https://www.youtube.com/playlist?list=' + so['playlist'])

o_short = {}

def dang_short(sach, chon):
    d = f'{YT_GOC}/{sach}'
    f = f'{d}/da_dang.json'
    so = json.load(open(f)) if os.path.exists(f) else {'playlist': None, 'video': {}, 'trong_ds': []}
    so.setdefault('short', {})
    ngay = o_ngay_s.value
    luc = datetime(ngay.year, ngay.month, ngay.day, o_gio.value, tzinfo=VN)
    for i, ten in enumerate(sorted(chon)):    # Short không vào playlist của sách
        try:
            q = json.load(open(f'{d}/short/{ten}.json', encoding='utf-8'))['cau_hoi'].replace('<', '').replace('>', '')
            if ten not in so['short']:
                tai = yt.videos().insert(part='snippet,status', body={
                    'snippet': {'title': q[:90] + ' #Shorts', 'categoryId': '27',
                                'description': f'{q}\nNghe trọn bộ trên kênh. Giọng đọc AI. #Shorts'},
                    'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}},
                    media_body=MediaFileUpload(f'{d}/short/{ten}.mp4', chunksize=16 * 1024 * 1024, resumable=True))
                kq = None
                while kq is None:
                    _, kq = tai.next_chunk(num_retries=5)
                so['short'][ten] = kq['id']; json.dump(so, open(f, 'w'), indent=1)
            vid = so['short'][ten]
            if o_lich.value:
                t = luc + timedelta(days=i)
                yt.videos().update(part='status', body={'id': vid, 'status': {'privacyStatus': 'private',
                    'publishAt': t.isoformat(), 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}}).execute()
                print(f'{ten}: công khai lúc {t:%H:%M %d/%m/%Y}')
            tap1 = so['video'].get('1')
            print(f'{ten}: https://youtu.be/{vid} → đặt Video liên quan: ' + (f'Tập 1 (https://youtu.be/{tap1})' if tap1 else 'Tập 1'))
        except Exception as e:
            print(f'{ten}: LỖI {str(e)[:200]}')

o_sach = w.Dropdown(options=ds_sach, description='Sách:', layout=w.Layout(width='500px'))
khung, ra, o_tap = w.VBox(), w.Output(), {}

def hien(*_):
    o_tap.clear()
    sach, dong = o_sach.value, []
    f = f'{YT_GOC}/{sach}/da_dang.json'
    da = json.load(open(f))['video'] if os.path.exists(f) else {}
    for n, duong in sorted(cac_tap(sach).items()):
        c = w.Checkbox(description=f'Tập {n}' + (' ✓ đã đăng' if str(n) in da else ''), indent=False)
        o_tap[n] = c
        dong.append(c)
        mt = duong[:-4] + '.txt'
        if os.path.exists(mt):                # liệt kê chương có trong tập
            chuong = re.findall(r'^\d[\d:]* (.+)$', open(mt, encoding='utf-8').read(), re.M)
            dong.append(w.HTML('<div style="margin-left:28px">' + '<br>'.join(
                x.replace('<', '') for x in chuong if x != 'Giới thiệu') + '</div>'))
    o_short.clear()
    d = f'{YT_GOC}/{sach}/short'
    if os.path.isdir(d):
        da_s = json.load(open(f)).get('short', {}) if os.path.exists(f) else {}
        dong.append(w.HTML('<b>Short</b>'))
        for x in sorted(x[:-4] for x in os.listdir(d) if x.endswith('.mp4') and os.path.exists(f'{d}/{x[:-4]}.json')):
            q = json.load(open(f'{d}/{x}.json', encoding='utf-8'))['cau_hoi']
            c = w.Checkbox(description=f'{x}: {q}' + (' ✓ đã đăng' if x in da_s else ''), indent=False,
                           layout=w.Layout(width='100%'))
            o_short[x] = c
            dong.append(c)
    khung.children = dong

def chon_chua_dang(_):
    for c in o_tap.values():
        c.value = 'đã đăng' not in c.description

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
VN = ZoneInfo('Asia/Ho_Chi_Minh')
hom_nay = datetime.now(VN).date()
thu = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']
o_lich = w.Checkbox(description='Lên lịch công khai, mỗi ngày 1 video', indent=False)
o_ngay = w.Dropdown(description='Ngày đầu:', options=[(f'{thu[d.weekday()]} {d:%d/%m/%Y}', d)
                    for d in (hom_nay + timedelta(days=i) for i in range(1, 121))])
o_gio = w.Dropdown(description='Giờ VN:', options=[(f'{h:02}:00', h) for h in [6, 7, 9, 11, 12, 15, 18, 19, 20, 21, 22]], value=19)
o_ds = w.Checkbox(description='Công khai luôn playlist', indent=False)
o_ngay_s = w.Dropdown(description='Short từ:', options=o_ngay.options)

def len_lich(sach, chon):
    f = f'{YT_GOC}/{sach}/da_dang.json'
    if not os.path.exists(f):
        return
    so = json.load(open(f))
    d = o_ngay.value
    luc = datetime(d.year, d.month, d.day, o_gio.value, tzinfo=VN)
    for i, n in enumerate(sorted(chon)):        # tập đã chọn, theo thứ tự, cách nhau 1 ngày
        k, t = str(n), luc + timedelta(days=i)
        if k not in so['video']:
            print(f'Tập {n}: chưa đăng được nên chưa lên lịch'); continue
        try:
            yt.videos().update(part='status', body={'id': so['video'][k], 'status': {
                'privacyStatus': 'private', 'publishAt': t.isoformat(),
                'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}}).execute()
            so.setdefault('lich', {})[k] = t.isoformat()
            print(f'Tập {n}: công khai lúc {t:%H:%M %d/%m/%Y}')
        except Exception as e:
            print(f'Tập {n}: KHÔNG lên lịch được (video đã từng công khai?): {str(e)[:200]}')
    json.dump(so, open(f, 'w'), indent=1)
    if o_ds.value and so.get('playlist'):
        yt.playlists().update(part='snippet,status', body={'id': so['playlist'],
            'snippet': {'title': yt.playlists().list(part='snippet', id=so['playlist']).execute()['items'][0]['snippet']['title']},
            'status': {'privacyStatus': 'public'}}).execute()
        print('Playlist đã công khai')

def bam_dang(_):
    with ra:
        ra.clear_output()
        chon = [n for n, c in o_tap.items() if c.value]
        chon_s = [t for t, c in o_short.items() if c.value]
        if not chon and not chon_s:
            print('Bạn chưa tick tập hay Short nào.'); return
        if chon:
            dang(o_sach.value, chon)
            if o_lich.value:
                len_lich(o_sach.value, chon)
        if chon_s:
            dang_short(o_sach.value, chon_s)
    hien()

o_sach.observe(hien, names='value')
nut1 = w.Button(description='Chọn tập chưa đăng', layout=w.Layout(width='220px'))
nut2 = w.Button(description='Đăng các tập đã chọn', button_style='success', layout=w.Layout(width='220px'))
nut1.on_click(chon_chua_dang); nut2.on_click(bam_dang)
hien()
display(w.VBox([o_sach, khung, o_lich, w.HBox([o_ngay, o_gio]), o_ngay_s, o_ds, w.HBox([nut1, nut2]), ra]))
