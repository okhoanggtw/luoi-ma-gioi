import { timingSafeEqual } from "node:crypto";
import { db } from "@/lib/track";

export const dynamic = "force-dynamic";

// Vercel Cron gọi mỗi ngày kèm "Authorization: Bearer $CRON_SECRET". ?dry=1 chỉ đọc, không ghi kho dữ liệu.
const API = "https://api.buffer.com";
const WINDOW_MS = 20 * 60 * 1000; // ghép bài Buffer với bài trong kho nếu lệch giờ đăng dưới 20 phút
const PICK = { views: "views", likes: "reactions", comments: "comments", shares: "shares" };

function authorized(request) {
  const want = `Bearer ${process.env.CRON_SECRET || ""}`;
  const got = request.headers.get("authorization") || "";
  return Boolean(process.env.CRON_SECRET) && got.length === want.length && timingSafeEqual(Buffer.from(got), Buffer.from(want));
}

async function gql(query) {
  const res = await fetch(API, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.BUFFER_API_KEY}` },
    body: JSON.stringify({ query }),
  });
  const json = await res.json().catch(() => ({}));
  if (!res.ok || json.errors) throw new Error(`Buffer ${res.status}: ${JSON.stringify(json.errors || json).slice(0, 300)}`);
  return json.data;
}

async function bufferPosts() {
  const { account } = await gql(`query { account { organizations { id } } }`);
  const org = account.organizations[0].id;
  const out = [];
  let after = null;
  for (let page = 0; page < 10; page++) {
    const cursor = after ? `, after: ${JSON.stringify(after)}` : "";
    const { posts } = await gql(`query {
      posts(first: 50${cursor}, input: { organizationId: "${org}", filter: { status: [sent] } }) {
        edges { node { id text dueAt sentAt channelService externalLink metricsUpdatedAt metrics { type name value unit } } }
        pageInfo { endCursor hasNextPage }
      }
    }`);
    out.push(...posts.edges.map((e) => e.node));
    if (!posts.pageInfo.hasNextPage) break;
    after = posts.pageInfo.endCursor;
  }
  return out;
}

const metric = (p, type) => {
  const m = (p.metrics || []).find((x) => String(x.type).toLowerCase() === type.toLowerCase());
  return m ? Number(m.value) || 0 : null;
};

export async function GET(request) {
  if (!authorized(request)) return Response.json({ error: "unauthorized" }, { status: 401 });
  if (!process.env.BUFFER_API_KEY) return Response.json({ error: "no BUFFER_API_KEY" }, { status: 500 });
  const dry = new URL(request.url).searchParams.get("dry") === "1";

  try {
    const sent = await bufferPosts();
    if (dry) {
      return Response.json({
        count: sent.length,
        posts: sent.map((p) => ({
          service: p.channelService, sentAt: p.sentAt, text: (p.text || "").slice(0, 30),
          hasLink: Boolean(p.externalLink), metricsUpdatedAt: p.metricsUpdatedAt,
          metrics: (p.metrics || []).map((m) => `${m.type}=${m.value}`),
        })),
      });
    }

    const { data: ours } = await db.from("posts").select("id, scheduled_at, channels(platforms(code))");
    const day = new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10);
    // Số lũy kế không thể giảm, mà Buffer có thể báo TikTok thấp hơn thực tế: giữ số lớn nhất đã ghi (kể cả nhập tay)
    const { data: recent = [] } = await db.from("post_metrics").select("post_id, views, likes, comments, shares")
      .order("captured_on", { ascending: false }).limit(1000);
    const best = (id, key, value) => Math.max(value ?? 0, ...recent.filter((r) => r.post_id === id).map((r) => r[key] ?? 0));
    const rows = [], links = [], unmatched = [];
    for (const p of sent) {
      const service = String(p.channelService).toLowerCase();
      const when = new Date(p.dueAt || p.sentAt).getTime();
      const mine = (ours || []).find((o) => o.channels?.platforms?.code === service
        && Math.abs(new Date(o.scheduled_at).getTime() - when) < WINDOW_MS);
      if (!mine) { unmatched.push(`${service} ${p.sentAt}`); continue; }
      links.push({ id: mine.id, posted_at: p.sentAt, post_url: p.externalLink });
      const views = metric(p, PICK.views) ?? metric(p, "impressions");   // Facebook chỉ có impressions
      if (views === null) continue;
      rows.push({
        post_id: mine.id, captured_on: day, views: best(mine.id, "views", views), source: "api",
        likes: best(mine.id, "likes", metric(p, PICK.likes)),
        comments: best(mine.id, "comments", metric(p, PICK.comments)),
        shares: best(mine.id, "shares", metric(p, PICK.shares)),
        avg_watch_sec: metric(p, "averageTimeWatched"),
      });
    }
    if (rows.length) {
      const { error } = await db.from("post_metrics").upsert(rows, { onConflict: "post_id,captured_on" });
      if (error) throw new Error(error.message);
    }
    for (const l of links) {
      await db.from("posts").update({ posted_at: l.posted_at, post_url: l.post_url }).eq("id", l.id);
    }
    return Response.json({ sent: sent.length, written: rows.length, linked: links.length, unmatched });
  } catch (e) {
    return Response.json({ error: e.message }, { status: 502 });
  }
}
