# Đăng các tập lên YouTube: riêng tư, mỗi sách một playlist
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

ds_sach = sorted(d for d in os.listdir(YT_GOC) if os.path.isdir(f'{YT_GOC}/{d}'))
assert THU_MUC_SACH in ds_sach, f'Điền THU_MUC_SACH là một trong: {ds_sach}'
thu_muc_sach = f'{YT_GOC}/{THU_MUC_SACH}'

video = {}                                    # số phần -> đường dẫn (bỏ qua bản cũ)
for d, _, fs in os.walk(thu_muc_sach):
    for f in fs:
        m = re.fullmatch(r'Tap_(\d+)\.mp4', f)
        if m and 'nghe_thu' not in d:
            video[int(m[1])] = os.path.join(d, f)
assert video, 'Chưa có video Tap_XX.mp4 trong thư mục này'
if CHON_PHAN.strip().lower() in ('', 'tat ca', 'all'):
    chon_so = sorted(video)
else:
    chon_so = set()
    for p in CHON_PHAN.replace(' ', '').split(','):
        a, _, b = p.partition('-')
        chon_so.update(range(int(a), int(b or a) + 1))
    chon_so = sorted(chon_so & set(video))

yt = build('youtube', 'v3', credentials=dang_nhap())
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

for n in chon_so:
    k = str(n)
    try:
        if k not in so['video']:
            tai = yt.videos().insert(part='snippet,status', body={
                'snippet': {'title': f'{ten_sach} - Tập {n}', 'categoryId': '27', 'description': mo_ta(n)},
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

