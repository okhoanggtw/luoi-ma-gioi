# Tự vận hành kênh Lười Mà Giỏi (từ 15/11/2026, không cần Claude)

File này là bản đồ: mỗi việc có 1 lệnh hoặc 1 trang, chi tiết nằm trong README đã ghi ở từng mục.
Thư mục làm việc: `Desktop\luoimagioi\lmg-studio\studio` (gọi tắt là **studio**).

## 1. Việc hằng ngày (khoảng 20 phút)

| Bước | Làm gì | Ở đâu |
|---|---|---|
| 1 | Chụp 1 bài Thread + 3–5 bình luận, bỏ vào `Desktop\thread\tN` (N là số tiếp theo) | threads.com, Win + Shift + S |
| 2 | Nhấp đúp `lam_thread.bat`, duyệt `KIEM_TRA.jpg`, sửa chữ hoặc vùng mờ trong Notepad | studio |
| 3 | Nhấp đúp `dung_video.bat` | studio |
| 4 | Hẹn đăng trên Buffer (3 kênh) | buffer.com |
| 5 | Thêm video ở `/admin` → **Thêm video đã đăng**, chọn **Cả 3 kênh** | https://luoimagioi.vercel.app/admin |
| 6 | Xem số | https://luoimagioi.vercel.app/dashboard |

Hướng dẫn chi tiết bước 1–4: `studio/README.md` mục **5A**. Bước 5–6: `link/README.md` mục **Nhập số liệu và Dashboard**.

**Lưu ý khi đăng Buffer:**
- Video trên 10 MB: tự kéo file vào Buffer.
- Facebook: chọn **Reel** và điền tiêu đề.
- YouTube: tiêu đề có `#shorts`, Category **Entertainment**.
- Gói Free cho tối đa 10 bài chờ mỗi kênh.
- Caption không ghi "(nguồn: Threads, đã ẩn danh)".
- Có link sản phẩm thì caption ghi "(có link tiếp thị liên kết)".

## 2. Video dài khổ ngang (tuỳ chọn)

1. Sửa `studio/projects/<mã>/script.yaml`, lấy `projects/21` hoặc `22` làm mẫu: mỗi câu trong `lines` có 1 dòng trong `beats`.
2. Kiểm tra lỗi: `python .claude/skills/video-giai-thich/scripts/kiem_tra_kich_ban.py <mã>`.
3. Dựng: `python giaithich.py <mã>`. Mất khoảng 20 phút, nếu giọng đọc lỗi thì máy tự thử lại.
4. **Không đăng qua Buffer**, vì Buffer chỉ đăng được YouTube Shorts. Đăng thẳng trên **YouTube Studio**:
   - Đăng nhập đúng tài khoản có kênh **Lười Mà Giỏi**, không phải kênh 5stuff.
   - **Create** → **Upload videos** → điền tiêu đề, mô tả → chọn **No, it's not made for kids**.
   - Ở bước **Visibility** chọn **Schedule** và đặt giờ.
   - Thumbnail: tải ảnh `out/thumbNN.jpg` lên, hoặc chọn một khung hình trong video.
5. Thêm ở `/admin`, ô **Đăng ở** chọn **Chỉ YouTube (video dài)**.
6. Số view video dài **không tự cập nhật** vì không qua Buffer: lấy trong YouTube Studio rồi nhập tay ở `/admin`.

## 3. Lịch các mốc

| Ngày | Việc | Ghi chú |
|---|---|---|
| 15–16/11 (trước 21:00 ngày 16) | Nhập số TikTok (từ TikTok Studio) và số video dài (từ YouTube Studio) vào `/admin` | Buffer báo thiếu view TikTok, cần số thật để DSS tính đúng |
| 16/11 21:00 | DSS tự chạy | Xem mục **Gợi ý cho giai đoạn B** trên Dashboard. Chưa thấy thì bấm **Chạy lại gợi ý** |
| 17–30/11 | Giai đoạn B: đăng theo giờ, chủ đề, kiểu hook DSS gợi ý | `/admin` tự gán giai đoạn B cho video đăng từ 17/11 |
| 30/11 | Nhập số TikTok và video dài lần cuối | |
| 01/12 | **Chốt số liệu**: chụp màn hình Dashboard, không sửa số sau ngày này | |
| 05/12 | Key Buffer hết hạn, số tự động dừng | Không sao nếu đã chốt 01/12 |
| 06/12 | Trình bày | |

## 4. Khi Shopee Affiliate duyệt

1. **Thanh toán:** nếu bị từ chối thông tin thuế, chụp lại đủ 2 mặt CCCD (rõ 4 góc, không lóa, không mờ) rồi gửi lại trong Shopee Affiliate.
2. **Lấy link:** Shopee Affiliate → **Custom Link** cho từng sản phẩm.
3. **Gắn link vào trang `/v/<mã>`:**
   - Mở `studio/db/seed_products.sql` trong Notepad, thay các dòng `THAY_LINK_..` bằng link thật, xoá dòng của video chưa có link.
   - Cột thứ hai `'vXX-n'` là mã video và thứ tự món: `'v15-1'` là món 1 của video 15. File mẫu đang ghi sẵn video 01–10, đổi cho đúng video thật sự có giới thiệu sản phẩm.
   - Video đó phải có trong `/admin` trước, nếu không link sẽ không được gắn.
   - Vào Supabase → **SQL Editor**, dán toàn bộ file → **Run**.
4. **Thử:** mở `https://luoimagioi.vercel.app/v/<mã>` xem có chuyển sang Shopee không.
5. **Đơn hàng:** sau 1–2 ngày xem báo cáo đơn trong Shopee Affiliate, nhập vào Supabase → **Table Editor** → bảng `conversions`.

Nếu đến 01/12 vẫn chưa có đơn: trong báo cáo ghi thật "chưa phát sinh đơn". Phễu vẫn đo được view → click vào trang link.

## 5. Lỗi hay gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Dựng video báo lỗi giọng đọc (Edge TTS) | Kiểm tra mạng rồi chạy lại đúng lệnh đó. Câu đã tải được giữ lại, không mất gì |
| `ffmpeg không phải lệnh` | Đóng, mở lại cửa sổ, hoặc chạy lại `cai_dat.bat` |
| Video còn lộ tên/avatar | Trong `script.yaml` tăng `blur_top` (vd 0.15), chạy `kiem_tra.bat <mã>`, rồi dựng lại |
| Buffer từ chối video | Video phải dọc 1080×1920. Video dài thì đăng YouTube Studio (mục 2) |
| Dashboard không đổi số | Số tự lấy khoảng 13:00 mỗi ngày. Xem ngày "mới nhất" ở đầu trang. TikTok thì nhập tay |
| Video mới không có trên Dashboard | Chưa thêm ở `/admin` → **Thêm video đã đăng** |
| Quên mật khẩu `/admin` | Vercel → project luoimagioi → Settings → Environment Variables → `ADMIN_PASSWORD` |
| Supabase báo project tạm dừng | Vào supabase.com bấm **Restore** (free tạm dừng sau 7 ngày không ai truy cập) |
