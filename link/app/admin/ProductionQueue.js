import { productionChannel, signProductionVideo } from "@/lib/production";
import { db, pad } from "@/lib/track";
import { approveProduction, queueProduction, retryRender } from "./production-actions";

const STATUS = {
  queued: "Chờ agent trên Windows",
  rendering: "Đang dựng video",
  render_failed: "Dựng video chưa thành công",
  review: "Chờ bạn duyệt",
  scheduling: "Đang gửi sang Buffer",
  verify_buffer: "Cần đối chiếu Buffer",
  scheduled: "Đã hẹn đăng",
};
const NOTICE = {
  queued: "Đã đưa project vào hàng đợi.",
  scheduled: "Buffer đã xác nhận lịch đăng YouTube Shorts.",
  duplicate: "Mã project này đã có trong hàng đợi hoặc lịch đăng.",
  invalid: "Mã project không hợp lệ.",
  time: "Chọn một giờ đăng trong tương lai theo giờ Việt Nam.",
  config: "Cần cấu hình API key và ID kênh YouTube trước khi hẹn đăng.",
  database: "Không lưu được thay đổi trong Supabase.",
  changed: "Trạng thái video đã thay đổi. Hãy xem lại hàng đợi bên dưới.",
  setup: "Chưa kết nối được với kênh Buffer hoặc kho video.",
  rejected: "Buffer từ chối lịch đăng. Xem lý do bên dưới.",
  verify: "Kiểm tra hàng chờ trên Buffer để xác nhận kết quả.",
};

const vnClock = (time) => new Date(time + 7 * 3_600_000).toISOString();
const formatTime = new Intl.DateTimeFormat("vi-VN", {
  dateStyle: "short", timeStyle: "short", timeZone: "Asia/Ho_Chi_Minh",
});

async function ProductionJob({ job, configured }) {
  let preview;
  if (job.status === "review") {
    preview = await signProductionVideo(job.video_path, 3600).catch(() => null);
  }
  const inputTime = job.scheduled_at && Date.parse(job.scheduled_at) > Date.now()
    ? vnClock(Date.parse(job.scheduled_at)).slice(0, 16)
    : `${vnClock(Date.now() + 86_400_000).slice(0, 10)}T18:00`;
  return (
    <article className="card production-job">
      <h3>{pad(job.project_code)} · {job.title || `Project ${pad(job.project_code)}`}</h3>
      <p className="muted">{STATUS[job.status]}</p>
      {job.error && <p className="note bad">{job.error}</p>}
      {job.status === "render_failed" && (
        <form action={retryRender}>
          <input type="hidden" name="job_id" value={job.id} />
          <button>Dựng lại</button>
        </form>
      )}
      {job.status === "review" && (
        <>
          {preview
            ? <video src={preview} controls playsInline preload="metadata" aria-label={`Xem video ${job.title}`} />
            : <p className="note bad">Không mở được video. Tải lại trang để thử lại.</p>}
          {job.caption && <p className="production-caption">{job.caption}</p>}
          <form action={approveProduction} className="stack">
            <input type="hidden" name="job_id" value={job.id} />
            <label>
              Giờ đăng YouTube Shorts (giờ Việt Nam)
              <input type="datetime-local" name="scheduled_at" defaultValue={inputTime} required />
            </label>
            <button disabled={!configured || !preview}>Duyệt &amp; hẹn đăng</button>
          </form>
        </>
      )}
      {job.scheduled_at && job.status !== "review" && <p>{formatTime.format(new Date(job.scheduled_at))} · YouTube Shorts</p>}
      {job.buffer_post_id && <p className="muted">Mã bài Buffer <code>{job.buffer_post_id}</code></p>}
      {job.status === "verify_buffer" || job.status === "scheduling" || job.status === "scheduled" ? (
        <a href="https://publish.buffer.com/" target="_blank" rel="noopener noreferrer">Mở hàng chờ Buffer ↗</a>
      ) : null}
    </article>
  );
}

export default async function ProductionQueue({ notice }) {
  const { data: jobs, error } = await db.from("production_jobs")
    .select("id,project_code,status,title,caption,video_path,scheduled_at,buffer_post_id,error")
    .order("created_at", { ascending: false }).limit(20);
  const configured = Boolean(productionChannel());
  return (
    <section id="production" aria-labelledby="production-title">
      <div className="production-heading">
        <h2 id="production-title" className="gap">Dựng và duyệt video</h2>
        {!error && <a href="/admin#production">Tải lại hàng đợi</a>}
      </div>
      {error ? (
        <p className="note bad">Chưa mở được hàng đợi. Kiểm tra kết nối Supabase và chạy <code>studio/db/production_queue.sql</code> nếu chưa cài.</p>
      ) : (
        <>
          <p className="muted">Chọn mã project có nguyên liệu trên máy Windows. Agent sẽ dựng video để bạn xem và duyệt trước khi hẹn đăng.</p>
          {!configured && <p className="note">Chưa cấu hình kênh YouTube trên Buffer. Bạn vẫn có thể dựng và xem video.</p>}
          {Object.hasOwn(NOTICE, notice) && <p className="note" role="status">{NOTICE[notice]}</p>}
          <form action={queueProduction} className="card production-request">
            <label>
              Mã project
              <input type="number" name="project_code" inputMode="numeric" min="1" placeholder="24" required />
            </label>
            <button>Đưa vào hàng đợi dựng</button>
          </form>
          <div className="production-jobs">
            {jobs.map((job) => <ProductionJob key={job.id} job={job} configured={configured} />)}
          </div>
          {jobs.length === 0 && <p className="muted">Chưa có video trong hàng đợi.</p>}
        </>
      )}
    </section>
  );
}
