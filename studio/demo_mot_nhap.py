"""Dựng video từ bộ ảnh bảo vệ, theo chế độ nhanh hoặc từng bước."""

import argparse
from datetime import datetime
from functools import partial
import os
from pathlib import Path
import shutil
import subprocess
import sys

from aiohttp import ClientError
from edge_tts.exceptions import EdgeTTSException

import lmg
import windows_voice


DEMO = Path(__file__).resolve().parents[1] / "demo-thuyet-trinh"
SOURCE = DEMO / "DEMO BAO VE"
OUTPUT = DEMO / "KET_QUA_DEMO"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}



def manual_review(project, script):
    editing = True
    while True:
        if editing:
            print("\n[2/3] Sửa kịch bản và kiểm tra ảnh")
            subprocess.Popen(["notepad.exe", str(script)])
            input("Nếu có sửa, bấm Ctrl + S. Quay lại đây và bấm Enter để cập nhật ảnh kiểm tra. ")
        revision = script.read_text(encoding="utf-8")
        try:
            spec = lmg.yaml.safe_load(revision)
        except lmg.yaml.YAMLError:
            print("Chưa đọc được kịch bản YAML. Kiểm tra lại dòng vừa sửa rồi lưu.")
            editing = True
            continue
        if not isinstance(spec, dict) or not spec.get("scenes"):
            print("Kịch bản thiếu danh sách cảnh. Sửa lại trong Notepad rồi lưu.")
            editing = True
            continue

        os.startfile(lmg.make_review_sheet(project, spec))
        print("\n[3/3] Duyệt ảnh và dựng MP4")
        while True:
            action = input("Enter để dựng Nam Minh, P + Enter để dựng Microsoft An offline, S + Enter để sửa, Q + Enter để dừng: ").strip().lower()
            if action in ("", "p", "s", "q"):
                break
        if action == "q":
            return None
        editing = action == "s"
        if editing:
            continue
        if script.read_text(encoding="utf-8") == revision:
            return action
        print("Kịch bản vừa thay đổi. Hãy xem ảnh kiểm tra mới trước khi duyệt.")


def main(step_by_step=False):
    images = [path for path in SOURCE.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS]
    if len(images) < 2:
        raise ValueError(f"Cần ít nhất hai ảnh trong {SOURCE}.")
    run = OUTPUT / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    source_copy = run / "anh_vao"
    source_copy.mkdir(parents=True)
    for image in images:
        shutil.copy2(image, source_copy / image.name)
    lmg.PROJECTS = run / "projects"
    lmg.PROJECTS.mkdir()

    if step_by_step:
        print("[1/3] Đọc ảnh nguồn và tạo kịch bản")
        print("Ảnh nguồn: " + ", ".join(path.name for path in sorted(images, key=lambda item: item.stat().st_mtime)))
    print(f"Đọc {len(images)} ảnh đã chuẩn bị từ DEMO BAO VE.", flush=True)
    config = lmg.load_config()
    code = lmg.auto_thread(source_copy, config)
    if code is None:
        raise RuntimeError("LMG Studio chưa tạo được project từ ảnh.")
    project = lmg.PROJECTS / f"{code:02d}"
    script = project / "script.yaml"
    offline = False
    if step_by_step:
        action = manual_review(project, script)
        if action is None:
            print(f"Đã dừng. Kịch bản được giữ tại {script}.")
            return
        offline = action == "p"
    else:
        spec = lmg.yaml.safe_load(script.read_text(encoding="utf-8"))
        print(f"Tiêu đề nhận được từ ảnh: {spec.get('hook_title', '')}")
        title = input("Nhập tiêu đề mới hoặc bấm Enter để giữ tiêu đề hiện tại: ").strip()
        if title:
            spec["hook_title"] = title
            script.write_text(lmg.yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
        os.startfile(lmg.make_review_sheet(project, spec))
        print(f"Đang dựng video “{spec['hook_title']}”.", flush=True)
    online_voice = partial(lmg.tts, retries=1, timeout=10, split_on_no_audio=True)
    while True:
        config["thread_tts"] = windows_voice.narrate if offline else online_voice
        voice_label = "Microsoft An offline" if offline else f"{config['voice']} ({config['rate']})"
        print(f"Dùng giọng {voice_label}.", flush=True)
        try:
            video = lmg.render(code, config)
        except (EdgeTTSException, ClientError, TimeoutError) as exc:
            print(f"Edge TTS chưa tạo được giọng Nam Minh ({type(exc).__name__}). Kịch bản đã lưu ở {script}.")
            while True:
                action = input("Enter để thử lại Nam Minh, P + Enter để dựng Microsoft An offline, Q + Enter để dừng: ").strip().lower()
                if action in ("", "p", "q"):
                    break
            if action == "q":
                return
            offline = action == "p"
        else:
            break
    print(f"Mở {video.name} và caption.txt trong thư mục kết quả.")
    os.startfile(video.parent)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tung-buoc", action="store_true", help="Tự sửa kịch bản, xem ảnh và duyệt dựng")
    args = parser.parse_args()
    try:
        main(step_by_step=args.tung_buoc)
    except (OSError, ValueError, RuntimeError, lmg.yaml.YAMLError) as exc:
        print(f"Demo dừng ở bước hiện tại: {exc}", file=sys.stderr)
        raise SystemExit(1)
