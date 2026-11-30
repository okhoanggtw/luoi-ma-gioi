-- Chạy SAU KHI Shopee Affiliate duyệt tài khoản.
-- Thay mọi 'https://s.shopee.vn/THAY_LINK_xx' bằng link affiliate thật (Shopee Affiliate → Lấy link) rồi mới Run.
-- Chưa có link cho video nào thì xóa dòng đó; trang /v/{mã} sẽ hiện "Sản phẩm đang được cập nhật".

INSERT INTO products (network_id, external_id, name, affiliate_url) VALUES
 (1, 'v01-1', 'Đế tản nhiệt laptop',     'https://s.shopee.vn/THAY_LINK_01'),
 (1, 'v02-1', 'Bàn phím không dây',      'https://s.shopee.vn/THAY_LINK_02'),
 (1, 'v03-1', 'Chuột không dây',         'https://s.shopee.vn/THAY_LINK_03'),
 (1, 'v04-1', 'Góc học tập – món 1',     'https://s.shopee.vn/THAY_LINK_04a'),
 (1, 'v04-2', 'Góc học tập – món 2',     'https://s.shopee.vn/THAY_LINK_04b'),
 (1, 'v04-3', 'Góc học tập – món 3',     'https://s.shopee.vn/THAY_LINK_04c'),
 (1, 'v04-4', 'Góc học tập – món 4',     'https://s.shopee.vn/THAY_LINK_04d'),
 (1, 'v04-5', 'Góc học tập – món 5',     'https://s.shopee.vn/THAY_LINK_04e'),
 (1, 'v05-1', 'Giá đỡ điện thoại',       'https://s.shopee.vn/THAY_LINK_05'),
 (1, 'v06-1', 'Sách kỹ năng xin việc',   'https://s.shopee.vn/THAY_LINK_06'),
 (1, 'v07-1', 'Tai nghe có mic',         'https://s.shopee.vn/THAY_LINK_07'),
 (1, 'v08-1', 'Bút trình chiếu',         'https://s.shopee.vn/THAY_LINK_08'),
 (1, 'v09-1', 'Đế laptop',               'https://s.shopee.vn/THAY_LINK_09a'),
 (1, 'v09-2', 'Kê tay chuột',            'https://s.shopee.vn/THAY_LINK_09b'),
 (1, 'v10-1', 'Micro cài áo',            'https://s.shopee.vn/THAY_LINK_10');

-- Gắn SP vào video theo external_id 'vXX-n'
INSERT INTO video_products (video_id, product_id, position)
SELECT v.id, p.id, split_part(p.external_id, '-', 2)::smallint
FROM products p
JOIN videos v ON v.code = substr(p.external_id, 2, 2)::int
WHERE p.external_id LIKE 'v__-%'
ON CONFLICT DO NOTHING;
