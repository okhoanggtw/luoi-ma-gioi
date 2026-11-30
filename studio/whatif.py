#!/usr/bin/env python3
"""
Video hoạt hình "Sẽ ra sao nếu..." vẽ hoàn toàn bằng code (PIL + FFmpeg), không dùng logo/thương hiệu thật.
Chạy: python whatif.py   -> projects/18/out/18_final.mp4 + caption.txt
Mỗi cảnh: lời đọc (Edge TTS, cắt khoảng nghỉ giữa câu) + hàm vẽ từng khung + phụ đề + sound effect.
"""
import math, random, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import lmg
from lmg import W, H, font, tts, probe_duration, run, group_words, write_ass, rel, FONTS, ROOT, make_follow_card

FPS = 24
CODE = 18
SUS = "assets/sfx/shelvis_makes_games-sus-meme-sound-181271.mp3"
BOOM = "assets/sfx/sfx5.mp3"
PUR, PUR2, PUR3 = "#6B3FD4", "#8A5FF0", "#4A2A9E"
YEL, INK = "#FFD23F", "#1E1E24"

# ---------------------------------------------------------------- nhân vật
def monster(d, cx, by, s, label="23:59", mouth=0.5, t=0.0):
    """Quái deadline: cao s px, đáy tại by. mouth 0-1 = độ há miệng."""
    w = s * 0.92; x0, y0 = cx - w / 2, by - s
    for sx in (-1, 1):                                      # sừng
        d.polygon([(cx + sx * w * .32, y0 + s * .08), (cx + sx * w * .47, y0 - s * .16),
                   (cx + sx * w * .16, y0 + s * .04)], fill=YEL)
    d.rounded_rectangle([x0, y0, cx + w / 2, by], s * .2, fill=PUR)
    d.polygon([(x0 + s * .04, y0 + s * .22), (cx, y0 + s * .02), (cx - w * .12, y0 + s * .4)], fill=PUR2)   # mảng sáng low-poly
    d.polygon([(cx + w / 2 - s * .03, by - s * .1), (cx + w * .15, by), (cx + w / 2 - s * .02, by - s * .4)], fill=PUR3)
    for sx in (-1, 1):                                      # mắt
        ex, ey, r = cx + sx * w * .22, y0 + s * .36, s * .09
        d.ellipse([ex - r, ey - r, ex + r, ey + r], fill="white")
        pr = r * .5; px = ex + math.sin(t * 3) * r * .3
        d.ellipse([px - pr, ey - pr, px + pr, ey + pr], fill=INK)
    my, mh = y0 + s * .56, s * (.08 + .3 * mouth)           # miệng + răng
    d.rounded_rectangle([cx - w * .32, my, cx + w * .32, my + mh], s * .03, fill="#2A0F3F")
    n = 6
    for k in range(n):
        tx = cx - w * .32 + (k + .5) * (w * .64 / n); tw = w * .05
        d.polygon([(tx - tw, my), (tx + tw, my), (tx, my + s * .07)], fill="white")
    if label and s > 150:
        f = font("Black", max(24, int(s * .13)))
        tw = d.textlength(label, font=f)
        d.text((cx - tw / 2, y0 + s * .11), label, font=f, fill=YEL, stroke_width=max(2, int(s * .008)), stroke_fill=INK)

def student(d, x, y, s, t=0.0, run_=False, skin="#F5C9A0", shirt="#2E86DE"):
    """Sinh viên đứng tại chân (x, y), cao s px."""
    swing = math.sin(t * 16) * s * .13 if run_ else 0
    d.line([(x - s * .06, y - s * .34), (x - s * .08 + swing, y)], fill=INK, width=int(s * .08))
    d.line([(x + s * .06, y - s * .34), (x + s * .08 - swing, y)], fill=INK, width=int(s * .08))
    d.rounded_rectangle([x - s * .17, y - s * .72, x + s * .17, y - s * .3], s * .06, fill=shirt)
    r = s * .15; hy = y - s * .86
    d.ellipse([x - r, hy - r, x + r, hy + r], fill=skin)
    d.pieslice([x - r * 1.1, hy - r * 1.15, x + r * 1.1, hy + r * .6], 180, 360, fill=INK)

def laptop(d, x, y, s, filename=None):
    d.polygon([(x - s, y), (x + s, y), (x + s * 1.15, y + s * .12), (x - s * 1.15, y + s * .12)], fill="#9AA5B1")
    d.rounded_rectangle([x - s * .92, y - s * 1.15, x + s * .92, y], s * .05, fill="#2C3440")
    d.rectangle([x - s * .84, y - s * 1.07, x + s * .84, y - s * .08], fill="white")
    if filename:
        f = font("Bold", int(s * .11))
        d.text((x - s * .8, y - s * 1.03), filename, font=f, fill="#555")

# ---------------------------------------------------------------- nền
def room(night=False):
    im = Image.new("RGB", (W, H), "#2B2F4A" if night else "#F4DDB5"); d = ImageDraw.Draw(im)
    d.rectangle([0, 1320, W, H], fill="#3A3350" if night else "#C98F5A")
    d.polygon([(0, 1320), (W, 1320), (W, 1340), (0, 1380)], fill="#2C2740" if night else "#B47C4A")
    d.rounded_rectangle([640, 420, 980, 800], 16, fill="#10142E" if night else "#9ED8F5", outline="#EDEDED", width=14)
    d.line([(810, 420), (810, 800)], fill="#EDEDED", width=10); d.line([(640, 610), (980, 610)], fill="#EDEDED", width=10)
    if night:
        d.ellipse([870, 470, 940, 540], fill="#FFF3B0")
    return im

def street(night=False):
    im = Image.new("RGB", (W, H), "#1B2145" if night else "#8FD3F4"); d = ImageDraw.Draw(im)
    rnd = random.Random(4)
    x = -40
    while x < W:
        w, h = rnd.randint(120, 220), rnd.randint(420, 900)
        c = rnd.choice(["#36406E", "#2C3560", "#3F4A80"] if night else ["#7C8DB5", "#9FB1CF", "#6F7FA5"])
        d.rectangle([x, 1180 - h, x + w, 1180], fill=c)
        for wy in range(1180 - h + 30, 1160, 70):
            for wx in range(x + 20, x + w - 30, 60):
                d.rectangle([wx, wy, wx + 28, wy + 36], fill="#FFE27A" if rnd.random() < .6 else "#55608F")
        x += w + 8
    d.rectangle([0, 1180, W, H], fill="#3B3F4C")
    d.rectangle([0, 1180, W, 1210], fill="#8E97A6")
    return im

# ---------------------------------------------------------------- cảnh: f(im, d, t, dur)
def label(d, text, y, size=64, fill=INK, bg=None):
    f = font("Black", size); tw = d.textlength(text, font=f)
    if bg:
        d.rounded_rectangle([(W - tw) / 2 - 30, y - 16, (W + tw) / 2 + 30, y + size + 24], 24, fill=bg)
    d.text(((W - tw) / 2, y), text, font=f, fill=fill)

def s_hook(im, d, t, dur):
    p = min(1, t / max(.1, dur)); s = 500 + 1250 * p ** 1.5
    monster(d, W / 2, 1500 + s * .28, s, mouth=.2 + .8 * p, t=t)

def s_day1(im, d, t, dur):
    d.rounded_rectangle([60, 1120, 620, 1290], 30, fill="#E86A6A")
    d.rounded_rectangle([70, 1090, 260, 1170], 24, fill="white")
    student(d, 340, 1130, 0, t)                              # (nằm: vẽ tay dưới đây)
    d.rounded_rectangle([200, 1060, 560, 1150], 40, fill="#2E86DE")
    d.ellipse([130, 1030, 240, 1140], fill="#F5C9A0")
    d.pieslice([122, 1022, 248, 1110], 180, 360, fill=INK)
    d.rounded_rectangle([250, 960, 330, 1060], 10, fill=INK)  # điện thoại
    monster(d, 880, 1330 + math.sin(t * 2) * 4, 170, label="", mouth=.1, t=t)
    label(d, "NGÀY 1", 260, 84, INK, YEL)
    if t > dur * .35:
        label(d, '"Còn tận 3 tuần, lo gì!"', 560, 54, "white", INK)

def s_grow(im, d, t, dur):
    p = min(1, t / dur); step = min(3, int(p * 4)); hs = [240, 420, 640, 900]
    k = (p * 4) % 1; pop = 1 + .12 * max(0, 1 - k * 5)
    student(d, 260, 1340, 420, t)
    monster(d, 760, 1370, hs[step] * pop, mouth=.25, t=t)
    label(d, ["CÒN 20 NGÀY", "CÒN 12 NGÀY", "CÒN 5 NGÀY", "CÒN 2 NGÀY"][step], 230, 76, INK, YEL)
    d.rounded_rectangle([120, 400, 960, 470], 30, outline=INK, width=8, fill="white")
    d.rounded_rectangle([130, 410, 130 + 820 * min(1, .25 + p * .75), 460], 24, fill="#E85D5D")
    label(d, 'Mức "mai làm"', 490, 44, INK)

def s_clean(im, d, t, dur):
    x = 300 + math.sin(t * 2.5) * 90
    monster(d, 800, 1380, 950 + math.sin(t * 5) * 22, mouth=.35, t=t)
    student(d, x, 1380, 430, t, run_=True)
    d.line([(x + 60, 1190), (x + 130 + math.sin(t * 9) * 30, 1370)], fill="#8B5A2B", width=16)   # chổi
    d.polygon([(x + 95 + math.sin(t * 9) * 30, 1360), (x + 165 + math.sin(t * 9) * 30, 1360),
               (x + 190 + math.sin(t * 9) * 30, 1400), (x + 80 + math.sin(t * 9) * 30, 1400)], fill=YEL)
    label(d, "CÒN 7 NGÀY", 230, 76, INK, YEL)
    if t > dur * .45:
        label(d, "Dọn phòng cuốn thật!", 370, 58, "white", INK)

def s_night(im, d, t, dur):
    p = min(1, t / dur)
    monster(d, W / 2, 1500, 1050 + 500 * p, mouth=.45, t=t)
    laptop(d, W / 2, 1530, 330, "Baocao_final_final_v7")
    student(d, W / 2, 1810, 300, t)
    label(d, "ĐÊM CUỐI", 170, 76, INK, YEL)

def s_chase(im, d, t, dur):
    off = int(t * 900) % 240
    for x in range(-240, W + 240, 240):
        d.rectangle([x - off, 1520, x - off + 130, 1544], fill="#F2E7B5")
    monster(d, 300 + math.sin(t * 3) * 40, 1720 + abs(math.sin(t * 9)) * -40, 880, mouth=.8, t=t)
    x = 800; y = 1720 - abs(math.sin(t * 9)) * 26
    student(d, x, y, 470, t, run_=True)
    laptop(d, x + 110, y - 250, 62)
    p = min(1, t / dur); clock = "23:00" if p < .4 else ("23:30" if p < .8 else "23:45")
    pages = 3 if p < .4 else (8 if p < .8 else 12)
    label(d, clock, 230, 110, "#FF5A5A", "white")
    label(d, f"{pages} trang", 400, 64, INK, YEL)

def s_submit(im, d, t, dur):
    im.paste("#111425", [0, 0, W, H])
    p = min(1, t / dur); r = int(330 + 50 * p)
    d.ellipse([W / 2 - 900, -700 - 200 * (1 - p), W / 2 + 900, 300 + 240 * p], fill=PUR3)     # miệng quái phủ từ trên
    for k in range(9):
        tx = 40 + k * 125; d.polygon([(tx - 50, 240 + 220 * p), (tx + 50, 240 + 220 * p), (tx, 370 + 240 * p)], fill="white")
    d.rounded_rectangle([110, 760, 970, 1320], 30, fill="white")
    label(d, "23:59", 800, 110, "#E03131")
    a = t * 300
    d.arc([W / 2 - 90, 980, W / 2 + 90, 1160], a, a + 280, fill="#2E86DE", width=20)
    label(d, "Đang nộp...", 1190, 56, INK)

CONFETTI = [(random.random() * W, random.random() * 500, random.choice(["#FF5A5A", YEL, "#2ED573", "#2E86DE", "#FF7ED4"]),
             random.uniform(300, 800)) for _ in range(120)]

def s_done(im, d, t, dur):
    for x, y0, c, v in CONFETTI:
        y = (y0 + v * t) % H
        d.rectangle([x, y, x + 22, y + 32], fill=c)
    d.rounded_rectangle([110, 330, 970, 660], 30, fill="white")
    label(d, "NỘP THÀNH CÔNG!", 420, 72, "#1F9D55")
    d.rounded_rectangle([200, 1170, 840, 1300], 50, fill="#2E86DE")
    d.ellipse([110, 1150, 260, 1300], fill="#F5C9A0")
    d.pieslice([100, 1140, 270, 1250], 180, 360, fill=INK)
    label(d, "Từ nay làm sớm! (thề)", 760, 54, INK, YEL)

def s_end(im, d, t, dur):
    student(d, 300, 1340, 430, t)
    wave = math.sin(t * 6) * 20
    monster(d, 860, 1340 + wave * .2, 190, label="", mouth=.15, t=t)
    label(d, "SÁNG HÔM SAU", 240, 76, INK, YEL)
    if t > dur * .25:
        label(d, "Deadline mới xin chào!", 1040, 52, "white", PUR)

def s_cta(im, d, t, dur):
    card = Image.open(CTA_CARD).convert("RGB")
    im.paste(card, ((W - card.width) // 2, 700))
    monster(d, W / 2, 680, 300, label="", mouth=.2, t=t)

CTA_CARD = None

# ---------------------------------------------------------------- kịch bản
SCENES = [
    ("street", False, s_hook, ["Sẽ ra sao nếu deadline là một con quái vật, và nó đang đuổi theo bạn?"], [(BOOM, 0)], True),
    ("room", False, s_day1, ["Ngày đầu tiên, nó bé tí.", "Bạn nhìn nó và nói: còn tận ba tuần, lo gì."], [], False),
    ("room", False, s_grow, ["Nhưng cứ mỗi lần bạn nói mai làm, nó lại lớn thêm một vòng."], [("assets/sfx/sfx3.mp3", 1.0)], False),
    ("room", False, s_clean, ["Một tuần trước hạn, nó cao bằng cái tủ.", "Còn bạn bỗng thấy dọn phòng thật là cuốn hút."], [(SUS, "end")], False),
    ("room", True, s_night, ["Đêm cuối, nó phá trần nhà.", "Bạn mở máy lên, và file vẫn trắng tinh."], [("assets/sfx/sfx2.mp3", "end")], False),
    ("street", True, s_chase, ["Rồi màn rượt đuổi bắt đầu.", "Mười một giờ, bạn viết được ba trang.", "Mười một giờ rưỡi, thêm năm trang.", "Bạn chưa bao giờ giỏi đến thế."], [], False),
    (None, False, s_submit, ["Hai mươi ba giờ năm mươi chín phút.", "Bấm nộp.", "Và vòng tròn tải quay."], [], False),
    ("room", False, s_done, ["Thành công!", "Con quái nổ tung.", "Bạn thề từ nay sẽ làm sớm."], [("assets/sfx/sfx4.mp3", 0)], True),
    ("room", False, s_end, ["Sáng hôm sau, một con quái bé tí lại ngồi ở góc phòng."], [(BOOM, "end")], False),
    ("cta", False, s_cta, ["Con quái của bạn đang to cỡ nào rồi?", "Bình luận cho mình biết, và follow để xem tập sau nhé."], [], False),
]
CAPTION = ("Deadline của bạn đang to cỡ nào rồi? 😭 (nội dung giả tưởng)\n"
           "#sinhvien #deadline #hoathinh #giaitri #seraosaonu\n")

# ---------------------------------------------------------------- dựng
def voice(i, sentences, wd, cfg):
    """Đọc từng câu, cắt lặng 2 đầu rồi nối -> (wav, groups phụ đề, thời lượng)."""
    wavs, groups, cur = [], [], 0.0
    for k, sent in enumerate(sentences):
        mp3 = wd / f"v{i}_{k}.mp3"; wav = wd / f"v{i}_{k}.wav"
        words = tts(sent, cfg["voice"], cfg["rate"], mp3)
        trim = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                "silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.12")
        run(["ffmpeg", "-y", "-i", mp3.name, "-af", trim, "-ar", "44100", "-ac", "2", wav.name], cwd=wd)
        lead = words[0][0] if words else 0
        groups += [(a - lead + cur, b - lead + cur, txt) for a, b, txt in group_words(words, sent)]
        wavs.append(wav); cur += probe_duration(wav)
    (wd / f"v{i}.txt").write_text("".join(f"file '{w.name}'\n" for w in wavs), encoding="utf-8")
    out = wd / f"v{i}.wav"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", f"v{i}.txt", "-c", "copy", out.name], cwd=wd)
    return out, groups, cur

def render_scene(i, scene, wd, cfg, bgs):
    bg_key, night, fn, sentences, sfx, shake = scene
    wav, groups, vdur = voice(i, sentences, wd, cfg)
    sfx_t = [(ROOT / f, vdur if at == "end" else float(at)) for f, at in sfx]
    dur = max([vdur + .15] + [t + min(1.2, probe_duration(f)) for f, t in sfx_t])
    ass = wd / f"s{i}.ass"
    write_ass(ass, groups, dur, cfg, y_center=1640 if bg_key != "cta" else 1700)
    bg = bgs.get((bg_key, night)) or Image.new("RGB", (W, H), "#FFD23F" if bg_key == "cta" else "#111425")
    ins, fc = ["-i", wav.name], ""
    mix = "[1:a]"
    n = 1
    if sfx_t:
        labels = ["[1:a]"]
        for f, t in sfx_t:
            n += 1; ins += ["-i", str(f)]
            d = int(t * 1000)
            fc += f"[{n}:a]volume=0.65,adelay={d}|{d},aformat=channel_layouts=stereo[s{n}];"
            labels.append(f"[s{n}]")
        fc += "".join(labels) + f"amix=inputs={len(labels)}:duration=longest:normalize=0[a];"
        mix = "[a]"
    else:
        fc += "[1:a]anull[a];"; mix = "[a]"
    fc += f"[0:v]subtitles={ass.name}:fontsdir={rel(FONTS, wd)},format=yuv420p[v]"
    out = wd / f"s{i}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", *ins, "-filter_complex", fc, "-map", "[v]", "-map", mix,
                          "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                          "-c:a", "aac", "-ar", "44100", "-ac", "2", out.name], stdin=subprocess.PIPE, cwd=wd)
    for f in range(int(dur * FPS) + 2):
        t = f / FPS
        im = bg.copy(); d = ImageDraw.Draw(im)
        fn(im, d, t, dur)
        if shake and t < .5:                                 # rung tắt dần đầu cảnh
            k = (1 - t / .5) * 26
            im = im.transform(im.size, Image.AFFINE, (1, 0, math.sin(t * 70) * k, 0, 1, math.cos(t * 55) * k))
        if shake and t < .07:
            im = Image.blend(im, Image.new("RGB", im.size, "white"), .6)
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    if p.returncode:
        raise RuntimeError(f"Lỗi dựng cảnh {i}")
    print(f"   cảnh {i}: {dur:.1f}s")
    return out, dur

def main():
    global CTA_CARD
    cfg = lmg.load_config()
    pdir = lmg.PROJECTS / f"{CODE:02d}"; wd = pdir / "_build"
    pdir.mkdir(exist_ok=True); wd.mkdir(exist_ok=True)
    CTA_CARD = wd / "cta_card.png"
    make_follow_card(CTA_CARD, "Follow để xem tập sau", cfg)
    bgs = {("room", False): room(), ("room", True): room(True), ("street", False): street(), ("street", True): street(True)}
    parts = [render_scene(i, s, wd, cfg, bgs) for i, s in enumerate(SCENES)]
    spec = {"caption": CAPTION, "music": "assets/music/mfcc-funny-comedy-sneaky-music-620907.mp3", "music_volume": 0.12}
    lmg.finish(pdir, CODE, spec, parts, wd, cfg)

if __name__ == "__main__":
    main()
