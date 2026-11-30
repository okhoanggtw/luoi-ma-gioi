// AI DSS (thống kê, không gọi API trả phí): từ số liệu giai đoạn A -> gợi ý giờ đăng, chủ đề, kiểu hook, sản phẩm.
// Thuần tính toán để test được: nhận mảng bài đăng, trả về danh sách gợi ý.

const SHRINK = 3;          // số "bài ảo" mức trung bình, kéo nhóm ít mẫu về 1.0 để tránh ăn may
const MIN_AGE_H = 48;      // bài chưa đủ 48 giờ thì view chưa ổn định, không tính
const MIN_VIDEOS = 4;      // ít hơn thì chưa đủ dữ liệu để gợi ý
const MIN_GROUP = 2;       // nhóm chỉ có 1 video không được làm gợi ý hàng đầu (dễ là ăn may)

const HOOK = { question: "Câu hỏi", shock_number: "Con số gây sốc", pain_point: "Nỗi khổ", list: "Danh sách" };
const confidence = (n) => (n >= 5 ? "khá" : n >= 3 ? "vừa" : "thấp");   // n = số video, không phải số bài đăng
const pctLift = (x) => Math.round((x - 1) * 100);

// Mỗi bài -> chỉ số = view / view trung bình của nền tảng đó (1.0 = bằng trung bình)
export function indexPosts(posts, now = Date.now()) {
  const ready = posts.filter((p) => p.phase === "A_baseline" && p.posted_at
    && now - new Date(p.posted_at).getTime() >= MIN_AGE_H * 3600e3);
  const sum = {};
  for (const p of ready) (sum[p.platform] ||= []).push(Number(p.views) || 0);
  const mean = Object.fromEntries(Object.entries(sum).map(([k, v]) => [k, v.reduce((a, b) => a + b, 0) / v.length]));
  return ready.map((p) => ({ ...p, index: mean[p.platform] > 0 ? (Number(p.views) || 0) / mean[p.platform] : 1 }));
}

// Một video đăng 3 kênh chỉ là 1 mẫu: gộp về từng video trước khi so sánh
export function byVideo(rows) {
  const v = {};
  for (const r of rows) (v[r.video_id] ||= []).push(r);
  return Object.values(v).map((g) => ({
    ...g[0],
    index: g.reduce((s, r) => s + r.index, 0) / g.length,
    avg_watch_sec: g.find((r) => r.avg_watch_sec !== null && r.avg_watch_sec !== undefined)?.avg_watch_sec ?? null,
  }));
}

function ranking(rows, keyOf) {
  const groups = {};
  for (const r of rows) {
    const key = keyOf(r);
    if (key === null || key === undefined || key === "") continue;
    (groups[key] ||= []).push(r);
  }
  return Object.entries(groups)
    .map(([key, g]) => ({
      key, n: g.length,
      raw: g.reduce((s, r) => s + r.index, 0) / g.length,
      score: (g.reduce((s, r) => s + r.index, 0) + SHRINK) / (g.length + SHRINK),
      watch: (() => {
        const w = g.map((r) => r.avg_watch_sec).filter((v) => v !== null && v !== undefined);
        return w.length ? w.reduce((a, b) => a + Number(b), 0) / w.length : null;
      })(),
    }))
    .sort((a, b) => (b.n >= MIN_GROUP) - (a.n >= MIN_GROUP) || b.score - a.score);
}

const hourVN = (iso) => (new Date(iso).getUTCHours() + 7) % 24;

function pick(kind, list, label, advice) {
  const fair = list.filter((g) => g.n >= MIN_GROUP);
  if (fair.length < 2) return null;                    // cần ít nhất 2 nhóm đủ mẫu mới so sánh được
  const best = fair[0], worst = fair.at(-1);
  const lift = pctLift(best.score / worst.score);
  return {
    kind,
    content: { value: best.key, label: label(best.key), lift, n: best.n, confidence: confidence(best.n),
      table: list.map((g) => ({ label: label(g.key), n: g.n, index: Number(g.raw.toFixed(2)), watch: g.watch })) },
    rationale: `${advice(label(best.key))} Nhóm này đạt ${best.raw.toFixed(2)} lần mức trung bình (${best.n} video), `
      + `hơn nhóm thấp nhất "${label(worst.key)}" khoảng ${lift}% sau khi đã giảm trọng số nhóm ít mẫu. Độ tin cậy: ${confidence(best.n)}.`,
  };
}

// posts: [{ platform, phase, posted_at, views, avg_watch_sec, topic, hook_type }]
// clicks: [{ product, clicks }] (tùy chọn)
export function recommend(posts, clicks = [], now = Date.now()) {
  const indexed = indexPosts(posts, now);
  const rows = byVideo(indexed);
  if (rows.length < MIN_VIDEOS) {
    return { enough: false, used: rows.length, need: MIN_VIDEOS, items: [] };
  }
  const items = [
    pick("post_time", ranking(rows, (r) => hourVN(r.posted_at)), (h) => `${String(h).padStart(2, "0")}:00`,
      (l) => `Ưu tiên đăng lúc ${l}.`),
    pick("topic", ranking(rows, (r) => r.topic), (t) => t, (l) => `Làm nhiều hơn chủ đề "${l}".`),
    pick("hook", ranking(rows, (r) => r.hook_type), (h) => HOOK[h] || h, (l) => `Mở video bằng hook kiểu "${l}".`),
  ].filter(Boolean);

  for (const platform of [...new Set(indexed.map((r) => r.platform))]) {
    const sub = indexed.filter((r) => r.platform === platform);
    const rec = sub.length >= MIN_VIDEOS && pick("post_time", ranking(sub, (r) => hourVN(r.posted_at)),
      (h) => `${String(h).padStart(2, "0")}:00`, (l) => `Riêng ${platform}: đăng lúc ${l}.`);
    if (rec) items.push({ ...rec, content: { ...rec.content, platform } });
  }

  const top = [...clicks].sort((a, b) => b.clicks - a.clicks)[0];
  if (top?.clicks > 0) {
    items.push({ kind: "product", content: { value: top.product, label: top.product, n: top.clicks, confidence: confidence(top.clicks) },
      rationale: `Sản phẩm được bấm nhiều nhất: "${top.product}" (${top.clicks} lượt). Nên giới thiệu lại hoặc tìm món tương tự.` });
  }
  return { enough: true, used: rows.length, need: MIN_VIDEOS, items };
}
