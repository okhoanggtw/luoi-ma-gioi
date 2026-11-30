-- Dữ liệu thật ban đầu: 3 kênh + 10 video (mã + tiêu đề lấy từ projects/*/script.yaml)
-- Chạy SAU schema.sql. KHÔNG chạy seed_demo.sql trên DB thật.
-- Sản phẩm affiliate: chạy seed_products.sql sau khi tài khoản Shopee Affiliate được duyệt.

INSERT INTO channels (platform_id, handle, url) VALUES
 (1, '@luoimagioi', 'https://www.tiktok.com/@luoimagioi'),
 (2, '@LuoiMaGioi', 'https://www.youtube.com/@LuoiMaGioi'),
 (3, 'Lười Mà Giỏi', NULL);

-- Mới có kịch bản => 'scripted'. Dựng xong đổi 'rendered', đăng xong đổi 'published'
INSERT INTO videos (code, title, status, phase) VALUES
 (1,  'Tóm tắt tài liệu 50 trang bằng NotebookLM', 'scripted', 'A_baseline'),
 (2,  '5 phím tắt Windows tiết kiệm thời gian',     'scripted', 'A_baseline'),
 (3,  'Tách họ tên trong Excel bằng Ctrl + E',      'scripted', 'A_baseline'),
 (4,  '5 món dưới 200k cho góc học tập',            'scripted', 'A_baseline'),
 (5,  'Chụp bảng giấy thành file Excel',            'scripted', 'A_baseline'),
 (6,  'Sửa CV theo từng JD bằng AI',                'scripted', 'A_baseline'),
 (7,  'Luyện nói tiếng Anh với AI miễn phí',        'scripted', 'A_baseline'),
 (8,  'Làm slide thuyết trình trong 2 phút',        'scripted', 'A_baseline'),
 (9,  'Setup chống mỏi cổ khi học online',          'scripted', 'A_baseline'),
 (10, 'Ghi chú buổi học tự động bằng AI',           'scripted', 'A_baseline');
