# Các link demo Lười Mà Giỏi

## Mở để chiếu

| Trang | Mở để xem |
| --- | --- |
| [Trang link TikTok](https://luoimagioi.vercel.app/?src=tt) | Nhập mã video và ghi nhận nguồn TikTok |
| [Trang link YouTube](https://luoimagioi.vercel.app/?src=yt) | Cùng chức năng, ghi nhận nguồn YouTube |
| [Trang link Facebook](https://luoimagioi.vercel.app/?src=fb) | Cùng chức năng, ghi nhận nguồn Facebook |
| [Dashboard](https://luoimagioi.vercel.app/dashboard) | Số liệu video, lượt bấm và gợi ý đăng bài |
| [Admin](https://luoimagioi.vercel.app/admin) | Hàng đợi dựng, duyệt và hẹn lịch YouTube Shorts |
| [Buffer Publish](https://publish.buffer.com/) | Xem hàng chờ và giờ đăng đã lên lịch |
| [TikTok Studio](https://www.tiktok.com/tiktokstudio) · [YouTube Studio](https://studio.youtube.com/) · [Meta Business Suite](https://business.facebook.com/) | Đối chiếu số liệu trực tiếp theo từng nền tảng |

Trước khi trình chiếu, chọn một mã đã xuất hiện trên trang công khai. Đăng nhập Dashboard và Admin, rồi mở trang link ở một tab khác. Khi demo lượt vào trang, tải lại Dashboard để đọc số mới. Lượt xem từ Buffer cập nhật theo lịch đồng bộ, khoảng 13h mỗi ngày theo cấu hình.

## Đăng nhập riêng của nhóm

- **Admin và Dashboard** chỉ có ô mật khẩu, dùng chung giá trị `ADMIN_PASSWORD`. Workspace này có mẫu cấu hình, còn giá trị đang dùng nằm ở [Vercel → project luoimagioi → Environment Variables](https://vercel.com/okhoanggtws-projects/luoimagioi/settings/environment-variables). Nếu biến được lưu kiểu Secret, người quản lý dự án có thể đặt giá trị mới và triển khai lại. [Hướng dẫn Config và Secret của Vercel](https://vercel.com/changelog/environment-variables-now-use-config-and-secret-types)
- **Buffer, TikTok Studio, YouTube Studio và Meta Business Suite** dùng tài khoản chủ kênh đã kết nối từng dịch vụ.
- **Khi cần hỗ trợ vận hành** mở [Supabase của dự án](https://supabase.com/dashboard/project/mzvxkqbhofjoflucetim). [Higgsfield](https://higgsfield.ai/) dành cho phần mở rộng nguồn hình.

Các link của dự án lấy từ tài liệu trong workspace. Trong MP4, giao diện được quay từ mã nguồn chạy cục bộ với dữ liệu mẫu. Clip không chứa phiên đăng nhập hay mật khẩu của tài khoản thật.

## Nguồn và dựng lại MP4

`nguon-video/man-hinh` chứa ảnh từ giao diện Lười Mà Giỏi chạy cục bộ. Script `capture.mjs` chụp lại ảnh qua Playwright với bộ dữ liệu mẫu và build hiện có của `link`. Cấu hình `LMG_NODE_MODULES` trỏ đến thư mục có Playwright và `LMG_BROWSER` trỏ đến Chrome, rồi chạy script bằng Node.js. Bản dựng lấy đoạn đầu dài 9 giây của video 36, ảnh kiểm tra của project 36 và nhạc nền đã dùng cho video đó.

Để xuất lại, chạy `python nguon-video/render.py` từ thư mục này với Pillow và FFmpeg. Nếu FFmpeg nằm ngoài PATH, đặt `FFMPEG_EXE` thành đường dẫn đến file thực thi.
