---
name: tim-video-threads
description: Tìm bài công khai có video trên Threads theo từ khóa cho Lười Mà Giỏi, xác minh bài gốc và lưu kết quả để nhóm duyệt.
---

# Tìm video trên Threads

1. Lấy từ khóa và số ứng viên từ yêu cầu. Nếu chủ đề rộng, thử một cụm tiếng Việt và một cụm tương đương mà tác giả thường dùng. Với chuyện học, có thể bắt đầu bằng `study vlog`.
2. Nếu phiên có `THREADS_ACCESS_TOKEN`, chạy một lượt nhiều chủ đề từ thư mục `lmg-studio`. Dùng `RECENT` cho bài gần đây và `TOP` để ưu tiên kết quả nổi bật trong tìm kiếm.

   ```powershell
   .\studio\chay_threads.bat --chu-de yeu-duong hoc-tap doi-song-sinh-vien
   ```

   `studio/chu_de_threads.json` lưu từ khóa và kịch bản gốc theo chủ đề. Kết quả gồm phiếu duyệt và CSV trong thư mục mới dưới `demo-thuyet-trinh/threads/cac_luot_chay/`. Chạy `tim_video_threads.bat --query "study vlog"` khi cần tìm riêng một từ khóa. Tìm bài công khai của người khác cần quyền `threads_keyword_search` được Meta duyệt, bên cạnh `threads_basic`. [Tài liệu Meta](https://developers.facebook.com/documentation/threads/keyword-search)
3. Nếu phiên chưa có token, dùng tìm kiếm của Threads qua trình duyệt khi có quyền truy cập. Mở bài gốc và kiểm tra trình phát video của đúng bài. Ghi tác giả, ngày nếu thấy, URL gốc và từ khóa truy vấn từ cấu hình vào CSV theo mẫu `demo-thuyet-trinh/threads/ket_qua_web_mau.csv`. Chạy `chay_threads.bat --web-csv <đường dẫn>` để tự gộp trùng và lập phiếu duyệt. Chỉ thêm hàng có bằng chứng video vào CSV.
4. Nếu có nhiều tác vụ độc lập và người dùng yêu cầu agent, dùng `threads_scout` để tìm, `threads_reviewer` để xác minh, rồi chuyển nguồn được chọn cho `threads_storyboard` khi cần kịch bản. [Skill chọn nguồn](../chon-nguon-threads/SKILL.md)
