import { timingSafeEqual } from "node:crypto";
import { runDss } from "@/lib/dss";

export const dynamic = "force-dynamic";

// Vercel Cron chạy tối 16/11 (hết giai đoạn A). ?dry=1 chỉ tính, không ghi.
export async function GET(request) {
  const want = `Bearer ${process.env.CRON_SECRET || ""}`;
  const got = request.headers.get("authorization") || "";
  if (!process.env.CRON_SECRET || got.length !== want.length || !timingSafeEqual(Buffer.from(got), Buffer.from(want))) {
    return Response.json({ error: "unauthorized" }, { status: 401 });
  }
  try {
    const dry = new URL(request.url).searchParams.get("dry") === "1";
    return Response.json(await runDss({ save: !dry }));
  } catch (e) {
    return Response.json({ error: e.message }, { status: 500 });
  }
}
