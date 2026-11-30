import { createHash } from "node:crypto";
import { createClient } from "@supabase/supabase-js";

// Client server-side (secret key bỏ qua RLS) — không bao giờ import file này vào component client
// Tạo lười để `next build` không cần env
let client = null;
export const db = new Proxy({}, {
  get(_, key) {
    client ??= createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SECRET_KEY, {
      auth: { persistSession: false },
    });
    return client[key];
  },
});

// ?src=tt|yt|fb -> platforms.code
const SRC = { tt: "tiktok", yt: "youtube", fb: "facebook" };
export const normSrc = (s) => (SRC[s] ? s : null);

let platformIds = null;
async function platformId(src) {
  if (!SRC[src]) return null;
  if (!platformIds) {
    const { data } = await db.from("platforms").select("id, code");
    platformIds = Object.fromEntries((data || []).map((p) => [p.code, p.id]));
  }
  return platformIds[SRC[src]] ?? null;
}

// Crawler xem trước link (TikTok/FB/Zalo...) không tính là click
const BOT = /bot|crawl|spider|preview|facebookexternalhit|meta-externalagent|slurp|curl|wget|python|headless/i;

export async function logClick(headers, { videoId, productId = null, src }) {
  const ua = headers.get("user-agent") || "";
  if (BOT.test(ua)) return;
  const ip = (headers.get("x-forwarded-for") || "").split(",")[0].trim();
  const visitor_hash = createHash("sha256")
    .update(`${ip}|${ua}|${process.env.HASH_SALT || ""}`)
    .digest("hex");
  const { error } = await db.from("link_clicks").insert({
    video_id: videoId,
    product_id: productId,
    platform_id: await platformId(src),
    visitor_hash,
    user_agent: ua.slice(0, 500),
    referrer: (headers.get("referer") || "").slice(0, 500) || null,
  });
  if (error) console.error("logClick", error.message);
}

// Video theo mã số đọc trong video (01 -> 1), kèm sản phẩm đang bật theo thứ tự
export async function getVideo(code) {
  const n = Number.parseInt(code, 10);
  if (!Number.isInteger(n) || n <= 0) return null;
  const { data, error } = await db
    .from("videos")
    .select("id, code, title, video_products(position, products(id, name, price_vnd, affiliate_url, is_active))")
    .eq("code", n)
    .maybeSingle();
  if (error) console.error("getVideo", error.message);
  if (!data) return null;
  const products = (data.video_products || [])
    .filter((vp) => vp.products?.is_active)
    .sort((a, b) => a.position - b.position)
    .map((vp) => vp.products);
  return { id: data.id, code: data.code, title: data.title, products };
}

// Gắn sub_id=v{mã}_{src} để báo cáo affiliate map đơn về video + nền tảng
export function affiliateUrl(url, code, src) {
  const u = new URL(url);
  u.searchParams.set(process.env.AFF_SUB_PARAM || "sub_id", `v${code}_${src || "na"}`);
  return u.toString();
}

export const pad = (n) => String(n).padStart(2, "0");
