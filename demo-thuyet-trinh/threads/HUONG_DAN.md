# Demo tìm video Threads

## Chạy một lượt cho nhiều chủ đề

Mở PowerShell trong thư mục `lmg-studio`. Chạy dòng đầu để thử bằng bảng kết quả đã xác minh. Sau khi nạp token Threads, chạy dòng thứ hai để tìm mới trên ba nhóm yêu đương, học tập và đời sống sinh viên.

```powershell
.\studio\chay_threads.bat --mau
.\studio\chay_threads.bat
```

Mỗi lượt có một thư mục riêng trong `demo-thuyet-trinh/threads/cac_luot_chay`. Mở `phieu_duyet.md` để xem bài đề xuất, ba cảnh tự quay và caption theo chủ đề. Mở `danh_sach_video.csv` để xem đủ link, từ khóa và nguồn xác minh. Trình gom dùng mã bài trên link để gộp bài trùng, rồi ưu tiên bài khớp nhiều truy vấn hơn. Các kịch bản gợi ý dùng mẫu riêng theo từng chủ đề, kể cả khi lượt đó chưa có bài tham khảo.

Tìm riêng hai nhóm với `.\studio\chay_threads.bat --chu-de yeu-duong hoc-tap`. Muốn đổi chủ đề hoặc từ khóa mặc định, sửa `studio/chu_de_threads.json`. Khi chưa có token, giao agent tìm trên giao diện Threads, lưu CSV theo các cột trong `ket_qua_web_mau.csv` rồi chạy `.\studio\chay_threads.bat --web-csv "<đường dẫn CSV>"`. Các bài trong danh sách chờ Tú chọn nguồn và duyệt nội dung.

## Chiếu mẫu đã chạy

1. Mở [tìm kiếm Threads với từ khóa study vlog](https://www.threads.com/search?q=study%20vlog) hoặc nhập `study vlog` vào ô tìm kiếm Threads.
2. Mở [bảng kết quả mẫu](ket_qua_web_mau.csv). Ba bài tiếng Việt được xác minh bằng trình phát video trên giao diện Threads ngày 29/11/2026. Nhấp link gốc của bài nhật ký học tập ngày 4 để minh họa. [Bài gốc](https://www.threads.com/@meason.yhe/post/Dd29Va0GBQT)
3. Mở [video hướng dẫn](Demo_tim_video_Threads.mp4) để xem lại các thao tác. Phần cuối có ví dụ chuyển chủ đề tham khảo thành video tự quay.

## Tự chạy tìm kiếm qua API

Mở PowerShell trong thư mục `lmg-studio`. Token có thể được tạo qua Graph API Explorer khi thử nghiệm. Meta yêu cầu `threads_basic` và `threads_keyword_search` đã được duyệt để tìm bài công khai của tài khoản khác. [Hướng dẫn của Meta](https://developers.facebook.com/documentation/threads/keyword-search)

```powershell
$env:THREADS_ACCESS_TOKEN = [System.Net.NetworkCredential]::new('', (Read-Host 'Nhap token Threads' -AsSecureString)).Password
.\studio\tim_video_threads.bat --query "study vlog" --order TOP --limit 10
```

Chương trình lưu kết quả API vào `demo-thuyet-trinh\threads\ket_qua_api.csv`. Để tìm theo từ khóa khác, sửa nội dung trong dấu ngoặc kép sau `--query`. Đóng cửa sổ PowerShell khi dùng xong để kết thúc phiên chứa token.

## Giao việc cho agent trong Codex

Mở thư mục `lmg-studio` làm dự án, rồi dùng lời nhắc sau.

> Dùng skill $tim-video-threads. Cho threads_scout tìm video tiếng Việt về yêu đương, học tập và đời sống sinh viên rồi lập phiếu duyệt. Cho threads_reviewer xác minh và chọn một bài phù hợp cho mỗi nhóm có dữ liệu. Dùng skill $chon-nguon-threads, giao threads_storyboard viết kịch bản 25 giây cho từng bài đã chọn với cảnh nhóm tự quay.

## Kịch bản tự quay từ mẫu đã chọn

**Chủ đề:** Khi chỉ còn 25 phút trước giờ ôn nhóm, bắt đầu từ đâu?

| Thời gian | Cảnh tự quay | Lời đọc gợi ý |
| --- | --- | --- |
| 0–5 giây | Đặt giáo trình, viết một câu hỏi lên giấy. | Còn 25 phút, mình chọn một câu phải trả lời được. |
| 5–15 giây | Đặt hẹn giờ, làm một ví dụ vào vở. | Mình làm một ví dụ trước để thấy chỗ nào đang vướng. |
| 15–25 giây | Khoanh lỗi sai, ghi việc tiếp theo. | Hết giờ, mình ghi lại một lỗi và việc cần làm ở lượt sau. |

Caption gợi ý. “Một phiên 25 phút của mình bắt đầu với một câu hỏi. Bạn thường bắt đầu từ đâu?”
