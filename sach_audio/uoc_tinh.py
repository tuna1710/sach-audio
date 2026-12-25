# Ước tính thời gian và gợi ý chia đợt
# ---- Ước tính
TD = f'{GOC}/toc_do.json'
toc = {'dich': 15, 'lam': 10}                 # từ/giây, số đoán ban đầu
da_do = os.path.exists(TD)
if da_do:
    toc.update(json.load(open(TD)))

def gio(tu):
    return tu * (1 / toc['dich'] + 1 / toc['lam']) / 3600

tong = sum(map(so_tu, CHUONG))
print(f'\n{len(CHUONG)} phần, {tong} từ, khoảng {tong/9000:.1f} giờ âm thanh, '
      f'xử lý khoảng {gio(tong):.1f} giờ ({"theo tốc độ đã đo" if da_do else "ước đoán, chưa đo"})')
if gio(tong) <= 3:
    print('Gợi ý: làm cả cuốn, CHON = tat ca')
else:
    dot, dau, cong = [], 0, 0
    for i, c in enumerate(CHUONG):
        if i > dau and gio(cong + so_tu(c)) > 3:
            dot.append((dau + 1, i)); dau, cong = i, 0
        cong += so_tu(c)
    dot.append((dau + 1, len(CHUONG)))
    print('Gợi ý: chia thành', len(dot), 'đợt, mỗi đợt tối đa khoảng 3 giờ. CHON =',
          '; '.join(f'{a}-{b}' for a, b in dot))

