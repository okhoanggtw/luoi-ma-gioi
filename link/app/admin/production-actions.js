"use server";

import { redirect } from "next/navigation";
import { isAdmin } from "@/lib/auth";
import { checkYoutubeChannel, createYoutubeSchedule } from "@/lib/buffer-publishing";
import { productionChannel, signProductionVideo } from "@/lib/production";
import { db } from "@/lib/track";

const DAY_SECONDS = 24 * 60 * 60;

function back(result) {
  redirect(`/admin?production=${result}#production`);
}

async function guard() {
  if (!(await isAdmin())) redirect("/admin");
}

function jobId(formData) {
  const id = formData.get("job_id");
  if (typeof id !== "string" || !/^[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i.test(id)) back("invalid");
  return id;
}

export async function queueProduction(formData) {
  await guard();
  const code = Number(formData.get("project_code"));
  if (!Number.isInteger(code) || code < 1 || code > 2_147_483_647) back("invalid");
  const { error } = await db.from("production_jobs").insert({ project_code: code });
  if (error) back(error.code === "23505" ? "duplicate" : "database");
  back("queued");
}

export async function retryRender(formData) {
  await guard();
  const { data, error } = await db.from("production_jobs")
    .update({ status: "queued", error: null, render_token: null, render_started_at: null })
    .eq("id", jobId(formData)).eq("status", "render_failed").select("id").maybeSingle();
  back(error ? "database" : data ? "queued" : "changed");
}

export async function approveProduction(formData) {
  await guard();
  const id = jobId(formData);
  const localTime = formData.get("scheduled_at");
  if (typeof localTime !== "string" || !/^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(localTime)) back("time");
  const due = new Date(`${localTime}:00+07:00`);
  if (!Number.isFinite(due.getTime()) || due.getTime() <= Date.now()
      || new Date(due.getTime() + 7 * 3_600_000).toISOString().slice(0, 16) !== localTime) back("time");
  const dueAt = due.toISOString();
  const channelId = productionChannel();
  if (!channelId) back("config");

  const { data: job, error } = await db.from("production_jobs")
    .select("title,caption,video_path").eq("id", id).eq("status", "review").maybeSingle();
  if (error) back("database");
  if (!job) back("changed");

  let videoUrl;
  try {
    const lifetime = Math.ceil((due.getTime() - Date.now()) / 1000) + 7 * DAY_SECONDS;
    [videoUrl] = await Promise.all([
      signProductionVideo(job.video_path, lifetime),
      checkYoutubeChannel(channelId),
    ]);
  } catch (error) {
    await db.from("production_jobs").update({ error: error.message }).eq("id", id).eq("status", "review");
    back("setup");
  }
  if (due.getTime() <= Date.now()) back("time");

  // A single request can claim the reviewed version before contacting Buffer.
  const { data: claim, error: claimError } = await db.from("production_jobs").update({
    status: "scheduling", approved_at: new Date().toISOString(), scheduled_at: dueAt,
    buffer_channel_id: channelId, error: null,
  }).eq("id", id).eq("status", "review").select("id").maybeSingle();
  if (claimError) back("database");
  if (!claim) back("changed");

  let outcome;
  let update;
  try {
    const post = await createYoutubeSchedule({ channelId, dueAt, title: job.title, caption: job.caption, videoUrl });
    if (post.rejected) {
      outcome = "rejected";
      update = { status: "review", approved_at: null, buffer_channel_id: null, error: post.rejected };
    } else if (post.status === "scheduled" && post.schedulingType === "automatic" && Date.parse(post.dueAt) === due.getTime()) {
      outcome = "scheduled";
      update = { status: "scheduled", buffer_post_id: post.id };
    } else {
      outcome = "verify";
      update = { status: "verify_buffer", buffer_post_id: post.id, error: "Buffer đã tạo bài nhưng chưa xác nhận đúng lịch đăng tự động." };
    }
  } catch {
    // A lost response can mean the post was created; never send a second mutation automatically.
    outcome = "verify";
    update = { status: "verify_buffer", error: "Buffer chưa xác nhận kết quả. Kiểm tra hàng chờ trên Buffer trước khi hẹn lại." };
  }

  const { error: saveError } = await db.from("production_jobs").update(update).eq("id", id).eq("status", "scheduling");
  back(saveError ? "verify" : outcome);
}
