# Ghép các phần thành một video
def do_dai(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
        'format=duration', '-of', 'csv=p=0', f]))

thieu = [so + 1 for so in chon if not os.path.exists(dich_den(so))]
assert not thieu, f'Còn thiếu phần {thieu}, hãy chạy lại ô 8'
t, moc = 0, []
with open('/content/ghep.txt', 'w', encoding='utf-8') as g:
    for so in chon:
        an_toan = dich_den(so).replace("'", "'\\''")
        g.write(f"file '{an_toan}'\n")
        s = int(t)
        moc.append(f'{s//3600}:{s%3600//60:02}:{s%60:02} {ten_chuong(so) or f"Phần {so+1}"}')
        t += do_dai(dich_den(so))
ten_ra = f'Gop_{chon[0]+1}-{chon[-1]+1}.mp4'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
    '-i', '/content/ghep.txt', '-c', 'copy', '/content/out/gop.mp4'], check=True)
shutil.copy('/content/out/gop.mp4', f'{SACH_DIR}/{ten_ra}')
print(f'Đã lưu {ten_ra}, dài {t/3600:.2f} giờ')
if t > 12 * 3600:
    print('Vượt giới hạn 12 giờ của YouTube, hãy ghép ít phần hơn')
print('\n'.join(moc))

