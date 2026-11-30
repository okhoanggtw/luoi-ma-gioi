#!/usr/bin/env python3
"""Tạo bảng cảnh để duyệt trước khi dựng. Cách dùng: python bang_canh.py 22
Ghi ra projects/<mã>/bang_canh.jpg (cảnh mở đầu từng phần), bang_chu.jpg (chữ, sổ điểm), bang_canh.md (từng câu)."""
import os, sys
from pathlib import Path
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
os.chdir(ROOT); sys.path.insert(0, str(ROOT))
import giaithich as g

KIEU = {"scene": "Tranh", "pop": "Chữ bật", "big": "Chữ lớn", "score": "Sổ điểm"}
MAT = {"happy": "vui", "sad": "buồn", "shock": "sốc", "think": "nghĩ", "tired": "mệt", "cool": "kính râm"}

def tam(sec, k):
    """Một khung hình của beat k."""
    s = dict(sec); s["beats"] = [sec["beats"][k]]; s["_starts"] = [0]; s["_voice"] = 3
    return g.render_frame(4.9 if k else 1.2, 5, s, {})

def sheet(frames, out, cols=3):
    w, h = 640, 360
    rows = (len(frames) + cols - 1) // cols
    im = Image.new("RGB", (cols * w + (cols + 1) * 10, rows * h + (rows + 1) * 10), "#444444")
    for i, f in enumerate(frames):
        im.paste(f.resize((w, h)), (10 + (i % cols) * (w + 10), 10 + (i // cols) * (h + 10)))
    im.save(out, quality=88)

def bang(ten, x, out):
    out.append(f"## {ten}\n\nTranh: `{x['scene']}`" + (f", trang phục: `{x['outfit']}`" if x.get("outfit") else "") + "\n")
    out.append("| # | Thoại | Hình | Mặt | Hiệu ứng |\n|---|---|---|---|---|")
    for i, (l, b) in enumerate(zip(x["lines"], x["beats"]), 1):
        k = next(k for k in KIEU if k in b)
        v = KIEU[k]
        if k == "pop": v += ": " + " / ".join(b["pop"])
        if k == "big": v += ": " + b["big"]
        if k == "score": v += f": dấu {x['stamp']}"
        fx = " ".join(y for y in ("rung" if b.get("shake") else "", "âm thanh" if b.get("sfx") else "") if y)
        out.append(f"| {i} | {l} | {v} | {MAT[b.get('expr', 'happy')]} | {fx} |")
    out.append("")

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    code = int(sys.argv[1])
    pdir = ROOT / "projects" / f"{code:02d}"
    spec = yaml.safe_load((pdir / "script.yaml").read_text(encoding="utf-8"))
    items = spec["items"]
    word = spec.get("item_word", "Cách")
    for n, it in enumerate(items, 1):
        it["label"] = f"{word} {n}/{len(items)}: {it['title']}"
        it["score_names"] = spec.get("score_names")
    plan = [spec["intro"], *items, spec["warning"], spec["outro"]]
    canh = []
    for sec in plan:
        k = next(i for i, b in enumerate(sec["beats"]) if b.get("scene"))
        canh.append(tam(sec, k))
    sheet(canh, pdir / "bang_canh.jpg")
    chu = []
    for sec in plan[1::2]:
        ks = [i for i, b in enumerate(sec["beats"]) if not b.get("scene")]
        chu += [tam(sec, k) for k in (ks[0], ks[len(ks) // 2], ks[-1])]
    sheet(chu, pdir / "bang_chu.jpg")
    out = [f"# Bảng cảnh video {code}", "", "Mỗi câu thoại một dòng. Xem ảnh ở `bang_canh.jpg` và `bang_chu.jpg`.", ""]
    bang("Mở đầu", spec["intro"], out)
    for n, it in enumerate(items, 1):
        bang(f"{word} {n}: {it['title']}", it, out)
    bang("Cảnh báo", spec["warning"], out); bang("Kết luận", spec["outro"], out)
    (pdir / "bang_canh.md").write_text("\n".join(out), encoding="utf-8")
    print("Đã tạo bảng cảnh:", pdir)

if __name__ == "__main__":
    main()
