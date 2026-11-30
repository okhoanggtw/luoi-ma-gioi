"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { isAdmin, setAdminCookie } from "@/lib/auth";
import { db } from "@/lib/track";

// Giai đoạn A hết ngày 16/11 (giờ VN), từ 17/11 là B
const phaseOf = (d) => (d < new Date("2026-11-17T00:00:00+07:00") ? "A_baseline" : "B_ai_guided");

export async function login(formData) {
  if (formData.get("password") === process.env.ADMIN_PASSWORD) await setAdminCookie();
  redirect(formData.get("next") === "/dashboard" ? "/dashboard" : "/admin");
}

async function guard() {
  if (!(await isAdmin())) redirect("/admin");
}

// Thêm video + 1 bài đăng cho mỗi kênh, cùng giờ đăng
export async function addVideo(formData) {
  await guard();
  const code = Number(formData.get("code"));
  const postedAt = new Date(`${formData.get("posted_at")}:00+07:00`);
  if (!code || Number.isNaN(postedAt.getTime())) redirect("/admin?err=input");

  const { data: video, error } = await db
    .from("videos")
    .upsert(
      {
        code,
        title: String(formData.get("title") || "").trim() || `Video ${code}`,
        topic: String(formData.get("topic") || "").trim() || null,
        hook_type: formData.get("hook_type") || null,
        status: "published",
        phase: phaseOf(postedAt),
      },
      { onConflict: "code" },
    )
    .select("id")
    .single();
  if (error) redirect(`/admin?err=${encodeURIComponent(error.message)}`);

  const only = String(formData.get("only") || "");
  const { data: channels } = await db.from("channels").select("id, platforms(code)");
  const posts = (channels || []).filter((c) => !only || c.platforms?.code === only).map((c) => ({
    video_id: video.id,
    channel_id: c.id,
    scheduled_at: postedAt.toISOString(),
    posted_at: postedAt.toISOString(),
    status: "posted",
  }));
  const res = await db.from("posts").upsert(posts, { onConflict: "video_id,channel_id" });
  if (res.error) redirect(`/admin?err=${encodeURIComponent(res.error.message)}`);
  revalidatePath("/admin");
  revalidatePath("/dashboard");
  redirect("/admin?ok=video");
}

// Ghi số liệu lũy kế trong ngày; ô trống thì bỏ qua, nhập lại cùng ngày sẽ ghi đè
export async function saveMetrics(formData) {
  await guard();
  const day = String(formData.get("day"));
  const num = (k) => {
    const v = String(formData.get(k) ?? "").replace(/[.,\s]/g, "");
    return v === "" ? null : Number(v);
  };
  const rows = [];
  for (const key of formData.keys()) {
    const m = key.match(/^views_(\d+)$/);
    if (!m) continue;
    const views = num(key);
    if (views === null || Number.isNaN(views)) continue;
    const id = m[1];
    rows.push({
      post_id: Number(id),
      captured_on: day,
      views,
      likes: num(`likes_${id}`) ?? 0,
      comments: num(`comments_${id}`) ?? 0,
      shares: num(`shares_${id}`) ?? 0,
      source: "manual",
    });
  }
  if (rows.length) {
    const { error } = await db.from("post_metrics").upsert(rows, { onConflict: "post_id,captured_on" });
    if (error) redirect(`/admin?err=${encodeURIComponent(error.message)}`);
  }
  revalidatePath("/dashboard");
  redirect(`/admin?ok=${rows.length}`);
}
