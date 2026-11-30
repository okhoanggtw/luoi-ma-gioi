import { redirect } from "next/navigation";
import { db, normSrc, pad } from "@/lib/track";

export const dynamic = "force-dynamic";

// Trang link bio: TikTok để ?src=tt, YouTube ?src=yt, Facebook ?src=fb
export default async function Home({ searchParams }) {
  const sp = await searchParams;
  const src = normSrc(sp.src);
  const q = src ? `?src=${src}` : "";

  // Form GET ?ma=05 -> /v/05
  if (sp.ma) redirect(`/v/${encodeURIComponent(String(sp.ma).trim())}${q}`);

  const { data: videos } = await db
    .from("videos")
    .select("code, title")
    .eq("status", "published")
    .order("code", { ascending: false })
    .limit(20);

  return (
    <>
      <h1>Lười Mà Giỏi</h1>
      <p className="muted">Nhập mã số ở cuối video để xem sản phẩm.</p>
      <form>
        {src && <input type="hidden" name="src" value={src} />}
        <input name="ma" inputMode="numeric" pattern="[0-9]*" placeholder="Mã số, vd 05" aria-label="Mã số" required />
        <button>Xem</button>
      </form>
      {videos?.length > 0 && (
        <ul className="list">
          {videos.map((v) => (
            <li key={v.code}>
              <a className="item" href={`/v/${pad(v.code)}${q}`}>
                <span><small>Mã {pad(v.code)}</small><b>{v.title}</b></span>
                <span aria-hidden="true">›</span>
              </a>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
