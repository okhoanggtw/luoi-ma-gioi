-- Dữ liệu mẫu để test dashboard (XÓA trước khi chạy thật)
INSERT INTO channels (platform_id, handle) VALUES (1,'@demo'),(2,'@demo'),(3,'demo');
INSERT INTO products (network_id, external_id, name, category, price_vnd, commission_rate, affiliate_url) VALUES
 (1,'SP1','Đế laptop nhôm','Phụ kiện',159000,8,'https://s.shopee.vn/x1'),
 (1,'SP2','Bàn phím cơ không dây','Phụ kiện',450000,6,'https://s.shopee.vn/x2');
INSERT INTO videos (code,title,topic,hook_type,status,phase) VALUES
 (1,'Prompt ChatGPT tóm tắt tài liệu','ChatGPT','pain_point','published','A_baseline'),
 (2,'5 món dưới 200k cho góc học tập','Góc học tập','list','published','B_ai_guided');
INSERT INTO video_products VALUES (1,1,1),(2,1,1),(2,2,2);
INSERT INTO posts (video_id,channel_id,scheduled_at,posted_at,status) VALUES
 (1,1,'2026-10-24 12:00+07','2026-10-24 12:05+07','posted'),
 (1,2,'2026-10-24 12:00+07','2026-10-24 12:10+07','posted'),
 (2,1,'2026-11-20 20:00+07','2026-11-20 20:02+07','posted'),
 (2,3,'2026-11-20 20:00+07','2026-11-20 20:04+07','posted');
INSERT INTO post_metrics (post_id,captured_on,views) VALUES
 (1,'2026-10-25',400),(1,'2026-10-26',800),(2,'2026-10-26',300),(3,'2026-11-22',1500),(4,'2026-11-22',600);
INSERT INTO link_clicks (video_id,product_id,platform_id)
 SELECT 1,1,1 FROM generate_series(1,8) UNION ALL SELECT 2,2,1 FROM generate_series(1,25) UNION ALL SELECT 2,1,3 FROM generate_series(1,5);
INSERT INTO conversions (network_id,order_ref,product_id,video_id,ordered_at,order_amount_vnd,commission_vnd,status) VALUES
 (1,'O1',1,2,'2026-11-21',159000,12720,'approved'),(1,'O2',2,2,'2026-11-22',450000,27000,'pending'),(1,'O3',1,1,'2026-10-26',159000,12720,'cancelled');
INSERT INTO costs (spent_on,category,amount_vnd) VALUES ('2026-11-01','domain',0),('2026-11-05','llm_api',50000);
