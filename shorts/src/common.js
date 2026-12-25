import { ExplainerStage } from "/core/runtime/stage.js";
import * as THREE from "/node_modules/three/build/three.module.js";
import { clamp, lerp, smoothstep, smootherstep, spring, createRng, noise2D } from "/core/runtime/motion.js";
export { THREE, clamp, lerp, smoothstep, smootherstep, spring, createRng, noise2D };
export const FONT = '"MontX", sans-serif';
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const S = (a, b, t) => smootherstep(a, b, t);
const base = new URL("./assets/", import.meta.url).href;

export async function boot({ id, title, accent = "#FFD23F", fov = 35, events = () => [], tail = 0.1 }) {
  for (const w of [800, 900]) {
    const f = new FontFace("MontX", `url(${base}montserrat-latin-${w}-normal.woff2)`, { weight: String(w) });
    document.fonts.add(await f.load());
  }
  const voice = await (await fetch(`${base}voice_${id}.json`)).json();
  const line = Object.fromEntries(voice.lines.map((l) => [l.k, l]));
  // time of the nth word (prefix match) inside a line
  const word = (k, w) => { const m = voice.words.find((x) => x.line === k && x.w.toLowerCase().startsWith(w)); if (!m) throw new Error(`word ${k}/${w}`); return m.s; };
  const dur = voice.dur + tail;
  const st = new ExplainerStage({ id, title, duration: dur, fps: 30, aspect: "9:16", events: events({ line, word }) });
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(st.W, st.H, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.localClippingEnabled = true;
  Object.assign(renderer.domElement.style, { width: "100%", height: "100%", display: "block" });
  st.glContainer.appendChild(renderer.domElement);
  const camera = new THREE.PerspectiveCamera(fov, st.W / st.H, 0.02, 400);
  return { st, ctx: st.ctx, voice, line, word, dur, renderer, camera, accent, caps: chunk(voice.words) };
}
export function start(film, draw) {
  const { st } = film;
  st.seekTo = (t) => { st.currentTime = t; st.frameTexts = []; st.ctx.setTransform(1, 0, 0, 1, 0, 0); st.ctx.clearRect(0, 0, st.W, st.H); draw(t); captions(film, t); };
  window.seekTo = window.render = (t) => st.seekTo(t);
  window.GL = film.renderer.domElement; window.C2 = st.canvas; window.__film = film;
  st.seekTo(0); window.READY = true;
  if (!st.captureMode) { const t0 = performance.now(); (function loop() { st.seekTo(((performance.now() - t0) / 1000) % film.dur); requestAnimationFrame(loop); })(); }
}
// ---------- geometry
export async function models(name) {
  const [man, buf] = await Promise.all([fetch(`${base}${name}.json`).then((r) => r.json()), fetch(`${base}${name}.bin`).then((r) => r.arrayBuffer())]);
  const out = {};
  for (const [k, e] of Object.entries(man)) {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(buf, e.p, e.nv * 3), 3));
    g.setAttribute("normal", new THREE.BufferAttribute(new Int16Array(buf, e.n, e.nv * 3), 3, true));
    g.setAttribute("color", new THREE.BufferAttribute(new Uint16Array(buf, e.c, e.nv * 3), 3, true));
    if (e.si !== undefined) { g.setAttribute("skinIndex", new THREE.BufferAttribute(new Uint16Array(buf, e.si, e.nv * 4), 4)); g.setAttribute("skinWeight", new THREE.BufferAttribute(new Float32Array(buf, e.sw, e.nv * 4), 4)); }
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(buf, e.i, e.ni), 1)); g.computeBoundingSphere(); out[k] = g;
  }
  return out;
}
export const texture = async (f, srgb = true) => { const t = await new THREE.TextureLoader().loadAsync(base + f); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
export const clay = (o = {}) => new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.55, clearcoat: 0.25, clearcoatRoughness: 0.5, ...o });
export const mat = (color, o = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: 0.5, ...o });
/** Material that melts from solid into a glowing x-ray shell: mat.userData.x.value 0..1 */
export function xray(o = {}, tint = "#8fd8ff") {
  const m = clay({ transparent: true, ...o }), x = { value: 0 }, tc = { value: new THREE.Color(tint) }; m.userData.x = x;
  m.onBeforeCompile = (s) => {
    s.uniforms.uX = x; s.uniforms.uT = tc;
    s.fragmentShader = s.fragmentShader.replace("void main() {", "uniform float uX; uniform vec3 uT;\nvoid main() {")
      .replace("#include <opaque_fragment>", `float fr = pow(1.0 - abs(dot(normalize(vViewPosition), normal)), 1.7);
        outgoingLight = mix(outgoingLight, outgoingLight*0.35 + uT*(0.12+fr*1.1), uX); diffuseColor.a = mix(1.0, 0.13 + 0.75*fr, uX);
        #include <opaque_fragment>`);
  };
  return m;
}
export const setX = (mesh, v) => { const m = mesh.material; m.userData.x.value = v; const w = v < 0.02; if (m.depthWrite !== w) { m.depthWrite = w; m.needsUpdate = true; } mesh.castShadow = v < 0.6; };
/** Rebuildable tube: update(points, radiusFn(u), colorFn(u,color)) */
export function tube(segs, rad, material, openArc = Math.PI * 2, arcStart = 0) {
  const g = new THREE.BufferGeometry(), nv = (segs + 1) * (rad + 1), P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), C = new Float32Array(nv * 3), idx = [];
  for (let i = 0; i < segs; i++) for (let j = 0; j < rad; j++) { const a = i * (rad + 1) + j, b = a + rad + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  g.setIndex(idx); for (const [k, a] of [["position", P], ["normal", N], ["color", C]]) g.setAttribute(k, new THREE.BufferAttribute(a, 3));
  const mesh = new THREE.Mesh(g, material); mesh.frustumCulled = false; const c = new THREE.Color(), p = V(), n = V();
  mesh.userData.update = (curve, radius, color) => {
    const fr = curve.computeFrenetFrames(segs, false);
    for (let i = 0, k = 0; i <= segs; i++) {
      const u = i / segs, r = radius(u); curve.getPointAt(u, p); color(u, c);
      for (let j = 0; j <= rad; j++, k += 3) {
        const a = arcStart + (j / rad) * openArc, s = Math.sin(a), q = -Math.cos(a), A = fr.normals[i], B = fr.binormals[i];
        n.set(q * A.x + s * B.x, q * A.y + s * B.y, q * A.z + s * B.z); P[k] = p.x + r * n.x; P[k + 1] = p.y + r * n.y; P[k + 2] = p.z + r * n.z;
        N[k] = n.x; N[k + 1] = n.y; N[k + 2] = n.z; C[k] = c.r; C[k + 1] = c.g; C[k + 2] = c.b;
      }
    }
    for (const a of ["position", "normal", "color"]) g.attributes[a].needsUpdate = true;
  };
  return mesh;
}
/** Fullscreen dim layer drawn over the environment but under organs + x-ray skin, so internals pop */
export function dimmer(color = "#07122b") { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: { o: { value: 0 }, c: { value: new THREE.Color(color) } }, vertexShader: "varying vec2 v; void main(){v=uv; gl_Position=vec4(position.xy,0.,1.);}", fragmentShader: "varying vec2 v; uniform float o; uniform vec3 c; void main(){ float d=length((v-.5)*vec2(.8,1.1)); gl_FragColor=vec4(mix(c*2.6,c,smoothstep(0.,.62,d)),o); }" })); m.frustumCulled = false; m.renderOrder = 1; return m; }
export const spline = (pts) => new THREE.CatmullRomCurve3(pts, false, "centripetal");
// ---------- light, sky, environment
export function gradientTex(stops, w = 8, h = 512) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d"), l = g.createLinearGradient(0, 0, 0, h);
  stops.forEach(([p, col]) => l.addColorStop(p, col)); g.fillStyle = l; g.fillRect(0, 0, w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
export function glowTex(inner = "rgba(255,255,255,1)", mid = "rgba(255,255,255,.35)") {
  const c = document.createElement("canvas"); c.width = c.height = 256; const g = c.getContext("2d"), l = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  l.addColorStop(0, inner); l.addColorStop(0.35, mid); l.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = l; g.fillRect(0, 0, 256, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
/** Soft studio reflections so nothing looks like flat plastic */
export function studioEnv(renderer, { top = "#ffffff", mid = "#8fa3c4", bottom = "#2a2f3d", box = 1 } = {}) {
  const c = document.createElement("canvas"); c.width = 512; c.height = 256; const g = c.getContext("2d"), l = g.createLinearGradient(0, 0, 0, 256);
  l.addColorStop(0, top); l.addColorStop(0.5, mid); l.addColorStop(1, bottom); g.fillStyle = l; g.fillRect(0, 0, 512, 256);
  g.filter = "blur(5px)"; g.fillStyle = `rgba(255,255,255,${box})`; g.fillRect(60, 30, 110, 62); g.fillRect(300, 44, 80, 90); g.fillRect(430, 20, 40, 120);
  const t = new THREE.CanvasTexture(c); t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.SRGBColorSpace;
  const p = new THREE.PMREMGenerator(renderer), r = p.fromEquirectangular(t).texture; p.dispose(); return r;
}
export function sun(scene, color, intensity, pos, { size = 4, map = 2048, target = [0, 0, 0], shadow = true } = {}) {
  const d = new THREE.DirectionalLight(color, intensity); d.position.set(...pos); d.target.position.set(...target); d.castShadow = shadow; d.shadow.mapSize.set(map, map);
  Object.assign(d.shadow.camera, { left: -size, right: size, top: size, bottom: -size, near: 0.1, far: 60 }); d.shadow.bias = -0.0004; d.shadow.normalBias = 0.02; d.shadow.radius = 5; scene.add(d, d.target); return d;
}
/** keys: [time, [pos], [target], fov]. Eased between keys + breathing drift so the frame never freezes. */
export function cam(camera, t, keys, drift = 0.012, shake = 0) {
  let i = 0; while (i < keys.length - 2 && t >= keys[i + 1][0]) i++;
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)], u = a === b ? 0 : S(a[0], b[0], t), m = (x, y) => x.map((v, j) => lerp(v, y[j], u));
  const p = m(a[1], b[1]), q = m(a[2], b[2]), d = Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
  p[0] += Math.sin(t * 0.9) * drift * d; p[1] += Math.sin(t * 1.3 + 1) * drift * d * 0.7;
  if (shake) { p[0] += noise2D(t * 17, 1, 3) * shake * d; p[1] += noise2D(2, t * 19, 5) * shake * d; q[0] += noise2D(t * 15, 5, 9) * shake * d; }
  camera.position.set(...p); camera.fov = lerp(a[3] ?? 35, b[3] ?? 35, u); camera.lookAt(...q); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
}
// ---------- 2D overlay
function chunk(words) {
  const out = []; let cur = [];
  const flush = () => { if (cur.length) out.push(cur); cur = []; };
  for (const w of words) {
    const len = cur.reduce((n, x) => n + x.w.length + 1, 0);
    if (cur.length && (cur[0].line !== w.line || cur.length >= 3 || len + w.w.length > 17)) flush();
    cur.push(w); if (/[.,?!]$/.test(w.w)) flush();
  }
  flush(); return out;
}
export function captions({ st, caps, accent }, t) {
  const i = caps.findIndex((c, k) => t >= c[0].s - 0.03 && t < (caps[k + 1] ? Math.min(caps[k + 1][0].s - 0.03, c.at(-1).e + 0.45) : 1e9)); if (i < 0) return;
  const c = caps[i], ctx = st.ctx, y = 1395; let size = 92; const txt = c.map((w) => w.w.replace(/[.,]$/, "").toUpperCase());
  const setF = () => { ctx.font = `900 ${size}px ${FONT}`; }; ctx.save(); setF(); const gap = () => size * 0.27;
  let W = txt.map((s) => ctx.measureText(s).width), tot = W.reduce((a, b) => a + b, 0) + gap() * (W.length - 1);
  if (tot > 900) { size *= 900 / tot; setF(); W = txt.map((s) => ctx.measureText(s).width); tot = W.reduce((a, b) => a + b, 0) + gap() * (W.length - 1); }
  ctx.restore();
  const pop = spring(Math.max(0, t - c[0].s + 0.05), { stiffness: 420, damping: 24 }); let x = st.W / 2 - tot / 2;
  ctx.save(); ctx.translate(st.W / 2, y); ctx.scale(0.82 + 0.18 * pop, 0.82 + 0.18 * pop); ctx.translate(-st.W / 2, -y);
  c.forEach((w, k) => {
    const on = t >= w.s - 0.03 && t < (c[k + 1] ? c[k + 1].s - 0.03 : 1e9), cx = x + W[k] / 2;
    st.drawText(txt[k], cx, y + 7, { size, weight: 900, family: FONT, align: "center", color: "rgba(0,0,0,.55)", strokeColor: "rgba(0,0,0,.55)", strokeWidth: size * 0.2, decorative: true });
    st.drawText(txt[k], cx, y, { size, weight: 900, family: FONT, align: "center", color: on ? accent : "#fff", strokeColor: "#0b0d12", strokeWidth: size * 0.17, role: "caption" }); x += W[k] + gap();
  });
  ctx.restore();
}
export function project(film, v) { const p = v.clone().project(film.camera); return [(p.x * 0.5 + 0.5) * film.st.W, (-p.y * 0.5 + 0.5) * film.st.H]; }
/** Big label with a leader to a 3D (or 2D) anchor. a = appear time, b = leave time */
export function label(film, t, a, b, text, anchor, at, { color = "#fff", size = 60, sub, align = "center", ink = "#0b0d12" } = {}) {
  if (t < a || t > b) return; const { st, ctx } = film, k = spring(t - a, { stiffness: 260, damping: 19 }), o = Math.min(1, (t - a) / 0.12) * Math.min(1, (b - t) / 0.15);
  ctx.save(); ctx.globalAlpha = o;
  if (anchor) {
    const [ax, ay] = Array.isArray(anchor) ? anchor : project(film, anchor), below = ay > at[1], y0 = at[1] + (below ? (sub ? size * 0.95 : size * 0.32) : -size * 0.95), g = Math.min(1, (t - a) / 0.25);
    ctx.lineCap = "round"; const ex = lerp(at[0], ax, g), ey = lerp(y0, ay, g);
    for (const [w, c] of [[13, ink], [6, color]]) { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(at[0], y0); ctx.lineTo(ex, ey); ctx.stroke(); }
    ctx.beginPath(); ctx.arc(ex, ey, 14, 0, 7); ctx.fillStyle = color; ctx.fill(); ctx.lineWidth = 5; ctx.strokeStyle = ink; ctx.stroke();
  }
  ctx.translate(at[0], at[1]); ctx.scale(0.6 + 0.4 * k, 0.6 + 0.4 * k);
  const f = { family: FONT, align, strokeColor: ink, weight: 900 };
  st.drawText(text, 0, 0, { ...f, size, color, strokeWidth: size * 0.2 }); if (sub) st.drawText(sub, 0, size * 0.72, { ...f, size: size * 0.52, weight: 800, color: "#fff", strokeWidth: size * 0.13 });
  ctx.restore();
}
export function vignette({ st, ctx }, k = 0.45, color = "0,0,0") {
  const g = ctx.createRadialGradient(st.W / 2, st.H * 0.46, st.H * 0.3, st.W / 2, st.H * 0.5, st.H * 0.72); g.addColorStop(0, `rgba(${color},0)`); g.addColorStop(1, `rgba(${color},${k})`); ctx.fillStyle = g; ctx.fillRect(0, 0, st.W, st.H);
}
export function flash({ st, ctx }, t, at, d = 0.18, color = "255,255,255", k = 0.8) { if (t >= at && t < at + d) { ctx.fillStyle = `rgba(${color},${k * (1 - (t - at) / d)})`; ctx.fillRect(0, 0, st.W, st.H); } }
export function sprites(n, tex, o = {}) { const g = new THREE.Group(); for (let i = 0; i < n; i++) g.add(new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, ...o }))); return g; }
