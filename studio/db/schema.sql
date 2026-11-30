-- =====================================================================
--  HỆ THỐNG THÔNG TIN QUẢN LÝ CHO DOANH NGHIỆP 1 NGƯỜI
--  Sản xuất video ngắn bằng AI + Affiliate marketing
--  PostgreSQL 14+ (chạy được trên Supabase free tier)
-- =====================================================================

-- ---------- 1. DANH MỤC ----------------------------------------------

CREATE TABLE platforms (
    id          SMALLSERIAL PRIMARY KEY,
    code        VARCHAR(20) UNIQUE NOT NULL,          -- tiktok | youtube | facebook
    name        VARCHAR(50) NOT NULL
);

CREATE TABLE channels (                               -- tài khoản/kênh trên từng nền tảng
    id          SERIAL PRIMARY KEY,
    platform_id SMALLINT NOT NULL REFERENCES platforms(id),
    handle      VARCHAR(100) NOT NULL,
    url         TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (platform_id, handle)
);

CREATE TABLE affiliate_networks (                     -- Shopee Affiliate, AccessTrade, Unica...
    id          SMALLSERIAL PRIMARY KEY,
    code        VARCHAR(30) UNIQUE NOT NULL,
    name        VARCHAR(100) NOT NULL,
    cookie_days SMALLINT                              -- thời gian ghi nhận đơn sau click
);

CREATE TABLE products (                               -- sản phẩm gắn link affiliate
    id              SERIAL PRIMARY KEY,
    network_id      SMALLINT NOT NULL REFERENCES affiliate_networks(id),
    external_id     VARCHAR(100),                     -- mã sản phẩm bên sàn
    name            VARCHAR(255) NOT NULL,
    category        VARCHAR(100),
    price_vnd       INTEGER CHECK (price_vnd >= 0),
    commission_rate NUMERIC(5,2) CHECK (commission_rate BETWEEN 0 AND 100),  -- %
    affiliate_url   TEXT NOT NULL,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (network_id, external_id)
);

-- ---------- 2. SẢN XUẤT NỘI DUNG -------------------------------------

CREATE TYPE video_status AS ENUM ('idea', 'scripted', 'rendered', 'published', 'archived');
CREATE TYPE experiment_phase AS ENUM ('A_baseline', 'B_ai_guided');

CREATE TABLE videos (
    id              SERIAL PRIMARY KEY,
    code            INTEGER UNIQUE NOT NULL,          -- "mã số" đọc trong video -> trang link
    title           VARCHAR(255) NOT NULL,
    topic           VARCHAR(100),                     -- vd: "ChatGPT", "Excel", "Góc học tập"
    hook_type       VARCHAR(50),                      -- question | shock_number | pain_point | list
    script          TEXT,
    duration_sec    SMALLINT,
    status          video_status NOT NULL DEFAULT 'idea',
    phase           experiment_phase NOT NULL DEFAULT 'A_baseline',
    ai_generated    BOOLEAN NOT NULL DEFAULT FALSE,   -- kịch bản do AI viết?
    file_path       TEXT,                             -- file mp4 sau khi render
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE video_products (                         -- 1 video giới thiệu n sản phẩm
    video_id    INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    product_id  INTEGER REFERENCES products(id),
    position    SMALLINT NOT NULL DEFAULT 1,          -- thứ tự trên trang link
    PRIMARY KEY (video_id, product_id)
);

CREATE TYPE post_status AS ENUM ('scheduled', 'reminded', 'posted', 'skipped');

CREATE TABLE posts (                                  -- 1 video đăng lên nhiều kênh
    id              SERIAL PRIMARY KEY,
    video_id        INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    channel_id      INTEGER NOT NULL REFERENCES channels(id),
    scheduled_at    TIMESTAMPTZ NOT NULL,             -- giờ dự kiến (Telegram bot nhắc)
    posted_at       TIMESTAMPTZ,                      -- giờ đăng thực tế
    post_url        TEXT,
    caption         TEXT,
    status          post_status NOT NULL DEFAULT 'scheduled',
    UNIQUE (video_id, channel_id)
);

CREATE TABLE post_metrics (                           -- snapshot số liệu mỗi ngày
    post_id         INTEGER REFERENCES posts(id) ON DELETE CASCADE,
    captured_on     DATE NOT NULL,
    views           INTEGER NOT NULL DEFAULT 0,       -- lũy kế tới ngày đó
    likes           INTEGER NOT NULL DEFAULT 0,
    comments        INTEGER NOT NULL DEFAULT 0,
    shares          INTEGER NOT NULL DEFAULT 0,
    avg_watch_sec   NUMERIC(6,2),
    source          VARCHAR(20) NOT NULL DEFAULT 'manual',  -- manual | csv | api
    PRIMARY KEY (post_id, captured_on)
);

-- ---------- 3. GIAO DỊCH (TPS): CLICK & ĐƠN --------------------------

CREATE TABLE link_clicks (
    id          BIGSERIAL PRIMARY KEY,
    video_id    INTEGER REFERENCES videos(id),
    product_id  INTEGER REFERENCES products(id),      -- NULL = mới vào trang, chưa bấm SP
    platform_id SMALLINT REFERENCES platforms(id),    -- lấy từ ?src=tt|yt|fb
    clicked_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    visitor_hash CHAR(64),                            -- sha256(ip + UA + salt), không lưu IP thô
    user_agent  TEXT,
    referrer    TEXT
);
CREATE INDEX idx_clicks_video_time ON link_clicks (video_id, clicked_at);

CREATE TYPE order_status AS ENUM ('pending', 'approved', 'cancelled');

CREATE TABLE conversions (                            -- import từ báo cáo affiliate (CSV/API)
    id               BIGSERIAL PRIMARY KEY,
    network_id       SMALLINT NOT NULL REFERENCES affiliate_networks(id),
    order_ref        VARCHAR(100) NOT NULL,           -- mã đơn bên sàn
    product_id       INTEGER REFERENCES products(id),
    video_id         INTEGER REFERENCES videos(id),   -- map từ sub_id = mã video
    ordered_at       TIMESTAMPTZ NOT NULL,
    order_amount_vnd INTEGER NOT NULL DEFAULT 0,
    commission_vnd   INTEGER NOT NULL DEFAULT 0,
    status           order_status NOT NULL DEFAULT 'pending',
    imported_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (network_id, order_ref, product_id)
);

-- ---------- 4. TÀI CHÍNH & AI ----------------------------------------

CREATE TABLE costs (
    id          SERIAL PRIMARY KEY,
    spent_on    DATE NOT NULL,
    category    VARCHAR(50) NOT NULL,                 -- llm_api | tts | hosting | domain | other
    amount_vnd  INTEGER NOT NULL CHECK (amount_vnd >= 0),
    note        TEXT
);

CREATE TABLE ai_recommendations (                     -- đầu ra của module DSS
    id          SERIAL PRIMARY KEY,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    kind        VARCHAR(30) NOT NULL,                 -- post_time | topic | hook | product
    content     JSONB NOT NULL,                       -- vd {"platform":"tiktok","hour":20,"lift":0.35}
    rationale   TEXT,
    applied     BOOLEAN NOT NULL DEFAULT FALSE
);

-- ---------- 5. VIEW CHO DASHBOARD (MIS) ------------------------------

-- Số view mới nhất của mỗi bài đăng
CREATE VIEW v_post_latest AS
SELECT DISTINCT ON (pm.post_id)
       pm.post_id, p.video_id, c.platform_id, pm.views, pm.likes, pm.shares, pm.captured_on
FROM post_metrics pm
JOIN posts p    ON p.id = pm.post_id
JOIN channels c ON c.id = p.channel_id
ORDER BY pm.post_id, pm.captured_on DESC;

-- Phễu theo video: view -> click -> đơn -> hoa hồng
CREATE VIEW v_video_funnel AS
WITH v AS (SELECT video_id, SUM(views) AS views FROM v_post_latest GROUP BY video_id),
     k AS (SELECT video_id, COUNT(*) FILTER (WHERE product_id IS NOT NULL) AS clicks   -- chỉ lượt bấm SP
           FROM link_clicks GROUP BY video_id),
     o AS (SELECT video_id,
                  COUNT(*) FILTER (WHERE status <> 'cancelled')               AS orders,
                  SUM(commission_vnd) FILTER (WHERE status = 'approved')      AS commission_approved,
                  SUM(commission_vnd) FILTER (WHERE status = 'pending')       AS commission_pending
           FROM conversions GROUP BY video_id)
SELECT vd.id AS video_id, vd.code, vd.title, vd.topic, vd.hook_type, vd.phase,
       COALESCE(v.views, 0)  AS views,
       COALESCE(k.clicks, 0) AS clicks,
       COALESCE(o.orders, 0) AS orders,
       ROUND(100.0 * COALESCE(k.clicks,0) / NULLIF(v.views,0), 2)  AS ctr_pct,
       ROUND(100.0 * COALESCE(o.orders,0) / NULLIF(k.clicks,0), 2) AS cr_pct,
       COALESCE(o.commission_approved, 0) AS commission_approved,
       COALESCE(o.commission_pending, 0)  AS commission_pending
FROM videos vd
LEFT JOIN v ON v.video_id = vd.id
LEFT JOIN k ON k.video_id = vd.id
LEFT JOIN o ON o.video_id = vd.id;

-- So sánh theo nền tảng
CREATE VIEW v_platform_summary AS
WITH v AS (SELECT platform_id, SUM(views) AS views, COUNT(*) AS posts
           FROM v_post_latest GROUP BY platform_id),
     k AS (SELECT platform_id, COUNT(*) FILTER (WHERE product_id IS NOT NULL) AS clicks
           FROM link_clicks GROUP BY platform_id)
SELECT pf.code AS platform, COALESCE(v.posts,0) AS posts, COALESCE(v.views,0) AS views,
       COALESCE(k.clicks,0) AS clicks,
       ROUND(COALESCE(v.views,0)::numeric / NULLIF(v.posts,0), 0) AS views_per_post,
       ROUND(100.0 * COALESCE(k.clicks,0) / NULLIF(v.views,0), 2) AS ctr_pct
FROM platforms pf
LEFT JOIN v ON v.platform_id = pf.id
LEFT JOIN k ON k.platform_id = pf.id;

-- Thí nghiệm A/B: trước và sau khi áp dụng gợi ý AI
CREATE VIEW v_experiment AS
SELECT phase, COUNT(*) AS videos,
       ROUND(AVG(views), 0)                                  AS avg_views,
       ROUND(100.0 * SUM(clicks) / NULLIF(SUM(views),0), 2)  AS ctr_pct,
       SUM(orders)                                           AS orders,
       SUM(commission_approved + commission_pending)         AS commission_vnd
FROM v_video_funnel
WHERE views > 0
GROUP BY phase;

-- Lãi/lỗ theo tháng
CREATE VIEW v_monthly_pnl AS
WITH r AS (SELECT date_trunc('month', ordered_at)::date AS month,
                  SUM(commission_vnd) FILTER (WHERE status = 'approved') AS revenue_approved,
                  SUM(commission_vnd) FILTER (WHERE status = 'pending')  AS revenue_pending
           FROM conversions GROUP BY 1),
     c AS (SELECT date_trunc('month', spent_on)::date AS month, SUM(amount_vnd) AS cost
           FROM costs GROUP BY 1)
SELECT COALESCE(r.month, c.month) AS month,
       COALESCE(r.revenue_approved,0) AS revenue_approved,
       COALESCE(r.revenue_pending,0)  AS revenue_pending,
       COALESCE(c.cost,0)             AS cost,
       COALESCE(r.revenue_approved,0) - COALESCE(c.cost,0) AS profit_approved
FROM r FULL JOIN c ON r.month = c.month
ORDER BY 1;

-- Hiệu quả theo giờ đăng (đầu vào cho AI gợi ý khung giờ)
CREATE VIEW v_hour_performance AS
SELECT pf.code AS platform,
       EXTRACT(HOUR FROM p.posted_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::int AS hour_vn,
       COUNT(*) AS posts,
       ROUND(AVG(l.views), 0) AS avg_views
FROM posts p
JOIN channels c   ON c.id = p.channel_id
JOIN platforms pf ON pf.id = c.platform_id
JOIN v_post_latest l ON l.post_id = p.id
WHERE p.posted_at IS NOT NULL
GROUP BY 1, 2
ORDER BY 1, 2;

-- ---------- 6. DỮ LIỆU DANH MỤC BAN ĐẦU ------------------------------
INSERT INTO platforms (code, name) VALUES
    ('tiktok', 'TikTok'), ('youtube', 'YouTube Shorts'), ('facebook', 'Facebook Reels');
INSERT INTO affiliate_networks (code, name) VALUES
    ('shopee', 'Shopee Affiliate'), ('accesstrade', 'AccessTrade'), ('unica', 'Unica');

-- ---------- 7. BẢO MẬT (Supabase) -----------------------------------
-- Bật RLS, không tạo policy => khóa anon/public key; trang link dùng secret key ở server.
DO $$ DECLARE t text; BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t);
  END LOOP;
END $$;
-- View chạy với quyền người gọi => cũng bị RLS chặn với anon
ALTER VIEW v_post_latest      SET (security_invoker = on);
ALTER VIEW v_video_funnel     SET (security_invoker = on);
ALTER VIEW v_platform_summary SET (security_invoker = on);
ALTER VIEW v_experiment       SET (security_invoker = on);
ALTER VIEW v_monthly_pnl      SET (security_invoker = on);
ALTER VIEW v_hour_performance SET (security_invoker = on);
