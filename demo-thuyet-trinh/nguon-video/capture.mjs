import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { createReadStream } from 'node:fs';
import { mkdir, stat } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';

const here = path.dirname(fileURLToPath(import.meta.url));
const project = path.resolve(here, '../..');
const linkApp = path.join(project, 'link');
const frames = path.join(here, 'man-hinh');
const require = createRequire(import.meta.url);
const { chromium } = require(path.join(process.env.LMG_NODE_MODULES, 'playwright'));
const port = 43128;
const origin = `http://localhost:${port}`;
const password = 'local-recording-demo-only';
const date = '2026-11-28';
const demoVideo = { id: 36, code: 36, title: 'Ôn thi trước bao nhiêu ngày' };
const bodyPath = path.join(project, 'studio/projects/36/out/36_final.mp4');
const bodyBytes = (await stat(bodyPath)).size;
const platforms = ['tiktok', 'youtube', 'facebook'];
let clickCount = 12;

const db = createServer(async (request, response) => {
  const url = new URL(request.url, 'http://localhost');
  const table = url.pathname.split('/').at(-1);
  const columns = url.searchParams.get('select') || '';
  if (url.pathname === '/video36') {
    const rangeStart = request.headers.range?.match(/^bytes=(\d+)-/)?.[1];
    const mediaHeaders = { 'content-type': 'video/mp4', 'accept-ranges': 'bytes' };
    if (rangeStart !== undefined) {
      const start = Number(rangeStart);
      response.writeHead(206, { ...mediaHeaders, 'content-length': bodyBytes - start, 'content-range': `bytes ${start}-${bodyBytes - 1}/${bodyBytes}` });
      return createReadStream(bodyPath, { start }).pipe(response);
    }
    response.writeHead(200, { ...mediaHeaders, 'content-length': bodyBytes });
    return createReadStream(bodyPath).pipe(response);
  }
  response.setHeader('Content-Type', 'application/json');
  if (request.method === 'POST' && url.pathname.startsWith('/storage/v1/object/sign/')) {
    return response.end(JSON.stringify({ signedURL: '/object/sign/lmg-production/video36?token=demo' }));
  }
  if (url.pathname.endsWith('/object/sign/lmg-production/video36')) {
    response.writeHead(302, { location: '/video36' });
    return response.end();
  }
  if (request.method === 'HEAD' && table === 'link_clicks') {
    response.setHeader('Content-Range', `0-${clickCount - 1}/${clickCount}`);
    return response.end();
  }
  if (request.method === 'POST' && table === 'link_clicks') {
    let body = '';
    for await (const chunk of request) body += chunk;
    const event = JSON.parse(body);
    assert.equal(event.video_id, demoVideo.id);
    assert.equal(event.platform_id, 1);
    assert.equal(event.product_id, null);
    clickCount += 1;
    response.statusCode = 201;
    return response.end();
  }
  const maybeObject = request.headers.accept?.includes('object+json');
  const rows = {
    videos: [{ ...demoVideo, video_products: [], posts: platforms.map((code, i) => ({
      id: i + 1, channels: { platforms: { code } }, post_metrics: [{ captured_on: date, views: [930, 2100, 810][i] }],
    })) }],
    platforms: platforms.map((code, i) => ({ id: i + 1, code })),
    v_video_funnel: [{ video_id: 36, code: 36, title: demoVideo.title, views: 3840, clicks: 0, orders: 0, phase: 'B_ai_guided', commission_approved: 0, commission_pending: 0 }],
    v_platform_summary: platforms.map((platform, i) => ({ platform, views: [930, 2100, 810][i], posts: 1, clicks: 0 })),
    v_experiment: [], v_monthly_pnl: [], v_hour_performance: [], ai_recommendations: [],
    v_post_latest: [{ video_id: 36, captured_on: date }],
    production_jobs: [{ id: 'demo-36', project_code: 36, status: 'review', title: demoVideo.title, caption: 'Bạn bắt đầu ôn thi trước bao nhiêu ngày?', video_path: 'video36' }],
  }[table];
  if (!rows) {
    response.writeHead(404);
    return response.end(JSON.stringify({ message: `Fixture table ${table} not available (${columns})` }));
  }
  response.end(JSON.stringify(maybeObject ? rows[0] : rows));
});

await mkdir(frames, { recursive: true });
await new Promise((resolve, reject) => db.listen(0, '127.0.0.1', resolve).on('error', reject));
const backend = `http://127.0.0.1:${db.address().port}`;
const server = spawn(process.execPath, ['node_modules/next/dist/bin/next', 'start', '-H', 'localhost', '-p', String(port)], {
  cwd: linkApp, windowsHide: true,
  env: { ...process.env, SUPABASE_URL: backend, SUPABASE_SECRET_KEY: 'demo-fixture', ADMIN_PASSWORD: password, HASH_SALT: 'offline-demo-salt', BUFFER_API_KEY: 'demo-fixture', LMG_BUFFER_YOUTUBE_CHANNEL_ID: 'demo-youtube', NEXT_TELEMETRY_DISABLED: '1' },
  stdio: ['ignore', 'pipe', 'pipe'],
});
let serverLog = '';
server.stdout.on('data', (chunk) => { serverLog += chunk; });
server.stderr.on('data', (chunk) => { serverLog += chunk; });
let browser;
try {
  for (let attempt = 0; ; attempt++) {
    if (server.exitCode !== null || attempt >= 35) throw new Error(`Local app did not start\n${serverLog}`);
    try {
      if ((await fetch(`${origin}/?src=tt`)).ok) break;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 350));
  }
  browser = await chromium.launch({ executablePath: process.env.LMG_BROWSER, headless: true });
  const page = await browser.newPage({
    viewport: { width: 1256, height: 720 }, deviceScaleFactor: 1,
    userAgent: `Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/${browser.version()} Safari/537.36`,
  });
  await page.route('**/*', (route) => route.request().url().startsWith(origin + '/') || route.request().url().startsWith(backend + '/') ? route.continue() : route.abort());
  async function capture(name) {
    await page.screenshot({ path: path.join(frames, `${name}.png`), animations: 'disabled' });
  }
  async function emphasize(locator) {
    await locator.evaluate((target) => {
      target.style.outline = '3px solid #18a982';
      target.style.outlineOffset = '4px';
    });
  }
  await page.goto(`${origin}/dashboard`);
  await page.getByRole('textbox', { name: 'Mật khẩu' }).or(page.locator('input[type=password]')).fill(password);
  await page.getByRole('button', { name: 'Vào', exact: true }).click();
  await page.getByText('12 lượt vào trang link', { exact: true }).waitFor();
  await emphasize(page.getByText('12 lượt vào trang link', { exact: true }).locator('..'));
  await capture('dashboard-truoc');

  await page.goto(`${origin}/?src=tt`);
  await page.getByRole('textbox', { name: 'Mã số' }).fill('36');
  await emphasize(page.getByRole('button', { name: 'Xem', exact: true }));
  await capture('nhap-ma');
  await page.getByRole('button', { name: 'Xem', exact: true }).click();
  await page.getByText('Sản phẩm đang được cập nhật.', { exact: true }).waitFor();
  assert.equal(clickCount, 13);
  await capture('trang-video');

  await page.goto(`${origin}/dashboard`);
  await page.getByText('13 lượt vào trang link', { exact: true }).waitFor();
  await emphasize(page.getByText('13 lượt vào trang link', { exact: true }).locator('..'));
  await capture('dashboard-sau');

  await page.goto(`${origin}/admin`);
  const schedule = page.getByRole('button', { name: 'Duyệt & hẹn đăng' });
  await schedule.waitFor();
  assert.equal(await schedule.isEnabled(), true);
  await page.waitForFunction(() => document.querySelector('video').readyState >= 2);
  await page.locator('video').evaluate(async (player) => {
    await new Promise((resolve) => {
      player.addEventListener('seeked', resolve, { once: true });
      player.currentTime = 3;
    });
  });
  await page.waitForFunction(() => !document.querySelector('video').seeking && document.querySelector('video').readyState >= 2);
  await emphasize(schedule);
  await page.locator('.production-job').evaluate((job) => job.scrollIntoView({ block: 'center' }));
  await capture('hen-lich');
  console.log(`Verified actual app routes with local fixtures (${clickCount} visits). Captured ${frames}.`);
} finally {
  await browser?.close();
  server.kill();
  db.closeAllConnections();
  db.close();
}
