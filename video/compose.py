"""手順書の説明動画を作る (ステップごとに 1 本)。

  uv run --with edge-tts --with pillow python -I video/compose.py <ステップのフォルダ> [...]

ステップのフォルダ (例 video/teichi-step3) に置くもの:
  narration.json  場面の配列 {id, title, text, read?}。read は読み上げ用 (カタカナ読みなど)
  shots.json      {"tag": "1 本目 ステップ 3", "out": "teichi-step3",
                   "scenes": {"<場面 id>": [コマ, ...]}}
  コマ: {at: 場面の中の位置 0〜1, kind: img|popup|title, img: 画像のパス (このフォルダから),
         crop: [x0,y0,x1,y1], hl: [x0,y0,x1,y1] か その配列 (元画像の座標), mask: [[x0,y0,x1,y1], ...],
         dots: [[x0,y0,x1,y1], ...] (●で埋める入力欄), sample: true (「画面の値は見本です」),
         back: popup の背景の画像, lines: title の文字 [[文字, 大きさ, "navy"|"green"], ...]}
できたもの: <フォルダ>/build/ (作業) と docs/video/<out>.mp4・.jpg
"""
import asyncio, json, os, re, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1920, 1080
HEAD, SUB = 96, 190
NAVY, GREEN, BG = (32, 41, 54), (0, 200, 95), (240, 244, 248)
COL = {'navy': NAVY, 'green': (0, 150, 70)}
FB = 'C:/Windows/Fonts/meiryob.ttc'
FN = 'C:/Windows/Fonts/meiryo.ttc'
VOICE, RATE = 'ja-JP-NanamiNeural', '+5%'
LEAD, TAIL = 0.4, 0.7
_fonts = {}


def font(path, size):
    k = (path, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(path, size)
    return _fonts[k]


def load(base, shot, key='img'):
    im = Image.open(os.path.join(base, shot[key])).convert('RGB')
    if key != 'img':
        return im
    d = ImageDraw.Draw(im)
    for r in shot.get('mask', []):
        d.rounded_rectangle(r, radius=4, fill=tuple(shot.get('maskColor', (207, 213, 221))))
    for r in shot.get('dots', []):
        x0, y0, x1, y1 = r
        d.rectangle(r, fill=(255, 255, 255))
        d.rectangle((x0 + 2, y0 + 3, x1 - 2, y1 - 2), outline=(118, 118, 118), width=1)
        d.text((x0 + 10, y0 + (y1 - y0) // 2 - 8), '●' * 14, font=font(FN, 11), fill=(60, 60, 60))
    return im


def fit(im, w, h):
    s = min(w / im.width, h / im.height)
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS), s


def boxes(hl):
    if not hl:
        return []
    return [hl] if isinstance(hl[0], (int, float)) else hl


def glow(d, box, s, ox, oy, cx=0, cy=0):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((ox + (x0 - cx) * s - 8, oy + (y0 - cy) * s - 8,
                         ox + (x1 - cx) * s + 8, oy + (y1 - cy) * s + 8), radius=12, outline=GREEN, width=7)


def content(base, shot):
    ch = H - HEAD - SUB
    can = Image.new('RGB', (W, ch), BG)
    kind = shot.get('kind', 'img')
    if kind == 'popup':
        back, _ = fit(load(base, shot, 'back'), W - 40, ch - 16)
        back = Image.blend(back, Image.new('RGB', back.size, (0, 0, 0)), 0.45)
        can.paste(back, ((W - back.width) // 2, (ch - back.height) // 2))
    im = load(base, shot)
    cx, cy = 0, 0
    if shot.get('crop'):
        cx, cy = shot['crop'][:2]
        im = im.crop(shot['crop'])
    if kind == 'popup':
        im2, s = fit(im, W - 40, ch - 16)
    else:
        im2, s = fit(im, W - 40, ch - 16)
    ox, oy = (W - im2.width) // 2, (ch - im2.height) // 2
    if kind == 'popup':
        sh = Image.new('RGBA', (im2.width + 60, im2.height + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((30, 30, im2.width + 30, im2.height + 30), fill=(0, 0, 0, 120))
        can.paste(sh.filter(ImageFilter.GaussianBlur(14)), (ox - 30, oy - 22), sh.filter(ImageFilter.GaussianBlur(14)))
    elif im2.width < W - 60 or im2.height < ch - 30:
        ImageDraw.Draw(can).rectangle((ox - 1, oy - 1, ox + im2.width, oy + im2.height), outline=(214, 220, 228))
    can.paste(im2, (ox, oy))
    d = ImageDraw.Draw(can)
    for b in boxes(shot.get('hl')):
        glow(d, b, s, ox, oy, cx, cy)
    if shot.get('sample'):
        f = font(FB, 26)
        t = '画面の値は見本です'
        tw = d.textlength(t, font=f)
        d.rounded_rectangle((W - tw - 90, 18, W - 30, 70), radius=26, fill=(255, 152, 0))
        d.text((W - tw - 60, 25), t, font=f, fill='white')
    if kind == 'title':
        ov = Image.new('RGBA', can.size, (255, 255, 255, 205))
        can = Image.alpha_composite(can.convert('RGBA'), ov).convert('RGB')
        d = ImageDraw.Draw(can)
        lines = shot['lines']
        y = ch // 2 - (len(lines) * 110) // 2 + 10
        for t, fz, col in lines:
            f = font(FB, fz)
            d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=COL.get(col, NAVY))
            y += 110
    return can


def frame(base, tag, title, shot, sub):
    img = Image.new('RGB', (W, H), BG)
    img.paste(content(base, shot), (0, HEAD))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HEAD), fill=NAVY)
    ft = font(FB, 24)
    tw = d.textlength(tag, font=ft)
    d.rounded_rectangle((32, 26, 32 + tw + 36, 70), radius=22, fill=GREEN)
    d.text((50, 31), tag, font=ft, fill='white')
    d.text((32 + tw + 70, 20), title, font=font(FB, 40), fill='white')
    d.rectangle((0, H - SUB, W, H), fill='white')
    d.line((0, H - SUB, W, H - SUB), fill=(214, 220, 228), width=2)
    fs = font(FN, 38)
    lines, cur = [], ''
    for c in sub:
        if d.textlength(cur + c, font=fs) > W - 160:
            lines.append(cur); cur = c
        else:
            cur += c
    if cur:
        lines.append(cur)
    y0 = H - SUB + (SUB - len(lines) * 58) // 2
    for i, ln in enumerate(lines):
        d.text(((W - d.textlength(ln, font=fs)) / 2, y0 + i * 58), ln, font=fs, fill=(30, 34, 40))
    return img


async def tts(scenes, out):
    import edge_tts
    for sc in scenes:
        p = os.path.join(out, sc['id'] + '.mp3')
        txt = sc.get('read', sc['text'])
        key = p + '.txt'
        if os.path.exists(p) and os.path.exists(key) and open(key, encoding='utf-8').read() == txt:
            continue
        await edge_tts.Communicate(txt, VOICE, rate=RATE).save(p)
        open(key, 'w', encoding='utf-8').write(txt)


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                          '-of', 'csv=p=0', p]).decode().strip())


def sentences(t):
    """「。」で文に分ける。かぎかっこの中の「。」では分けない"""
    out, cur, depth = [], '', 0
    for c in t:
        cur += c
        depth += (c == '「') - (c == '」')
        if c == '。' and depth <= 0:
            out.append(cur); cur = ''
    if cur.strip():
        out.append(cur)
    return out


def build(base):
    base = os.path.abspath(base)
    out = os.path.join(base, 'build')
    if os.path.isdir(out):
        for f in os.listdir(out):
            if f.endswith('.png'):
                os.remove(os.path.join(out, f))
    os.makedirs(out, exist_ok=True)
    scenes = json.load(open(os.path.join(base, 'narration.json'), encoding='utf-8'))
    conf = json.load(open(os.path.join(base, 'shots.json'), encoding='utf-8'))
    asyncio.run(tts(scenes, out))
    vlist, alist, n, total = [], [], 0, 0.0
    for sc in scenes:
        a = os.path.join(out, sc['id'] + '.mp3')
        ad = dur(a)
        T = LEAD + ad + TAIL
        ts, rs = sentences(sc['text']), sentences(sc.get('read', sc['text']))
        if len(ts) != len(rs):
            rs = ts
        tot = sum(len(r) for r in rs)
        cuts, acc = [], LEAD
        for t, r in zip(ts, rs):
            cuts.append((0 if not cuts else acc, t)); acc += ad * len(r) / tot
        shots = conf['scenes'][sc['id']]
        marks = sorted(set([c[0] for c in cuts] + [s.get('at', 0) * T for s in shots] + [0.0]))
        marks = [m for m in marks if m < T]
        for i, m in enumerate(marks):
            end = marks[i + 1] if i + 1 < len(marks) else T
            shot = [s for s in shots if s.get('at', 0) * T <= m + 1e-6][-1]
            sub = [c for c in cuts if c[0] <= m + 1e-6][-1][1]
            n += 1
            fp = os.path.join(out, f'v{n:03d}.png')
            frame(base, conf['tag'], sc['title'], shot, sub).save(fp)
            vlist.append((fp, end - m))
        w = os.path.join(out, sc['id'] + '.wav')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-af',
                        f'adelay={int(LEAD*1000)}:all=1,apad=whole_dur={T:.3f}', '-ar', '48000', '-ac', '1', w],
                       check=True)
        alist.append(w)
        total += T
    with open(os.path.join(out, 'v.txt'), 'w', encoding='utf-8') as f:
        for fp, d in vlist:
            f.write(f"file '{fp}'\nduration {d:.3f}\n")
        f.write(f"file '{vlist[-1][0]}'\n")
    with open(os.path.join(out, 'a.txt'), 'w', encoding='utf-8') as f:
        for w in alist:
            f.write(f"file '{w}'\n")
    name = conf['out']
    mp4 = os.path.join(ROOT, 'docs', 'video', name + '.mp4')
    os.makedirs(os.path.dirname(mp4), exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error',
                    '-f', 'concat', '-safe', '0', '-i', os.path.join(out, 'v.txt'),
                    '-f', 'concat', '-safe', '0', '-i', os.path.join(out, 'a.txt'),
                    '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-tune', 'stillimage', '-crf', '24',
                    '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', mp4], check=True)
    Image.open(vlist[0][0]).resize((960, 540), Image.LANCZOS).save(mp4[:-4] + '.jpg', quality=82)
    print(f'{name}: {total:.0f}s {os.path.getsize(mp4)//1024}KB')


if __name__ == '__main__':
    for b in sys.argv[1:]:
        build(b)
