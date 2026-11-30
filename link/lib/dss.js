import { db } from "@/lib/track";
import { recommend } from "@/lib/dss-core";

// Đọc số liệu từ kho -> tính gợi ý. save=true thì ghi vào ai_recommendations.
export async function runDss({ save = false } = {}) {
  const { data, error } = await db
    .from("posts")
    .select("video_id, posted_at, videos(topic, hook_type, phase), channels(platforms(code)), post_metrics(captured_on, views, avg_watch_sec)");
  if (error) throw new Error(error.message);

  const posts = (data || []).flatMap((p) => {
    const last = [...(p.post_metrics || [])].sort((a, b) => (a.captured_on < b.captured_on ? 1 : -1))[0];
    if (!last) return [];
    return [{
      video_id: p.video_id, posted_at: p.posted_at, platform: p.channels?.platforms?.code,
      phase: p.videos?.phase, topic: p.videos?.topic, hook_type: p.videos?.hook_type,
      views: last.views, avg_watch_sec: last.avg_watch_sec,
    }];
  });

  const { data: clickRows } = await db.from("link_clicks").select("products(name)").not("product_id", "is", null);
  const count = {};
  for (const c of clickRows || []) {
    const name = c.products?.name;
    if (name) count[name] = (count[name] || 0) + 1;
  }
  const clicks = Object.entries(count).map(([product, n]) => ({ product, clicks: n }));

  const result = recommend(posts, clicks);
  if (save && result.items.length) {
    const rows = result.items.map((i) => ({ kind: i.kind, content: i.content, rationale: i.rationale }));
    const res = await db.from("ai_recommendations").insert(rows);
    if (res.error) throw new Error(res.error.message);
  }
  return result;
}

// Đợt gợi ý mới nhất để hiện trên Dashboard
export async function latestRecommendations() {
  const { data: last } = await db.from("ai_recommendations").select("created_at").order("id", { ascending: false }).limit(1);
  if (!last?.length) return [];
  const { data } = await db.from("ai_recommendations").select("*").eq("created_at", last[0].created_at).order("id");
  return data || [];
}
