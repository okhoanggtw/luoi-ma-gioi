#!/usr/bin/env python3
"""
LMG Studio – công cụ tự động dựng video cho kênh "Lười Mà Giỏi".

Quy trình:  quay màn hình -> thả vào projects/<mã>/raw.mp4 -> máy tự:
  1) đọc kịch bản (script.yaml), tạo giọng đọc AI (Edge TTS) + phụ đề theo từng chữ
  2) cắt/tăng tốc đoạn quay cho khớp lời đọc, zoom vào vùng cần xem
  3) ghép layout dọc 9:16: tiêu đề + màn hình + phụ đề + màn CTA có mã số
  4) xuất out/<mã>_final.mp4 + caption.txt
  5) đến giờ post_at: gửi video + caption qua Telegram, bấm nút "Đã đăng" để ghi log

Lệnh:
  python lmg.py render 03        # dựng 1 video
  python lmg.py render all       # dựng mọi project có raw mà chưa có bản final mới nhất
  python lmg.py daemon           # chạy nền: tự dựng + tự nhắc đăng (để máy bật là được)
  python lmg.py new 11           # tạo thư mục + script.yaml mẫu cho video mới
  python lmg.py new 12 thread    # mẫu video đọc Thread (ảnh bài + bình luận trên nền gameplay)
  python lmg.py auto             # TỰ ĐỘNG: Desktop\thread\t1, t2... (ảnh Thread) -> script.yaml + KIEM_TRA.jpg để duyệt
  python lmg.py auto D:\anh\t5   # hoặc chỉ 1 thư mục; thêm --render để dựng luôn không cần duyệt
  python lmg.py render all       # dựng mọi video mới/đã sửa (sau khi duyệt)
  python lmg.py schedule         # hẹn giờ nhắc trên máy tính (Task Scheduler) cho mọi video có post_at
  python lmg.py remind 11        # nhắc ngay: copy caption + mở thư mục video + hộp thông báo
  python lmg.py chatid           # lấy chat_id Telegram (sau khi bấm Start với bot)
  python lmg.py send 11          # gửi ngay video 11 + caption qua Telegram
"""
import asyncio, csv, json, os, re, shutil, subprocess, sys, textwrap, time
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
PROJECTS = ROOT / "projects"
DATA = ROOT / "data"
W, H, FPS = 1080, 1920, 30

# ----------------------------------------------------------------- config
def load_config():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    cfg.setdefault("voice", "vi-VN-NamMinhNeural")
    cfg.setdefault("rate", "+8%")
    cfg.setdefault("brand", {})
    b = cfg["brand"]
    b.setdefault("bg", "#FFD23F"); b.setdefault("ink", "#1E1E24")
    b.setdefault("handle", "@luoimagioi"); b.setdefault("name", "Lười Mà Giỏi")
    return cfg

def font(weight, size):
    return ImageFont.truetype(str(FONTS / f"Inter-{weight}.otf"), size)

def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg lỗi:\n" + " ".join(map(str, cmd)) + "\n" + r.stderr[-2000:])
    return r.stdout

def probe_duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out.strip())

def probe_size(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
               "stream=width,height", "-of", "csv=p=0:s=x", str(path)])
    w, h = out.strip().split("x")
    return int(w), int(h)

# ----------------------------------------------------------------- TTS
async def _tts(text, voice, rate, mp3_path):
    if os.environ.get("LMG_CA_BUNDLE"):          # chỉ dùng khi mạng có proxy riêng (phải đặt trước import)
        import certifi
        certifi.where = lambda: os.environ["LMG_CA_BUNDLE"]
    import edge_tts
    com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(mp3_path, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append((chunk["offset"] / 1e7, (chunk["offset"] + chunk["duration"]) / 1e7, chunk["text"]))
    return words

def tts_in_parts(parts, voice, rate, mp3_path, timeout):
    words = []
    offset = 0.0
    with TemporaryDirectory(dir=mp3_path.parent) as folder:
        work = Path(folder)
        clips = []
        for i, part in enumerate(parts):
            clip = work / f"voice-{i}.mp3"
            timing = tts(part, voice, rate, clip, retries=2, timeout=timeout)
            words.extend((start + offset, end + offset, word) for start, end, word in timing)
            offset += probe_duration(clip)
            clips.append(clip)
        (work / "voices.txt").write_text(
            "".join(f"file '{clip.name}'\n" for clip in clips), encoding="ascii",
        )
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "1", "-i", "voices.txt",
             "-c:a", "libmp3lame", "-q:a", "3", str(mp3_path.resolve())], cwd=work)
    return words


def tts(text, voice, rate, mp3_path, retries=15, *, timeout=None, split_on_no_audio=False):
    """Edge TTS có cache (data/tts_cache): câu đã đọc thì lấy lại, khỏi gọi mạng khi dựng lại."""
    import hashlib
    cache = DATA / "tts_cache"; cache.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(f"{voice}|{rate}|{text}".encode("utf-8")).hexdigest()[:16]
    c_mp3, c_json = cache / f"{key}.mp3", cache / f"{key}.json"
    if c_mp3.exists() and c_json.exists():
        shutil.copyfile(c_mp3, mp3_path)
        return [tuple(w) for w in json.loads(c_json.read_text(encoding="utf-8"))]
    for i in range(retries):
        try:
            from edge_tts.exceptions import NoAudioReceived

            try:
                words = asyncio.run(asyncio.wait_for(_tts(text, voice, rate, mp3_path), timeout))
            except NoAudioReceived as exc:
                if not split_on_no_audio or i + 1 < retries or getattr(exc, "close_code", None) is not None:
                    raise
                text_for_speech = re.sub(r"[,;:]\.{2,}", ",", text)
                parts = [
                    part
                    for sentence in re.split(r"(?<=[.!?;…])\s+", text_for_speech)
                    for part in textwrap.wrap(sentence, width=75, break_long_words=False,
                                              break_on_hyphens=False)
                ]
                if len(parts) < 2:
                    raise
                print("   Đang tạo lại giọng theo từng đoạn.", flush=True)
                words = tts_in_parts(parts, voice, rate, mp3_path, timeout)
            shutil.copyfile(mp3_path, c_mp3)
            c_json.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
            return words
        except Exception as e:  # mạng chập chờn
            if i == retries - 1:
                raise
            print(f"   TTS lỗi ({type(e).__name__}), thử lại...", flush=True)
            time.sleep(min(25, 4 * (i + 1)))   # Edge TTS hay trả NoAudioReceived khi gọi dày, đợi lâu dần

def prefetch_tts(sentences, cfg, tmp, minutes=40):
    """Edge TTS đôi lúc lỗi ngẫu nhiên từng câu: quét vòng qua các câu còn thiếu thay vì đợi một câu."""
    miss, t0, r = list(sentences), time.time(), 0
    while miss and time.time() - t0 < minutes * 60:
        left = []
        for s in miss:
            try:
                tts(s, cfg["voice"], cfg["rate"], tmp, retries=1)
            except OSError:
                raise                     # lỗi đường dẫn/ổ đĩa: thử lại cũng vô ích
            except Exception:
                left.append(s)
            time.sleep(2)
        r += 1; miss = left
        print(f"   Tải giọng đọc: vòng {r}, còn thiếu {len(miss)} câu", flush=True)
    if miss:
        raise RuntimeError(f"Còn {len(miss)} câu chưa tải được giọng đọc, chạy lại lệnh sau ít phút")

# ----------------------------------------------------------------- subtitles (ASS)
def group_words(words, text, max_chars=20, replace=None):
    """Gom từ thành cụm phụ đề ngắn, ngắt ở dấu câu. Gắn lại dấu câu từ văn bản gốc."""
    tokens = text.split()
    if len(tokens) == len(words):                 # khớp 1-1 -> lấy chữ gốc (có dấu câu)
        words = [(a, b, tok) for (a, b, _), tok in zip(words, tokens)]
    groups, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        joined = " ".join(x[2] for x in cur)
        punct = re.search(r"[.,!?:;]$", w[2])
        left = len(words) - k - 1
        if punct or (len(joined) >= max_chars and left != 1):   # tránh để sót 1 chữ lẻ cuối câu
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    out = []
    for g in groups:
        txt = re.sub(r"[.,!?:;]+$", "", " ".join(x[2] for x in g))
        for a, b in (replace or {}).items():
            txt = re.sub(re.escape(a), b, txt, flags=re.I)
        out.append((g[0][0], g[-1][1], txt))
    return out

def make_key_badge(path, keys):
    f = font("Black", 84)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    tw = int(tmp.textlength(keys, font=f))
    im = Image.new("RGBA", (tw + 120, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 14, tw + 120, 170], 36, fill=(0, 0, 0, 255))        # bóng phím
    d.rounded_rectangle([0, 0, tw + 120, 152], 36, fill="#FFFFFF", outline="#1E1E24", width=8)
    d.text((60, 24), keys, font=f, fill="#1E1E24")
    im.save(path)
    return im.size

def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def write_ass(path, groups, total, cfg, y_center):
    ink = cfg["brand"]["ink"].lstrip("#")
    ass_ink = f"&H00{ink[4:6]}{ink[2:4]}{ink[0:2]}"
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Inter ExtraBold,82,&H00FFFFFF,&H00FFFFFF,{ass_ink},&H64000000,0,0,0,0,100,100,0,0,1,9,0,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for i, (a, b, txt) in enumerate(groups):
        end = groups[i + 1][0] if i + 1 < len(groups) else total
        # hiệu ứng "pop": phóng 115% -> 100% trong 120ms
        fx = r"{\pos(%d,%d)\fscx115\fscy115\t(0,120,\fscx100\fscy100)}" % (W // 2, y_center)
        lines.append(f"Dialogue: 0,{ass_time(a)},{ass_time(end)},Sub,,0,0,0,,{fx}{txt.upper()}")
    Path(path).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")

# ----------------------------------------------------------------- static layers (PIL)
def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

def circle_avatar(size):
    av = Image.open(ASSETS / "avatar.png").convert("RGBA").resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).ellipse((0, 0, size - 1, size - 1), fill=255)
    av.putalpha(m)
    return av

def make_background(path, headline, panel, cfg):
    """Nền tĩnh: thanh thương hiệu + tiêu đề + khung màn hình (panel = x,y,w,h)."""
    b = cfg["brand"]
    im = Image.new("RGB", (W, H), b["bg"])
    d = ImageDraw.Draw(im)
    av = circle_avatar(110)
    im.paste(av, (50, 70), av)
    d.text((180, 82), b["name"], font=font("ExtraBold", 44), fill=b["ink"])
    d.text((180, 136), b["handle"], font=font("SemiBold", 32), fill=b["ink"])
    f = font("Black", 76)
    lines = wrap(d, headline.upper(), f, W - 120)[:3]
    y = 230
    for ln in lines:
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y), ln, font=f, fill=b["ink"])
        y += 92
    x, py, pw, ph = panel
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([x + 10, py + 16, x + pw + 10, py + ph + 16], 34, fill=(0, 0, 0, 70))
    im.paste(shadow.filter(ImageFilter.GaussianBlur(14)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(14)))
    d.rounded_rectangle([x - 12, py - 12, x + pw + 12, py + ph + 12], 40, fill=b["ink"])
    im.save(path)

def make_panel_mask(path, pw, ph, r=28):
    m = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, ph - 1], r, fill=255)
    m.save(path)

def make_cta_card(path, code, product_line, cfg):
    b = cfg["brand"]
    im = Image.new("RGB", (W, H), b["bg"])
    d = ImageDraw.Draw(im)
    av = circle_avatar(420)
    im.paste(av, ((W - 420) // 2, 250), av)
    def center(text, fnt, y, fill=b["ink"]):
        tw = d.textlength(text, font=fnt)
        d.text(((W - tw) / 2, y), text, font=fnt, fill=fill)
    center("LINK Ở BIO", font("Black", 96), 760)
    d.rounded_rectangle([150, 900, W - 150, 1180], 50, fill=b["ink"])
    center(f"MÃ SỐ {code:02d}", font("Black", 150), 950, fill=b["bg"])
    y = 1260
    for ln in wrap(d, product_line, font("Bold", 52), W - 200)[:2]:
        center(ln, font("Bold", 52), y); y += 70
    center(b["handle"], font("SemiBold", 46), 1640)
    im.save(path)

# ----------------------------------------------------------------- render
def plan_panel(crop_w, crop_h):
    """Đặt khung màn hình giữa vùng tiêu đề và phụ đề, giữ tỉ lệ vùng crop."""
    max_w, max_h, top = 1000, 900, 520
    scale = min(max_w / crop_w, max_h / crop_h)
    pw, ph = int(crop_w * scale) // 2 * 2, int(crop_h * scale) // 2 * 2
    return ((W - pw) // 2, top + (max_h - ph) // 2, pw, ph)

def render_scene(i, sc, raw, raw_wh, wd, cfg, headline):
    """sc: dict(text, clip=(a,b), zoom=(x,y,w,h) tỉ lệ 0-1). Trả về path mp4 của cảnh."""
    mp3 = wd / f"s{i:02d}.mp3"
    words = tts(sc["text"], cfg["voice"], cfg["rate"], mp3)
    dur = probe_duration(mp3) + 0.25
    img = sc.get("image_path")        # cảnh dùng ảnh tĩnh (ảnh sản phẩm) thay cho đoạn quay
    zx, zy, zw, zh = sc.get("zoom") or ((0, 0, 1, 1) if img else (cfg.get("default_zoom") or (0, 0, 1, 1)))
    rw, rh = Image.open(img).size if img else raw_wh
    cw, ch = int(rw * zw) // 2 * 2, int(rh * zh) // 2 * 2
    cx, cy = int(rw * zx), int(rh * zy)
    panel = plan_panel(cw, ch)
    bg = wd / f"bg{i:02d}.png"; mask = wd / f"mask{i:02d}.png"
    make_background(bg, headline, panel, cfg)
    make_panel_mask(mask, panel[2], panel[3])
    groups = group_words(words, sc["text"], replace=cfg.get("display_replace"))
    ass = wd / f"s{i:02d}.ass"
    write_ass(ass, groups, dur, cfg, y_center=1620)

    if img:
        src_in = ["-loop", "1", "-framerate", str(FPS), "-i", str(Path(img).resolve())]
        src_fc = ""
    else:
        a, b = sc["clip"]
        seg = max(0.1, b - a)
        speed = seg / dur
        if speed > 4:                 # đoạn quay quá dài so với lời: tua 4x, cắt bớt
            speed = 4.0; b = a + 4 * dur
        speed = max(speed, 0.5)       # quá ngắn: chậm tối đa 0.5x rồi đứng hình cảnh cuối
        src_in = ["-i", str(raw)]
        src_fc = f"trim=start={a:.3f}:end={b:.3f},setpts=(PTS-STARTPTS)/{speed:.4f},"
    x, y, pw, ph = panel
    extra_in, badge_fc = [], ""
    if sc.get("keys"):                # nút phím tắt nảy lên ở mép dưới khung màn hình
        kb = wd / f"key{i:02d}.png"; kw, kh = make_key_badge(kb, sc["keys"])
        extra_in = ["-loop", "1", "-i", kb.name]
        t0 = sc.get("keys_at", 0.35) * dur
        badge_fc = (f"[4:v]format=rgba[kb];[base][kb]overlay=x={(W - kw) // 2}:"
                    f"y='{y + ph - kh // 2}+max(0,60*(1-(t-{t0:.2f})/0.15))':enable='gte(t,{t0:.2f})'[base2];")
    base_out = "[base]" if badge_fc else "[base2]"
    fc = (f"[1:v]{src_fc}"
          f"crop={cw}:{ch}:{cx}:{cy},scale={pw}:{ph}:flags=lanczos,fps={FPS},"
          f"tpad=stop_mode=clone:stop_duration=60,format=rgba[scr];"
          f"[2:v]format=gray[m];[scr][m]alphamerge[scrm];"
          f"[0:v][scrm]overlay={x}:{y}:shortest=0{base_out};"
          f"{badge_fc}"
          f"[base2]subtitles={ass.name}:fontsdir={rel(FONTS, wd)},format=yuv420p[v]")
    out = wd / f"s{i:02d}.mp4"
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", bg.name, *src_in,
         "-loop", "1", "-i", mask.name, "-i", mp3.name, *extra_in, "-filter_complex", fc,
         "-map", "[v]", "-map", "3:a", "-t", f"{dur:.3f}", "-r", str(FPS),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", "-af", "apad", out.name], cwd=wd)
    return out, dur

def render_cta(code, text, product_line, wd, cfg):
    mp3 = wd / "cta.mp3"
    words = tts(text, cfg["voice"], cfg["rate"], mp3)
    dur = probe_duration(mp3) + 0.9
    card = wd / "cta.png"
    make_cta_card(card, code, product_line, cfg)
    out = wd / "cta.mp4"
    # zoom nhẹ 100% -> 104% cho màn CTA đỡ tĩnh
    fc = (f"[0:v]scale={W*2}:{H*2},zoompan=z='min(1+on/{int(dur*FPS)}*0.04,1.04)':"
          f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},format=yuv420p[v]")
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", card.name, "-i", mp3.name,
         "-filter_complex", fc, "-map", "[v]", "-map", "1:a", "-t", f"{dur:.3f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", "-af", "apad", out.name], cwd=wd)
    return out, dur

# ----------------------------------------------------------------- chế độ "thread"
# Ảnh chụp bài Thread + bình luận (tự làm mờ tên/avatar) nổi giữa nền gameplay tự quay chạy liên tục.
def speakable(text, cfg):
    """Teencode -> chữ đầy đủ cho TTS đọc đúng (ko -> không, dc -> được, 10tr -> 10 triệu...)."""
    text = re.sub(r"(\d+)\s?(tr|củ)\b", r"\1 triệu", text, flags=re.I)
    text = re.sub(r"(\d+)\s?k\b", r"\1 nghìn", text, flags=re.I)
    for a, b in (cfg.get("speak_replace") or {}).items():
        text = re.sub(rf"(?<!\w){re.escape(a)}(?!\w)", b, text, flags=re.I)
    return text

def anonymize(src, dst, regions, top=0):
    """Làm mờ vùng tên + avatar. regions: 'auto' | 'none' | [[x, y, rộng, cao], ...] tỉ lệ 0-1.
    auto = dải trên cùng (hàng avatar + tên), cao ~15% chiều rộng ảnh, phủ 80% bề ngang.
    top = blur_top trong script.yaml: làm mờ thêm dải trên cùng cao bằng tỉ lệ này (sửa tay khi còn lộ tên)."""
    im = Image.open(src).convert("RGB"); w, h = im.size
    if regions in (None, "auto"):
        regions = [[0, 0, 0.8, min(1, 0.15 * w / h)]]
    elif regions == "none":
        regions = []
    regions = list(regions) + ([[0, 0, 1, float(top)]] if top else [])
    for x, y, rw, rh in regions:
        box = (int(w * x), int(h * y), int(w * (x + rw)), int(h * (y + rh)))
        bw, bh = max(1, box[2] - box[0]), max(1, box[3] - box[1])
        part = im.crop(box).resize((max(1, bw // 20), max(1, bh // 20)), Image.BILINEAR)
        im.paste(part.resize((bw, bh), Image.NEAREST).filter(ImageFilter.GaussianBlur(6)), box[:2])
    im.save(dst)

def make_card_overlay(path, img_path, max_w=960, max_h=1300):
    """Khung hình trong suốt 1080x1920: ảnh bo góc + bóng đổ, đặt giữa màn hình."""
    card = Image.open(img_path).convert("RGBA")
    s = min(max_w / card.width, max_h / card.height)
    card = card.resize((int(card.width * s), int(card.height * s)), Image.LANCZOS)
    m = Image.new("L", card.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, card.width - 1, card.height - 1], 30, fill=255)
    card.putalpha(m)
    x, y = (W - card.width) // 2, int(H * 0.46 - card.height / 2)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x + 6, y + 14, x + card.width + 6, y + card.height + 14], 34, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    im.alpha_composite(card, (x, y))
    im.save(path)
    return y + card.height

def make_follow_card(path, text, cfg):
    """Thẻ cuối video thread: avatar + tên kênh + lời mời follow (cùng kiểu thẻ bài)."""
    b = cfg["brand"]
    im = Image.new("RGB", (900, 560), "#FFFFFF")
    d = ImageDraw.Draw(im)
    av = circle_avatar(200)
    im.paste(av, (350, 50), av)
    for ln, f, y in ((b["name"], font("Black", 64), 280), (b["handle"], font("SemiBold", 40), 360)):
        d.text(((900 - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=b["ink"])
    f = font("ExtraBold", 40)
    tw = d.textlength(text, font=f)
    d.rounded_rectangle([(900 - tw) / 2 - 50, 440, (900 + tw) / 2 + 50, 520], 40, fill=b["ink"])   # nút giãn theo chữ
    d.text(((900 - tw) / 2, 456), text, font=f, fill="#FFFFFF")
    im.save(path)

def find_gameplay(pdir, spec, cfg):
    """gameplay: file trong project, hoặc file/thư mục ở config (thư mục -> chọn file theo mã video)."""
    cands = [pdir / spec["gameplay"]] if spec.get("gameplay") else []
    for p in cands + [ROOT / cfg.get("gameplay", "assets/gameplay")]:
        if p.is_file():
            return p
        if p.is_dir():
            vids = sorted(f for f in p.iterdir() if f.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"))
            if vids:
                return vids[int(spec["code"]) % len(vids)]
    raise FileNotFoundError("Chưa có gameplay: bỏ video tự quay vào assets/gameplay/ hoặc ghi gameplay: trong script.yaml")

def make_title_overlay(path, text, cfg):
    """Chữ hook to, vàng viền đen, nằm phía trên ảnh (khung trong suốt 1080x1920)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font("Black", 92)
    y = 250
    for ln in wrap(d, text.upper(), f, W - 120)[:3]:
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y), ln, font=f, fill=cfg["brand"]["bg"], stroke_width=12, stroke_fill="#000000")
        y += 112
    im.save(path)

# nảy vào: 75% -> 108% (0.12s) -> 100% (0.22s)
POP = "if(lt(t,0.12),0.75+0.33*t/0.12,if(lt(t,0.22),1.08-0.08*(t-0.12)/0.1,1))"

def render_thread_scene(i, sc, gameplay, offset, wd, cfg, pop, subtitles):
    """Một ảnh + lời đọc trên nền gameplay, gameplay chạy tiếp từ giây offset.
    sc tùy chọn: title (chữ to), sfx (file âm thanh), sfx_at (giây | end), sfx_vol, fx: [shake, flash]."""
    mp3 = wd / f"s{i:02d}.mp3"
    spoken = speakable(sc["text"], cfg)
    narrator = cfg.get("thread_tts", tts)
    words = narrator(spoken, cfg["voice"], cfg["rate"], mp3)
    if not subtitles:                  # Rút khoảng nghỉ giữa câu để giữ nhịp
        tight = wd / f"s{i:02d}t.mp3"
        run(["ffmpeg", "-y", "-i", mp3.name, "-af",
             "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05:"
             "stop_periods=-1:stop_duration=0.3:stop_threshold=-45dB:stop_silence=0.25",
             tight.name], cwd=wd)
        mp3 = tight
    voice_at = float(sc.get("voice_at", 0))
    voice_end = voice_at + probe_duration(mp3)
    dur = voice_end + (0.35 if subtitles else 0.1)
    ov = wd / f"card{i:02d}.png"
    card_bottom = make_card_overlay(ov, sc["image_path"])
    ins = ["-stream_loop", "-1", "-ss", f"{offset:.3f}", "-i", str(gameplay.resolve()),
           "-loop", "1", "-framerate", str(FPS), "-i", ov.name, "-i", mp3.name]
    nxt = 3
    scale = f",scale=w='iw*({POP})':h='ih*({POP})':eval=frame" if pop else ""
    fc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1[g];"
          f"[1:v]format=rgba{scale}[c];[g][c]overlay=x='(W-w)/2':y='H*0.46-h*0.46'[b0];")
    last = "b0"
    if sc.get("title"):
        tp = wd / f"title{i:02d}.png"; make_title_overlay(tp, sc["title"], cfg)
        ins += ["-loop", "1", "-framerate", str(FPS), "-i", tp.name]
        fc += (f"[{nxt}:v]format=rgba,scale=w='iw*({POP})':h='ih*({POP})':eval=frame[tt];"
               f"[{last}][tt]overlay=x='(W-w)/2':y='300-h*0.16'[b1];")
        last, nxt = "b1", nxt + 1
    fx = sc.get("fx") or []
    ts = voice_end + 0.05 if sc.get("sfx_at") == "end" else float(sc.get("sfx_at", 0))   # end = ngay sau câu chốt
    if "flash" in fx:
        fc += f"[{last}]drawbox=x=0:y=0:w=iw:h=ih:color=white@0.55:t=fill:enable='between(t,{ts},{ts + 0.08})'[b2];"
        last = "b2"
    if "shake" in fx:                  # rung tắt dần 0.6s quanh thời điểm sfx
        k = f"exp(-(t-{ts})*6)*between(t,{ts},{ts + 0.6})"
        fc += (f"[{last}]crop={W - 48}:{H - 48}:x='24+22*sin((t-{ts})*80)*{k}':y='24+22*cos((t-{ts})*65)*{k}',"
               f"scale={W}:{H}[b3];")
        last = "b3"
    if subtitles:
        ass = wd / f"s{i:02d}.ass"
        write_ass(ass, group_words(words, spoken), dur, cfg, y_center=min(H - 160, card_bottom + 150))
        fc += f"[{last}]subtitles={ass.name}:fontsdir={rel(FONTS, wd)}[b4];"
        last = "b4"
    fc += f"[{last}]format=yuv420p[v];"
    vd = int(voice_at * 1000)
    if sc.get("sfx"):
        sfx = Path(sc["sfx"]) if Path(sc["sfx"]).is_absolute() else ROOT / sc["sfx"]
        ins += ["-i", str(sfx.resolve())]
        dur = max(dur, ts + probe_duration(sfx) + 0.1)
        sd = int(ts * 1000)
        fc += (f"[2:a]adelay={vd}|{vd},aformat=channel_layouts=stereo[va];"
               f"[{nxt}:a]volume={sc.get('sfx_vol', 0.7)},adelay={sd}|{sd},aformat=channel_layouts=stereo[sa];"
               f"[va][sa]amix=inputs=2:duration=longest:normalize=0,apad[a]")
    else:
        fc += f"[2:a]adelay={vd}|{vd},apad[a]"
    out = wd / f"s{i:02d}.mp4"
    run(["ffmpeg", "-y", *ins, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
         "-t", f"{dur:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", out.name], cwd=wd)
    return out, dur

def apply_tone(spec):
    """tone: calm -> video chữa lành/tâm sự: bỏ âm meme + rung/chớp, nhạc nhẹ trong assets/music/calm, nhỏ hơn."""
    if spec.get("tone") != "calm":
        return spec
    spec = {**spec, "hook_fx": [], "scenes": [{k: v for k, v in s.items() if k not in ("sfx", "sfx_at", "fx")}
                                             for s in spec["scenes"]]}
    spec.pop("hook_sfx", None)
    calm = sorted((ASSETS / "music" / "calm").glob("*.mp3"))
    if calm and "calm/" not in str(spec.get("music", "")):
        spec["music"] = str(calm[int(spec["code"]) % len(calm)].relative_to(ROOT)).replace("\\", "/")
    spec.setdefault("music_volume", 0.045)
    return spec

def render_thread(pdir, spec, cfg, wd):
    cfg = {**cfg, "speak_replace": {**(cfg.get("speak_replace") or {}), **(spec.get("speak_replace") or {})}}
    gameplay = find_gameplay(pdir, spec, cfg)
    g_dur = probe_duration(gameplay)
    scenes = [dict(s) for s in spec["scenes"]]
    for k, s_ in enumerate(scenes):
        src = s_["image_path"]
        s_["image_path"] = str(wd / f"an{k:02d}.png")
        anonymize(src, s_["image_path"], s_.get("blur", spec.get("blur", "auto")), s_.get("blur_top", 0))
    if spec.get("hook"):              # hook đọc trên ảnh bài đầu tiên: chữ to + sfx + chớp + rung
        hook = {"text": spec["hook"], "image_path": scenes[0]["image_path"],
                "title": spec.get("hook_title", spec["hook"]), "fx": spec.get("hook_fx", ["flash", "shake"])}
        if spec.get("hook_sfx"):
            hook.update(sfx=spec["hook_sfx"], sfx_at=spec.get("hook_sfx_at", 0), voice_at=spec.get("hook_voice_at", 0.25))
        scenes.insert(0, hook)
    if spec.get("cta") and not spec.get("product_line"):     # không có SP: thẻ mời follow
        make_follow_card(wd / "follow.png", spec.get("follow_text", "Follow để xem tiếp"), cfg)
        scenes.append({"text": spec["cta"], "image_path": str(wd / "follow.png")})
    # mỗi video lấy 1 đoạn khác nhau của cùng file gameplay dài
    offset = float(spec.get("gameplay_start", (int(spec["code"]) * 47) % max(1, int(g_dur - 60))))
    parts, prev = [], None
    for i, sc in enumerate(scenes):
        print(f"   cảnh {i}/{len(scenes) - 1}: {sc['text'][:50]}")
        out, dur = render_thread_scene(i, sc, gameplay, offset % g_dur, wd, cfg,
                                       pop=sc["image_path"] != prev, subtitles=spec.get("subtitles", False))
        parts.append((out, dur)); offset += dur; prev = sc["image_path"]
    if spec.get("cta") and spec.get("product_line"):
        print("   màn CTA")
        parts.append(render_cta(int(spec["code"]), spec["cta"], spec["product_line"], wd, cfg))
    return parts

# ----------------------------------------------------------------- tự động: thư mục ảnh Thread -> video
# Không cần Claude: OCR (Tesseract) đọc chữ + tìm dòng tên để làm mờ, tự viết script.yaml rồi dựng.
NAME_ROW = re.compile(r"^\W*\w*[._\d]\w*[\w.]*(\s|$)")      # tên tài khoản: có . _ hoặc số, vd lee.thuongg26
JUNK = re.compile(r"\S*ranslat\w*|\S*ranslet\w*|\S*ranslar\w*|\b(Dịch|Xem bản dịch|Trả lời|Reply)\b", re.I)
NAME_TOKEN = re.compile(r"(^|\s)\W*[^\W\d_]+\w*[._]\w+|(^|\s)[^\W\d_]{3,}\d+\b|\b\d{1,2}(h|m|d|w|ngày|giờ)\b"
                        r"|\b\d{1,2}/\d{1,2}(/\d{2,4})?\b", re.I)    # lee.thuongg26 · rapunzell_ng9 · 14h · 05/02/26
ICON_TOKEN = re.compile(r"^[OoQqCcƠơÔôDGgSsPpn0-9©®@Ø.,:;)(]{1,5}$")   # icon tim/bình luận/chia sẻ bị đọc thành chữ

def tesseract_bin(cfg):
    for p in (cfg.get("tesseract"), shutil.which("tesseract"), r"C:\Program Files\Tesseract-OCR\tesseract.exe"):
        if p and Path(p).exists():
            return str(p)
    raise FileNotFoundError("Chưa cài Tesseract: winget install UB-Mannheim.TesseractOCR")

def ocr_lines(img_path, cfg, wd):
    """Trả về [(text, x0, y0, x1, y1)] theo thứ tự đọc, toạ độ theo ảnh gốc. Ảnh nền tối thì đảo màu, phóng 2x.
    Bỏ dòng có độ tin cậy trung bình < 60 (avatar, icon, dòng số tim/bình luận bị đọc thành chữ rác)."""
    from PIL import ImageOps, ImageStat
    im = Image.open(img_path).convert("L")
    if ImageStat.Stat(im).mean[0] < 110:
        im = ImageOps.invert(im)
    tmp = wd / f"ocr_{Path(img_path).stem}.png"
    im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(tmp)
    out = subprocess.run([tesseract_bin(cfg), str(tmp), "stdout", "-l", "vie", "--tessdata-dir",
                          str(ASSETS / "tessdata"), "--psm", "6", "-c", "tessedit_create_tsv=1"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    lines = {}
    for row in out.splitlines()[1:]:
        c = row.split("\t")
        if len(c) < 12 or not c[11].strip():
            continue
        key = (c[2], c[3], c[4])                       # block, par, line
        x, y, w, h = (int(v) // 2 for v in c[6:10])
        lines.setdefault(key, []).append((c[11], x, y, x + w, y + h, float(c[10])))
    result = []
    for words in lines.values():
        if len(words) > 1:
            first, second = words[:2]
            gap = second[1] - first[3]
            if (not any(ch.isalnum() for ch in first[0]) or
                    (gap > second[4] - second[2] and re.fullmatch(r"[A-Za-z]\d", first[0]))):
                words = words[1:]
        if sum(w[5] for w in words) / len(words) >= 60:
            result.append((" ".join(w[0] for w in words), min(w[1] for w in words),
                           min(w[2] for w in words), max(w[3] for w in words), max(w[4] for w in words)))
    return result

def is_text_line(t):
    letters = sum(ch.isalpha() for ch in t)
    return letters >= 2 and letters / max(1, len(t.replace(" ", ""))) > 0.6

def clean_line(t):
    t = JUNK.sub("", t)
    t = re.sub(r"^[^\wÀ-ỹ\"'(]+", "", t)               # ký hiệu lẻ đầu dòng (icon, emoji đọc sai)
    t = re.sub(r"[^\w\sÀ-ỹ.,!?:;'\"()%/+-]+", "", t)   # bỏ ký hiệu rác giữa dòng
    return re.sub(r"\s+", " ", t).strip(" -")

def is_icon_row(t):
    toks = t.split()
    return len(toks) <= 6 and sum(bool(ICON_TOKEN.match(x)) for x in toks) * 2 >= len(toks)

def read_thread_image(img_path, cfg, wd):
    """-> (nội dung đọc được, vùng làm mờ tỉ lệ 0-1).
    Vùng phía trên dòng nội dung đầu tiên = tên + avatar + giờ -> làm mờ cả dải (không cần đọc được tên).
    Dòng dạng tên tài khoản ở giữa/cuối ảnh (vd tên bình luận kế tiếp bị chụp dính) cũng làm mờ."""
    W, H = Image.open(img_path).size
    lines = [l for l in ocr_lines(img_path, cfg, wd) if is_text_line(l[0]) and not is_icon_row(clean_line(l[0]))]
    names = [l for l in lines if (NAME_ROW.match(clean_line(l[0])) and len(l[0].split()) <= 4)
             or (len(l[0].split()) <= 7 and re.search(r"\b\d{1,2}[hmdw]\s*[.…_]*$", l[0], re.I))]
    body_lines = [l for l in lines if l not in names]
    if not body_lines:
        return "", "auto"
    # dải trên cùng: làm mờ tới dòng nội dung "sạch" đầu tiên (không chứa tên tài khoản / giờ / ngày).
    # Tên dính chung dòng với nội dung, hoặc OCR không đọc ra tên -> vẫn nằm trong dải này.
    t0, bx0, by0, bx1, by1 = body_lines[0]
    lh = min(40, max(12, by1 - by0))
    head_px = max(0, by0 - 3)
    head = min(1, head_px / H)
    blur = [[0, 0, 0.9, head]] if head_px else []
    left = max(0, min(bx0 - 4, 0.22 * W))
    if left:
        blur.append([0, 0, left / W, min(1, (head_px + 1.2 * lh) / H)])
    for t, x0, y0, x1, y1 in names:
        if y0 / H > head:
            h = y1 - y0
            top, bot = max(0, y0 - 0.6 * h), min(H, y1 + 0.5 * h)
            blur += [[0, top / H, min(1, (x1 + 12) / W), (bot - top) / H],
                     [0, top / H, max(0.08, (x0 - 4) / W), min(1, (y1 + 2.2 * h) / H) - top / H]]
    body, prev = [], ""
    for l in body_lines:
        t = clean_line(l[0])
        toks = t.split()
        if len(toks) > 1 and (re.fullmatch(r"[A-Z]{1,2}", toks[0]) and toks[1][:1].islower()
                              or len(toks[0]) <= 3 and toks[1][:1].isupper()):
            t = " ".join(toks[1:])                         # "NO vào…", "Te Phụ nữ…": avatar bị đọc thành chữ lẻ
        if len(t) < 2 or not is_text_line(t):
            continue
        if body and prev and prev[-1] not in ".,!?:;" and t[:1].isupper():
            body[-1] += "."                                # xuống dòng bắt đầu chữ hoa = câu mới (bong bóng chat)
        body.append(t); prev = t
    if len(body) > 1 and len(body[-1].split()) <= 3 and re.search(r"\d", body[-1]):
        body.pop()                                         # dòng số tim/bình luận cuối ảnh
    text = " ".join(body)
    text = re.sub(r"\b\d{1,2}/\d{1,2}(/\d{2,4})?\b", "", text)                 # ngày đăng 05/02/26
    toks = text.split()
    while toks and (re.search(r"[a-z]", toks[0], re.I) and re.search(r"[._\d]", toks[0])
                    or re.fullmatch(r"\d{1,2}\w?", toks[0]) or re.fullmatch(r"\W+", toks[0])):
        toks.pop(0)                                        # tên tài khoản/giờ còn dính ở đầu (rapunzell_ng9 2 …)
    text = " ".join(t for t in toks if t not in ("Ø", "@", "®"))
    m = re.search(r"\b\d{1,2}(h|m|d|w)\b\s*(\.\.\.|…)?\s*", text[:80])
    if m and NAME_TOKEN.search(text[:m.start()] + " "):
        text = text[m.end():]                              # "Tà isa wood.isa wood 0h ... Nói…" -> "Nói…"
    text = re.sub(r"\s+\d{1,2}$", "", text)                 # "1/4" (số trang Threads) đọc thành "14" ở cuối
    return text[:1].upper() + text[1:], blur

def make_review_sheet(pdir, spec):
    """KIEM_TRA.jpg: mỗi ảnh SAU khi làm mờ + chữ máy sẽ đọc bên dưới -> người dùng duyệt nhanh."""
    wd = pdir / "_review"; wd.mkdir(exist_ok=True)
    f, fb = font("Medium", 26), font("Bold", 28)
    W = 1000; blocks = []
    hook = Image.new("RGB", (W, 120), "#FFD23F"); d = ImageDraw.Draw(hook)
    d.text((20, 15), f"VIDEO {spec['code']:02d}  ·  chữ to: {spec.get('hook_title', '')}", font=fb, fill="#000")
    d.text((20, 60), "Còn lộ tên? thêm  blur_top: 0.15  dưới ảnh đó trong script.yaml (số to = mờ nhiều)", font=f, fill="#000")
    blocks.append(hook)
    for k, sc in enumerate(spec["scenes"]):
        tmp = wd / f"a{k}.png"; anonymize(pdir / sc["image"], tmp, sc.get("blur", "auto"), sc.get("blur_top", 0))
        im = Image.open(tmp).convert("RGB")
        im = im.resize((W - 40, int(im.height * (W - 40) / im.width)))
        lines = wrap(ImageDraw.Draw(im), sc["text"], f, W - 40)
        b = Image.new("RGB", (W, im.height + 70 + 36 * len(lines)), "#FFFFFF"); d = ImageDraw.Draw(b)
        d.text((20, 10), f"{sc['image']}  (ảnh {k + 1}/{len(spec['scenes'])})", font=fb, fill="#C0392B")
        b.paste(im, (20, 50))
        for j, ln in enumerate(lines):
            d.text((20, im.height + 60 + 36 * j), ln, font=f, fill="#111")
        blocks.append(b)
    sheet = Image.new("RGB", (W, sum(b.height + 12 for b in blocks)), "#888888")
    y = 0
    for b in blocks:
        sheet.paste(b, (0, y)); y += b.height + 12
    sheet.save(pdir / "KIEM_TRA.jpg", quality=88)
    shutil.rmtree(wd, ignore_errors=True)
    return pdir / "KIEM_TRA.jpg"

def first_sentence(text, max_len=90):
    s = re.split(r"(?<=[.!?])\s|\s*[:=;]?\)\)+\s*", text.strip())[0]
    if len(s) > max_len:
        s = s[:max_len].rsplit(" ", 1)[0]
    return s.rstrip(".,!") + ("" if s.endswith("?") else "?")

def short_title(text, max_len=34):
    s = first_sentence(text, 200).rstrip("?")
    s = re.sub(r"^(mọi người ơi|mọi người|mn ơi|cho mình hỏi|cho t hỏi|các bạn ơi)[,\s]*", "", s, flags=re.I)
    s = s[:1].upper() + s[1:]
    if len(s) > max_len:
        s = s[:max_len].rsplit(" ", 1)[0]
    return s + "?!"

def next_code():
    codes = [int(p.name) for p in PROJECTS.iterdir()
             if p.is_dir() and p.name.isdigit() and (p / "script.yaml").exists()]   # thư mục rỗng sót lại không tính
    return max(codes + [10]) + 1

def auto_thread(src, cfg, render_now=False):
    """Một thư mục ảnh (ảnh chụp sớm nhất = bài gốc) -> projects/NN/script.yaml (+ dựng video)."""
    import random
    src = Path(src)
    imgs = sorted((p for p in src.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")),
                  key=lambda p: (p.stat().st_mtime, p.name))
    if len(imgs) < 2:
        print(f"⚠ {src}: cần ít nhất 2 ảnh (bài gốc + bình luận)"); return None
    done = src / "_da_lam.txt"
    if done.exists():
        print(f"   bỏ qua {src.name}: đã làm thành video {done.read_text().strip()}"); return None
    code = next_code(); pdir = PROJECTS / f"{code:02d}"; pdir.mkdir(parents=True, exist_ok=True)
    wd = pdir / "_ocr"; wd.mkdir()
    sfx = [f"assets/sfx/{p.name}" for p in sorted((ASSETS / "sfx").glob("*.mp3")) if p.stem != "sfx5"]
    music = [f"assets/music/{p.name}" for p in sorted((ASSETS / "music").glob("*.mp3"))]
    rnd = random.Random(code)
    scenes = []
    for k, img in enumerate(imgs):
        name = "post.png" if k == 0 else f"c{k}.png"
        Image.open(img).convert("RGB").save(pdir / name)
        text, blur = read_thread_image(pdir / name, cfg, wd)
        sc = {"image": name, "text": text or "(SỬA: gõ lại chữ trong ảnh)", "blur_top": 0, "blur": blur}
        if k > 0 and sfx:
            sc.update(sfx=rnd.choice(sfx), sfx_at="end", fx=["shake", "flash"] if k == len(imgs) - 1 else ["shake"])
        scenes.append(sc)
        print(f"   {name}: {text[:70]}")
    shutil.rmtree(wd, ignore_errors=True)
    post = scenes[0]["text"]
    spec = {"mode": "thread", "code": code,
            "tone": "funny",                               # đổi thành calm cho bài chữa lành/tâm sự
            "title": short_title(post).rstrip("?!"),
            "hook": first_sentence(post), "hook_title": short_title(post),
            "music": rnd.choice(music) if music else None, "hook_sfx": "assets/sfx/sfx5.mp3",
            "scenes": scenes,
            "cta": "Bạn nghĩ sao? Bình luận cho mình biết, và follow để xem tiếp nhé.",
            "follow_text": "Follow để xem tiếp",
            "caption": f"{first_sentence(post, 80)} 😂 Bạn nghĩ sao?\n#docthread #threads #sinhvien #giaitri #fyp\n",
            "platforms": ["TikTok", "YouTube", "Facebook"]}
    spec = {k: v for k, v in spec.items() if v is not None}
    (pdir / "script.yaml").write_text(
        "# Tạo tự động từ " + str(src) + ". Kiểm tra lại chữ (text:) rồi chạy: dung_video.bat " + f"{code:02d}\n"
        + yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    done.write_text(f"{code:02d}", encoding="utf-8")
    make_review_sheet(pdir, spec)
    print(f"✔ Tạo projects/{code:02d}: script.yaml + KIEM_TRA.jpg ({len(imgs)} ảnh từ {src.name})")
    if render_now:
        render(code, cfg)
    return code

def auto_threads(root, cfg, render_now=False):
    """root có thư mục con t1, t2... (mỗi bài 1 thư mục) hoặc chính nó là 1 bài."""
    root = Path(root)
    subs = sorted(p for p in root.iterdir() if p.is_dir())
    made = []
    for d in (subs or [root]):
        try:
            c = auto_thread(d, cfg, render_now)
            if c:
                made.append(c)
        except Exception as e:
            print(f"⚠ {d.name}: {e}")
    print(f"\nXong {len(made)} kịch bản:", ", ".join(f"{c:02d}" for c in made) or "không có")
    if made and not render_now and os.name == "nt":    # mở ảnh kiểm tra + script.yaml để duyệt/sửa
        for c in made[:5]:
            os.startfile(PROJECTS / f"{c:02d}" / "KIEM_TRA.jpg")
            subprocess.Popen(["notepad", str(PROJECTS / f"{c:02d}" / "script.yaml")])
        if len(made) > 5:
            os.startfile(PROJECTS)
    return made

def rel(p, start):
    return os.path.relpath(p, start).replace("\\", "/")

def find_raw(pdir):
    for ext in ("mp4", "mov", "mkv", "webm"):
        p = pdir / f"raw.{ext}"
        if p.exists():
            return p
    return None

def assign_clips(scenes, raw_dur, est):
    """Cảnh không ghi clip -> chia đoạn quay theo thứ tự, tỉ lệ với độ dài lời đọc ước tính."""
    free = [i for i, s in enumerate(scenes) if not s.get("clip") and not s.get("image")]
    total = sum(est[i] for i in free) or 1
    t = 0.0
    for i in free:
        span = raw_dur * est[i] / total
        scenes[i]["clip"] = (t, min(raw_dur, t + span)); t += span
    for s in scenes:
        if isinstance(s.get("clip"), str):          # "00:05-00:12"
            a, b = [sum(float(x) * 60 ** k for k, x in enumerate(reversed(p.split(":"))))
                    for p in s["clip"].split("-")]
            s["clip"] = (a, b)

def render(code, cfg, *, out_dir=None):
    pdir = PROJECTS / f"{int(code):02d}"
    work_root = Path(out_dir).resolve() if out_dir is not None else pdir
    spec = yaml.safe_load((pdir / "script.yaml").read_text(encoding="utf-8"))
    raw = find_raw(pdir)
    for s_ in spec["scenes"]:
        if s_.get("image"):
            s_["image_path"] = str(pdir / s_["image"])
            if not Path(s_["image_path"]).exists():
                raise FileNotFoundError(f"Thiếu ảnh {s_['image_path']}")
    image_only = all(s_.get("image") for s_ in spec["scenes"])
    if not raw and not image_only:
        raise FileNotFoundError(f"Chưa có raw.mp4 trong {pdir}")
    print(f"▶ Dựng video {int(code):02d}: {spec['title']}")
    wd = work_root / "_build"; shutil.rmtree(wd, ignore_errors=True); wd.mkdir()
    if spec.get("mode") == "thread":
        spec = apply_tone(spec)
        return finish(work_root, code, spec, render_thread(pdir, spec, cfg, wd), wd, cfg)
    raw_dur, raw_wh = (probe_duration(raw), probe_size(raw)) if raw else (0, (1080, 1080))
    if spec.get("default_zoom"):
        cfg = {**cfg, "default_zoom": spec["default_zoom"]}
    cfg = {**cfg, "display_replace": {**(cfg.get("display_replace") or {}),
                                      **(spec.get("display_replace") or {})}}

    scenes = [dict(s) for s in spec["scenes"]]
    est = [max(1.0, len(s["text"]) / 14) for s in scenes]   # ~14 ký tự/giây
    assign_clips(scenes, raw_dur, est)
    # Hook: mặc định chiếu KẾT QUẢ (2.5s cuối đoạn quay) để giữ chân người xem
    if raw:
        hook = {"text": spec["hook"], "clip": (max(0, raw_dur - 2.5), raw_dur),
                "zoom": spec.get("hook_zoom") or (scenes[-1].get("zoom") if scenes else None)}
    else:                             # video toàn ảnh: hook dùng ảnh đầu tiên
        hook = {"text": spec["hook"], "image_path": scenes[0]["image_path"], "zoom": scenes[0].get("zoom")}
    parts = []
    for i, sc in enumerate([hook] + scenes):
        print(f"   cảnh {i}/{len(scenes)}: {sc['text'][:50]}")
        parts.append(render_scene(i, sc, raw, raw_wh, wd, cfg, spec.get("headline", spec["title"])))
    print("   màn CTA")
    parts.append(render_cta(int(code), spec["cta"], spec.get("product_line", ""), wd, cfg))
    return finish(work_root, code, spec, parts, wd, cfg)

def finish(work_root, code, spec, parts, wd, cfg):
    """Nối các cảnh + nhạc nền -> out/<mã>_final.mp4 + caption.txt."""
    (wd / "list.txt").write_text("".join(f"file '{p.name}'\n" for p, _ in parts), encoding="utf-8")
    out_dir = work_root / "out"; out_dir.mkdir(exist_ok=True)
    final = out_dir / f"{int(code):02d}_final.mp4"
    music = spec.get("music") or cfg.get("music")       # script.yaml ghi đè config: mỗi video một bài
    if music and not Path(music).is_absolute():
        music = str(ROOT / music)
    cfg = {**cfg, "music_volume": spec.get("music_volume", cfg.get("music_volume", 0.08))}
    if music and Path(music).exists():
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-stream_loop", "-1",
             "-i", str(Path(music).resolve()), "-filter_complex",
             f"[1:a]volume={cfg.get('music_volume', 0.08)},"
             f"afade=t=out:st={max(0, sum(d for _, d in parts) - 1.5):.2f}:d=1.5[m];"     # nhạc nhỏ dần 1.5s cuối
             f"[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",                     # normalize=0: giữ nguyên âm lượng giọng
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-movflags", "+faststart",
             str(final.resolve())], cwd=wd)
    else:
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy",
             "-movflags", "+faststart", str(final.resolve())], cwd=wd)
    caption = spec.get("caption", "").strip()
    (out_dir / "caption.txt").write_text(caption + "\n", encoding="utf-8")
    total = sum(d for _, d in parts)
    print(f"✔ Xong: {final}  ({total:.1f}s)")
    if not cfg.get("keep_build"):
        shutil.rmtree(wd, ignore_errors=True)
    return final

def needs_render(pdir):
    raw = find_raw(pdir); spec = pdir / "script.yaml"
    final = pdir / "out" / f"{pdir.name}_final.mp4"
    if not spec.exists():
        return False
    sp = yaml.safe_load(spec.read_text(encoding="utf-8"))
    imgs = [pdir / s["image"] for s in sp.get("scenes", []) if s.get("image")]
    if imgs and len(imgs) == len(sp["scenes"]):
        if not all(p.exists() for p in imgs):
            return False
        srcs = imgs
    elif raw:
        srcs = [raw]
    else:
        return False
    newest = max([spec.stat().st_mtime] + [p.stat().st_mtime for p in srcs])
    return not final.exists() or final.stat().st_mtime < newest

# ----------------------------------------------------------------- Telegram reminder
class Telegram:
    def __init__(self, cfg):
        t = cfg.get("telegram") or {}
        self.token, self.chat = t.get("bot_token"), t.get("chat_id")
        self.offset = 0

    @property
    def ok(self):
        return bool(self.token and self.chat)

    def api(self, method, files=None, **data):
        import requests
        r = requests.post(f"https://api.telegram.org/bot{self.token}/{method}", data=data, files=files, timeout=120)
        return r.json()

    def send_post_reminder(self, code, video, caption, platforms):
        kb = {"inline_keyboard": [[{"text": f"✅ Đã đăng {p}", "callback_data": f"posted:{code}:{p}"}
                                   for p in platforms]]}
        with open(video, "rb") as f:
            self.api("sendVideo", files={"video": f}, chat_id=self.chat,
                     caption=f"⏰ Đến giờ đăng video {code:02d}!\n\n{caption}"[:1024],
                     reply_markup=json.dumps(kb), supports_streaming="true")

    def poll(self):
        """Đọc nút bấm 'Đã đăng' -> ghi data/posts.csv (sau này import vào bảng posts)."""
        res = self.api("getUpdates", offset=self.offset, timeout=0)
        for u in res.get("result", []):
            self.offset = u["update_id"] + 1
            cb = u.get("callback_query")
            if cb and cb.get("data", "").startswith("posted:"):
                _, code, plat = cb["data"].split(":")
                log_post(int(code), plat)
                self.api("answerCallbackQuery", callback_query_id=cb["id"], text=f"Đã ghi: {plat} ✔")

# ----------------------------------------------------------------- nhắc trên máy tính (Windows)
def ps(script, wait=True):
    """Chạy đoạn PowerShell (ghi ra file UTF-8 BOM để giữ tiếng Việt)."""
    DATA.mkdir(exist_ok=True)
    f = DATA / f"_ps_{abs(hash(script)) % 10**8}.ps1"
    f.write_text(script, encoding="utf-8-sig")
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(f)]
    return subprocess.run(cmd, capture_output=True, text=True) if wait else subprocess.Popen(cmd)

def desktop_remind(code):
    """Đến giờ đăng: copy caption, mở thư mục chọn sẵn video, hiện hộp thông báo trên cùng."""
    pdir = PROJECTS / f"{int(code):02d}"
    spec = yaml.safe_load((pdir / "script.yaml").read_text(encoding="utf-8"))
    final, cap = pdir / "out" / f"{pdir.name}_final.mp4", pdir / "out" / "caption.txt"
    plats = ", ".join(spec.get("platforms", ["TikTok", "YouTube", "Facebook"]))
    subprocess.Popen(["explorer", "/select,", str(final)])
    msg = (f"Đến giờ đăng video {int(code):02d}: {spec.get('title', '')}\\n\\n"
           f"Caption đã được copy, chỉ cần Ctrl + V.\\nĐăng lên: {plats}\\n\\nĐăng xong nhớ báo giờ đăng để ghi số liệu.")
    ps(f"""Get-Content -Raw -Encoding UTF8 '{cap}' | Set-Clipboard
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.MessageBox]::Show("{msg}".Replace('\\n', "`n"), 'LMG - Đến giờ đăng!', 'OK', 'Information', 'Button1', 'DefaultDesktopOnly') | Out-Null
""", wait=False)
    print(f"⏰ Đã nhắc đăng video {int(code):02d}")

def schedule_reminders():
    """Tạo Task Scheduler cho mỗi video có bản final + post_at trong tương lai (chạy kể cả khi tắt cửa sổ)."""
    pyw = Path(sys.executable).with_name("pythonw.exe")
    for pdir in sorted(p for p in PROJECTS.iterdir() if (p / "script.yaml").exists()):
        spec = yaml.safe_load((pdir / "script.yaml").read_text(encoding="utf-8"))
        at, final = spec.get("post_at"), pdir / "out" / f"{pdir.name}_final.mp4"
        if not at or not final.exists() or datetime.fromisoformat(str(at)) <= datetime.now():
            continue
        r = ps(f"""$a = New-ScheduledTaskAction -Execute '{pyw}' -Argument '"{ROOT / "lmg.py"}" remind {pdir.name}' -WorkingDirectory '{ROOT}'
$t = New-ScheduledTaskTrigger -Once -At '{datetime.fromisoformat(str(at)).isoformat()}'
$s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'LMG nhac dang {pdir.name}' -Action $a -Trigger $t -Settings $s -Force | Out-Null
""")
        print(f"   {'✔' if r.returncode == 0 else '⚠'} video {pdir.name}: nhắc lúc {at}", r.stderr.strip()[-300:])

def log_post(code, platform):
    DATA.mkdir(exist_ok=True)
    f = DATA / "posts.csv"; new = not f.exists()
    with open(f, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["video_code", "platform", "posted_at"])
        w.writerow([code, platform, datetime.now().isoformat(timespec="seconds")])
    print(f"   📝 ghi nhận: video {code:02d} đã đăng {platform}")

def daemon(cfg):
    tg = Telegram(cfg)
    state_f = DATA / "reminders.json"; DATA.mkdir(exist_ok=True)
    sent = set(json.loads(state_f.read_text())) if state_f.exists() else set()
    print("LMG Studio đang chạy nền (Ctrl+C để dừng). Telegram:", "BẬT" if tg.ok else "TẮT – chỉ in nhắc nhở ra màn hình")
    while True:
        for pdir in sorted(p for p in PROJECTS.iterdir() if p.is_dir()):
            try:
                if needs_render(pdir):
                    render(pdir.name, cfg)
                spec = yaml.safe_load((pdir / "script.yaml").read_text(encoding="utf-8"))
                final = pdir / "out" / f"{pdir.name}_final.mp4"
                post_at = spec.get("post_at")
                if post_at and final.exists() and pdir.name not in sent:
                    if datetime.now() >= datetime.fromisoformat(str(post_at)):
                        cap = (pdir / "out" / "caption.txt").read_text(encoding="utf-8")
                        plats = spec.get("platforms", ["TikTok", "YouTube", "Facebook"])
                        if tg.ok:
                            tg.send_post_reminder(int(pdir.name), final, cap, plats)
                        print(f"⏰ ĐẾN GIỜ ĐĂNG video {pdir.name}: {final}")
                        sent.add(pdir.name); state_f.write_text(json.dumps(sorted(sent)))
            except Exception as e:
                print(f"⚠ {pdir.name}: {e}")
        if tg.ok:
            try:
                tg.poll()
            except Exception as e:
                print("⚠ telegram:", e)
        time.sleep(cfg.get("poll_seconds", 30))

TEMPLATE = """code: {code}
title: "Tiêu đề video"
headline: "Dòng chữ to trên đầu video"
hook: "Câu mở đầu 3 giây, nói ngay lợi ích."
scenes:              # quay màn hình theo đúng thứ tự các cảnh, máy tự chia đoạn quay
  - text: "Bước 1 ..."
  - text: "Bước 2 ..."
    # zoom: [0, 0, 0.5, 0.6]     # tùy chọn: vùng cần phóng to (x, y, rộng, cao theo tỉ lệ 0-1)
    # clip: "00:05-00:12"        # tùy chọn: chỉ định đoạn trong file quay
cta: "Sản phẩm ... ở link bio, mã số {code:02d}."
product_line: "Tên sản phẩm gắn link"
caption: |
  Mô tả ngắn. Mã số {code:02d} ở link bio (có link tiếp thị liên kết)
  #meocongnghe #sinhvien #AI
post_at: "2026-11-01 20:00"
platforms: [TikTok, YouTube, Facebook]
"""

THREAD_TEMPLATE = """# Chế độ đọc Thread: chụp bài + 3-5 bình luận hay, lưu post.png, c1.png... trong thư mục này.
# Cắt ảnh sao cho hàng avatar + tên nằm SÁT MÉP TRÊN (máy tự làm mờ dải đó).
# Cần chỉnh vùng mờ: blur: [[x, y, rộng, cao]] tỉ lệ 0-1;  không làm mờ: blur: none
mode: thread
code: {code}
title: "Tiêu đề video"
hook: "Câu mở đầu 3 giây, vd: Bạn sẽ làm gì nếu gặp chuyện này?"
scenes:
  - image: post.png
    text: "Dán nguyên văn nội dung bài Thread vào đây"
  - image: c1.png
    text: "Bình luận 1"
  - image: c2.png
    text: "Bình luận 2"
cta: "Bạn sẽ làm gì? Bình luận cho mình biết, follow để nghe chuyện tiếp theo."
follow_text: "Follow để xem tiếp"
# product_line: "..."    # có SP affiliate thì ghi vào, cuối video thành màn MÃ SỐ
# gameplay: gameplay.mp4 # mặc định lấy từ assets/gameplay/
# subtitles: true        # hiện phụ đề dưới ảnh (mặc định tắt vì chữ đã có trên ảnh)
caption: |
  Mô tả ngắn, kết bằng câu hỏi cho người xem bình luận
  #docthread #sinhvien #tamsu
post_at: "2026-11-03 20:00"
platforms: [TikTok, YouTube, Facebook]
"""

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    cfg = load_config()
    cmd = sys.argv[1]
    if cmd == "render":
        target = sys.argv[2] if len(sys.argv) > 2 else "all"
        if target == "all":
            for p in sorted(PROJECTS.iterdir()):
                if p.is_dir() and needs_render(p):
                    render(p.name, cfg)
        else:
            render(target, cfg)
    elif cmd == "daemon":
        daemon(cfg)
    elif cmd == "auto":               # thư mục ảnh Thread -> video (mặc định Desktop\thread)
        root = sys.argv[2] if len(sys.argv) > 2 else str(Path.home() / "Desktop" / "thread")
        auto_threads(root, cfg, render_now="--render" in sys.argv)
    elif cmd == "check":              # sau khi sửa script.yaml: vẽ lại KIEM_TRA.jpg và mở ra xem
        pdir = PROJECTS / f"{int(sys.argv[2]):02d}"
        spec = yaml.safe_load((pdir / "script.yaml").read_text(encoding="utf-8"))
        for s_ in spec["scenes"]:
            s_.setdefault("text", "")
        sheet = make_review_sheet(pdir, spec)
        print("Đã vẽ lại", sheet)
        if os.name == "nt" and "--no-open" not in sys.argv:
            os.startfile(sheet)
    elif cmd == "remind":
        desktop_remind(sys.argv[2])
    elif cmd == "schedule":
        schedule_reminders()
    elif cmd == "chatid":             # sau khi bấm Start với bot: in chat_id để điền vào config.yaml
        res = Telegram(cfg).api("getUpdates")
        ids = {u["message"]["chat"]["id"]: u["message"]["chat"].get("first_name", "")
               for u in res.get("result", []) if "message" in u}
        print(ids or "Chưa thấy tin nhắn: mở bot trên Telegram, bấm Start rồi chạy lại.", res.get("description", ""))
    elif cmd == "send":               # gửi ngay video + caption (thử bot, hoặc đăng sớm)
        pdir = PROJECTS / f"{int(sys.argv[2]):02d}"
        spec = yaml.safe_load((pdir / "script.yaml").read_text(encoding="utf-8"))
        tg = Telegram(cfg)
        if not tg.ok:
            print("Chưa điền telegram.bot_token / chat_id trong config.yaml"); return
        tg.send_post_reminder(int(sys.argv[2]), pdir / "out" / f"{pdir.name}_final.mp4",
                              (pdir / "out" / "caption.txt").read_text(encoding="utf-8"),
                              spec.get("platforms", ["TikTok", "YouTube", "Facebook"]))
        print("Đã gửi video", pdir.name)
    elif cmd == "new":
        code = int(sys.argv[2]); p = PROJECTS / f"{code:02d}"; p.mkdir(parents=True, exist_ok=True)
        f = p / "script.yaml"
        if not f.exists():
            tpl = THREAD_TEMPLATE if sys.argv[3:4] == ["thread"] else TEMPLATE
            f.write_text(tpl.format(code=code), encoding="utf-8")
        print("Đã tạo", f)
    else:
        print(__doc__)

if __name__ == "__main__":
    main()
