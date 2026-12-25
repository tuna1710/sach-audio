# Dựng thử khoảng 1 phút
from IPython.display import Video
so = PHAN_THU - 1
goc_chuong, goc_dir, mau_thu, n = CHUONG[so], SACH_DIR, [], 0
for d in goc_chuong:
    mau_thu.append(' '.join(d.split()[:170 - n])); n += len(mau_thu[-1].split())
    if n >= 170:
        break
try:
    CHUONG[so], SACH_DIR = mau_thu, f'{goc_dir}/nghe_thu'
    dich([so])
    dung_video(so, doc(so))
    display(Video('/content/out/chuong.mp4', embed=True, width=720))
finally:
    CHUONG[so], SACH_DIR = goc_chuong, goc_dir

