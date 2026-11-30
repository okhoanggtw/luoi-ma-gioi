"""Tìm video Threads theo nhiều chủ đề và tạo phiếu duyệt trong một lần chạy."""

import argparse
import csv
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit
import uuid

from tim_video_threads import SearchError, find_videos, post_url, spreadsheet_text


STUDIO = Path(__file__).resolve().parent
DEMO = STUDIO.parent / "demo-thuyet-trinh" / "threads"
FIELDS = ("chu_de", "tu_khoa", "tac_gia", "ngay_dang", "noi_dung", "link_goc",
          "nguon_xac_minh", "trang_thai_duyet")


def add_candidate(candidates, topic, query, link, author, date, caption, source):
    url = post_url(link)
    if url is None:
        return
    # Threads .net and .com permalinks may refer to the same post.
    match = re.fullmatch(r"/@[A-Za-z0-9_.-]+/post/([A-Za-z0-9_-]+)/?", urlsplit(url).path)
    if match is None:
        return
    shortcode = match[1]
    if shortcode not in candidates:
        candidates[shortcode] = {
            "chu_de": [], "tu_khoa": [], "tac_gia": author, "ngay_dang": date,
            "noi_dung": " ".join(caption.split())[:280], "link_goc": url,
            "nguon_xac_minh": source, "trang_thai_duyet": "Chờ người dùng duyệt",
        }
    row = candidates[shortcode]
    for field, value in (("chu_de", topic), ("tu_khoa", query)):
        if value not in row[field]:
            row[field].append(value)


def search_topics(topics, token, order, limit):
    candidates = {}
    completed = []
    for name, topic in topics.items():
        for query in topic["tu_khoa"]:
            print(f"Đang tìm {topic['ten']} / {query}", flush=True)
            try:
                posts = find_videos(query, token, order, limit, pages=1)
            except SearchError as exc:
                if not completed:
                    raise
                return candidates, completed, f"Dừng tại từ khóa “{query}”. {exc}"
            completed.append(query)
            for post in posts:
                add_candidate(candidates, name, query, post["permalink"], post.get("username") or "",
                              post.get("timestamp") or "", post.get("text") or "", "Threads Keyword Search API")
    return candidates, completed, None


def import_web_results(path, topics):
    candidates = {}
    observed = set()
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        required = {"tu_khoa", "media_type", "link_goc", "nguon_xac_minh"}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError("CSV web thiếu cột bắt buộc. Dùng các cột trong ket_qua_web_mau.csv.")
        for post in rows:
            query = (post["tu_khoa"] or "").strip()
            evidence = (post["nguon_xac_minh"] or "").strip()
            if post["media_type"] != "VIDEO" or not evidence or not post_url(post["link_goc"]):
                continue
            for name, topic in topics.items():
                if query.casefold() in {word.casefold() for word in topic["tu_khoa"]}:
                    observed.add(query)
                    add_candidate(candidates, name, query, post["link_goc"], post.get("tac_gia") or "",
                                  post.get("ngay_dang") or "", post.get("noidung") or "", evidence)
    return candidates, sorted(observed), None


def markdown_text(value):
    # Labels come from web metadata. Keep them as text in the review document.
    return str(value).replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]").replace("<", "&lt;").replace(">", "&gt;")


def make_review(topics, candidates, completed, error, mode):
    lines = ["# Phiếu duyệt video Threads", "", f"**Nguồn dữ liệu** · {mode}",
             f"Sau khi gộp trùng, có {len(candidates)} bài kèm video.",
             f"**Từ khóa đã chạy hoặc có dữ liệu** · {', '.join(completed) or 'chưa có'}", ""]
    if error:
        lines.extend([f"**Lượt tìm chưa hoàn tất.** {error}", ""])
    used = set()
    for slug, topic in topics.items():
        lines.extend([f"## {topic['ten']}", ""])
        matches = [row for row in candidates if slug in row["chu_de"]]
        options = [row for row in matches if row["link_goc"] not in used]
        if options:
            recommended = options[0]
            used.add(recommended["link_goc"])
            lines.extend([f"**Bài đề xuất duyệt** · {markdown_text(recommended['tac_gia'] or 'Tác giả trên Threads')} "
                          f"· [mở bài gốc]({recommended['link_goc']})", "",
                          markdown_text(recommended["noi_dung"]), ""])
        elif matches:
            lines.extend(["Các bài của chủ đề này đã được đề xuất ở mục trước. Xem thêm trong danh_sach_video.csv.", ""])
        else:
            lines.extend(["Chưa có bài phù hợp trong dữ liệu của lượt này.", ""])
        draft = topic["kich_ban"]
        lines.extend([f"**Kịch bản gốc gợi ý · {draft['tieu_de']}**", ""])
        for duration, scene, voice in draft["canh"]:
            lines.append(f"- **{duration}** · {scene} Đọc “{voice}”")
        lines.extend(["", f"Caption gợi ý. {draft['caption']}", ""])
    return "\n".join(lines) + "\n"


def save_run(root, mode_key, mode, topics, candidates, completed, error):
    root.mkdir(parents=True, exist_ok=True)
    suffix = f"{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}"
    destination = root / f"{mode_key}_{suffix}"
    pending = root / f".{destination.name}.tmp"
    pending.mkdir()
    try:
        ranked = sorted(candidates.values(), key=lambda row: -len(row["tu_khoa"]))
        with (pending / "danh_sach_video.csv").open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=FIELDS)
            writer.writeheader()
            for candidate in ranked:
                writer.writerow({
                    field: spreadsheet_text(" / ".join(candidate[field]) if isinstance(candidate[field], list)
                                            else candidate[field])
                    for field in FIELDS
                })
        review = make_review(topics, ranked, completed, error, mode)
        (pending / "phieu_duyet.md").write_text(review, encoding="utf-8")
        pending.rename(destination)
    finally:
        if pending.exists():
            shutil.rmtree(pending)
    return destination


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chu-de", nargs="+", metavar="MA", help="Ví dụ: yeu-duong hoc-tap doi-song-sinh-vien")
    parser.add_argument("--order", type=str.upper, choices=("RECENT", "TOP"), default="TOP")
    parser.add_argument("--limit", type=int, choices=range(1, 26), default=5, metavar="1-25")
    parser.add_argument("--output", type=Path, default=DEMO / "cac_luot_chay")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--mau", action="store_true", help="Chạy lại bằng ba bài đã xác minh trên giao diện Threads")
    source.add_argument("--web-csv", type=Path, help="Đọc CSV do agent xác minh trên web")
    args = parser.parse_args(argv)
    try:
        topics = json.loads((STUDIO / "chu_de_threads.json").read_text(encoding="utf-8"))
        requested = args.chu_de or list(topics)
        unknown = set(requested) - set(topics)
        if unknown:
            parser.error(f"Chủ đề chưa có: {', '.join(sorted(unknown))}. Dùng: {', '.join(topics)}.")
        selected = {key: topics[key] for key in requested}
        if args.mau or args.web_csv:
            web_data = DEMO / "ket_qua_web_mau.csv" if args.mau else args.web_csv
            mode_key = "mau" if args.mau else "web"
            mode = "Bản mẫu quan sát trên giao diện Threads" if args.mau else "Bảng do agent thu thập trên web"
            candidates, completed, failure = import_web_results(web_data, selected)
        else:
            token = os.environ.get("THREADS_ACCESS_TOKEN", "").strip()
            if not token:
                print("Thiếu THREADS_ACCESS_TOKEN. Thêm --mau để chạy với dữ liệu đã xác minh trên Threads.",
                      file=sys.stderr)
                return 2
            mode_key, mode = "api", "Threads Keyword Search API"
            candidates, completed, failure = search_topics(selected, token, args.order, args.limit)
        destination = save_run(args.output, mode_key, mode, selected, candidates, completed, failure)
    except (OSError, ValueError, SearchError) as exc:
        print(f"Lượt tìm dừng lại. {exc}", file=sys.stderr)
        return 1
    print(f"{len(candidates)} bài có video. Mở phiếu duyệt tại {destination.resolve() / 'phieu_duyet.md'}")
    if failure:
        print(failure, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
