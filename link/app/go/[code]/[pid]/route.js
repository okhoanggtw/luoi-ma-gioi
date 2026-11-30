import { affiliateUrl, getVideo, logClick, normSrc } from "@/lib/track";

export const dynamic = "force-dynamic";

// /go/{mã}/{product_id}?src=tt -> ghi link_clicks -> 302 sang link affiliate kèm sub_id
export async function GET(request, { params }) {
  const { code, pid } = await params;
  const src = normSrc(new URL(request.url).searchParams.get("src"));
  const video = await getVideo(code);
  const product = video?.products.find((p) => String(p.id) === pid);
  if (!product) return Response.redirect(new URL(`/v/${code}`, request.url), 302);

  await logClick(request.headers, { videoId: video.id, productId: product.id, src });
  return new Response(null, {
    status: 302,
    headers: { Location: affiliateUrl(product.affiliate_url, video.code, src), "Cache-Control": "no-store" },
  });
}
