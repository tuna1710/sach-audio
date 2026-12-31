# AI đề xuất bảng tên riêng
from huggingface_hub import list_repo_files, hf_hub_download
BO = set('The A An He She It They We You I But And So Then When If In On At For My His Her Our Their This That There What Why How Yes No Not Mr Mrs Miss Dr Sir Chapter Old Young'.split())

def tim_ten(toi_da=40):
    dem, vd = collections.Counter(), {}
    for c in CHUONG:
        for d in c:
            for m in re.finditer(r'(?<![.!?"“] )(?<![.!?"“])(?<!^)\b[A-Z][a-z]+(?: [A-Z][a-z]+)*', d):
                t = m[0]
                if t.split()[0] not in BO:
                    dem[t] += 1
                    vd.setdefault(t, d[max(m.start()-80, 0):m.end()+80])
    return [(t, vd[t]) for t, n in dem.most_common(toi_da) if n >= 2]

if globals().get('TIENG_VIET') and not os.path.exists(BANG):
    open(BANG, 'w', encoding='utf-8').write('# Tên gốc | Viết trong sách | (bỏ trống) | Cách đọc\n# Ví dụ: Paris | Paris | | Pa-ri\n')
if os.path.exists(BANG):
    print('Đã có bảng tên, giữ nguyên. Xoá file nếu muốn tạo lại:', BANG)
else:
    ds_ten, goi_y = tim_ten(), {}
    try:
        repo = 'bartowski/Qwen2.5-7B-Instruct-GGUF'
        f = [x for x in list_repo_files(repo) if x.endswith('Q4_K_M.gguf')][0]
        with mo_server(hf_hub_download(repo, f), 8192):
            for i in range(0, len(ds_ten), 10):
                hoi_ai = ('Đây là các tên riêng trong một cuốn sách tiếng Anh, kèm ngữ cảnh. Trả về CHỈ một mảng JSON, '
                    'mỗi phần tử có: "ten" (tên gốc), "dich" (cách viết trong bản tiếng Việt, tên người thường giữ nguyên), '
                    '"xung_ho" (người kể nên gọi là gì: ông, bà, anh, cô bé...; để trống nếu không rõ), '
                    '"doc" (phiên âm kiểu Việt để máy đọc).\n\n' + '\n'.join(f'- {t}: {v}' for t, v in ds_ten[i:i+10]))
                try:
                    tl = hoi(hoi_ai)
                    for x in json.loads(tl[tl.index('['):tl.rindex(']')+1]):
                        goi_y[x.get('ten')] = x
                except Exception as e:
                    print('Bỏ qua một nhóm tên:', e)
    except Exception as e:
        print('Không dùng được AI đề xuất, bảng chỉ có tên gốc:', e)
    with open(BANG, 'w', encoding='utf-8') as g:
        g.write('# Tên gốc | Viết trong bản dịch | Ghi chú xưng hô | Cách đọc (để trống = đọc như viết)\n')
        for t, _ in ds_ten:
            x = goi_y.get(t, {})
            g.write(f"{t} | {x.get('dich') or t} | {x.get('xung_ho') or ''} | {x.get('doc') or ''}\n")
    print(f'Đã ghi {len(ds_ten)} tên. Mở và sửa file này trước khi chạy ô 7:', BANG)
print(open(BANG, encoding='utf-8').read())

