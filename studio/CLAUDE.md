# Dự án: MIS cho doanh nghiệp 1 người – kênh "Lười Mà Giỏi"

Bài tập lớn môn **Phát triển Hệ thống thông tin quản lý** (PTIT), làm cá nhân. Trình bày ở buổi học cuối **06/12/2026**.
Trả lời bằng tiếng Việt, ngắn gọn, ưu tiên ví dụ có số liệu cụ thể.

## Doanh nghiệp
- Kênh video ngắn **Lười Mà Giỏi**: mẹo công nghệ & AI + series "đọc Thread" về đời sống sinh viên/đi làm.
- Handle: TikTok `@luoimagioi`, YouTube `@LuoiMaGioi`, Facebook Page `Lười Mà Giỏi`. Email kênh: luoimagioi@gmail.com
- Thu nhập: Shopee Affiliate (hoa hồng ~1,3–3,7% theo ngành, tối đa 70k/đơn), sau này TikTok Shop khi đủ 1.000 follower.
- Ưu tiên hiện tại: **kéo view trước**, affiliate sau. Đăng thủ công, máy nhắc giờ.

## Hệ thống (6 module)
| Module | Loại HT | Trạng thái |
|---|---|---|
| LMG Studio (`lmg.py`): raw.mp4 + script.yaml → video 9:16 (Edge TTS, phụ đề ASS, zoom, nút phím, màn CTA mã số) | Ứng dụng AI | Đã có, đã test |
| Telegram bot nhắc đăng + nút "Đã đăng" → `data/posts.csv` | OAS | Đã có trong `lmg.py daemon` |
| Trang link tracking `/v/{mã}?src=tt|yt|fb` → ghi `link_clicks` → redirect link affiliate kèm `sub_id=v{mã}_{src}` | TPS | Đã chạy: https://luoimagioi.vercel.app (Vercel `okhoanggtws-projects/luoimagioi`, Supabase `mzvxkqbhofjoflucetim`, Singapore) |
| CSDL PostgreSQL (`db/schema.sql`, 12 bảng + 5 view) | Nền dữ liệu | Schema đã test |
| Dashboard: phễu view→click→đơn, theo nền tảng, lãi/lỗ, A vs B | MIS/ESS | Đã chạy: `/dashboard`, số liệu tự lấy từ Buffer API mỗi ngày (`/api/sync-metrics`), nhập tay dự phòng ở `/admin` (khoá bằng ADMIN_PASSWORD). Video mới phải thêm ở `/admin` thì mới ghép được số |
| AI DSS: gợi ý giờ đăng, chủ đề, hook, sản phẩm từ dữ liệu giai đoạn A | DSS | Đã có, dạng thống kê (`link/lib/dss-core.js`), tự chạy 21:00 16/11, hiện trên `/dashboard` |

Stack đề xuất: FastAPI hoặc Next.js + Supabase (Postgres) + Vercel, tất cả free tier. Không lưu IP thô (chỉ sha256 hash).

## Thí nghiệm (lõi của báo cáo)
- Giai đoạn A (03/11–16/11): đăng theo cảm tính, xoay vòng giờ & kiểu hook. `videos.phase = 'A_baseline'`
- Giai đoạn B (17/11–30/11): đăng theo gợi ý AI DSS. `videos.phase = 'B_ai_guided'`
- Chỉ số chính: view TB/video, % xem hết, follow mới; phụ: CTR, CR, hoa hồng. Chốt số liệu 01/12.
- Tỷ lệ nội dung/tuần (14 video, 2/ngày): 8 đọc Thread, 4 mẹo quay màn hình, 2 AI 100%.

## Mốc
- Trang link chạy trước 03/11 · Dashboard trước 09/11 · DSS chạy tối 16/11 · Chốt số liệu 01/12 · Trình bày 06/12
- **Gói Claude Pro hết 14/11**: từ 15/11 người dùng tự vận hành. Mọi module phải chạy bằng 1 lệnh/1 nút, không cần API trả phí, có hướng dẫn tiếng Việt.

## Việc tiếp theo (theo thứ tự)
1. Code + deploy trang link tracking, nối với `schema.sql`.
2. Chạy thử LMG Studio trên máy (cai_dat.bat, điền Telegram token trong config.yaml).
3. **Tự động hoá Thread (không cần Claude):** `lam_thread.bat` (OCR Tesseract `assets/tessdata` → script.yaml + `KIEM_TRA.jpg` để người dùng duyệt, sửa `blur_top`/`text`) → `dung_video.bat` → Buffer. Hướng dẫn: README mục 5A.
   ~~Chế độ "thread"~~ đã có (`mode: thread`, `lmg.py new 12 thread`): ảnh bài + bình luận có sẵn (tự làm mờ dải tên/avatar), chữ dán vào yaml, nền `assets/gameplay/`. Còn thiếu: tự quay gameplay.
4. Dựng video 02 (phím tắt) và 09 (chống mỏi cổ) loại AI 100% (đồ họa, không giả lập giao diện app).
5. Dashboard, rồi AI DSS.

## Tự vận hành
Từ 15/11 người dùng tự làm theo `lmg-studio/TU_VAN_HANH.md` (việc hằng ngày, video dài, mốc 16/11–06/12, Shopee, lỗi hay gặp). Sửa quy trình thì cập nhật file đó.

## Video dài khổ ngang
Làm bằng `giaithich.py`, mẫu `projects/20`. Claude dùng skill `video-giai-thich` (`.claude/skills/`) khi viết thoại và dựng; người dùng tự chạy theo README mục "Video dài khổ ngang".

## Đăng bài
- Hẹn giờ qua **Buffer** (gói Free: 3 kênh, 10 bài chờ/kênh), kết nối TikTok @luoimagioi, YouTube @LuoiMaGioi, FB Page (đăng dạng Reel). Giờ hẹn = `posts.posted_at`.
- Buffer múi giờ Asia/Bangkok (= giờ VN). Video > 10 MB: người dùng tự kéo file vào Buffer.
- `lmg.py schedule` (nhắc trên máy tính) chỉ dùng khi không hẹn qua Buffer, tránh nhắc trùng.

## Quy tắc nội dung
- Không giả lập giao diện app thật rồi trình bày như demo thật; video demo app phải là bản quay thật.
- Video Thread: che tên/avatar người đăng, bỏ bài riêng tư/nhạy cảm, nền gameplay tự quay (không reup).
- Caption luôn ghi "(có link tiếp thị liên kết)".

## Ghi chú kỹ thuật
- Edge TTS cần mạng; trên máy có proxy riêng thì đặt `LMG_CA_BUNDLE`.
- Mặc định `default_zoom: [0, 0, 0.6, 1]` (lấy 60% trái màn hình); video quay điện thoại đặt `[0, 0, 1, 1]` trong script.yaml.
