# LMG Studio – máy dựng video tự động cho kênh Lười Mà Giỏi

Bạn chỉ làm 2 việc: **quay màn hình** và **bấm đăng**. Còn lại máy tự làm:
giọng đọc AI → phụ đề → zoom → khung dọc 9:16 → màn "MÃ SỐ xx" → đến giờ gửi video + caption qua Telegram.

## 1. Cài đặt (1 lần, ~10 phút, Windows)
1. Cài **Python 3.11+** từ python.org (nhớ tick *Add Python to PATH*).
2. Nhấp đúp **`cai_dat.bat`**. File này cài thư viện Python và FFmpeg.
3. (Nên làm) Tạo bot Telegram để nhận nhắc đăng:
   - Mở Telegram, chat với **@BotFather** → gõ `/newbot` → đặt tên → nhận **token**.
   - Bấm vào bot vừa tạo, gõ `/start`.
   - Chat với **@userinfobot** để lấy **id** của bạn (đây là `chat_id`).
   - Mở `config.yaml`, điền `bot_token` và `chat_id`.

## 2. Mỗi video (~10 phút công)
1. Mở `projects/<mã>/script.yaml` để xem các cảnh cần quay.
2. Quay màn hình bằng **Win + Alt + R** (bấm lần nữa để dừng; file nằm ở `Videos\Captures`).
   - Phóng to ứng dụng lên 150% (Ctrl + lăn chuột).
   - **Để nội dung chính ở 60% bên trái màn hình.** Mặc định máy chỉ lấy phần này cho chữ to trên điện thoại.
   - Làm từng bước đúng thứ tự cảnh, dừng ~1 giây giữa các bước. Không cần nói.
3. Đổi tên file thành **`raw.mp4`**, chép vào `projects/<mã>/`.
   - Video 04 không cần quay: tải 5 ảnh sản phẩm, đặt tên `sp1.jpg` … `sp5.jpg`.
   - Video 05, 07, 09 quay bằng điện thoại (dọc), vẫn đặt tên `raw.mp4`.
4. Xong. Nếu `chay_nen.bat` đang chạy, khoảng 1 phút sau sẽ có `projects/<mã>/out/<mã>_final.mp4`.
   Muốn dựng ngay thì gõ: `dung_video.bat 03`

## 3. Lên lịch & nhắc đăng
**Nhắc trên máy tính (không cần Telegram, không cần để cửa sổ mở):** dựng xong video, chạy
`python lmg.py schedule`. Đến giờ `post_at`, Windows tự hiện hộp thông báo, mở thư mục chọn sẵn video
và copy sẵn caption (chỉ cần Ctrl + V). Máy tắt đúng giờ thì nhắc ngay khi bật lại.
Đổi `post_at` thì chạy lại `schedule`. Thử ngay: `python lmg.py remind 11`.

**Nhắc qua Telegram (khi đăng bằng điện thoại):**
- Nhấp đúp **`chay_nen.bat`** và để cửa sổ mở. Máy sẽ:
  - tự dựng mọi video có `raw.mp4` mới (hoặc khi bạn sửa `script.yaml`),
  - đến giờ `post_at` trong `script.yaml`: gửi video + caption vào Telegram.
- Tải video từ Telegram về điện thoại → đăng TikTok, YouTube Shorts, Facebook Reels → bấm nút **✅ Đã đăng ...**
  dưới tin nhắn. Mỗi lần bấm được ghi vào `data/posts.csv` (dữ liệu cho dashboard và báo cáo).
- Tự chạy khi bật máy: nhấn Win + R → gõ `shell:startup` → kéo **shortcut** của `chay_nen.bat` vào thư mục đó.

## 4. Chỉnh kịch bản (`script.yaml`)
| Trường | Ý nghĩa |
| --- | --- |
| `headline` | Chữ to trên đầu video |
| `hook` | Câu nói 3 giây đầu; hình là **kết quả** (2,5 giây cuối đoạn quay) để giữ chân người xem |
| `scenes[].text` | Lời đọc từng cảnh; máy tự chia đoạn quay theo độ dài lời |
| `scenes[].keys` | Hiện nút phím tắt to, ví dụ `"Ctrl + E"` |
| `scenes[].zoom` | Vùng phóng to `[x, y, rộng, cao]` theo tỉ lệ 0–1, ví dụ `[0, 0.2, 0.5, 0.6]` |
| `scenes[].clip` | Chỉ định đoạn quay, ví dụ `"00:05-00:12"` |
| `display_replace` | Đọc một kiểu, phụ đề hiện kiểu khác (`"Control E": "Ctrl + E"`) |
| `post_at` | Giờ nhắc đăng, ví dụ `"2026-10-29 18:00"` |

Tạo video mới: `python lmg.py new 11`. Đổi giọng nữ: trong `config.yaml` đặt `voice: vi-VN-HoaiMyNeural`.

## 5A. Video đọc Thread TỰ ĐỘNG (không cần Claude) — dùng cách này
Mỗi video ~5 phút công. Cần 1 lần: Tesseract (đã cài) + gameplay trong `assets/gameplay/` + nhạc `assets/music/` + âm `assets/sfx/`.

1. **Chụp ảnh:** trên threads.com (Ctrl + cho to 150%), Win + Shift + S chụp **bài gốc trước**, rồi 3–5 bình luận,
   mỗi bình luận 1 ảnh. Lấy cả dòng tên ở trên (máy tự làm mờ). Kéo ảnh từ `Pictures\Screenshots`
   vào `Desktop\thread\t1`, bài khác vào `t2`, `t3`… (ảnh chụp sớm nhất = bài gốc).
2. **Nhấp đúp `lam_thread.bat`** (hoặc kéo 1 thư mục ảnh thả vào nó). Máy tự: đọc chữ, làm mờ tên/avatar,
   viết hook + caption, chọn âm thanh + nhạc → tạo `projects/<mã>/script.yaml` và mở **`KIEM_TRA.jpg`** + Notepad.
3. **Duyệt (2–3 phút)** trên `KIEM_TRA.jpg`:
   - **Còn lộ tên/avatar?** trong Notepad, dưới ảnh đó sửa `blur_top: 0` thành `blur_top: 0.15` (to hơn = mờ nhiều hơn).
   - **Chữ đọc sai/thừa?** sửa dòng `text:` (máy đọc đúng teencode: ko, dc, 10tr…). Xoá cả cảnh nếu không hay.
   - `hook:` = câu nói 3 giây đầu, `hook_title:` = chữ vàng to — sửa cho giật hơn nếu muốn.
   - Bài **chữa lành/tâm sự** (không hài): đổi `tone: funny` thành `tone: calm` → máy bỏ âm meme + rung,
     dùng nhạc nhẹ trong `assets/music/calm/` (tải thêm từ Pixabay, tìm "lofi chill", bỏ vào thư mục đó).
   - Lưu Notepad, chạy `kiem_tra.bat <mã>` để xem lại.
4. **Dựng:** nhấp đúp `dung_video.bat` (dựng mọi video mới/đã sửa) hoặc `dung_video.bat <mã>`.
   Video ở `projects/<mã>/out/<mã>_final.mp4`, caption ở `out/caption.txt`.
5. **Đăng:** Buffer → New Post → kéo video vào → dán caption → Customize: Facebook chọn **Reel** + tiêu đề;
   YouTube tiêu đề có `#shorts`, Category **Entertainment** → Set Date and Time → **Schedule Posts**.
   Xoay vòng giờ đăng (12:00 / 18:00 / 21:00) trong giai đoạn A để có dữ liệu cho DSS.

Thư mục đã làm có file `_da_lam.txt` → chạy lại `lam_thread.bat` sẽ bỏ qua, chỉ làm bài mới.

## 5. Video đọc Thread (viết tay script.yaml)
1. **Gameplay (1 lần):** tự quay 10–20 phút game (Minecraft parkour, Subway…) bằng Win + Alt + R,
   bỏ vào `assets/gameplay/`. Có nhiều file thì máy chọn theo mã video; mỗi video lấy một đoạn khác nhau. Không dùng video tải về.
2. `python lmg.py new 12 thread` tạo `projects/12/script.yaml` mẫu.
3. Chụp bài Thread → `post.png`, 3–5 bình luận hay → `c1.png`, `c2.png`…
   **Cắt ảnh để hàng avatar + tên nằm sát mép trên**: máy tự làm mờ dải đó.
   Ảnh không đúng kiểu thì ghi vùng mờ trong cảnh, vd `blur: [[0, 0, 0.8, 0.12], [0, 0.5, 0.2, 0.1]]`.
4. Dán **nguyên văn** chữ của bài/bình luận vào `text:`. Teencode (ko, dc, j…) được đổi sang chữ đầy đủ khi đọc, theo `speak_replace` trong `config.yaml`.
5. `dung_video.bat 12`, rồi **xem lại toàn bộ video**, kiểm tra không còn tên/avatar nào lộ (kể cả @tên trong nội dung).

Bỏ qua bài riêng tư/nhạy cảm, bài có ảnh mặt người. Không có SP thì video kết thúc bằng thẻ "Follow để xem tiếp".
Có SP thì ghi `product_line:` để cuối video thành màn MÃ SỐ.

## 6. Lỗi thường gặp
- `ffmpeg không phải lệnh` → đóng và mở lại cửa sổ sau khi cài, hoặc chạy lại `cai_dat.bat`.
- TTS lỗi kết nối → kiểm tra mạng; máy tự thử lại 3 lần.
- Video sai nhịp → thêm `clip: "mm:ss-mm:ss"` cho cảnh bị lệch.

## Video dài khổ ngang (kể chuyện, chấm điểm)
Sửa `projects/<mã>/script.yaml` (`mode: explainer`, xem mẫu `projects/20`) rồi chạy: `python giaithich.py 20`.
Thêm `--test` để chỉ dựng phần mở đầu và mục đầu tiên. Không dùng `dung_video.bat` cho loại này.
Mỗi câu trong `lines` có 1 dòng tương ứng trong `beats` (tranh cảnh, chữ bật, chữ lớn, sổ chấm điểm, nét mặt); danh sách tùy chọn ở đầu `giaithich.py`. Muốn dài hơn: thêm câu vào `lines` và thêm dòng vào `beats`.
Nếu Edge TTS lỗi, lệnh tự quét lại các câu còn thiếu (tối đa 40 phút). Câu đã tải được lưu lại, chạy lại lệnh không mất gì.
