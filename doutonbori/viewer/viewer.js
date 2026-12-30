import * as THREE from 'three';
import { loadTown } from '../town/town.js?v=20261230b';
const VERSION = 'v2026-12-30b';
const CFG = {
  fov: 62, far: 1500,
  speed: 13, accel: 1.1, brake: 1.7,                  // 速さ m/s（低い所で約0.7倍、高い所で約1.5倍）、なめらかさ
  yaw: .55, pitch: .34, turnEase: 2.4, bank: .045, pitchMax: 1.0, pitchMin: -1.15, stick: 92, dead: .16, // 曲がる速さ rad/s、指を動かす幅 px
  low: 2.2, high: 230, out: -6, soft: 40, clear: 2.4,            // 低さ、高さ、町の外へ出られる幅、ふちでゆっくり止まる幅、建物との間
  shadow: 2048, dprMax: 2,
};
const PLACES = [ // [名前, 位置, 見る所]
  ['<ruby>戎橋<rt>えびすばし</rt></ruby>', [1, 13, -13], [-23, 13.5, 11]],
  ['<ruby>道頓堀<rt>どうとんぼり</rt></ruby>の<ruby>通<rt>とお</rt></ruby>り', [232, 9, 36], [120, 9, 34]],
  ['<ruby>大<rt>おお</rt></ruby>きな<ruby>観覧車<rt>かんらんしゃ</rt></ruby>', [158, 40, 52], [131, 42, -14]],
  ['<ruby>御堂筋<rt>みどうすじ</rt></ruby>', [-88, 22, 150], [-88, 14, 0]],
  ['<ruby>川<rt>かわ</rt></ruby>の<ruby>上<rt>うえ</rt></ruby>', [262, 5.5, -1.5], [120, 9, -1.5]],
  ['<ruby>千日前通<rt>せんにちまえどお</rt></ruby>りの<ruby>高速道路<rt>こうそくどうろ</rt></ruby>', [330, 34, 236], [120, 12, 214]],
  ['<ruby>町<rt>まち</rt></ruby>を ぜんぶ', [-300, 240, 60], [60, 0, 0]],
];
const $ = q => document.querySelector(q), q = new URLSearchParams(location.search), clamp = THREE.MathUtils.clamp;
const mobile = matchMedia('(pointer:coarse)').matches;
const quality = q.get('q') || (mobile && (navigator.deviceMemory || 4) <= 3 ? 'low' : 'high');
$('#ver').textContent = VERSION;
const canvas = $('#c'), R = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
let dpr = Math.min(devicePixelRatio || 1, CFG.dprMax); R.setPixelRatio(dpr);
R.toneMapping = THREE.ACESFilmicToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.shadowMap.autoUpdate = false;
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(CFG.fov, 1, .4, CFG.far);
cam.rotation.order = 'YXZ'; scene.fog = new THREE.Fog(0xb9d6e6, 260, 1150);
const sun = new THREE.DirectionalLight(0xfff0d6, 3), hemi = new THREE.HemisphereLight(0xcfe6f7, 0x8f8a80, 1.9); scene.add(sun, sun.target, hemi);
sun.position.set(-330, 430, 300); sun.target.position.set(60, 0, -19); sun.castShadow = true; sun.shadow.mapSize.set(CFG.shadow * (quality === 'low' ? 1 : 2), CFG.shadow * (quality === 'low' ? 1 : 2));
Object.assign(sun.shadow.camera, { left: -470, right: 470, top: 400, bottom: -400, near: 60, far: 1200 }); sun.shadow.bias = -.0012; sun.shadow.normalBias = .35;
// 空
const sky = new THREE.Mesh(new THREE.SphereGeometry(1300, 24, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { n: { value: 0 }, f: { value: new THREE.Color() } }, vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `varying vec3 p;uniform float n;uniform vec3 f;
float h(vec2 a){return fract(sin(dot(a,vec2(127.1,311.7)))*43758.5453);}float v(vec2 a){vec2 i=floor(a),f=fract(a);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
void main(){vec3 d=normalize(p);float y=max(d.y,0.);vec3 a=mix(vec3(.50,.68,.80),vec3(.10,.30,.66),pow(y,.55));vec2 u=d.xz/(y+.22)*2.2;float c=v(u)*.5+v(u*2.1)*.27+v(u*4.3)*.15+v(u*8.7)*.08;c=smoothstep(.52,.78,c)*smoothstep(.05,.42,y);a=mix(a,vec3(.95),c*.8);
vec3 b=mix(vec3(.082,.056,.09),vec3(.008,.012,.045),pow(y,.45));b+=vec3(.05,.04,.055)*c*.5;float s=h(floor(d.xy*260.)+floor(d.z*260.)*7.);b+=step(.9985,s)*(1.-c)*smoothstep(.1,.4,y)*.6;
gl_FragColor=vec4(mix(a,b,n),1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
gl_FragColor.rgb=mix(f,gl_FragColor.rgb,smoothstep(0.,.16,d.y));   // 地平線は かすみの色
}` })); scene.add(sky);
const floor = new THREE.Mesh(new THREE.CircleGeometry(1300, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ fog: false, toneMapped: false })); floor.position.set(60, -1.6, -19); scene.add(floor);

const S = { ready: false, paused: true, night: 0, nightTo: 0, pos: new THREE.Vector3(...PLACES[0][1]), yaw: 0, pitch: 0, roll: 0, v: new THREE.Vector3(), place: 0, breaking: false, broken: 0, frames: 0, time: 0, jump: null };
const inp = { on: false, id: null, x: 0, y: 0, sx: 0, sy: 0, t0: 0, moved: 0, keys: new Set(), mouse: false };
const aim = (p, t) => { const d = new THREE.Vector3(...t).sub(new THREE.Vector3(...p)).normalize(); return [Math.atan2(-d.x, -d.z), Math.asin(d.y)]; };
[S.yaw, S.pitch] = aim(PLACES[0][1], PLACES[0][2]);
let town = null;

function applyNight() {
  const n = S.night; town && town.setNight(n); sky.material.uniforms.n.value = n;
  scene.fog.color.setRGB(.50, .68, .80).lerp(new THREE.Color().setRGB(.075, .052, .085), n); scene.fog.near = 260 - 60 * n;
  sun.intensity = 2.9 * (1 - n) + .32 * n; sun.color.set(0xfff0d6).lerp(new THREE.Color(0xb4bce6), n);
  hemi.intensity = 1.75 * (1 - n) + 1.15 * n; hemi.color.set(0xcfe6f7).lerp(new THREE.Color(0x6e6c9c), n); hemi.groundColor.set(0x8f8a80).lerp(new THREE.Color(0x6a4a3a), n);
  floor.material.color.copy(scene.fog.color); scene.fog.color.getRGB(sky.material.uniforms.f.value, THREE.SRGBColorSpace);   // 町なみの先は、かすみの色
  R.toneMappingExposure = 1.02 + .1 * n; town && town.setSky(new THREE.Color().setRGB(.42, .60, .74));
}
let lastW = 0, lastH = 0;
function resize() { const w = canvas.clientWidth, h = canvas.clientHeight; if (w === lastW && h === lastH) return; lastW = w; lastH = h; R.setSize(w, h, false); cam.aspect = w / h; cam.fov = w / h > 1 ? CFG.fov : 78; cam.updateProjectionMatrix(); }

// ---- 動き ----
const fw = new THREE.Vector3(), want = new THREE.Vector3();
function step(dt) {
  S.time += dt; const k = inp.keys, K = (...a) => a.some(c => k.has(c)) ? 1 : 0;
  let tx = 0, ty = 0, go = 0, side = 0, up = 0;
  if (inp.on && inp.id !== 'mouse2') { tx = clamp((inp.x - inp.sx) / CFG.stick, -1, 1); ty = clamp((inp.y - inp.sy) / CFG.stick, -1, 1); const dz = v => Math.sign(v) * (Math.max(0, Math.abs(v) - CFG.dead) / (1 - CFG.dead)) ** 1.6;  /* 少しの指のずれでは曲がらない */ tx = dz(tx); ty = dz(ty); if (performance.now() - inp.t0 > 160 || inp.moved > 12 || inp.force) go = 1; }
  tx += K('KeyD', 'ArrowRight') - K('KeyA', 'ArrowLeft'); go = Math.max(go, K('KeyW', 'ArrowUp')) - K('KeyS', 'ArrowDown'); up = K('KeyE', 'Space') - K('KeyQ', 'ShiftLeft');
  if (S.jump) { // 名所へ飛ぶ
    const j = S.jump; j.t = Math.min(1, j.t + dt / j.T); const e = j.t ** 3 * (j.t * (6 * j.t - 15) + 10); S.pos.lerpVectors(j.a, j.b, e); S.pos.y += Math.sin(Math.PI * e) * j.h; S.yaw = j.ya + j.dy * e; S.pitch = j.pa + (j.pb - j.pa) * e - Math.sin(Math.PI * e) * .05; S.v.set(0, 0, 0); if (j.t >= 1) S.jump = null; return;
  }
  S.ty = (S.ty || 0) + (tx - (S.ty || 0)) * (1 - Math.exp(-dt * CFG.turnEase)); S.tp = (S.tp || 0) + (ty - (S.tp || 0)) * (1 - Math.exp(-dt * CFG.turnEase));
  S.yaw -= S.ty * CFG.yaw * dt; S.pitch = clamp(S.pitch - S.tp * CFG.pitch * dt, CFG.pitchMin, CFG.pitchMax);
  if (go > 0 && Math.abs(ty) < .02 && !inp.mouse) S.pitch *= Math.exp(-dt * .25);                  // まっすぐ飛ぶとゆっくり水平へ
  fw.set(-Math.sin(S.yaw) * Math.cos(S.pitch), Math.sin(S.pitch), -Math.cos(S.yaw) * Math.cos(S.pitch));
  const hi = clamp((S.pos.y - 10) / 120, 0, 1), sp = CFG.speed * (.7 + .8 * hi);
  want.copy(fw).multiplyScalar(go * sp); want.y += up * sp * .7; S.v.lerp(want, 1 - Math.exp(-dt * (want.lengthSq() > 1 ? CFG.accel : CFG.brake)));
  const B = town.bounds, o = CFG.out, soft = (v, d) => v * clamp(d / CFG.soft, 0, 1);   // 町のふちでは、ふわっと止まる
  const ex = S.v.x > 0 ? B[2] + o - S.pos.x : S.pos.x - B[0] + o, ez = S.v.z > 0 ? B[3] + o - S.pos.z : S.pos.z - B[1] + o;
  if (go > 0 && S.v.length() > 3 && ((ex < 6 && Math.abs(S.v.x) > 3) || (ez < 6 && Math.abs(S.v.z) > 3)) && S.time > (S.edgeT || 0)) { S.edgeT = S.time + 12; show('#tip', 2600, 'ここから <ruby>先<rt>さき</rt></ruby>は <ruby>遠<rt>とお</rt></ruby>くの けしき だよ'); }
  const n = S.pos.clone(); n.x += soft(S.v.x, ex) * dt; n.y += S.v.y * dt; n.z += soft(S.v.z, ez) * dt;
  n.x = clamp(n.x, B[0] - CFG.out, B[2] + CFG.out); n.z = clamp(n.z, B[1] - CFG.out, B[3] + CFG.out);
  // 建物：かべはすべる。屋上の近くは上にのる
  const A = town.touching(n.x + S.v.x * .8, n.z + S.v.z * .8, CFG.clear, n.y - CFG.clear); if (A.length) { const u = Math.max(...A.map(o => o.top)) + CFG.clear - n.y; if (u < 5) n.y += Math.min(u * 3, 6) * dt; }   // 屋上の手前から、ゆっくり上がる
  const T = town.touching(n.x, n.z, CFG.clear, n.y - CFG.clear); if (T.length) {
    const top = Math.max(...T.map(o => o.top)); if (top + CFG.clear - n.y < 5) n.y += Math.min((top + CFG.clear - n.y) * 4, 5) * dt; if (n.y < top + .5) { const p = town.pushOut(n.x, n.z, CFG.clear, n.y - CFG.clear); n.x = p.x; n.z = p.z; }
  }
  const g = town.ground(n.x, n.z) + CFG.low; if (n.y < g) n.y = Math.max(n.y + Math.min((g - n.y) * 5, 9) * dt, g - 1.6); n.y = Math.min(n.y, CFG.high); S.pos.copy(n);
  S.roll += (-S.ty * CFG.bank * Math.min(1, S.v.length() / 8) - S.roll) * Math.min(1, dt * 1.8);
}
function goPlace(i, quick) {
  S.place = i; const [nm, p, t] = PLACES[i], [y, pt] = aim(p, t); $('#place').innerHTML = nm; show('#place', 2600);
  if (quick) { S.pos.set(...p); S.yaw = y; S.pitch = pt; S.v.set(0, 0, 0); S.jump = null; return; }
  const a = S.pos.clone(), b = new THREE.Vector3(...p), d = a.distanceTo(b); let dy = (y - S.yaw) % (Math.PI * 2); if (dy > Math.PI) dy -= Math.PI * 2; if (dy < -Math.PI) dy += Math.PI * 2;
  let h = 20; for (let k = 1; k < 24; k++) { const e = k / 24, x = a.x + (b.x - a.x) * e, z = a.z + (b.z - a.z) * e, o = town.touching(x, z, 5); if (o.length) h = Math.max(h, (Math.max(...o.map(q => q.top)) + 8 - (a.y + (b.y - a.y) * e)) / Math.sin(Math.PI * e)); }
  S.jump = { a, b, t: 0, T: clamp(Math.max(d / 36, Math.abs(dy) / .35), 4, 11), h: Math.min(h, 150), ya: S.yaw, dy, pa: S.pitch, pb: pt }; S.roll = 0;
}
const tm = {}; function show(s, ms, h) { const e = $(s); if (h) e.innerHTML = h; e.classList.add('on'); clearTimeout(tm[s]); tm[s] = setTimeout(() => e.classList.remove('on'), ms); }

// ---- こわす ----
const dust = []; const dg = new THREE.IcosahedronGeometry(1, 1), dm = new THREE.MeshLambertMaterial({ color: 0xb9ae9f, transparent: true, opacity: .75, depthWrite: false });
function smash(cx, cy) {
  const r = canvas.getBoundingClientRect(), v = new THREE.Vector3((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1, .5).unproject(cam).sub(cam.position).normalize(), h = town.raycast(cam.position, v, 700); if (!h) return null;
  const o = h.object; if (!town.collapse(o, { dir: v, time: clamp(o.h / 14, .9, 2.4), onEnd: () => { R.shadowMap.needsUpdate = true; } })) return null; S.broken++; $('#bBack').hidden = false; snd.crash(Math.min(1, o.h / 40), h.distance);
  const w = Math.max(4, (o.box[2] - o.box[0] + o.box[3] - o.box[1]) / 2); for (let i = 0; i < 16; i++) { const m = new THREE.Mesh(dg, dm.clone()), a = Math.random() * 6.28; m.position.set(o.x + Math.cos(a) * w * .5, o.y + 1, o.z + Math.sin(a) * w * .5); m.userData = { t: -Math.random() * .5, T: 1.6 + Math.random(), v: new THREE.Vector3(Math.cos(a) * w * .35, 2 + Math.random() * 5, Math.sin(a) * w * .35), s: w * (.16 + Math.random() * .2) }; m.scale.setScalar(.01); scene.add(m); dust.push(m); }
  return o;
}
function stepDust(dt) { for (let i = dust.length; i--;) { const m = dust[i], u = m.userData; u.t += dt; const k = clamp(u.t / u.T, 0, 1); m.scale.setScalar(Math.max(.01, u.s * (.4 + 1.3 * Math.sqrt(k)))); m.position.addScaledVector(u.v, u.t > 0 ? dt * (1 - k) : 0); m.material.opacity = .75 * (1 - k); m.material.color.setScalar(1).lerp(new THREE.Color(.25, .22, .28), S.night).multiply(new THREE.Color(.73, .68, .62)); if (k >= 1) { scene.remove(m); m.material.dispose(); dust.splice(i, 1); } } }

// ---- 音（風と町のざわめき、くずれる音） ----
const snd = {
  ac: null, start() { if (this.ac) return this.ac.resume(); const A = this.ac = new (window.AudioContext || webkitAudioContext)(); A.resume(); const b = A.createBuffer(1, A.sampleRate * 3, A.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++)d[i] = Math.random() * 2 - 1; this.b = b; const mk = (f, Q, type) => { const s = A.createBufferSource(); s.buffer = b; s.loop = true; const l = A.createBiquadFilter(); l.type = type; l.frequency.value = f; l.Q.value = Q; const g = A.createGain(); g.gain.value = 0; s.connect(l).connect(g).connect(A.destination); s.start(); return { l, g }; }; this.w = mk(420, .6, 'lowpass'); this.c = mk(520, 1.1, 'bandpass'); },
  tick() { if (!this.ac) return; const t = this.ac.currentTime, v = S.paused ? 0 : S.v.length() / 20; this.w.g.gain.setTargetAtTime(v * .10, t, .25); this.w.l.frequency.setTargetAtTime(260 + v * 620, t, .25); this.c.g.gain.setTargetAtTime(S.paused ? 0 : .018 * clamp(1.4 - S.pos.y / 60, 0, 1), t, .5); },
  crash(p, d) { if (!this.ac) return; const A = this.ac, t = A.currentTime, s = A.createBufferSource(), l = A.createBiquadFilter(), g = A.createGain(); s.buffer = this.b; l.type = 'lowpass'; l.frequency.setValueAtTime(900, t); l.frequency.exponentialRampToValueAtTime(90, t + 1.6); const v = (.25 + .35 * p) * clamp(1.2 - d / 500, .2, 1); g.gain.setValueAtTime(.001, t); g.gain.exponentialRampToValueAtTime(v, t + .06); g.gain.exponentialRampToValueAtTime(.001, t + 1.9); s.connect(l).connect(g).connect(A.destination); s.start(t, Math.random()); s.stop(t + 2); }
};

// ---- 操作 ----
const stick = $('#stick');
function down(x, y, id) { inp.on = true; inp.id = id; inp.x = inp.sx = x; inp.y = inp.sy = y; inp.t0 = performance.now(); inp.moved = 0; stick.style.left = x + 'px'; stick.style.top = y + 'px'; stick.firstElementChild.style.transform = ''; if (!inp.mouse) stick.classList.add('on'); }
function move(x, y) { inp.moved = Math.max(inp.moved, Math.hypot(x - inp.sx, y - inp.sy)); inp.x = x; inp.y = y; const l = Math.hypot(x - inp.sx, y - inp.sy), m = Math.min(1, 34 / (l || 1)); stick.firstElementChild.style.transform = `translate(${(x - inp.sx) * m}px,${(y - inp.sy) * m}px)`; }
function up() { if (!inp.on) return; const tap = performance.now() - inp.t0 < 260 && inp.moved < 12; inp.on = false; inp.id = null; stick.classList.remove('on'); if (tap && S.breaking && !S.paused && !smash(inp.x, inp.y)) show('#tip', 1400, '<ruby>近<rt>ちか</rt></ruby>くの <ruby>建物<rt>たてもの</rt></ruby>を さわってね'); }
canvas.addEventListener('pointerdown', e => { if (S.paused || inp.on) return; e.preventDefault(); inp.mouse = e.pointerType === 'mouse'; S.jump = null; try { canvas.setPointerCapture(e.pointerId); } catch { } down(e.clientX, e.clientY, e.pointerId); if (inp.mouse) stick.classList.add('on'); });
canvas.addEventListener('pointermove', e => { if (inp.on && e.pointerId === inp.id) move(e.clientX, e.clientY); });
for (const n of ['pointerup', 'pointercancel']) addEventListener(n, e => { if (e.pointerId === inp.id) up(); });
addEventListener('keydown', e => { if (e.repeat) return; if (S.paused) { if (e.code === 'Escape') $('#dClose').click(); return; } inp.keys.add(e.code); if (/Arrow|Space/.test(e.code)) { e.preventDefault(); S.jump = null; } if (/Key[WASDQE]/.test(e.code)) S.jump = null; if (e.code === 'KeyN') $('#bNight').click(); if (e.code === 'KeyP') $('#bPlace').click(); });
addEventListener('keyup', e => inp.keys.delete(e.code)); addEventListener('blur', () => { inp.keys.clear(); up(); });
document.addEventListener('gesturestart', e => e.preventDefault()); document.addEventListener('contextmenu', e => e.preventDefault());
document.addEventListener('touchmove', e => { if (!e.target.closest('.card')) e.preventDefault(); }, { passive: false });
let lt = 0; document.addEventListener('touchend', e => { const n = Date.now(); if (n - lt < 300 && !e.target.closest('button,a')) e.preventDefault(); lt = n; }, { passive: false });

const pause = v => { S.paused = v; up(); inp.keys.clear(); };
$('#bHelp').onclick = () => { $('#help').hidden = false; pause(true); };
$('#bData').onclick = () => { $('#data').hidden = false; pause(true); };
$('#dClose').onclick = () => { if ($('#data').hidden) return; $('#data').hidden = true; pause(!$('#help').hidden); };
$('#go').onclick = () => { $('#help').hidden = true; snd.start(); pause(false); if (!S.started) { S.started = true; show('#place', 2600, PLACES[0][0]); setTimeout(() => S.time < 6 && show('#tip', 3200, '<ruby>画面<rt>がめん</rt></ruby>を <ruby>押<rt>お</rt></ruby>しつづけると とぶよ'), 1200); } };
const nightUI = () => { const n = S.nightTo; $('#bNight').innerHTML = n ? '<span class="ic">☾</span><b><ruby>夜<rt>よる</rt></ruby></b>' : '<span class="ic">☀</span><b><ruby>昼<rt>ひる</rt></ruby></b>'; };
$('#bNight').onclick = () => { S.nightTo = S.nightTo ? 0 : 1; nightUI(); };
$('#bPlace').onclick = () => { up(); goPlace((S.place + 1) % PLACES.length); };
$('#bBreak').onclick = () => { S.breaking = !S.breaking; $('#bBreak').classList.toggle('on', S.breaking); show('#tip', 2600, S.breaking ? '<ruby>建物<rt>たてもの</rt></ruby>を ちょんと さわると こわれるよ' : 'こわすのを やめたよ'); };
$('#bBack').onclick = () => { town.reset(); S.broken = 0; $('#bBack').hidden = true; R.shadowMap.needsUpdate = true; show('#tip', 1500, '<ruby>元<rt>もと</rt></ruby>に もどしたよ'); };

// ---- まわす ----
let last = 0, slow = 0, manual = false, shadowT = 0;
function draw() {
  resize(); cam.position.copy(S.pos); cam.rotation.set(S.pitch, S.yaw, S.roll); sky.position.copy(S.pos); R.render(scene, cam); S.frames++;
}
function tick(dt) {
  if (S.night !== S.nightTo) { S.night = clamp(S.night + Math.sign(S.nightTo - S.night) * dt / 1.2, 0, 1); applyNight(); }
  if (!S.paused) step(dt); town.update(dt); stepDust(dt); snd.tick();
}
function loop(t) {
  requestAnimationFrame(loop); if (!S.ready || manual) return; const raw = (t - last) / 1000; last = t; const dt = Math.min(raw, 1 / 30);
  tick(dt); draw();
  // 重いときは、細かさを少し下げる
  if (!S.paused && !document.hidden && raw < .5 && !q.get('q')) { slow += raw > 1 / 38 ? 1 : -.6; slow = Math.max(0, slow); if (slow > 50 && dpr > 1) { dpr = Math.max(1, dpr - .25); R.setPixelRatio(dpr); lastW = 0; slow = 0; } }
}
(async () => {
  try {
    town = await loadTown({ quality, around: q.get('around') !== '0' }); scene.add(town.group);
    if (q.get('night')) { S.night = S.nightTo = 1; nightUI(); } applyNight(); resize();
    R.shadowMap.needsUpdate = true; draw(); S.ready = true; $('#go').disabled = false; $('#goT').textContent = 'はじめる'; requestAnimationFrame(t => { last = t; loop(t); });
  } catch (e) { console.error(e); $('#goT').textContent = 'よみこめませんでした'; const x = $('#err'); x.hidden = false; x.textContent = '町のデータを読み込めませんでした。通信を確かめて、もう一度開いてください。（' + e.message + '）'; }
})();
// テスト用
window.__game = { state: S, cfg: CFG, camera: cam, scene, renderer: R, get entities() { return town ? town.objects : []; }, get town() { return town; }, get frames() { return S.frames; },
  api: { manual: v => { manual = v; }, tick(n = 1, dt = 1 / 60) { for (let i = 0; i < n; i++)tick(dt); draw(); }, state: () => ({ pos: S.pos.toArray(), yaw: S.yaw, pitch: S.pitch, night: S.night, broken: S.broken, paused: S.paused, calls: R.info.render.calls, tris: R.info.render.triangles }), view(p, t) { S.jump = null; S.pos.set(...p);[S.yaw, S.pitch] = aim(p, t); S.roll = 0; S.v.set(0, 0, 0); }, night(v) { S.night = S.nightTo = v; nightUI(); applyNight(); }, hold(x, y) { inp.force = true; down(100, 100, 'test'); move(100 + x * CFG.stick, 100 + y * CFG.stick); }, release() { inp.force = false; up(); }, place: goPlace, smash } };
