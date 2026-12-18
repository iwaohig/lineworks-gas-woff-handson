"""1本目 ステップ3「接続の設定を入れる」の説明動画を作る。

uv run --with edge-tts --with pillow python -I compose.py
→ build/teichi-step3.mp4 (docs/video/ へ写す)

frames/ のコマ:
  f1〜f8  撮影用コピーのスプレッドシート (1568x689)
  a43〜a49 Google の許可の小窓 (666x798、上の 62px はアドレスバー)
"""
import asyncio, json, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(HERE, 'frames')
OUT = os.path.join(HERE, 'build')
os.makedirs(OUT, exist_ok=True)

W, H = 1920, 1080
HEAD, SUB = 96, 190
NAVY, GREEN, BG = (32, 41, 54), (0, 200, 95), (240, 244, 248)
FB = 'C:/Windows/Fonts/meiryob.ttc'
FN = 'C:/Windows/Fonts/meiryo.ttc'
VOICE, RATE = 'ja-JP-NanamiNeural', '+5%'
LEAD, TAIL = 0.4, 0.7


def font(path, size):
    return ImageFont.truetype(path, size)


# ---------- コマの下ごしらえ ----------
POP_CROP = (8, 62, 658, 792)          # 小窓からアドレスバーと枠を外す
POP_MASK = {                           # Google アカウントのメールを隠す (小窓の座標)
    'a43': [(281, 371, 452, 389), (378, 446, 522, 464)],
    'a44': [(140, 361, 280, 380), (332, 542, 473, 561)],
    'a46': [(332, 122, 473, 141)],
}
SECRET_BAR = (581, 195, 986, 225)      # 拡張機能が灰色で隠した Client Secret の欄


def load_sheet(name):
    im = Image.open(os.path.join(FR, name + '.jpg')).convert('RGB')
    if name in ('f5', 'f6', 'f7'):
        d = ImageDraw.Draw(im)
        x0, y0, x1, y1 = SECRET_BAR
        d.rectangle((x0, y0, x1, y1), fill=(255, 255, 255))
        d.rectangle((x0 + 2, y0 + 3, x1 - 2, y1 - 2), outline=(118, 118, 118), width=1)
        d.text((x0 + 10, y0 + 6), '●' * 14, font=font(FN, 11), fill=(60, 60, 60))
    return im


def load_popup(name):
    im = Image.open(os.path.join(FR, name + '.png')).convert('RGB')
    d = ImageDraw.Draw(im)
    for r in POP_MASK.get(name, []):
        d.rounded_rectangle(r, radius=4, fill=(95, 99, 104))
    return im


def glow(d, box, scale, ox, oy):
    x0, y0, x1, y1 = box
    b = (ox + x0 * scale - 8, oy + y0 * scale - 8, ox + x1 * scale + 8, oy + y1 * scale + 8)
    d.rounded_rectangle(b, radius=12, outline=GREEN, width=7)


def content(shot):
    """内容の部分 (W x (H-HEAD-SUB)) を作る"""
    ch = H - HEAD - SUB
    can = Image.new('RGB', (W, ch), BG)
    kind, name, hl = shot['kind'], shot['img'], shot.get('hl')
    if kind in ('sheet', 'title'):
        im = load_sheet(name)
        cx, cy = 0, 0
        if shot.get('crop'):
            cx, cy = shot['crop'][:2]
            im = im.crop(shot['crop'])
            if hl:
                hl = (hl[0] - cx, hl[1] - cy, hl[2] - cx, hl[3] - cy)
        s = min((W - 40) / im.width, (ch - 16) / im.height)
        im2 = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        ox, oy = (W - im2.width) // 2, (ch - im2.height) // 2
        can.paste(im2, (ox, oy))
        d = ImageDraw.Draw(can)
        if hl:
            glow(d, hl, s, ox, oy)
    else:  # popup: うすく暗くしたシートの上に小窓
        back = load_sheet('f1')
        s0 = min((W - 40) / back.width, (ch - 16) / back.height)
        back = back.resize((round(back.width * s0), round(back.height * s0)), Image.LANCZOS)
        back = Image.blend(back, Image.new('RGB', back.size, (0, 0, 0)), 0.45)
        can.paste(back, ((W - back.width) // 2, (ch - back.height) // 2))
        im = load_popup(name).crop(POP_CROP)
        s = (ch - 16) / im.height
        im2 = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        ox, oy = (W - im2.width) // 2, (ch - im2.height) // 2
        sh = Image.new('RGBA', (im2.width + 60, im2.height + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((30, 30, im2.width + 30, im2.height + 30), fill=(0, 0, 0, 120))
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        can.paste(sh, (ox - 30, oy - 22), sh)
        can.paste(im2, (ox, oy))
        d = ImageDraw.Draw(can)
        if hl:
            x0, y0, x1, y1 = hl
            glow(d, (x0 - POP_CROP[0], y0 - POP_CROP[1], x1 - POP_CROP[0], y1 - POP_CROP[1]), s, ox, oy)
    if shot.get('sample'):
        d = ImageDraw.Draw(can)
        f = font(FB, 26)
        t = '画面の値は見本です'
        tw = d.textlength(t, font=f)
        d.rounded_rectangle((W - tw - 90, 18, W - 30, 70), radius=26, fill=(255, 152, 0))
        d.text((W - tw - 60, 25), t, font=f, fill='white')
    if kind == 'title':
        ov = Image.new('RGBA', can.size, (255, 255, 255, 205))
        can = Image.alpha_composite(can.convert('RGBA'), ov).convert('RGB')
        d = ImageDraw.Draw(can)
        for i, (t, fz, col) in enumerate(shot['lines']):
            f = font(FB, fz)
            tw = d.textlength(t, font=f)
            y = ch // 2 - 90 + i * 110
            d.text(((W - tw) / 2, y), t, font=f, fill=col)
    return can


def frame(scene_title, shot, sub):
    img = Image.new('RGB', (W, H), BG)
    img.paste(content(shot), (0, HEAD))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HEAD), fill=NAVY)
    tag = '1 本目 ステップ 3'
    ft = font(FB, 24)
    tw = d.textlength(tag, font=ft)
    d.rounded_rectangle((32, 26, 32 + tw + 36, 70), radius=22, fill=GREEN)
    d.text((50, 31), tag, font=ft, fill='white')
    d.text((32 + tw + 70, 20), scene_title, font=font(FB, 40), fill='white')
    # 字幕
    d.rectangle((0, H - SUB, W, H), fill='white')
    d.line((0, H - SUB, W, H - SUB), fill=(214, 220, 228), width=2)
    fs = font(FN, 38)
    lines, cur = [], ''
    for ch in sub:
        if d.textlength(cur + ch, font=fs) > W - 160:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    y0 = H - SUB + (SUB - len(lines) * 58) // 2
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=fs)
        d.text(((W - tw) / 2, y0 + i * 58), ln, font=fs, fill=(30, 34, 40))
    return img


# ---------- 場面ごとのコマ ----------
SAMPLE = True
SHOTS = {
    's1': [dict(at=0, kind='title', img='f1', lines=[('LINE WORKS × スプレッドシート', 44, NAVY),
                                                     ('接続の設定を入れる', 72, NAVY)])],
    's2': [dict(at=0, kind='sheet', img='f1', crop=(0, 0, 1250, 517), hl=(590, 32, 678, 56))],
    's3': [dict(at=0, kind='sheet', img='f2', crop=(0, 0, 1250, 517), hl=(592, 60, 884, 88)),
           dict(at=0.42, kind='sheet', img='f3', crop=(160, 60, 1410, 577), hl=(962, 380, 1018, 414))],
    's5': [dict(at=0, kind='popup', img='a43', hl=(160, 478, 526, 508))],
    's6': [dict(at=0, kind='popup', img='a44'),
           dict(at=0.3, kind='popup', img='a46', hl=(106, 316, 240, 352)),
           dict(at=0.62, kind='popup', img='a49', hl=(106, 730, 548, 776))],
    's7': [dict(at=0, kind='sheet', img='f4', crop=(380, 36, 1190, 650), hl=(575, 120, 995, 495))],
    's8': [dict(at=0, kind='sheet', img='f5', crop=(380, 36, 1190, 650), hl=(575, 120, 995, 282), sample=SAMPLE),
           dict(at=0.5, kind='sheet', img='f6', crop=(380, 36, 1190, 650), hl=(575, 288, 995, 495), sample=SAMPLE)],
    's9': [dict(at=0, kind='sheet', img='f7', crop=(380, 36, 1190, 650), hl=(642, 503, 890, 530), sample=SAMPLE),
           dict(at=0.45, kind='sheet', img='f8', crop=(380, 36, 1190, 650), hl=(578, 120, 995, 495), sample=SAMPLE)],
    's10': [dict(at=0, kind='title', img='f8', lines=[('接続の準備ができました', 60, NAVY),
                                                      ('次は「テスト送信」', 44, (0, 150, 70))])],
}


async def tts(scenes):
    import edge_tts
    for sc in scenes:
        p = os.path.join(OUT, sc['id'] + '.mp3')
        if not os.path.exists(p):
            await edge_tts.Communicate(sc.get('read', sc['text']), VOICE, rate=RATE).save(p)


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                          '-of', 'csv=p=0', p]).decode().strip())


def sentences(t):
    return [s for s in re.split(r'(?<=。)', t) if s.strip()]


def main():
    scenes = json.load(open(os.path.join(HERE, 'narration.json'), encoding='utf-8'))
    asyncio.run(tts(scenes))
    vlist, alist, n, total = [], [], 0, 0.0
    for sc in scenes:
        a = os.path.join(OUT, sc['id'] + '.mp3')
        ad = dur(a)
        T = LEAD + ad + TAIL
        # 字幕: 読みの長さの割合で文を割り当てる
        ts, rs = sentences(sc['text']), sentences(sc.get('read', sc['text']))
        if len(ts) != len(rs):
            rs = ts
        tot = sum(len(r) for r in rs)
        cuts, acc = [], LEAD
        for t, r in zip(ts, rs):
            cuts.append((0 if not cuts else acc, t)); acc += ad * len(r) / tot
        shots = SHOTS[sc['id']]
        marks = sorted(set([c[0] for c in cuts] + [s['at'] * T for s in shots] + [0.0]))
        marks = [m for m in marks if m < T]
        for i, m in enumerate(marks):
            end = marks[i + 1] if i + 1 < len(marks) else T
            shot = [s for s in shots if s['at'] * T <= m + 1e-6][-1]
            sub = [c for c in cuts if c[0] <= m + 1e-6][-1][1]
            n += 1
            fp = os.path.join(OUT, f'v{n:03d}.png')
            frame(sc['title'], shot, sub).save(fp)
            vlist.append((fp, end - m))
        w = os.path.join(OUT, sc['id'] + '.wav')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-af',
                        f'adelay={int(LEAD*1000)}:all=1,apad=whole_dur={T:.3f}', '-ar', '48000', '-ac', '1', w],
                       check=True)
        alist.append(w)
        total += T
        print(sc['id'], f'{T:.1f}s')
    with open(os.path.join(OUT, 'v.txt'), 'w', encoding='utf-8') as f:
        for fp, d in vlist:
            f.write(f"file '{fp}'\nduration {d:.3f}\n")
        f.write(f"file '{vlist[-1][0]}'\n")
    with open(os.path.join(OUT, 'a.txt'), 'w', encoding='utf-8') as f:
        for w in alist:
            f.write(f"file '{w}'\n")
    mp4 = os.path.join(OUT, 'teichi-step3.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error',
                    '-f', 'concat', '-safe', '0', '-i', os.path.join(OUT, 'v.txt'),
                    '-f', 'concat', '-safe', '0', '-i', os.path.join(OUT, 'a.txt'),
                    '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-tune', 'stillimage', '-crf', '24',
                    '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', mp4], check=True)
    print('total', f'{total:.1f}s', mp4, os.path.getsize(mp4) // 1024, 'KB')


if __name__ == '__main__':
    main()
