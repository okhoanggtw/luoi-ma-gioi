import { isAdmin } from "@/lib/auth";
import { db, pad } from "@/lib/track";
import { addVideo, saveMetrics } from "./actions";
import LoginForm from "./LoginForm";
import ProductionQueue from "./ProductionQueue";

export const dynamic = "force-dynamic";
export const maxDuration = 30;
export const metadata = { title: "Quản trị – Lười Mà Giỏi" };

const today = () => new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10); // ngày giờ VN
const PLATFORM = { tiktok: "TikTok", youtube: "YouTube", facebook: "Facebook" };

export default async function Admin({ searchParams }) {
  const sp = await searchParams;
  if (!(await isAdmin())) {
    return (
      <>
        <h1>Quản trị</h1>
        <p className="muted">Trang riêng của chủ kênh.</p>
        <LoginForm next="/admin" />
      </>
    );
  }

  const { data: videos } = await db
    .from("videos")
    .select("id, code, title, posts(id, posted_at, channels(platforms(code)), post_metrics(captured_on, views))")
    .eq("status", "published")
    .order("code", { ascending: false })
    .limit(40);

  return (
    <div className="wide">
      <h1>Quản trị</h1>
      <ProductionQueue notice={sp.production} />

      <h2 className="gap">Nhập số liệu</h2>
      <p className="muted">
        Mỗi tối nhập số view <b>hiện tại</b> của từng bài (lũy kế, không phải số tăng thêm). <a href="/dashboard">Xem Dashboard ›</a>
      </p>
      {sp.ok && <p className="note ok">{sp.ok === "video" ? "Đã thêm video." : `Đã lưu ${sp.ok} dòng số liệu.`}</p>}
      {sp.err && <p className="note bad">Lỗi: {sp.err}</p>}

      <form action={saveMetrics} className="stack">
        <label className="row">
          Ngày <input type="date" name="day" defaultValue={today()} required />
        </label>
        {(videos || []).map((v) => (
          <section key={v.id} className="card">
            <h2>
              {pad(v.code)} · {v.title}
            </h2>
            <table className="entry">
              <thead>
                <tr><th>Kênh</th><th>View</th><th>Tim</th><th>Bình luận</th><th>Chia sẻ</th></tr>
              </thead>
              <tbody>
                {(v.posts || []).map((p) => {
                  const code = p.channels?.platforms?.code;
                  const last = [...(p.post_metrics || [])].sort((a, b) => (a.captured_on < b.captured_on ? 1 : -1))[0];
                  return (
                    <tr key={p.id}>
                      <td>{PLATFORM[code] || code}</td>
                      <td><input name={`views_${p.id}`} inputMode="numeric" placeholder={last ? String(last.views) : "0"} aria-label={`View ${code}`} /></td>
                      <td><input name={`likes_${p.id}`} inputMode="numeric" aria-label={`Tim ${code}`} /></td>
                      <td><input name={`comments_${p.id}`} inputMode="numeric" aria-label={`Bình luận ${code}`} /></td>
                      <td><input name={`shares_${p.id}`} inputMode="numeric" aria-label={`Chia sẻ ${code}`} /></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </section>
        ))}
        {videos?.length > 0 ? <button>Lưu số liệu</button> : <p className="muted">Chưa có video nào. Thêm video ở dưới.</p>}
      </form>

      <h2 className="gap">Thêm video đã đăng</h2>
      <form action={addVideo} className="stack card">
        <label>Mã số <input name="code" type="number" min="1" required /></label>
        <label>Tiêu đề <input name="title" required /></label>
        <label>Chủ đề <input name="topic" placeholder="vd: Thread: công sở" /></label>
        <label>
          Kiểu hook
          <select name="hook_type" defaultValue="question">
            <option value="question">Câu hỏi</option>
            <option value="shock_number">Con số gây sốc</option>
            <option value="pain_point">Nỗi khổ</option>
            <option value="list">Danh sách</option>
          </select>
        </label>
        <label>Giờ đăng <input name="posted_at" type="datetime-local" required /></label>
        <label>
          Đăng ở
          <select name="only" defaultValue="">
            <option value="">Cả 3 kênh (video ngắn)</option>
            <option value="youtube">Chỉ YouTube (video dài)</option>
          </select>
        </label>
        <button>Thêm video</button>
      </form>
    </div>
  );
}
