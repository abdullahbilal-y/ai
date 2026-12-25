// usage: node render.mjs <id> <outdir> <shard> <shards> [fps]   deterministic frame render of one time slice
// usage: node render.mjs <id> <outdir> events                  dump sound events + duration
import path from "node:path"; import fs from "node:fs"; import { spawn } from "node:child_process";
const R = process.env.EXPLAINER_ROOT, { startStaticServer } = await import(R + "/core/render/server.mjs"), { launchHeadlessBrowser } = await import(R + "/core/render/browser.mjs");
const [id, out, shard, shards, fps = "30"] = process.argv.slice(2), abs = path.resolve("src", id + ".html"), srv = await startStaticServer({ rootDir: R, extraMount: path.dirname(abs) }), b = await launchHeadlessBrowser();
fs.mkdirSync(out, { recursive: true }); const p = await (await b.newContext({ viewport: { width: 1080, height: 1920 } })).newPage(); p.on("pageerror", (e) => { console.error("ERR", e.stack); process.exit(1); });
await p.goto(`${srv.baseUrl}/external/${id}.html?aspect=9:16&capture=1`); await p.waitForFunction(() => window.READY === true, null, { timeout: 60000 });
const meta = await p.evaluate(() => ({ duration: window.__film.dur, events: window.__film.st.meta.events }));
if (shard === "events") { fs.writeFileSync(`${out}/${id}.events.json`, JSON.stringify(meta)); console.log(id, meta.duration.toFixed(2), meta.events.length, "events"); }
else {
  const N = Math.round(meta.duration * fps), a = Math.floor((N * shard) / shards), z = Math.floor((N * (+shard + 1)) / shards), f = `${out}/${id}.${shard}.mp4`;
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", fps, "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-threads", "2", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", f], { stdio: ["pipe", "inherit", "inherit"] }), done = new Promise((r, j) => ff.on("close", (c) => (c ? j(new Error("ffmpeg " + c)) : r())));
  await p.evaluate(() => { const c = (window.__cv = document.createElement("canvas")); c.width = 1080; c.height = 1920; window.__g = c.getContext("2d", { willReadFrequently: true }); }); const t0 = Date.now();
  for (let i = a; i < z; i++) { const u = await p.evaluate((t) => { window.seekTo(t); window.__g.drawImage(window.GL, 0, 0); window.__g.drawImage(window.C2, 0, 0); return window.__cv.toDataURL("image/jpeg", 0.96); }, i / fps); if (!ff.stdin.write(Buffer.from(u.split(",")[1], "base64"))) await new Promise((r) => ff.stdin.once("drain", r)); if ((i - a) % 60 === 59) console.log(`${id}.${shard} ${i - a + 1}/${z - a} ${((Date.now() - t0) / (i - a + 1)).toFixed(0)}ms/f`); }
  ff.stdin.end(); await done; console.log("done", f, z - a, "frames"); }
await b.close(); await srv.close(); process.exit(0);
