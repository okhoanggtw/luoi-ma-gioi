import { isAdmin } from "@/lib/auth";
import { latestRecommendations } from "@/lib/dss";
import { db, pad } from "@/lib/track";
import LoginForm from "../admin/LoginForm";
import { rerunDss } from "./actions";

export const dynamic = "force-dynamic";
export const metadata = { title: "Dashboard – Lười Mà Giỏi" };

const n = (v) => Number(v || 0).toLocaleString("vi-VN");
const pct = (v) => (v === null || v === undefined ? "–" : `${Number(v).toLocaleString("vi-VN")}%`);
const PHASE = { A_baseline: "A: theo cảm tính", B_ai_guided: "B: theo gợi ý AI" };
const PLATFORM = { tiktok: "TikTok", youtube: "YouTube", facebook: "Facebook" };
const KIND = { post_time: "Giờ đăng", topic: "Chủ đề", hook: "Kiểu hook", product: "Sản phẩm" };

function Tile({ label, value, hint }) {
  return (
    <div className="tile">
      <small>{label}</small>
      <b>{value}</b>
      {hint && <small>{hint}</small>}
    </div>
  );
}

// Biểu đồ cột ngang một chuỗi: tên ở trái, số ở phải, di chuột để xem chi tiết
function Bars({ rows, unit = "view" }) {
  const max = Math.max(1, ...rows.map((r) => Number(r.value) || 0));
  return (
    <div className="bars">
      {rows.map((r) => (
        <div className="bar" key={r.label} title={`${r.label}: ${n(r.value)} ${unit}${r.note ? ` · ${r.note}` : ""}`}>
          <span>{r.label}</span>
          <i><em style={{ width: `${(100 * (Number(r.value) || 0)) / max}%` }} /></i>
          <b>{n(r.value)}</b>
        </div>
      ))}
    </div>
  );
}

export default async function Dashboard({ searchParams }) {
  const sp = await searchParams;
  if (!(await isAdmin())) {
    return (
      <>
        <h1>Dashboard</h1>
        <p className="muted">Trang riêng của chủ kênh.</p>
        <LoginForm next="/dashboard" />
      </>
    );
  }

  const [funnel, platforms, experiment, pnl, hours, totals, snaps] = await Promise.all([
    db.from("v_video_funnel").select("*").order("views", { ascending: false }),
    db.from("v_platform_summary").select("*"),
    db.from("v_experiment").select("*"),
    db.from("v_monthly_pnl").select("*"),
    db.from("v_hour_performance").select("*"),
    db.from("link_clicks").select("id", { count: "exact", head: true }),
    db.from("v_post_latest").select("video_id, captured_on"),
  ]);
  const recs = await latestRecommendations();
  const snapped = new Set((snaps.data || []).map((s) => s.video_id));     // gồm cả video đã đăng nhưng đang 0 view
  const videos = (funnel.data || []).filter((v) => snapped.has(v.video_id) || v.clicks > 0);
  const lastDay = (snaps.data || []).map((s) => s.captured_on).sort().pop();
  const views = videos.reduce((s, v) => s + Number(v.views), 0);
  const clicks = videos.reduce((s, v) => s + Number(v.clicks), 0);
  const orders = videos.reduce((s, v) => s + Number(v.orders), 0);
  const money = videos.reduce((s, v) => s + Number(v.commission_approved) + Number(v.commission_pending), 0);

  // gộp 3 nền tảng theo giờ đăng để thấy khung giờ nào hiệu quả
  const byHour = {};
  for (const h of hours.data || []) {
    const b = (byHour[h.hour_vn] ||= { posts: 0, sum: 0 });
    b.posts += Number(h.posts);
    b.sum += Number(h.posts) * Number(h.avg_views);
  }
  const hourRows = Object.entries(byHour)
    .sort((a, b) => Number(a[0]) - Number(b[0]))
    .map(([hour, b]) => ({ label: `${pad(hour)}:00`, value: Math.round(b.sum / b.posts), note: `${b.posts} bài` }));

  const err = [funnel, platforms, experiment, pnl, hours].find((r) => r.error)?.error;

  return (
    <div className="wide">
      <h1>Dashboard</h1>
      <p className="muted">
        Số liệu tự lấy từ Buffer khoảng 13:00 mỗi ngày
        {lastDay && `, mới nhất ngày ${lastDay.slice(8, 10)}/${lastDay.slice(5, 7)}`}.
        {" "}TikTok trên Buffer có thể chậm, lấy số thật ở TikTok Studio rồi <a href="/admin">nhập số liệu ›</a>
      </p>
      {err && <p className="note bad">Lỗi đọc dữ liệu: {err.message}</p>}

      <div className="tiles">
        <Tile label="Video có số liệu" value={n(videos.length)} />
        <Tile label="Tổng view" value={n(views)} hint={videos.length ? `TB ${n(Math.round(views / videos.length))}/video` : null} />
        <Tile label="Bấm sản phẩm" value={n(clicks)} hint={`${n(totals.count)} lượt vào trang link`} />
        <Tile label="Đơn hàng" value={n(orders)} />
        <Tile label="Hoa hồng" value={`${n(money)}đ`} />
      </div>

      <h2 className="gap">Gợi ý cho giai đoạn B</h2>
      {sp.dss === "few" && (
        <p className="note">Chưa đủ dữ liệu: mới có {sp.used} video đăng trên 48 giờ, cần ít nhất {sp.need}.</p>
      )}
      {recs.length ? (
        <div className="stack">
          {recs.map((r) => (
            <div className="card" key={r.id}>
              <b>{r.content.platform ? `${PLATFORM[r.content.platform] || r.content.platform}: ` : ""}{KIND[r.kind] || r.kind}: {r.content.label}</b>
              <p className="muted" style={{ margin: "4px 0 0" }}>{r.rationale}</p>
            </div>
          ))}
          <p className="muted">Tính lúc {new Date(recs[0].created_at).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" })}.</p>
        </div>
      ) : <p className="muted">Chưa có gợi ý. Máy tự chạy tối 16/11, hoặc bấm nút dưới đây.</p>}
      <form action={rerunDss}><button>Chạy lại gợi ý</button></form>

      <h2 className="gap">Thí nghiệm A và B</h2>
      {experiment.data?.length ? (
        <table className="data">
          <thead>
            <tr><th>Giai đoạn</th><th>Video</th><th>View TB</th><th>CTR</th><th>Đơn</th><th>Hoa hồng</th></tr>
          </thead>
          <tbody>
            {experiment.data.map((e) => (
              <tr key={e.phase}>
                <td>{PHASE[e.phase] || e.phase}</td><td>{n(e.videos)}</td><td>{n(e.avg_views)}</td>
                <td>{pct(e.ctr_pct)}</td><td>{n(e.orders)}</td><td>{n(e.commission_vnd)}đ</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : <p className="muted">Chưa có số liệu view.</p>}

      <h2 className="gap">View theo nền tảng</h2>
      <Bars rows={(platforms.data || []).map((p) => ({
        label: PLATFORM[p.platform] || p.platform, value: p.views, note: `${n(p.posts)} bài, ${n(p.clicks)} bấm`,
      }))} />

      <h2 className="gap">View trung bình theo giờ đăng</h2>
      {hourRows.length ? <Bars rows={hourRows} unit="view TB" /> : <p className="muted">Chưa có số liệu view.</p>}

      <h2 className="gap">Từng video</h2>
      {videos.length ? (
        <div className="scroll">
          <table className="data">
            <thead>
              <tr><th>Mã</th><th>Video</th><th>View</th><th>Bấm</th><th>CTR</th><th>Đơn</th><th>Giai đoạn</th></tr>
            </thead>
            <tbody>
              {videos.map((v) => (
                <tr key={v.video_id}>
                  <td>{pad(v.code)}</td><td>{v.title}</td><td>{n(v.views)}</td><td>{n(v.clicks)}</td>
                  <td>{pct(v.ctr_pct)}</td><td>{n(v.orders)}</td><td>{v.phase === "A_baseline" ? "A" : "B"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <p className="muted">Chưa có số liệu.</p>}

      <h2 className="gap">Lãi lỗ theo tháng</h2>
      {pnl.data?.length ? (
        <table className="data">
          <thead><tr><th>Tháng</th><th>Đã duyệt</th><th>Chờ duyệt</th><th>Chi phí</th><th>Lãi</th></tr></thead>
          <tbody>
            {pnl.data.map((m) => (
              <tr key={m.month}>
                <td>{String(m.month).slice(0, 7)}</td><td>{n(m.revenue_approved)}đ</td><td>{n(m.revenue_pending)}đ</td>
                <td>{n(m.cost)}đ</td><td>{n(m.profit_approved)}đ</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : <p className="muted">Chưa có đơn hàng hay chi phí.</p>}
    </div>
  );
}
