# Đọc bằng VieNeu, phát âm, phụ đề
def tach_cau(text, toi_da=160):
    kq = []
    for dong in text.split('\n'):
        for cau in re.split(r'(?<=[.!?…])\s+', dong.strip()):
            while len(cau) > toi_da:            # câu dài: cắt ở dấu phẩy hoặc khoảng trắng
                i = max(cau.rfind(x, 0, toi_da) for x in (',', ';', ':'))
                if i < 40:
                    i = cau.rfind(' ', 0, toi_da)
                if i <= 0:
                    break
                kq.append(cau[:i+1].strip()); cau = cau[i+1:].strip()
            if any(ch.isalnum() for ch in cau):
                kq.append(cau)
    return kq

def ts(s):
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def phat_am(c):                               # chỉ đổi chữ đưa vào giọng đọc
    for g, d, _, doc_la in doc_bang():
        if doc_la:
            c = re.sub(rf'\b{re.escape(d or g)}\b', lambda m: doc_la, c)
    so_la = {'I':1,'II':2,'III':3,'IV':4,'V':5,'VI':6,'VII':7,'VIII':8,'IX':9,'X':10,
             'XI':11,'XII':12,'XIII':13,'XIV':14,'XV':15,'XVI':16,'XVII':17,'XVIII':18,'XIX':19,'XX':20}
    return re.sub(r'\b(Chương|Phần|Thế kỷ|thế kỷ) ([IVX]+)\b',
                  lambda m: f'{m[1]} {so_la.get(m[2], m[2])}', c)

def doc(so):                                  # tạo WAV + SRT, trả về số giây
    dong = open(f'{thu_muc(so)}/ban_dich.txt', encoding='utf-8').read().split('\n')
    cau = tach_cau('\n'.join(d for d in dong if not d.startswith(('>', '##', '!!'))))
    audios = []
    for i in range(0, len(cau), 32):
        audios += tts.infer_batch([phat_am(c) for c in cau[i:i+32]], voice=GIONG.value)
        print(f'\r  Đọc {100*len(audios)/len(cau):.0f}%', end='')
    print()
    pos, phan, srt = 0, [], []
    lang = np.zeros(int(SR * NGHI), dtype=np.float32)
    for i, (c, a) in enumerate(zip(cau, audios), 1):
        a = np.asarray(a, dtype=np.float32).reshape(-1)
        srt.append(f'{i}\n{ts(pos/SR)} --> {ts((pos+len(a))/SR)}\n{c}\n')
        phan += [a, lang]; pos += len(a) + len(lang)
    sf.write('/content/out/chuong.wav', np.concatenate(phan), SR)
    open('/content/out/chuong.srt', 'w', encoding='utf-8').write('\n'.join(srt))
    return pos / SR

