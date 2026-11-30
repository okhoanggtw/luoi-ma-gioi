"""Windows worker for the video drafts queued in /admin."""

import argparse
import os
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import requests
import yaml

import lmg

BUCKET = "lmg-production"
MAX_BYTES = 49_000_000  # Leave room below the Supabase Free upload limit.
ENV_FILE = lmg.ROOT.parent / "link" / ".env.local"


class Queue:
    def __init__(self, url, key):
        self.url = url.rstrip("/")
        self.session = requests.Session()
        self.session.headers["apikey"] = key
        if not key.startswith("sb_secret_"):
            self.session.headers["Authorization"] = f"Bearer {key}"

    def rows(self, method, params, values=None):
        response = self.session.request(
            method, f"{self.url}/rest/v1/production_jobs", params=params, json=values,
            headers={"Prefer": "return=representation"}, timeout=20,
        )
        response.raise_for_status()
        return response.json()

    def claim(self):
        now = datetime.now(timezone.utc)
        stale = (now - timedelta(hours=2)).isoformat()
        candidates = self.rows("GET", {
            "select": "id,project_code,status,render_token",
            "or": f"(status.eq.queued,and(status.eq.rendering,render_started_at.lt.{stale}))",
            "order": "created_at.asc", "limit": 1,
        })
        if not candidates:
            return None
        job = candidates[0]
        filters = {"id": f"eq.{job['id']}", "status": f"eq.{job['status']}"}
        if job["status"] == "rendering":
            filters["render_token"] = f"eq.{job['render_token']}"
        rows = self.rows("PATCH", filters, {
            "status": "rendering", "render_started_at": now.isoformat(),
            "render_token": str(uuid4()), "error": None,
        })
        return rows[0] if rows else None

    def finish(self, job, values):
        return self.rows("PATCH", {
            "id": f"eq.{job['id']}", "status": "eq.rendering",
            "render_token": f"eq.{job['render_token']}",
        }, values)

    def upload(self, path, video):
        with video.open("rb") as body:
            response = self.session.post(
                f"{self.url}/storage/v1/object/{BUCKET}/{path}", data=body,
                headers={"Content-Type": "video/mp4", "Cache-Control": "no-store"}, timeout=(10, 180),
            )
        if not response.ok:
            raise RuntimeError(f"Supabase Storage từ chối video (HTTP {response.status_code}).")


def connection(env_file):
    values = {}
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() in {"SUPABASE_URL", "SUPABASE_SECRET_KEY"}:
                values[name.strip()] = value.strip().strip("\"'")
    url = os.environ.get("SUPABASE_URL") or values.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SECRET_KEY") or values.get("SUPABASE_SECRET_KEY")
    if not url or not key:
        raise SystemExit("Thiếu SUPABASE_URL hoặc SUPABASE_SECRET_KEY. Xem link/README.md.")
    return Queue(url, key)


def prepare(job, work_dir):
    code = job["project_code"]
    script = lmg.PROJECTS / f"{code:02d}" / "script.yaml"
    if not script.is_file():
        raise FileNotFoundError(f"Không tìm thấy projects/{code:02d}/script.yaml.")
    spec = yaml.safe_load(script.read_text(encoding="utf-8"))
    if spec.get("mode") in {"explainer", "whatif"} or not spec.get("scenes"):
        raise ValueError("Chọn project video dọc có kịch bản và nguyên liệu.")

    video = lmg.render(code, lmg.load_config(), out_dir=work_dir)
    duration = lmg.probe_duration(video)
    if not 0 < duration <= 180 or lmg.probe_size(video) != (1080, 1920):
        raise ValueError("YouTube Shorts cần video dọc 1080×1920, tối đa 3 phút.")
    if video.stat().st_size > MAX_BYTES:
        compressed = work_dir / "short.mp4"
        video_kbps = int((MAX_BYTES - 2_000_000) * 8 / duration / 1000) - 128
        lmg.run([
            "ffmpeg", "-y", "-i", str(video), "-c:v", "libx264", "-preset", "fast",
            "-b:v", f"{video_kbps}k", "-maxrate", f"{video_kbps}k", "-bufsize", f"{video_kbps * 2}k",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(compressed),
        ])
        if compressed.stat().st_size > MAX_BYTES:
            raise ValueError("Video vượt giới hạn dung lượng Supabase Storage sau khi nén.")
        video = compressed

    caption_path = work_dir / "out" / "caption.txt"
    caption = caption_path.read_text(encoding="utf-8").strip()
    return video, spec["title"].strip()[:100], caption[:5000]


def process(queue, job):
    try:
        with tempfile.TemporaryDirectory(prefix="lmg-production-") as work_dir:
            video, title, caption = prepare(job, Path(work_dir))
            video_path = f"{job['id']}/{job['render_token']}.mp4"
            queue.upload(video_path, video)
            if queue.finish(job, {"status": "review", "video_path": video_path, "title": title, "caption": caption}):
                print(f"Video {job['project_code']:02d} đang chờ duyệt trong /admin.")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError, requests.RequestException, yaml.YAMLError) as exc:
        print(f"Dựng bản nháp thất bại: {exc}", flush=True)
        queue.finish(job, {"status": "render_failed", "error": str(exc)[-550:]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Xử lý tối đa một video rồi thoát.")
    parser.add_argument("--env-file", type=Path, default=ENV_FILE)
    args = parser.parse_args()
    queue = connection(args.env_file)
    print("Agent dựng video đang chờ công việc từ /admin.", flush=True)
    while True:
        try:
            job = queue.claim()
            if job:
                process(queue, job)
        except requests.RequestException as exc:
            print(f"Không kết nối được hàng đợi Supabase: {exc}", flush=True)
            if args.once:
                raise SystemExit(1) from None
        if args.once:
            return
        time.sleep(8)


if __name__ == "__main__":
    main()
