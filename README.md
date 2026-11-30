# Lười Mà Giỏi

Đồ án về quy trình sản xuất và phân phối video đa nền tảng cho nhà sáng tạo độc lập. Studio trên Windows dựng video từ tư liệu có sẵn. Ứng dụng web hỗ trợ duyệt bản dựng, theo dõi số liệu và gợi ý giờ đăng.

| Thư mục | Nội dung |
| --- | --- |
| [studio](studio/README.md) | Python, FFmpeg, Tesseract, công cụ Windows, dự án video và lược đồ Supabase |
| [link](link/README.md) | Next.js, trang quản trị, Dashboard và kết nối Buffer |
| [demo-thuyet-trinh](demo-thuyet-trinh) | Tư liệu đầu vào, BAT trình diễn, kết quả và demo Threads |
| [bao-ve](bao-ve) | Báo cáo, PowerPoint và kịch bản thuyết trình |
| [demo-higgsfield](demo-higgsfield) | Tư liệu minh họa cho hướng mở rộng video |

Video được lưu bằng Git LFS. Sau khi tải repo bằng Git, chạy `git lfs pull` để nhận các tệp video.

Để chạy demo trên Windows, cài các phụ thuộc trong `studio/requirements.txt`, FFmpeg và Tesseract theo hướng dẫn Studio. Chạy `demo-thuyet-trinh/DEMO_TUNG_BUOC.bat` để duyệt và dựng từ hai ảnh có sẵn. Để kết nối Admin và Dashboard, dùng `link/.env.example` làm mẫu cho cấu hình riêng trên máy.
