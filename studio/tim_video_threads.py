"""Tìm bài video qua Threads Keyword Search API và lưu link gốc vào CSV."""

import argparse
import csv
import json
import os
import sys
import uuid
from pathlib import Path
from urllib import error, parse, request


ENDPOINT = "https://graph.threads.com/v1.0/keyword_search"
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "demo-thuyet-trinh" / "threads" / "ket_qua_api.csv"
FIELDS = ("id", "text", "media_type", "permalink", "timestamp", "username")


class SearchError(Exception):
    pass


def api_error(status, details):
    code = details.get("code") if isinstance(details, dict) else None
    if status == 401 or code == 190:
        return SearchError("Token Threads hết hạn hoặc không hợp lệ. Hãy cấp lại token.")
    if status == 429 or code in (4, 17, 32, 613):
        return SearchError("Đã chạm giới hạn truy vấn của Meta. Hãy thử lại sau.")
    if status == 403 or code in (10, 200):
        return SearchError("Meta từ chối truy cập. Kiểm tra quyền threads_basic và threads_keyword_search.")
    return SearchError(f"Meta trả lỗi API (HTTP {status}).")


def fetch_page(params, token):
    req = request.Request(f"{ENDPOINT}?{parse.urlencode(params)}", headers={"Accept": "application/json"})
    req.add_unredirected_header("Authorization", f"Bearer {token}")
    try:
        with request.urlopen(req, timeout=25) as response:
            payload = json.load(response)
    except error.HTTPError as exc:
        with exc:
            try:
                body = json.load(exc)
            except (ValueError, OSError):
                body = {}
        raise api_error(exc.code, body.get("error") if isinstance(body, dict) else {}) from None
    except (error.URLError, OSError):
        raise SearchError("Không kết nối được Threads API. Kiểm tra Internet rồi chạy lại.") from None
    except ValueError:
        raise SearchError("Threads API trả về dữ liệu không đọc được.") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        if isinstance(payload, dict) and "error" in payload:
            raise api_error(200, payload["error"])
        raise SearchError("Phản hồi của Threads API thiếu danh sách bài đăng.")
    return payload


def post_url(value):
    if not isinstance(value, str):
        return None
    try:
        url = parse.urlsplit(value)
        permitted = ("www.threads.com", "threads.com", "www.threads.net", "threads.net")
        if url.scheme == "https" and url.netloc.lower() in permitted and "/post/" in url.path:
            return parse.urlunsplit((url.scheme, url.netloc, url.path, "", ""))
    except ValueError:
        pass
    return None


def find_videos(query, token, order, limit, pages):
    params = {"q": query, "media_type": "VIDEO", "search_type": order, "fields": ",".join(FIELDS)}
    videos = {}
    cursors = set()
    for _ in range(pages):
        params["limit"] = min(100, limit - len(videos))
        page = fetch_page(params, token)
        for item in page["data"]:
            if not isinstance(item, dict) or item.get("media_type") != "VIDEO":
                continue
            link = post_url(item.get("permalink"))
            post_id = item.get("id")
            if link and isinstance(post_id, str) and post_id and post_id not in videos:
                videos[post_id] = {**item, "permalink": link}
                if len(videos) == limit:
                    return list(videos.values())
        paging = page.get("paging") or {}
        cursor = (paging.get("cursors") or {}).get("after")
        if not paging.get("next") or not isinstance(cursor, str) or not cursor or cursor in cursors:
            break
        cursors.add(cursor)
        params["after"] = cursor
    return list(videos.values())


def spreadsheet_text(value):
    text = str(value or "")
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        return "'" + text
    return text


def save_csv(output, query, videos):
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_name(f".{output.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temp.open("x", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=("query", *FIELDS))
            writer.writeheader()
            for item in videos:
                row = {field: spreadsheet_text(item.get(field)) for field in FIELDS}
                writer.writerow({"query": spreadsheet_text(query), **row})
        os.replace(temp, output)
    finally:
        temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", help="Từ khóa, ví dụ: ôn thi")
    parser.add_argument("--order", type=str.upper, choices=("RECENT", "TOP"), default="RECENT")
    parser.add_argument("--limit", type=int, default=10, help="Số video tối đa muốn giữ (1–500, mặc định 10)")
    parser.add_argument("--pages", type=int, default=1, help="Số trang tối đa nếu API cấp cursor (1–5)")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Đường dẫn CSV kết quả")
    args = parser.parse_args(argv)
    if not 1 <= args.pages <= 5 or not 1 <= args.limit <= 500:
        parser.error("--pages phải từ 1 đến 5 và --limit từ 1 đến 500.")
    token = os.environ.get("THREADS_ACCESS_TOKEN", "").strip()
    if not token:
        print("Thiếu biến môi trường THREADS_ACCESS_TOKEN. Dùng token Threads có quyền threads_basic và "
              "threads_keyword_search. Tìm bài công khai của người khác cần Meta duyệt quyền tìm kiếm.",
              file=sys.stderr)
        return 2
    try:
        query = (args.query if args.query is not None else input("Nhập từ khóa tìm video Threads: ")).strip()
        if not query:
            parser.error("Hãy nhập một từ khóa.")
        videos = find_videos(query, token, args.order, args.limit, args.pages)
        save_csv(args.output, query, videos)
    except (KeyboardInterrupt, EOFError):
        print("Đã dừng tìm kiếm.", file=sys.stderr)
        return 1
    except (SearchError, OSError) as exc:
        print(f"Tìm kiếm chưa hoàn tất: {exc}", file=sys.stderr)
        return 1
    print(f"Tìm được {len(videos)} video. CSV: {args.output.resolve()}")
    if not videos:
        print("Thử từ khóa ngắn hơn. Với quyền tìm kiếm chưa được Meta duyệt, API chỉ tìm bài của tài khoản xác thực.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
