#!/usr/bin/env python3
"""
Video dài kể chuyện khổ ngang, hoạt họa nét vẽ tay: con lười đổi đồ theo từng nghề, đổi nét mặt theo từng câu.
Sửa projects/<mã>/script.yaml (mode: explainer) rồi chạy: python giaithich.py 20
Thêm --test để chỉ dựng phần mở đầu và mục đầu tiên.

Mỗi phần có `lines` (câu đọc) và `beats` (mỗi câu 1 dòng, cùng thứ tự):
  scene: true          hiện tranh cảnh của phần (khóa `scene` ở phần: wallet cafe classroom street desk office shop phone market scam crossroad)
  pop: [chữ, chữ]      chữ viết tay bật quanh con lười
  big: "chữ lớn"       chữ thật to giữa màn hình; thêm shake: true để rung
  score: true          sổ chấm điểm + đóng dấu (dùng cho câu cuối của mỗi cách)
  expr: happy|sad|shock|think|tired|cool     nét mặt
  sfx: tên file        âm thanh trong assets/sfx
Trang phục: khóa `outfit` ở phần: apron teacher helmet laptop tie parcel phone chart bowl rod meme docs pajama headset chopsticks sack bun pan coupon
Đổi tiêu chí chấm: `score_names: [Tên 1, Tên 2, Tên 3]` ở đầu file (điểm vẫn ghi ở tien, ranh, hoc). Đổi chữ "Cách" trên nhãn: `item_word: Kiểu`
"""
import math, subprocess, sys
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import yaml
import lmg
from lmg import run, ROOT, FONTS, rel, probe_duration, group_words, write_ass, tts

W, H, FPS = 1920, 1080, 24
lmg.W, lmg.H = W, H                       # write_ass dùng kích thước khung ngang
PAPER, INK, ACC, YEL, BLUE, GREEN = "#FFFDF6", "#1E1E24", "#E8552D", "#FFD23F", "#2F6FDE", "#2E9E6B"
FUR, FACE, PATCH = "#8D6B4F", "#EBD9BD", "#4B3627"
SFX = ROOT / "assets" / "sfx"
HAND = Path("C:/Windows/Fonts/Candaraz.ttf")      # phông nét mềm có sẵn trên Windows, đủ dấu tiếng Việt (Segoe Print, Comic Sans thiếu dấu)
SLOT = {1: [(1530, 300)], 2: [(390, 300), (1530, 300)], 3: [(390, 230), (1530, 230), (390, 590)],
        4: [(390, 230), (1530, 230), (390, 590), (1530, 590)]}
SCORE = [("Tiền", "tien"), ("Linh hoạt", "ranh"), ("Học được", "hoc")]
CHAR_X = {"scene": 310, "big": 310, "pop": 960, "score": 1590}

@lru_cache(maxsize=64)
def hf(size):
    return ImageFont.truetype(str(HAND), size) if HAND.exists() else lmg.font("ExtraBold", size)

def ease(p):
    p = max(0.0, min(1.0, p))
    return 1 - (1 - p) ** 3

def back(p):
    """Nảy lố nhẹ rồi về đúng cỡ."""
    p = max(0.0, min(1.0, p)) - 1
    return 1 + 2.7 * p ** 3 + 1.7 * p ** 2

# ----------------------------------------------------------------- bút vẽ (vẽ gấp đôi rồi thu nhỏ cho nét mịn)
class Pen:
    S = 2
    def __init__(self, w, h, bg=(0, 0, 0, 0)):
        self.size = (w, h)
        self.im = Image.new("RGBA", (w * 2, h * 2), bg)
        self.d = ImageDraw.Draw(self.im)
    def _p(self, pts):
        return [(x * 2, y * 2) for x, y in pts]
    def poly(self, pts, fill=None, w=6, line=INK):
        p = self._p(pts)
        self.d.polygon(p, fill=fill)
        if w:
            self.d.line(p + p[:2], fill=line, width=w * 2, joint="curve")
    def rect(self, box, fill=None, r=0, w=6, line=INK):
        self.d.rounded_rectangle([v * 2 for v in box], r * 2, fill=fill, outline=line if w else None, width=w * 2)
    def oval(self, cx, cy, rx, ry, fill=None, w=6, line=INK):
        self.d.ellipse([(cx - rx) * 2, (cy - ry) * 2, (cx + rx) * 2, (cy + ry) * 2], fill=fill,
                       outline=line if w else None, width=w * 2)
    def line(self, pts, w=6, fill=INK):
        p = self._p(pts)
        self.d.line(p, fill=fill, width=w * 2, joint="curve")
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - w, y - w, x + w, y + w], fill=fill)
    def arc(self, box, a, b, w=6, fill=INK):
        self.d.arc([v * 2 for v in box], a, b, fill=fill, width=w * 2)
    def text(self, xy, s, size, fill=INK, anchor="mm"):
        self.d.text((xy[0] * 2, xy[1] * 2), s, font=hf(size * 2), fill=fill, anchor=anchor)
    def done(self):
        return self.im.resize(self.size, Image.LANCZOS)

# ----------------------------------------------------------------- con lười
CW, CH = 640, 860

def face(p, expr, mouth, blink):
    p.oval(320, 250, 178, 160, FUR)                                     # đầu
    for x in (190, 450):
        p.oval(x, 145, 34, 30, FUR)
    p.oval(320, 268, 136, 112, FACE, w=0)
    p.poly([(190, 225), (265, 205), (285, 275), (215, 300)], PATCH, w=0)  # mảng lông quanh mắt
    p.poly([(450, 225), (375, 205), (355, 275), (425, 300)], PATCH, w=0)
    sun = expr == "cool"
    for x in (248, 392):
        p.oval(x, 245, 54, 54, INK if sun else "#FFFFFF", w=9)
    p.line([(302, 240), (338, 240)], 9)
    p.oval(320, 310, 16, 10, INK, w=0)                                  # mũi
    if sun:
        for x in (226, 370):
            p.line([(x, 225), (x + 26, 212)], 6, "#FFFFFF")
    elif blink or expr == "tired":
        for x in (248, 392):
            p.line([(x - 26, 248), (x + 26, 248)], 7)
    else:
        r, dx, dy = {"shock": (9, 0, 0), "think": (15, 12, -14)}.get(expr, (17, 4, 3))
        for x in (248, 392):
            p.oval(x + dx, 245 + dy, r, r, INK, w=0)
    if expr == "sad":
        p.line([(205, 178), (272, 162)], 8); p.line([(435, 178), (368, 162)], 8)
    elif expr == "shock":
        p.line([(205, 165), (270, 150)], 8); p.line([(435, 165), (370, 150)], 8)
    elif expr == "think":
        p.line([(205, 168), (272, 172)], 8); p.line([(370, 155), (435, 170)], 8)
    # miệng
    if expr == "shock":
        p.oval(320, 356, 30, 34 if mouth else 26, "#7A2B20")
    elif mouth:
        p.oval(320, 352, 30, 20, "#7A2B20")
    elif expr in ("sad", "tired"):
        p.arc([285, 346, 355, 386], 200, 340, 7)
    elif expr == "think":
        p.line([(295, 352), (345, 346)], 7)
    else:
        p.arc([278, 310, 362, 368], 25, 155, 7)
    if expr in ("shock", "tired"):                                      # giọt mồ hôi
        p.poly([(478, 190), (462, 228), (494, 228)], "#8FD3F4", w=4)

def body(p, outfit):
    if outfit == "helmet":                                              # thùng giao hàng sau lưng
        p.rect([140, 420, 500, 660], ACC, 16)
        p.text((320, 470), "GIAO", 40, "#FFFFFF")
    for a, b in (((282, 640), (262, 790)), ((358, 640), (378, 790))):
        p.line([a, b], 13)
        p.oval(b[0] + (-14 if a[0] < 320 else 14), 800, 34, 15, "#FFFFFF")
    shirt = {"tie": "#FFFFFF", "teacher": "#BFE3C0", "pajama": "#BBD0F5"}.get(outfit, YEL)
    p.rect([222, 400, 418, 660], shirt, 46)
    if outfit == "pajama":
        for y in (455, 505, 555, 605):
            p.line([(232, y), (408, y)], 5, "#FFFFFF")
    elif outfit == "apron":
        p.rect([250, 455, 390, 650], "#3B7DD8", 12)
        p.line([(262, 460), (292, 400)], 7); p.line([(378, 460), (348, 400)], 7)
    elif outfit == "tie":
        p.poly([(305, 415), (335, 415), (328, 445), (345, 570), (320, 600), (295, 570), (312, 445)], ACC, w=5)
        p.rect([350, 500, 404, 560], "#FFFFFF", 6, w=4); p.line([(362, 520), (392, 520)], 4); p.line([(362, 536), (392, 536)], 4)
    elif outfit == "teacher":
        p.line([(340, 470), (392, 470)], 5, BLUE)
    else:
        p.poly([(335, 450), (290, 535), (322, 535), (304, 610), (360, 515), (326, 515), (352, 450)], "#FFFFFF", w=4)

def prop(p, outfit, x, y):
    if outfit == "apron":
        p.line([(x - 95, y - 8), (x + 95, y - 8)], 10)
        p.rect([x - 55, y - 74, x + 5, y - 12], "#FFFFFF", 8, w=5)
        p.arc([x - 8, y - 66, x + 26, y - 30], 270, 90, 5)
        p.line([(x - 40, y - 96), (x - 34, y - 80)], 4); p.line([(x - 22, y - 98), (x - 16, y - 82)], 4)
    elif outfit == "teacher":
        p.line([(x - 8, y + 6), (x + 110, y - 110)], 8, "#A9744F")
    elif outfit == "helmet":
        p.oval(x + 34, y, 42, 42, "#FFFFFF", w=6); p.line([(x + 34, y - 42), (x + 34, y + 42)], 5)
    elif outfit == "laptop":
        p.rect([x - 110, y - 10, x + 70, y + 110], "#D9DDE3", 10)
        p.oval(x - 20, y + 50, 14, 14, ACC, w=0)
    elif outfit == "tie":
        p.rect([x - 42, y - 8, x + 68, y + 100], "#F5C84B", 6)
        p.line([(x - 22, y + 30), (x + 48, y + 30)], 4); p.line([(x - 22, y + 56), (x + 48, y + 56)], 4)
    elif outfit == "parcel":
        p.rect([x - 76, y - 70, x + 80, y + 60], "#D9A568", 4)
        p.rect([x - 16, y - 70, x + 20, y + 60], "#EFC998", w=3)
    elif outfit == "phone":
        p.rect([x - 26, y - 92, x + 34, y + 18], INK, 10)
        p.rect([x - 18, y - 82, x + 26, y + 6], "#7CC8F2", 4, w=0)
    elif outfit == "chart":
        p.rect([x - 60, y - 92, x + 96, y + 18], "#FFFFFF", 6, w=5)
        p.line([(x - 44, y - 72), (x - 8, y - 50), (x + 18, y - 58), (x + 78, y - 8)], 7, ACC)
    elif outfit == "bowl":
        p.line([(x - 30, y - 120), (x + 40, y - 40)], 6, "#A9744F"); p.line([(x - 8, y - 126), (x + 54, y - 44)], 6, "#A9744F")
        p.oval(x + 16, y - 36, 72, 30, "#FFFFFF", w=5)
        p.d.pieslice([(x - 58) * 2, (y - 92) * 2, (x + 90) * 2, (y + 46) * 2], 0, 180, fill="#D9EAF7", outline=INK, width=10)
    elif outfit == "rod":
        p.line([(x - 10, y + 20), (x + 96, y - 300)], 9, "#A9744F")
        p.line([(x + 96, y - 300), (x + 110, y - 90)], 3)
        p.arc([x + 96, y - 96, x + 124, y - 68], 0, 200, 4)
    elif outfit == "meme":
        p.rect([x - 60, y - 96, x + 104, y + 44], "#FFFFFF", 6, w=5)
        p.oval(x + 22, y - 26, 44, 44, YEL, w=5)
        p.arc([x - 6, y - 50, x + 16, y - 28], 200, 340, 4); p.arc([x + 28, y - 50, x + 50, y - 28], 200, 340, 4)
        p.arc([x - 2, y - 36, x + 46, y - 2], 20, 160, 5)
    elif outfit == "docs":
        for k in (2, 1, 0):
            p.rect([x - 56 + k * 9, y - 88 - k * 9, x + 72 + k * 9, y + 56 - k * 9], "#FFFFFF", 4, w=4)
        p.line([(x - 36, y - 56), (x + 52, y - 56)], 4); p.line([(x - 36, y - 28), (x + 52, y - 28)], 4); p.line([(x - 36, y), (x + 30, y)], 4)
    elif outfit == "pajama":
        p.rect([x - 76, y - 58, x + 96, y + 58], "#FFFFFF", 30)
        p.arc([x - 44, y - 30, x + 60, y + 30], 200, 340, 3, "#BBD0F5")
    elif outfit == "chopsticks":
        p.line([(x - 6, y + 10), (x + 74, y - 120)], 7, "#A9744F"); p.line([(x + 18, y + 16), (x + 92, y - 112)], 7, "#A9744F")
        p.oval(x + 84, y - 124, 22, 16, "#FFFFFF", w=4)
    elif outfit == "sack":
        p.rect([x - 66, y - 92, x + 92, y + 90], "#E8D5AE", 26)
        p.line([(x - 40, y - 62), (x + 66, y - 62)], 6); p.text((x + 13, y + 10), "GẠO", 40)
    elif outfit == "bun":
        p.oval(x + 26, y - 30, 74, 58, "#FFFFFF", w=5)
        for dx in (-22, 0, 22):
            p.line([(x + 26 + dx, y - 80), (x + 26 + dx * .5, y - 44)], 3, "#C9CED6")
    elif outfit == "pan":
        p.line([(x - 4, y + 6), (x + 40, y - 30)], 11, "#3F4A5A")
        p.oval(x + 80, y - 44, 50, 30, "#3F4A5A"); p.oval(x + 80, y - 48, 32, 15, "#F3D18B", w=3)
    elif outfit == "coupon":
        p.rect([x - 56, y - 74, x + 112, y + 34], YEL, 8, w=5)
        p.line([(x - 22, y - 74), (x - 22, y + 34)], 3); p.text((x + 44, y - 20), "-15k", 40, ACC)

@lru_cache(maxsize=512)
def sloth(expr, mouth, blink, arm, outfit):
    p = Pen(CW, CH)
    body(p, outfit)
    a = math.radians(205 + arm * 14)                                    # tay trái vung theo lời nói
    p.line([(236, 450), (236 + 165 * math.cos(a), 450 - 165 * math.sin(-a) * -1)], 12)
    hx, hy = 505, 505                                                   # tay phải cầm đạo cụ
    p.line([(404, 450), (hx, hy)], 12)
    prop(p, outfit, hx, hy)
    face(p, expr, mouth, blink)
    if outfit == "headset":
        p.arc([136, 70, 504, 400], 180, 360, 15, "#3F4A5A")
        for x in (136, 504):
            p.rect([x - 34, 205, x + 34, 305], ACC, 20)
    if outfit == "helmet":
        p.d.pieslice([(320 - 190) * 2, (120 - 100) * 2, (320 + 190) * 2, (120 + 160) * 2], 180, 360, fill="#3FA7D6", outline=INK, width=12)
        p.line([(120, 150), (525, 150)], 10)
    return p.done()

# ----------------------------------------------------------------- tranh cảnh
PW, PH = 1040, 660

def s_wallet(p):
    p.rect([0, 0, PW, PH], "#FFF3C9", w=0)
    p.rect([160, 170, 640, 500], "#9C6B3F", 26)
    p.rect([420, 280, 640, 390], "#7E5430", 16)
    p.oval(590, 335, 15, 15, YEL)
    p.rect([210, 120, 470, 230], "#CFE8C9", 8, w=5); p.text((340, 175), "30.000đ", 44)
    p.rect([690, 110, 960, 440], "#FFFFFF", 12)
    p.rect([690, 110, 960, 190], ACC, 12); p.text((825, 150), "TIỀN TRỌ", 36, "#FFFFFF")
    p.text((825, 250), "Hạn:", 40); p.text((825, 340), "NGÀY MAI", 46, ACC)

def s_cafe(p):
    p.rect([0, 0, PW, PH], "#FCE7CF", w=0)
    p.rect([60, 50, 460, 320], "#2F3B37", 12)
    for i, s in enumerate(("Cà phê  25k", "Trà sữa  30k", "Bạc xỉu  28k")):
        p.text((260, 110 + i * 78), s, 38, "#FFFFFF")
    p.rect([0, 450, PW, PH], "#A9744F", w=6)
    p.rect([560, 200, 760, 450], "#D9DDE3", 14)
    p.rect([610, 130, 710, 200], "#9AA3AE", 8); p.line([(660, 300), (660, 380)], 16)
    for x in (830, 930):
        p.rect([x, 340, x + 76, 450], "#FFFFFF", 10); p.oval(x + 38, 346, 38, 11, "#6F4A2F", w=4)
        p.line([(x + 30, 300), (x + 40, 320)], 5); p.line([(x + 46, 296), (x + 56, 318)], 5)

def s_classroom(p):
    p.rect([0, 0, PW, PH], "#E8F3E6", w=0)
    p.rect([90, 60, 950, 470], "#2E5E4E", 12, w=10)
    p.text((510, 170), "x² + 2x = 8", 76, "#FFFFFF")
    p.text((510, 310), "x = 2  ?", 66, YEL)
    p.line([(90, 500), (950, 500)], 12, "#A9744F")
    p.rect([360, 520, 680, 640], "#D9A568", 8)

def s_street(p):
    p.rect([0, 0, PW, 400], "#BFD8EA", w=0)
    for i in range(28):
        x, y = (i * 137) % PW, (i * 71) % 380
        p.line([(x, y), (x - 12, y + 34)], 4, BLUE)
    for x, h in ((70, 260), (280, 190), (640, 280), (850, 210)):
        p.rect([x, 400 - h, x + 170, 400], "#9AA7B4", 4, w=5)
    p.rect([0, 400, PW, PH], "#5B6168", w=0)
    p.line([(0, 400), (PW, 400)], 6)
    for x in range(40, PW, 210):
        p.line([(x, 530), (x + 120, 530)], 10, "#FFFFFF")
    p.oval(380, 500, 66, 66, "#23262B"); p.oval(680, 500, 66, 66, "#23262B")
    p.poly([(380, 490), (450, 390), (640, 390), (690, 490)], ACC)
    p.rect([430, 290, 610, 395], YEL, 10); p.text((520, 342), "GIAO HÀNG", 28)

def s_desk(p):
    p.rect([0, 0, PW, PH], "#E9E6F5", w=0)
    p.rect([0, 500, PW, PH], "#B98B62", w=6)
    p.rect([260, 110, 780, 440], "#23262B", 16)
    p.rect([284, 134, 756, 416], "#FFFFFF", 6, w=0)
    p.text((520, 180), "Hồ sơ của mình", 40, ACC)
    for i, s in enumerate(("Bài viết: xong", "Thiết kế: xong", "Dựng video: xong")):
        p.text((520, 250 + i * 56), s, 34)
    p.poly([(190, 500), (850, 500), (780, 440), (260, 440)], "#AEB5BF")
    p.rect([880, 400, 980, 500], "#FFFFFF", 10); p.arc([960, 420, 1010, 470], 270, 90, 7)

def s_office(p):
    p.rect([0, 0, PW, PH], "#E4EEF7", w=0)
    p.rect([0, 0, PW, 90], "#CAD8E5", w=0)
    for x in (70, 400, 730):
        p.rect([x, 180, x + 240, 340], "#7CC8F2", 8)
        p.rect([x - 30, 340, x + 270, 372], "#A9744F", 4)
        p.line([(x + 120, 372), (x + 120, 560)], 12)
    p.text((520, 45), "CÔNG TY", 40)
    p.rect([0, 580, PW, PH], "#9AA7B4", w=4)

def s_shop(p):
    p.rect([0, 0, PW, PH], "#FDEBDD", w=0)
    p.rect([0, 540, PW, PH], "#B98B62", w=6)
    for x, y, c in ((60, 370, "#D9A568"), (240, 370, "#EFC998"), (60, 200, "#EFC998"), (150, 60, "#D9A568"), (240, 200, "#D9A568")):
        p.rect([x, y, x + 176, y + 170], c, 4); p.rect([x + 68, y, x + 108, y + 170], "#F6DDB6", w=3)
    p.rect([520, 60, 880, 530], INK, 30)
    p.rect([546, 110, 854, 480], "#FFFFFF", 8, w=0)
    p.text((700, 170), "ĐƠN MỚI", 44, ACC)
    p.text((700, 300), "0", 150, INK)
    p.text((700, 430), "chưa ai mua", 34)

def s_phone(p):
    p.rect([0, 0, PW, PH], "#F6E3F0", w=0)
    p.oval(780, 330, 210, 210, "#FFF6C8", w=10)
    p.oval(780, 330, 150, 150, "#F6E3F0", w=8)
    p.rect([180, 40, 470, 620], INK, 34)
    p.rect([204, 90, 446, 570], "#7CC8F2", 8, w=0)
    p.poly([(290, 260), (290, 400), (390, 330)], "#FFFFFF", w=0)
    p.text((325, 490), "+1 video", 34, "#FFFFFF")
    p.text((780, 330), "ĐANG QUAY", 40, ACC)

def s_market(p):
    p.rect([0, 0, PW, PH], "#23262B", w=0)
    for y in range(90, 600, 100):
        p.line([(50, y), (PW - 50, y)], 2, "#4A4F58")
    x, y = 90, 130
    for i, (dy, h) in enumerate(((40, 90), (-30, 80), (70, 110), (50, 120), (-40, 100), (90, 130), (70, 120), (60, 120))):
        c = GREEN if dy < 0 else ACC
        p.line([(x + 24, y - 20), (x + 24, y + h + 20)], 5, c)
        p.rect([x, y, x + 48, y + h], c, 4, w=0)
        x += 112; y += dy
    p.line([(120, 170), (960, 560)], 14, ACC)
    p.poly([(960, 560), (900, 500), (880, 570)], ACC, w=0)

def s_scam(p):
    p.rect([0, 0, PW, PH], "#FFE0DA", w=0)
    p.rect([360, 30, 680, 630], INK, 34)
    p.rect([386, 90, 654, 590], "#FFFFFF", 8, w=0)
    p.text((520, 170), "VIỆC NHẸ", 42, ACC); p.text((520, 240), "LƯƠNG CAO", 42, ACC)
    p.text((520, 340), "Tại nhà", 36); p.text((520, 400), "500k/ngày", 42)
    p.rect([430, 470, 610, 540], ACC, 14, w=0); p.text((520, 505), "Nạp ngay", 30, "#FFFFFF")
    for x, y in ((170, 170), (860, 190), (170, 480), (870, 470)):
        p.poly([(x, y - 90), (x - 90, y + 70), (x + 90, y + 70)], YEL, w=8)
        p.line([(x, y - 34), (x, y + 18)], 13); p.oval(x, y + 44, 8, 8, INK, w=0)

def s_crossroad(p):
    p.rect([0, 0, PW, PH], "#CFE9F7", w=0)
    p.oval(860, 100, 54, 54, YEL)
    p.rect([0, 470, PW, PH], "#A8D59B", w=6)
    p.poly([(440, 470), (600, 470), (760, PH), (280, PH)], "#7A8088", w=4)
    p.line([(520, 180), (520, 500)], 18, "#A9744F")
    p.poly([(520, 80), (130, 80), (70, 140), (130, 200), (520, 200)], ACC)
    p.text((300, 140), "TIỀN NGAY", 44, "#FFFFFF")
    p.poly([(520, 220), (900, 220), (970, 285), (900, 350), (520, 350)], BLUE)
    p.text((730, 285), "5 NĂM SAU", 44, "#FFFFFF")

# tranh video 21: tin nhắn
def bubble(p, box, s, size=34, me=True):
    p.rect(box, BLUE if me else "#ECECEC", 22, w=4)
    p.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), s, size, "#FFFFFF" if me else INK)

def handset(p, x0, y0, x1, y1):
    p.rect([x0, y0, x1, y1], INK, 34)
    p.rect([x0 + 22, y0 + 46, x1 - 22, y1 - 46], "#FFFFFF", 8, w=0)

def s_seen(p):
    p.rect([0, 0, PW, PH], "#E3ECF7", w=0)
    handset(p, 330, 30, 710, 630)
    p.text((520, 120), "Crush", 40); p.line([(352, 158), (688, 158)], 3, "#C9CED6")
    bubble(p, [570, 230, 666, 300], "Hi", 40)
    p.text((618, 330), "Đã xem", 28, "#7A8088")
    p.text((520, 500), "3 tiếng trước", 34, "#7A8088")
    p.oval(170, 210, 100, 100, "#FFFFFF", w=8)
    p.line([(170, 210), (170, 140)], 8); p.line([(170, 210), (222, 238)], 8, ACC)
    p.rect([810, 520, 930, 620], "#C97B4A", 10)                         # chậu cây héo
    p.line([(870, 520), (866, 390), (800, 350)], 7, GREEN)
    p.poly([(800, 350), (760, 392), (816, 400)], GREEN, w=5)

def s_rice(p):
    p.rect([0, 0, PW, PH], "#FCE7CF", w=0)
    p.rect([0, 500, PW, PH], "#A9744F", w=6)
    p.d.pieslice([100 * 2, 280 * 2, 440 * 2, 610 * 2], 0, 180, fill="#D9EAF7", outline=INK, width=12)
    p.oval(270, 410, 170, 70, "#FFFFFF")
    p.oval(270, 380, 118, 58, "#FFFFFF", w=5)
    p.line([(320, 180), (292, 372)], 9, "#A9744F"); p.line([(380, 186), (322, 372)], 9, "#A9744F")
    handset(p, 600, 30, 960, 630)
    bubble(p, [660, 170, 930, 245], "Ăn cơm chưa?", 34)
    bubble(p, [632, 300, 750, 370], "Rồi.", 36, me=False)
    p.text((780, 480), "Hết.", 56, ACC)

def s_hi(p):
    p.rect([0, 0, PW, PH], "#FFF3C4", w=0)
    p.rect([90, 70, 950, 590], "#FFFFFF", 18)
    p.text((520, 140), "Toàn bộ nội dung tin nhắn:", 42)
    bubble(p, [478, 320, 562, 376], "Hi", 34)
    p.oval(520, 348, 130, 130, w=11)
    p.line([(612, 440), (760, 560)], 22, "#A9744F")

def s_bait(p):
    p.rect([0, 0, PW, PH], "#CFE9F7", w=0)
    p.rect([0, 300, PW, PH], "#6FB5DE", w=6)
    p.line([(70, 0), (560, 150)], 12, "#A9744F")
    p.line([(560, 150), (560, 330)], 3)
    bubble(p, [320, 330, 800, 410], "Bạn có mệt không?", 38)
    p.text((560, 450), "chép trên mạng", 32, "#FFFFFF")
    for x, y, c in ((190, 540, ACC), (840, 530, YEL)):
        s = 1 if x < 500 else -1
        p.oval(x, y, 92, 44, c)
        p.poly([(x - s * 86, y), (x - s * 146, y - 44), (x - s * 146, y + 44)], c)
        p.oval(x + s * 50, y - 12, 12, 12, "#FFFFFF", w=4)
        p.line([(x + s * 40, y + 16), (x + s * 70, y + 16)], 5)

def s_story(p):
    p.rect([0, 0, PW, PH], "#F6E3F0", w=0)
    p.rect([100, 30, 450, 630], INK, 34)
    p.rect([122, 76, 428, 584], "#FFE8C8", 8, w=0)
    for i in range(3):
        p.rect([140 + i * 92, 92, 222 + i * 92, 100], "#FFFFFF" if i == 0 else "#D0B79A", 3, w=0)
    p.oval(275, 320, 118, 42, "#F3D18B")
    p.d.pieslice([157 * 2, 240 * 2, 393 * 2, 460 * 2], 0, 180, fill="#FFFFFF", outline=INK, width=12)
    p.oval(250, 316, 28, 9, "#B65A3C", w=3); p.oval(310, 322, 22, 8, "#B65A3C", w=3)
    for x in (225, 275, 325):
        p.arc([x - 16, 200, x + 16, 250], 90, 270, 5, "#9AA3AE")
    p.rect([146, 520, 404, 566], "#FFFFFF", 22, w=3); p.text((275, 543), "Trả lời...", 26, "#7A8088")
    bubble(p, [510, 240, 960, 340], "Thịt đếm được thế?", 44)
    p.text((740, 410), "Vào bằng cửa sau", 40, ACC)

def s_meme(p):
    p.rect([0, 0, PW, PH], "#E7F5D9", w=0)
    p.rect([120, 40, 620, 620], "#FFFFFF", 10)
    p.text((370, 100), "KHI CRUSH CƯỜI", 46); p.text((370, 565), "VỚI MEME CỦA BẠN", 42)
    p.oval(370, 330, 158, 158, YEL)
    p.arc([270, 250, 350, 330], 200, 340, 10); p.arc([390, 250, 470, 330], 200, 340, 10)
    p.d.pieslice([278 * 2, 300 * 2, 462 * 2, 450 * 2], 0, 180, fill="#7A2B20", outline=INK, width=12)
    p.poly([(242, 330), (212, 392), (262, 392)], "#8FD3F4", w=4); p.poly([(498, 330), (478, 392), (528, 392)], "#8FD3F4", w=4)
    bubble(p, [670, 180, 950, 270], "Hahaha", 44, me=False)
    bubble(p, [710, 340, 950, 430], "Rồi sao?", 40)

def s_copier(p):
    p.rect([0, 0, PW, PH], "#E8E4F5", w=0)
    p.rect([0, 540, PW, PH], "#BDB5DB", w=6)
    p.rect([260, 180, 760, 560], "#D9DDE3", 14)
    p.rect([240, 130, 780, 196], "#9AA3AE", 10)
    p.rect([310, 300, 620, 350], INK, 8)
    p.text((510, 250), "MÁY PHOTO", 44)
    p.oval(690, 260, 22, 22, GREEN, w=5)
    for k in range(3):
        p.rect([770 + k * 6, 330 - k * 10, 940 + k * 6, 400 - k * 10], "#FFFFFF", 4, w=4)
    p.text((862, 345), "Tài liệu", 28)

def s_night(p):
    p.rect([0, 0, PW, PH], "#1F2A4D", w=0)
    p.rect([70, 60, 450, 370], "#0F1730", 8, line="#FFFFFF")
    p.oval(320, 170, 62, 62, "#FFF6C8", w=0); p.oval(346, 150, 54, 54, "#0F1730", w=0)
    for x, y in ((130, 110), (200, 250), (390, 300), (120, 310)):
        p.oval(x, y, 6, 6, "#FFFFFF", w=0)
    p.rect([560, 70, 950, 230], "#0F1730", 14, line="#FFFFFF")
    p.text((755, 150), "02:00", 100, "#FF6A5A")
    p.rect([60, 480, 620, 620], "#5C6FA8", 20, line="#FFFFFF")
    p.oval(170, 465, 90, 42, "#FFFFFF")
    bubble(p, [640, 330, 950, 430], "Ngủ chưa?", 50)
    p.text((795, 510), "Câu hỏi không ai cần", 34, "#FFFFFF")

def s_album(p):
    p.rect([0, 0, PW, PH], "#DFF1EE", w=0)
    p.rect([90, 90, 500, 500], ACC, 12)
    p.oval(295, 295, 160, 160, INK, w=0)
    p.oval(295, 295, 112, 112, "#3F4A5A", w=0)
    p.oval(295, 295, 56, 56, YEL, w=5); p.oval(295, 295, 12, 12, INK, w=0)
    bubble(p, [540, 180, 960, 280], "Bài nào đỉnh nhất?", 42)
    bubble(p, [540, 340, 900, 430], "Cậu cũng nghe à?!", 38, me=False)
    p.text((295, 560), "Nghe lâu chưa?", 44)

def s_stop(p):
    p.rect([0, 0, PW, PH], "#FFE0DA", w=0)
    handset(p, 90, 30, 430, 630)
    for y in (140, 240, 340):
        bubble(p, [190, y, 386, y + 66], "Sao không rep?", 25)
    p.text((288, 460), "Đã xem", 28, "#7A8088")
    cx, cy, r = 730, 330, 240
    pts = [(cx + r * math.cos(math.radians(22.5 + i * 45)), cy + r * math.sin(math.radians(22.5 + i * 45))) for i in range(8)]
    p.poly(pts, "#D93A2B", w=12)
    p.text((cx, cy), "DỪNG", 110, "#FFFFFF")

def s_goodchat(p):
    p.rect([0, 0, PW, PH], "#DFF5E3", w=0)
    handset(p, 300, 30, 740, 630)
    bubble(p, [440, 110, 700, 180], "Quán đó ở đâu?", 30)
    bubble(p, [340, 215, 640, 285], "Gần trường mình!", 30, me=False)
    bubble(p, [460, 320, 700, 390], "Đi thử không?", 32)
    bubble(p, [340, 425, 470, 490], "...", 44, me=False)
    for x, y, r in ((160, 200, 40), (880, 170, 52), (890, 480, 34)):
        p.oval(x - r * .5, y, r * .6, r * .6, ACC); p.oval(x + r * .5, y, r * .6, r * .6, ACC)
        p.poly([(x - r * 1.06, y + r * .18), (x + r * 1.06, y + r * .18), (x, y + r * 1.4)], ACC, w=0)

# tranh video 22: cuối tháng
def s_taped(p):
    p.rect([0, 0, PW, PH], "#FCEBD2", w=0)
    p.rect([90, 170, 700, 490], "#CDE6C6", 10)
    p.text((295, 330), "20.000", 110, "#2E7D5B")
    p.line([(590, 170), (570, 240), (610, 300), (567, 370), (605, 430), (590, 490)], 5)
    p.poly([(555, 150), (625, 150), (630, 510), (550, 510)], "#FFF0A8", w=3, line="#D9C777")
    p.rect([770, 110, 970, 370], "#FFFFFF", 12)
    p.rect([770, 110, 970, 180], ACC, 12)
    p.text((870, 145), "THÁNG NÀY", 28, "#FFFFFF"); p.text((870, 275), "20", 110)
    p.text((395, 570), "Còn đúng 50k", 52, ACC)

def s_noodle(p):
    p.rect([0, 0, PW, PH], "#FFF3C4", w=0)
    p.rect([0, 530, PW, PH], "#A9744F", w=6)
    p.rect([120, 300, 560, 530], "#D9DDE3", 24)
    p.oval(340, 300, 220, 46, "#F3D18B")
    for x in (220, 290, 360, 430):
        p.arc([x - 26, 276, x + 26, 318], 180, 360, 6, "#D8A94E")
    for x in (230, 340, 450):
        p.arc([x - 20, 160, x + 20, 260], 90, 270, 6, "#9AA3AE")
    for k, (x, y) in enumerate(((640, 440), (780, 440), (710, 340), (710, 240))):
        p.rect([x, y, x + 150, y + 96], "#E8552D" if k % 2 else YEL, 12)
        p.text((x + 75, y + 48), "MÌ", 40, INK)

def s_share(p):
    p.rect([0, 0, PW, PH], "#E3ECF7", w=0)
    p.rect([0, 470, PW, PH], "#A9744F", w=6)
    p.rect([320, 310, 720, 500], "#FFFFFF", 18)
    p.oval(450, 390, 90, 56, "#FFFFFF", w=5); p.oval(600, 400, 72, 44, "#F3D18B", w=5)
    p.line([(0, 110), (440, 370)], 10, "#A9744F"); p.line([(0, 150), (420, 382)], 10, "#A9744F")
    p.line([(PW, 200), (640, 380)], 10, "#A9744F"); p.line([(PW, 240), (660, 392)], 10, "#A9744F")
    bubble(p, [300, 60, 760, 150], "Cho tớ thử một miếng", 40, me=False)

def s_village(p):
    p.rect([0, 0, PW, PH], "#CFE9F7", w=0)
    p.oval(880, 100, 56, 56, YEL)
    p.rect([0, 400, PW, PH], "#A8D59B", w=6)
    p.rect([230, 280, 620, 500], "#FFF3DE", 6)
    p.poly([(190, 280), (425, 130), (660, 280)], "#C65A3A")
    p.rect([385, 370, 465, 500], "#A9744F", 6)
    p.rect([270, 340, 345, 420], "#CFE9F7", 4); p.rect([505, 340, 580, 420], "#CFE9F7", 4)
    p.line([(830, 500), (830, 290)], 20, "#8D6B4F")
    p.oval(830, 240, 104, 94, GREEN)
    bubble(p, [40, 50, 370, 130], "Ăn đi con!", 44, me=False)

def s_seminar(p):
    p.rect([0, 0, PW, PH], "#E8E4F5", w=0)
    p.rect([230, 40, 810, 300], "#FFFFFF", 10)
    p.text((520, 130), "HỘI THẢO", 46, BLUE); p.text((520, 210), "CHUYỂN ĐỔI SỐ", 54)
    for y in (420, 520):
        for x in range(80, 700, 130):
            p.rect([x, y, x + 96, y + 70], "#6C7AA8", 10)
    p.rect([740, 400, 990, 590], "#FFFFFF", 10)
    p.text((865, 440), "TIỆC NHẸ", 36, ACC)
    for x in (810, 920):
        p.oval(x, 530, 48, 38, "#FFF6E8", w=5)

def s_cook(p):
    p.rect([0, 0, PW, PH], "#E7F5D9", w=0)
    p.rect([0, 480, PW, PH], "#C7B299", w=6)
    p.rect([70, 300, 340, 480], "#D9DDE3", 20); p.oval(205, 300, 138, 28, "#F7F7F2")
    p.oval(490, 442, 106, 38, "#3F4A5A"); p.line([(590, 442), (720, 420)], 12, "#3F4A5A")
    p.oval(490, 430, 72, 22, "#F3D18B", w=4)
    p.rect([640, 50, 980, 340], "#FFFFFF", 6)
    p.text((810, 100), "LỊCH RỬA BÁT", 34, ACC)
    for k, s in enumerate(("T2: Bạn A", "T3: Bạn B", "T4: Bạn C")):
        p.text((810, 170 + k * 56), s, 32)
    p.oval(810, 50, 10, 10, ACC, w=3)

def s_coupon(p):
    p.rect([0, 0, PW, PH], "#F6E3F0", w=0)
    handset(p, 130, 30, 490, 630)
    p.rect([174, 180, 446, 360], YEL, 12)
    p.text((310, 240), "GIẢM 15K", 44, ACC); p.text((310, 310), "đơn từ 99k", 32)
    p.rect([190, 410, 430, 480], ACC, 14, w=0); p.text((310, 445), "Mua ngay", 30, "#FFFFFF")
    p.rect([600, 170, 960, 340], "#0F1730", 14)
    p.text((780, 255), "00:00", 90, "#FF6A5A")
    p.text((780, 420), "Canh mã giữa đêm", 42)

def s_thrift(p):
    p.rect([0, 0, PW, PH], "#FCE7CF", w=0)
    for k, c in enumerate((BLUE, ACC, GREEN)):
        p.rect([80 + k * 12, 470 - k * 80, 430 + k * 12, 550 - k * 80], c, 8)
        p.text((255 + k * 12, 510 - k * 80), "GIÁO TRÌNH", 34, "#FFFFFF")
    p.line([(520, 90), (960, 90)], 10, "#A9744F")
    p.arc([700, 90, 760, 150], 180, 360, 6)
    p.poly([(730, 150), (600, 230), (640, 300), (660, 280), (660, 520), (800, 520), (800, 280), (820, 300), (860, 230)], "#3B7DD8")
    p.rect([560, 430, 710, 520], YEL, 8); p.text((635, 475), "30k", 44)

def s_callmom(p):
    p.rect([0, 0, PW, PH], "#FFF0DD", w=0)
    handset(p, 110, 30, 470, 630)
    p.oval(290, 220, 74, 74, "#F4C9A0", w=6)
    p.oval(262, 210, 8, 8, INK, w=0); p.oval(318, 210, 8, 8, INK, w=0)
    p.arc([258, 214, 322, 262], 25, 155, 5)
    p.text((290, 340), "Mẹ", 54); p.text((290, 400), "đang gọi...", 32, "#7A8088")
    p.oval(290, 520, 40, 40, GREEN, w=5)
    bubble(p, [560, 130, 950, 230], "Ăn cơm chưa con?", 42, me=False)
    p.rect([620, 400, 880, 560], "#D9DDE3", 20)
    p.oval(750, 400, 130, 30, "#F3D18B")
    for x in (680, 750, 820):
        p.arc([x - 16, 310, x + 16, 380], 90, 270, 5, "#9AA3AE")

def s_loan(p):
    p.rect([0, 0, PW, PH], "#FFE0DA", w=0)
    p.rect([120, 30, 480, 630], INK, 34)
    p.rect([146, 90, 454, 590], "#FFFFFF", 8, w=0)
    p.text((300, 170), "VAY NHANH", 46, ACC); p.text((300, 240), "5 PHÚT", 46, ACC)
    p.text((300, 340), "Không thế chấp", 32)
    p.rect([190, 420, 410, 490], ACC, 14, w=0); p.text((300, 455), "Vay ngay", 30, "#FFFFFF")
    for k, s in enumerate(("Đòi nợ gọi", "Đòi nợ gọi", "Đòi nợ gọi")):
        bubble(p, [560 + k * 26, 140 + k * 130, 880 + k * 26, 226 + k * 130], s, 38, me=False)

def s_feast(p):
    p.rect([0, 0, PW, PH], "#DFF5E3", w=0)
    p.oval(520, 350, 360, 240, "#C9A06A")
    p.oval(520, 350, 320, 208, "#E6C698", w=4)
    p.oval(400, 290, 90, 60, "#FFFFFF"); p.oval(400, 286, 60, 36, YEL, w=4)
    p.oval(640, 290, 90, 60, "#FFFFFF"); p.oval(640, 286, 62, 36, GREEN, w=4)
    p.oval(520, 430, 100, 62, "#FFFFFF"); p.oval(520, 426, 68, 38, "#D9583B", w=4)
    for x, y in ((120, 150), (920, 150), (120, 540), (920, 540)):
        p.oval(x, y, 62, 44, "#FFFFFF"); p.oval(x, y - 8, 44, 24, "#FFFFFF", w=4)

@lru_cache(maxsize=16)
def scene_img(name):
    p = Pen(PW, PH, PAPER)
    globals()[f"s_{name}"](p)
    p.d.rectangle([0, 0, PW * 2 - 1, PH * 2 - 1], outline=INK, width=16)
    return p.done().convert("RGB")

# ----------------------------------------------------------------- chữ bật lên
@lru_cache(maxsize=256)
def word_img(text, size, color, angle, limit=620):
    f = hf(size)
    while f.getlength(text) > limit and size > 40:
        size -= 6; f = hf(size)
    box = f.getbbox(text)
    im = Image.new("RGBA", (box[2] + 60, box[3] + 50), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((30, 15), text, font=f, fill=color, stroke_width=7, stroke_fill=PAPER)
    return im.rotate(angle, Image.BICUBIC, expand=True)

def paste_c(im, spr, x, y, s=1.0):
    if s <= .02:
        return
    if abs(s - 1) > .01:
        spr = spr.resize((max(2, int(spr.width * s)), max(2, int(spr.height * s))), Image.BILINEAR)
    im.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)

def pop_at(i, n, d):
    return .08 + i * (d * .7 / max(n, 1))

def lay_scene(im, tb, d, sec):
    prog = tb / max(d, .1)
    z = 1.0 + .08 * prog                                               # tranh đẩy gần chậm cho có chuyển động
    src = scene_img(sec["scene"])
    w, h = int(PW / z), int(PH / z)
    crop = src.crop(((PW - w) // 2, (PH - h) // 2, (PW + w) // 2, (PH + h) // 2)).resize((PW, PH), Image.BILINEAR)
    panel = crop.convert("RGBA").rotate(-1.5, Image.BILINEAR, expand=True)
    x = 1290 + (1 - ease(tb / .32)) * 1100
    paste_c(im, panel, x, 470)

def lay_pop(im, t, d, beat):
    words = beat.get("pop", [])
    slots = SLOT[min(len(words), 4)] if words else []
    colors = (ACC, BLUE, GREEN, INK)
    for i, w in enumerate(words[:4]):
        a = pop_at(i, len(words), d)
        if t < a:
            continue
        spr = word_img(w, 74, colors[i % 4], (-4, 3, -2, 5)[i % 4])
        x, y = slots[i]
        paste_c(im, spr, x, y + math.sin((t + i) * 2.2) * 5, back((t - a) / .24))

def lay_big(im, t, d, beat):
    spr = word_img(beat["big"], 132, ACC, -2, 1040)
    paste_c(im, spr, 1210, 400, back(t / .26))
    full = min(1000, spr.width - 60)
    w = full * ease((t - .25) / .35)
    if w > 4:
        dr = ImageDraw.Draw(im)
        dr.line([(1210 - full / 2, 520), (1210 - full / 2 + w, 508)], fill=YEL, width=16)

@lru_cache(maxsize=64)
def stamp_img(text):
    f = hf(70)
    w = int(f.getlength(text)) + 90
    im = Image.new("RGBA", (w + 20, 180), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 20, w + 10, 160], 22, outline=ACC, width=10)
    d.text((w // 2 + 10, 88), text, font=f, fill=ACC, anchor="mm")
    return im.rotate(8, Image.BICUBIC, expand=True)

def stamp_time(d):
    return max(.8, d * .45)

def lay_score(im, t, d, sec):
    x0, y0 = 90 - (1 - ease(t / .3)) * 1300, 130
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([x0, y0, x0 + 1120, y0 + 680], 24, fill="#FFFFFF", outline=INK, width=7)
    for k in range(1, 6):
        dr.line([(x0 + 40, y0 + k * 112), (x0 + 1080, y0 + k * 112)], fill="#D8E6F3", width=3)
    names = sec.get("score_names") or [n for n, _ in SCORE]
    for k, (label, key) in enumerate(zip(names, (key for _, key in SCORE))):
        y = y0 + 58 + k * 112
        dr.text((x0 + 60, y), label, font=hf(54), fill=INK, anchor="lm")
        v = int(sec.get(key, 0))
        for j in range(5):
            on = j + 1 <= v and t > .25 + k * .2 + j * .08
            cx, cy = x0 + 440 + j * 112, y
            pts = []
            for q in range(10):
                r = 42 if q % 2 == 0 else 19
                ang = -math.pi / 2 + q * math.pi / 5
                pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
            dr.polygon(pts, fill=YEL if on else "#EFE8D8", outline=INK if on else "#CFC6B2")
    a = stamp_time(d)
    if t > a and sec.get("stamp"):
        paste_c(im, stamp_img(sec["stamp"]), x0 + 830, y0 + 450, 1 + 1.3 * (1 - ease((t - a) / .13)))
    if t > a + .2:
        dr.text((x0 + 60, y0 + 590), sec["verdict"], font=hf(46), fill=INK, anchor="lm")

# ----------------------------------------------------------------- khung hình
def layout(beat):
    return "score" if beat.get("score") else "big" if beat.get("big") else "pop" if beat.get("pop") else "scene"

def render_frame(t, dur, sec, ctx):
    starts, beats = sec["_starts"], sec["beats"]
    k = max(i for i, a in enumerate(starts) if a <= t)
    beat, tb = beats[k], t - starts[k]
    d = (starts[k + 1] if k + 1 < len(starts) else dur) - starts[k]
    kind = layout(beat)
    im = Image.new("RGBA", (W, H), PAPER)
    dr = ImageDraw.Draw(im)
    dr.line([(0, 918), (W, 906)], fill="#E3DCCB", width=6)

    if kind == "scene":
        lay_scene(im, tb, d, sec)
    elif kind == "big":
        lay_big(im, tb, d, beat)
    elif kind == "pop":
        lay_pop(im, tb, d, beat)
    else:
        lay_score(im, tb, d, sec)

    prev = CHAR_X[layout(beats[k - 1])] if k else -380
    x = prev + (CHAR_X[kind] - prev) * ease(tb / (.34 if k else .55))
    talking = t < sec["_voice"] - .15
    mouth = int(talking and int(t * 7.5) % 2 == 0)
    blink = int((t % 3.3) < .13)
    arm = 2 + int(round(2 * math.sin(t * 3.1))) if talking else 1
    hop = abs(math.sin(t * 5.5)) * 8 if talking else 0
    spr = sloth(beat.get("expr", "happy"), mouth, blink, arm, sec.get("outfit", ""))
    im.paste(spr, (int(x - CW / 2), int(925 - CH - hop)), spr)

    if sec.get("label"):                                               # nhãn góc trên
        f = hf(40); w = f.getlength(sec["label"])
        dr.rectangle([30, 26, 66 + w, 92], fill=YEL)
        dr.text((48, 58), sec["label"], font=f, fill=INK, anchor="lm")
    if t < .34:                                                        # mảng màu lướt qua khi chuyển phần
        q = ease(t / .34) * (W + 500)
        dr.polygon([(q, 0), (W + 500, 0), (W + 500, H), (q - 300, H)], fill=YEL)

    # máy quay: đẩy gần chậm, đấm nhẹ đầu câu, rung khi đóng dấu
    z = 1 + .028 * min(1, tb / max(d, .1)) + .022 * (1 - ease(tb / .2))
    sx = sy = 0
    hit = None
    if kind == "score" and sec.get("stamp"):
        hit = tb - stamp_time(d)
    elif beat.get("shake"):
        hit = tb - .05
    if hit is not None and 0 <= hit < .32:
        amp = 16 * (1 - hit / .32)
        sx, sy = amp * math.sin(hit * 90), amp * math.cos(hit * 70)
    a = 1 / z
    return im.convert("RGB").transform((W, H), Image.AFFINE,
                                       (a, 0, W / 2 * (1 - a) + sx, 0, a, H / 2 * (1 - a) + sy), Image.BILINEAR)

# ----------------------------------------------------------------- âm thanh
FX = {"pop": ["-f", "lavfi", "-i", "aevalsrc=0.6*sin(2*PI*(500+2600*t)*t)*exp(-t*35):d=0.14"],
      "whoosh": ["-f", "lavfi", "-i", "anoisesrc=d=0.42:c=pink:a=0.55"],
      "thump": ["-f", "lavfi", "-i", "aevalsrc=0.9*sin(2*PI*85*t)*exp(-t*14)+0.25*sin(2*PI*1200*t)*exp(-t*60):d=0.35"]}

def fx_file(name):
    f = SFX / f"fx_{name}.wav"
    if not f.exists():
        af = ["-af", "highpass=f=900,afade=t=in:d=0.12,afade=t=out:st=0.12:d=0.3"] if name == "whoosh" else []
        run(["ffmpeg", "-y", *FX[name], *af, "-ar", "44100", "-ac", "2", str(f)])
    return f

def fx_events(sec, dur):
    """Danh sách (giây, file, âm lượng) khớp với lúc chữ bật và lúc đóng dấu."""
    ev = [(0.0, fx_file("whoosh"), .5)]
    starts = sec["_starts"]
    for k, beat in enumerate(sec["beats"]):
        s = starts[k]
        d = (starts[k + 1] if k + 1 < len(starts) else dur) - s
        n = len(beat.get("pop", []))
        ev += [(s + pop_at(i, n, d), fx_file("pop"), .55) for i in range(min(n, 4))]
        if beat.get("big"):
            ev.append((s, fx_file("pop"), .7))
        if beat.get("score") and sec.get("stamp"):
            ev.append((s + stamp_time(d), fx_file("thump"), .7))
        if beat.get("sfx"):
            ev.append((s + .05, SFX / beat["sfx"], .6))
    return ev

def mix_audio(wav, ev, dur, out, wd):
    cmd = ["ffmpeg", "-y", "-i", wav.name]
    fc = [f"[0:a]apad=whole_dur={dur:.3f}[v]"]
    labels = "[v]"
    for i, (t, f, vol) in enumerate(ev, 1):
        cmd += ["-i", rel(f, wd)]
        ms = int(t * 1000)
        fc.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[f{i}]")
        labels += f"[f{i}]"
    fc.append(f"{labels}amix=inputs={len(ev) + 1}:duration=first:normalize=0[a]")
    run(cmd + ["-filter_complex", ";".join(fc), "-map", "[a]", "-t", f"{dur:.3f}", out.name], cwd=wd)

# ----------------------------------------------------------------- dựng
def voice(i, lines, wd, cfg):
    wavs, groups, cur, starts = [], [], 0.0, []
    for k, sent in enumerate(lines):
        starts.append(cur)
        spoken = lmg.speakable(sent, cfg)
        mp3 = wd / f"v{i}_{k}.mp3"; wav = wd / f"v{i}_{k}.wav"
        words = tts(spoken, cfg["voice"], cfg["rate"], mp3)
        trim = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                "silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.22")
        run(["ffmpeg", "-y", "-i", mp3.name, "-af", trim, "-ar", "44100", "-ac", "2", wav.name], cwd=wd)
        lead = words[0][0] if words else 0
        groups += [(a - lead + cur, b - lead + cur, txt) for a, b, txt in group_words(words, spoken, max_chars=42)]
        wavs.append(wav); cur += probe_duration(wav)
    (wd / f"v{i}.txt").write_text("".join(f"file '{w.name}'\n" for w in wavs), encoding="utf-8")
    out = wd / f"v{i}.wav"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", f"v{i}.txt", "-c", "copy", out.name], cwd=wd)
    return out, groups, cur, starts

def render_section(i, sec, wd, cfg, ctx):
    wav, groups, vdur, starts = voice(i, sec["lines"], wd, cfg)
    if len(sec["beats"]) != len(sec["lines"]):
        raise ValueError(f"Phần {sec.get('label') or sec['title']}: số beats phải bằng số lines")
    sec["_starts"], sec["_voice"] = starts, vdur
    dur = vdur + (1.1 if sec.get("stamp") else .35)                    # giữ thêm để kịp nhìn dấu
    ass = wd / f"s{i}.ass"
    write_ass(ass, groups, dur, cfg, y_center=1022)
    ass.write_text(ass.read_text(encoding="utf-8").replace(",82,", ",44,", 1).replace(",9,0,5,", ",5,0,5,", 1), encoding="utf-8")
    aud = wd / f"a{i}.wav"
    mix_audio(wav, fx_events(sec, dur), dur, aud, wd)
    fc = f"[0:v]subtitles={ass.name}:fontsdir={rel(FONTS, wd)},format=yuv420p[v]"
    out = wd / f"s{i}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", aud.name, "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                          "-t", f"{dur:.3f}", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                          "-c:a", "aac", "-ar", "44100", "-ac", "2", out.name], stdin=subprocess.PIPE, cwd=wd)
    for f in range(int(dur * FPS) + 2):
        p.stdin.write(render_frame(f / FPS, dur, sec, ctx).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode:
        raise RuntimeError(f"Lỗi dựng phần {i}")
    print(f"   phần {i}: {dur:.1f}s", flush=True)
    return out, dur

def main():
    code = int(sys.argv[1]); test = "--test" in sys.argv
    pdir = lmg.PROJECTS / f"{code:02d}"; wd = pdir / "_build"; wd.mkdir(exist_ok=True)
    spec = yaml.safe_load((pdir / "script.yaml").read_text(encoding="utf-8"))
    cfg = lmg.load_config()
    items = spec["items"]
    for n, it in enumerate(items, 1):
        it["label"] = f"{spec.get('item_word', 'Cách')} {n}/{len(items)}: {it['title']}"
        it["score_names"] = spec.get("score_names")
    plan = [spec["intro"], *items, spec["warning"], spec["outro"]]
    if test:
        plan = plan[:2]
    lmg.prefetch_tts([lmg.speakable(x, cfg) for sec in plan for x in sec["lines"]], cfg, wd / "p.mp3")
    parts = [render_section(i, sec, wd, cfg, {}) for i, sec in enumerate(plan)]
    lmg.finish(pdir, code, spec, parts, wd, cfg)

if __name__ == "__main__":
    main()
