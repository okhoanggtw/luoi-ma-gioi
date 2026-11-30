import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { getVideo, logClick, normSrc, pad } from "@/lib/track";

export const dynamic = "force-dynamic";

export default async function VideoPage({ params, searchParams }) {
  const { code } = await params;
  const src = normSrc((await searchParams).src);
  const q = src ? `?src=${src}` : "";
  const video = await getVideo(code);

  if (!video) {
    return (
      <>
        <h1>Không tìm thấy mã {code}</h1>
        <p className="muted">Kiểm tra lại mã số ở cuối video nhé.</p>
        <a className="back" href={`/${q}`}>‹ Nhập mã khác</a>
      </>
    );
  }

  // 1 sản phẩm: chuyển thẳng tới sàn (route /go tự ghi click)
  if (video.products.length === 1) redirect(`/go/${video.code}/${video.products[0].id}${q}`);

  // Nhiều sản phẩm: ghi lượt vào trang (product_id = NULL) rồi hiện danh sách
  await logClick(await headers(), { videoId: video.id, src });

  return (
    <>
      <span className="code">MÃ {pad(video.code)}</span>
      <h1>{video.title}</h1>
      <p className="muted">Sản phẩm trong video:</p>
      {video.products.length === 0 && <p>Sản phẩm đang được cập nhật.</p>}
      <ul className="list">
        {video.products.map((p, i) => (
          <li key={p.id}>
            {/* thẻ <a> thường (không dùng next/link) để không prefetch làm ảo số click */}
            <a className="item" href={`/go/${video.code}/${p.id}${q}`} rel="nofollow sponsored">
              <span>
                <small>#{i + 1}</small>
                <b>{p.name}</b>
                {p.price_vnd ? <small>~{p.price_vnd.toLocaleString("vi-VN")}đ</small> : null}
              </span>
              <span className="btn">Xem ›</span>
            </a>
          </li>
        ))}
      </ul>
      <a className="back" href={`/${q}`}>‹ Nhập mã khác</a>
    </>
  );
}
