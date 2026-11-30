#!/usr/bin/env python3
"""Kiểm tra projects/<mã>/script.yaml trước khi dựng. Cách dùng: python kiem_tra_kich_ban.py 20"""
import re, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[4]
EXPR = {"happy", "sad", "shock", "think", "tired", "cool"}
KIEU = {"scene", "pop", "big", "score"}

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    code = int(sys.argv[1])
    spec = yaml.safe_load((ROOT / "projects" / f"{code:02d}" / "script.yaml").read_text(encoding="utf-8"))
    scenes = set(re.findall(r"^def s_(\w+)\(", (ROOT / "giaithich.py").read_text(encoding="utf-8"), re.M))
    code_gt = (ROOT / "giaithich.py").read_text(encoding="utf-8")
    outfits = set(re.findall(r'outfit == "(\w+)"', code_gt))
    loi = []

    def need(ten, sec, keys):
        for k in keys:
            if k not in sec:
                loi.append(f"{ten}: thiếu `{k}`")

    def beats(ten, sec, can_score):
        lines, bs = sec.get("lines") or [], sec.get("beats") or []
        if len(lines) != len(bs):
            loi.append(f"{ten}: {len(lines)} câu nhưng {len(bs)} beats")
        if sec.get("scene") and sec["scene"] not in scenes:
            loi.append(f"{ten}: chưa có tranh `{sec['scene']}`")
        for n, b in enumerate(bs, 1):
            if not KIEU & set(b):
                loi.append(f"{ten}, beat {n}: thiếu scene/pop/big/score")
            if b.get("expr", "happy") not in EXPR:
                loi.append(f"{ten}, beat {n}: nét mặt `{b['expr']}` không có")
            if b.get("sfx") and not (ROOT / "assets" / "sfx" / b["sfx"]).exists():
                loi.append(f"{ten}, beat {n}: không thấy âm thanh `{b['sfx']}`")
        if can_score and not (bs and bs[-1].get("score")):
            loi.append(f"{ten}: beat cuối phải là score")
        return len(lines)

    need("Video", spec, ["mode", "code", "title", "music", "music_volume", "intro", "items", "warning", "outro", "caption"])
    if spec.get("mode") != "explainer":
        loi.append("Video: mode phải là explainer")
    if spec.get("music") and not (ROOT / spec["music"]).exists():
        loi.append(f"Video: không thấy nhạc `{spec['music']}`")

    sn = spec.get("score_names")
    if sn is not None and (len(sn) != 3 or not all(isinstance(x, str) for x in sn)):
        loi.append('Video: score_names cần 3 chữ, đặt trong ngoặc kép (YAML đọc No thành false)')

    tong = 0
    for ten in ("intro", "warning", "outro"):
        sec = spec.get(ten) or {}
        need(ten, sec, ["label", "title", "scene", "lines", "beats"])
        tong += beats(ten, sec, False)
    for n, it in enumerate(spec.get("items") or [], 1):
        ten = f"Mục {n}"
        need(ten, it, ["title", "tien", "ranh", "hoc", "lines", "verdict", "scene", "outfit", "stamp", "beats"])
        for k in ("tien", "ranh", "hoc"):
            if k in it and it[k] not in (1, 2, 3, 4, 5):
                loi.append(f"{ten}: `{k}` phải từ 1 đến 5")
        if it.get("outfit") and it["outfit"] not in outfits:
            loi.append(f"{ten}: trang phục `{it['outfit']}` không có")
        tong += beats(ten, it, True)

    print(f"{tong} câu")
    if loi:
        print(f"{len(loi)} lỗi:", *loi, sep="\n- ")
        sys.exit(1)
    print("Kịch bản ổn.")

if __name__ == "__main__":
    main()
