# Trang link tracking – Lười Mà Giỏi (module TPS)

Luồng: link bio `/?src=tt` → người xem nhập **mã số** → `/v/05?src=tt` → `/go/05/{product_id}?src=tt`
→ ghi 1 dòng `link_clicks` → chuyển 302 sang link Shopee kèm `sub_id=v5_tt`.

| URL | Ghi gì vào `link_clicks` |
|---|---|
| `/v/{mã}` video có **1 SP** | Không ghi, chuyển thẳng sang `/go` |
| `/v/{mã}` video có **nhiều SP** | 1 dòng `product_id = NULL` (vào trang) |
| `/go/{mã}/{sp}` | 1 dòng có `product_id` (bấm SP) → view phễu đếm dòng này là "click" |

Không lưu IP thô: `visitor_hash = sha256(ip | user-agent | HASH_SALT)`. Bot xem trước link (facebookexternalhit…) bị bỏ qua.

## Deploy (~30 phút, free tier)

### 1. Supabase – tạo CSDL
1. Vào https://supabase.com → đăng nhập GitHub → **New project**.
   Tên `luoimagioi`, đặt mật khẩu DB (lưu lại), **Region: Southeast Asia (Singapore)**. Giữ bật **Data API**.
2. Đợi ~2 phút → menu trái **SQL Editor** → **New query**:
   - Dán toàn bộ `studio/db/schema.sql` → **Run**. (Không chạy `seed_demo.sql` trên DB thật.)
   - New query → dán `studio/db/seed_real.sql` → **Run** (3 kênh + 10 video, chưa có sản phẩm).
3. Chưa có affiliate vẫn deploy được: trang `/v/{mã}` hiện "Sản phẩm đang được cập nhật" và vẫn ghi lượt vào trang.
   Khi Shopee Affiliate duyệt: thay link trong `studio/db/seed_products.sql` → Run. Video 04 có 5 món, đổi `name` cho đúng.
4. **Project Settings → API Keys** (hoặc *API*), chép 2 thứ:
   - **Project URL**: `https://xxxx.supabase.co`
   - **Secret key** (`sb_secret_...`) hoặc legacy **service_role**. Key này chỉ dán vào Vercel, không gửi ai, không đưa lên GitHub.

### 2. Chạy thử trên máy (tùy chọn, 2 phút)
```bash
cd lmg-studio/link
copy .env.example .env.local      # rồi điền 3 giá trị ở bước 1.4
npm install
npm run dev
```
Mở http://localhost:3000/v/09?src=tt → thấy "Sản phẩm đang được cập nhật" (có SP rồi thì bấm → sang Shopee).
Kiểm tra bảng `link_clicks` có dòng mới.

### 3. Vercel – đưa lên mạng
Cách nhanh nhất (không cần GitHub), chạy trong thư mục `lmg-studio/link`:
```bash
npx vercel login
npx vercel                      # hỏi gì cứ Enter; tên project: luoimagioi
npx vercel env add SUPABASE_URL production
npx vercel env add SUPABASE_SECRET_KEY production
npx vercel env add HASH_SALT production
npx vercel --prod
```
`HASH_SALT`: gõ chuỗi ngẫu nhiên bất kỳ, **đặt 1 lần rồi không đổi** (đổi là cùng 1 người bị đếm thành 2 visitor).
Có thể thêm env qua web: vercel.com → project → Settings → Environment Variables, rồi Deployments → Redeploy.

Xong sẽ có link dạng `https://luoimagioi.vercel.app` (đổi tên ở Settings → Domains nếu trùng).

### 4. Gắn link bio (mỗi nền tảng 1 link riêng để đo theo nền tảng)
| Nền tảng | Link bio |
|---|---|
| TikTok | `https://luoimagioi.vercel.app/?src=tt` |
| YouTube | `https://luoimagioi.vercel.app/?src=yt` |
| Facebook | `https://luoimagioi.vercel.app/?src=fb` |

Trang chủ chỉ liệt kê video `status = 'published'`. Đăng xong video nào thì chạy (hoặc sửa trong Table Editor):
```sql
UPDATE videos SET status = 'published' WHERE code = 1;
```

### 5. Kiểm tra sau deploy
1. Mở link TikTok trên điện thoại (4G) → nhập `09` → thấy trang mã 09 (có SP thì bấm thử → về Shopee).
2. Supabase SQL Editor:
   ```sql
   SELECT clicked_at, video_id, product_id, platform_id, left(visitor_hash, 8) FROM link_clicks ORDER BY id DESC LIMIT 5;
   SELECT code, clicks FROM v_video_funnel WHERE clicks > 0;
   ```
3. **Kiểm tra sub_id với Shopee (khi đã có affiliate):** sau 1–2 ngày có click, vào Shopee Affiliate → Báo cáo
   xem cột **Sub ID** có `v9_tt` không. Nếu không, link rút gọn `s.shopee.vn` không nhận tham số thêm:
   tạo **Custom Link** trong Shopee Affiliate với Sub_id điền sẵn, hoặc đổi `AFF_SUB_PARAM` theo tên tham số Shopee dùng.
   Click vẫn được ghi đầy đủ trong `link_clicks` dù sub_id có hoạt động hay không.

## Nhập số liệu và Dashboard (dùng hằng ngày)
Mật khẩu là `ADMIN_PASSWORD` trên Vercel (đổi: Vercel → Settings → Environment Variables, rồi Redeploy).

- **Số liệu tự động:** mỗi ngày khoảng 13:00 giờ VN, Vercel Cron gọi `/api/sync-metrics`, lấy số từ Buffer API ghi vào
  `post_metrics` (TikTok/YouTube: `views`; Facebook: `impressions`, vì Buffer không trả `views` của Facebook).
  Cần `BUFFER_API_KEY` (key Buffer hết hạn 05/12/2026) và `CRON_SECRET` trên Vercel. Không cần nhập tay nữa.
- **Nhập tay (dự phòng):** https://luoimagioi.vercel.app/admin, gõ số **hiện tại** (lũy kế) rồi bấm **Lưu số liệu**.
  Ô trống thì bỏ qua. Số tự động không bao giờ làm giảm số đã ghi, nên số tay lớn hơn được giữ lại.
- **TikTok:** Buffer có thể chậm hoặc thiếu (đã gặp: thật 300 view, Buffer báo 0). Trước khi DSS chạy 16/11 và trước khi chốt số
  01/12, mở TikTok Studio → Posts, chép View/Tim/Bình luận vào `/admin` (nhập đủ các ô, ô trống Tim/Bình luận được tính là 0).
- **Sau khi hẹn video mới trên Buffer:** kéo xuống **Thêm video đã đăng**, điền mã, tiêu đề, chủ đề, kiểu hook,
  giờ đăng. Giai đoạn A/B tự tính theo ngày (từ 17/11 là B).
- **Xem kết quả:** https://luoimagioi.vercel.app/dashboard: tổng view, A và B, theo nền tảng, theo giờ đăng, từng video, lãi lỗ.
- **AI DSS:** tự chạy 21:00 ngày 16/11 (Vercel Cron gọi `/api/dss`), kết quả hiện ở mục **Gợi ý cho giai đoạn B** trên Dashboard.
  Muốn chạy lại: bấm **Chạy lại gợi ý**. Thuật toán (`lib/dss-core.js`): chỉ dùng video giai đoạn A đăng trên 48 giờ; chia view cho
  trung bình từng nền tảng; một video trên 3 kênh tính là 1 mẫu; nhóm dưới 2 video không được gợi ý; nhóm ít mẫu bị kéo về mức trung bình.
  **Muốn DSS gợi ý đúng:** khi thêm video ở `/admin` phải điền đúng chủ đề và kiểu hook.
- Đơn hàng và chi phí chưa có form nhập; nhập trực tiếp trong Supabase Table Editor (bảng `conversions`, `costs`).

## Dựng và duyệt video YouTube Shorts trong `/admin`

Bản đầu tiên dùng project video dọc có sẵn trong `studio/projects/<mã>/`, gồm `script.yaml` và ảnh hoặc clip quay. Mỗi mã có một bản ghi trong hàng đợi. Agent dựng lại từ nguyên liệu trong thư mục tạm và đưa MP4 vào bucket riêng tư để xem trong trang quản trị.

1. Trong Supabase SQL Editor, chạy `studio/db/production_queue.sql` để thêm hàng đợi và bucket `lmg-production`. Giữ giới hạn tải file toàn dự án ở mức đủ cho MP4 (bản này nén video vượt 49 MB).
2. Đặt `BUFFER_API_KEY` có quyền tạo bài và `LMG_BUFFER_YOUTUBE_CHANNEL_ID` trên server chạy Next.js. Lấy ID kênh YouTube bằng truy vấn [Get Channels](https://developers.buffer.com/examples/get-channels.html). Nếu dùng Vercel, triển khai lại ứng dụng sau khi thiết lập biến môi trường.
3. Trên máy Windows có nguyên liệu, cài Python, các gói trong `studio/requirements.txt`, FFmpeg và FFprobe như hướng dẫn Studio. Đặt `SUPABASE_URL` và `SUPABASE_SECRET_KEY` trong `link/.env.local` hoặc trong môi trường của agent. Các giá trị phải trỏ tới cùng dự án Supabase mà web đang dùng. Nhấp đúp `studio/chay_agent.bat` và để cửa sổ chạy. Có thể chạy `python studio/production.py --once` từ thư mục `lmg-studio` để lấy tối đa một việc rồi thoát.
4. Đăng nhập `/admin`, nhập một mã project dọc có đủ nguyên liệu và bấm **Đưa vào hàng đợi dựng**. Khi agent báo xong, bấm **Tải lại hàng đợi**, xem MP4 và caption. Chọn ngày giờ Việt Nam và bấm **Duyệt & hẹn đăng** để gửi lên duy nhất kênh YouTube đã cấu hình. Trạng thái **Đã hẹn đăng** có kèm mã bài Buffer.

Nếu Buffer trả lời từ chối, bản nháp quay lại **Chờ bạn duyệt** cùng lý do. Nếu không xác định được Buffer đã nhận bài hay chưa, mở hàng chờ Buffer để đối chiếu trước khi thực hiện thêm thao tác. Lịch đăng đã được Buffer xác nhận sẽ tiếp tục chạy khi máy Windows tắt.

## Ghi chú
- Bảng bật RLS không policy: key public (anon) không đọc/ghi được gì; chỉ server Vercel (secret key) truy cập.
- Supabase free tạm dừng project sau 7 ngày **không có truy cập**; có click hằng ngày thì không sao.
