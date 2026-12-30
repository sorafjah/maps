// 道頓堀の3Dの町（部品）。使い方は同じリポジトリの README.md
// import { loadTown } from '.../doutonbori/town/town.js';  const town = await loadTown(); scene.add(town.group);
import * as THREE from 'three';
const HERE = new URL('./', import.meta.url).href, V = new URL(import.meta.url).search;
const FCOL = 6, FROW = 5, LAYERS = 27, U = 0.02;

const img = u => new Promise((ok, ng) => { const i = new Image(); i.crossOrigin = 'anonymous'; i.onload = () => ok(i); i.onerror = () => ng(new Error('読み込めません: ' + u)); i.src = u; });
async function bin(u) {
  const r = await fetch(u); if (!r.ok) throw new Error('読み込めません: ' + u);
  const b = await r.arrayBuffer(), h = new Uint8Array(b, 0, 2);
  if (h[0] !== 0x1f || h[1] !== 0x8b) return b;            // もう展開されている
  return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

const VERT = `
attribute vec4 aInfo; attribute float aId; attribute vec2 aUv;
uniform sampler2D tParts; uniform vec4 uB;
varying vec2 vU; varying vec4 vInfo; varying vec4 vTint; varying float vId;
vec4 part(int k){ int i=int(aId+.5); return texelFetch(tParts, ivec2((i%256)*4+k, i/256), 0); }
vec3 qrot(vec4 q, vec3 v){ return v+2.*cross(q.xyz, cross(q.xyz,v)+q.w*v); }
`;
const MOVE = `
vec4 pp=part(0), po=part(1), pq=part(2);
vec3 transformed=position*${U}-pp.xyz; transformed.y*=max(pp.w,0.);
transformed=qrot(pq,transformed)+pp.xyz+po.xyz;
if(pp.w<=0.) transformed=vec3(0./0.);
`.replace('vec3(0./0.)', 'vec3(1e9)');

export async function loadTown(opt = {}) {
  const base = opt.base || HERE, low = opt.quality === 'low', size = low ? 256 : 512;
  const [meta, buf, fac, facM, sg, aMeta, aBuf] = await Promise.all([
    fetch(base + 'town.json' + V).then(r => r.json()), bin(base + 'town.bin.gz' + V),
    img(base + 'facade.webp' + V), img(base + 'facade_m.webp' + V), img(base + 'signs.webp' + V),
    opt.around && fetch(base + 'around.json' + V).then(r => r.json()), opt.around && bin(base + 'around.bin.gz' + V)]);
  // ---- 絵 ----
  const cv = document.createElement('canvas'); cv.width = size * FCOL; cv.height = size * FROW;
  const cx = cv.getContext('2d', { willReadFrequently: true }), arr = new Uint8Array(size * size * 4 * LAYERS);
  for (const [im, mask] of [[fac, 0], [facM, 1]]) {
    cx.drawImage(im, 0, 0, cv.width, cv.height);
    for (let l = 0; l < LAYERS; l++) {
      const d = cx.getImageData((l % FCOL) * size, Math.floor(l / FCOL) * size, size, size).data, o = l * size * size * 4;
      if (mask) for (let i = 0; i < d.length; i += 4) arr[o + i + 3] = d[i];
      else for (let i = 0; i < d.length; i += 4) { arr[o + i] = d[i]; arr[o + i + 1] = d[i + 1]; arr[o + i + 2] = d[i + 2]; }
    }
  }
  cv.width = cv.height = 1;
  const tFac = new THREE.DataArrayTexture(arr, size, size, LAYERS);
  Object.assign(tFac, { format: THREE.RGBAFormat, colorSpace: THREE.SRGBColorSpace, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: opt.anisotropy ?? 4, needsUpdate: true });
  let sgSrc = sg;
  if (low) { sgSrc = document.createElement('canvas'); sgSrc.width = 2048; sgSrc.height = 1024; sgSrc.getContext('2d').drawImage(sg, 0, 0, 2048, 1024); }
  const tSign = new THREE.Texture(sgSrc);
  Object.assign(tSign, { colorSpace: THREE.SRGBColorSpace, flipY: false, anisotropy: opt.anisotropy ?? 4, needsUpdate: true });
  // ---- 部品ごとの状態（位置・向き・色・見える/見えない） ----
  const objects = meta.objects, N = objects.length + 1, rows = Math.ceil((N * 2 + 128) / 256), P = new Float32Array(1024 * rows * 4);
  const tParts = new THREE.DataTexture(P, 1024, rows, THREE.RGBAFormat, THREE.FloatType); tParts.needsUpdate = true;
  const at = (i, k) => (Math.floor(i / 256) * 1024 + (i % 256) * 4 + k) * 4;
  const put = (i, k, a) => P.set(a, at(i, k));
  const init = o => { put(o.id, 0, [o.x, o.y, o.z, 1]); put(o.id, 1, [0, 0, 0, 0]); put(o.id, 2, [0, 0, 0, 1]); put(o.id, 3, [...(o.tint || [1, 1, 1]), 1]); o.hidden = false; o.scaleY = 1; };
  for (const i of [0, N]) { put(i, 0, [0, 0, 0, 1]); put(i, 1, [0, 0, 0, 0]); put(i, 2, [0, 0, 0, 1]); put(i, 3, [1, 1, 1, 1]); }
  for (const o of objects) { init(o); put(o.id + N, 0, [o.x, o.y, o.z, 1]); put(o.id + N, 1, [-o.x, -o.y, -o.z, 0]); put(o.id + N, 2, [0, 0, 0, 1]); put(o.id + N, 3, [...(o.tint || [1, 1, 1]), 1]); }
  if (aMeta) aMeta.palette.forEach((c, k) => { put(N * 2 + k, 0, [0, 0, 0, 1]); put(N * 2 + k, 1, [0, 0, 0, 0]); put(N * 2 + k, 2, [0, 0, 0, 1]); put(N * 2 + k, 3, [...c, 1]); });   // まわりの町の色
  // ---- 材質 ----
  const uni = { tFac: { value: tFac }, tSign: { value: tSign }, tParts: { value: tParts }, uNight: { value: 0 }, uTime: { value: 0 }, uB: { value: new THREE.Vector4(...meta.bounds) } };
  const patch = (m, sign) => {
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, uni);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>' + VERT)
        .replace('#include <beginnormal_vertex>', 'vec3 objectNormal=qrot(part(2),normal);')
        .replace('#include <begin_vertex>', MOVE + 'vU=aUv; vInfo=aInfo; vTint=part(3); vId=aId;')
        // 町の外側は、遠くなるほど かすみに とける
        .replace('#include <fog_vertex>', `#include <fog_vertex>
#ifdef USE_FOG
vec2 wq=(modelMatrix*vec4(transformed,1.)).xz; vFogDepth+=1500.*smoothstep(330.,665.,length(max(max(uB.xy-wq,wq-uB.zw),0.)));
#endif`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
precision highp sampler2DArray;
uniform sampler2DArray tFac; uniform sampler2D tSign; uniform float uNight,uTime;
varying vec2 vU; varying vec4 vInfo; varying vec4 vTint; varying float vId;
float h3(vec3 p){ p=fract(p*vec3(.1031,.1130,.0973)); p+=dot(p,p.yzx+33.33); return fract((p.x+p.y)*p.z); }`)
        .replace('#include <map_fragment>', sign ? `
vec4 st=texture2D(tSign,vU); diffuseColor.rgb=st.rgb;
float an=vInfo.y>.5? .62+.38*smoothstep(-.2,.2,sin(uTime*2.4+vId*1.7)) : 1.;
vec3 glowC=st.rgb*(vInfo.x/255.)*mix(.10,1.55,uNight)*an*vTint.a;` : `
float lay=floor(vInfo.x+.5), sp=floor(vInfo.y+.5); vec2 g1=dFdx(vU)*.25, g2=dFdy(vU)*.25; vec2 tu=vec2(vU.x,-vU.y)*.25;
float vid=floor(vId+.5); bool two=sp>16.5; bool isShop=sp>.5&&vU.y<(two?2.:1.); if(two) sp-=16.; bool wall=lay<9.5||(lay>11.5&&lay<12.5);
if(isShop){ float k=sp-1., vy=vU.y; if(vy>=1.){ k=mod(k+5.,12.); vy-=1.; } lay=13.+floor(k/4.); tu.y=(mod(k,4.)+1.-clamp(vy,.015,.985))*.25; }
vec4 ft=textureGrad(tFac,vec3(tu,lay),g1,g2); diffuseColor.rgb=ft.rgb;
vec3 glowC=vec3(0.);
if(isShop){ glowC=ft.rgb*ft.a*mix(.12,1.25,uNight)*vTint.a; }
else if(wall){
  float lum=dot(ft.rgb,vec3(.33)); diffuseColor.rgb*=mix(vec3(1.),vTint.rgb,smoothstep(.10,.45,lum));
  vec2 cell=floor(vU); float r=h3(vec3(cell,vid)), on=step(r,vInfo.z/255.);
  vec3 wc=mix(vec3(1.,.72,.38),vec3(.82,.92,1.),step(.72,fract(r*37.)));
  glowC=wc*ft.a*on*uNight*.85*vTint.a;
  diffuseColor.rgb*=mix(.74,1.,smoothstep(0.,2.2,vU.y));
  glowC+=ft.rgb*vTint.rgb*mix(vec3(1.,.42,.30),vec3(1.,.70,.40),fract(vid*.37))*(vInfo.w/255.)*(.05+.34*exp(-max(vU.y-1.,0.)*.33))*uNight;
} else {
  diffuseColor.rgb*=lay==24.?vTint.rgb:mix(vec3(1.),vTint.rgb,.22);
  if(vInfo.w>.5&&!wall) diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.8),.2);
  float gl=lay==19.?.30:lay==18.?.12:lay==20.?.16:lay==17.||lay==26.?.055:lay==23.?.42:0.;
  glowC=ft.rgb*vec3(1.,.74,.5)*gl*uNight;
}`)
        .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=glowC;');
    };
    m.customProgramCacheKey = () => 'town' + sign; return m;
  };
  const Mat = opt.material || THREE.MeshLambertMaterial;
  const mats = [patch(new Mat(), 0), patch(new Mat(), 1)];
  const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  depth.onBeforeCompile = s => { Object.assign(s.uniforms, uni); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>' + VERT).replace('#include <begin_vertex>', MOVE); };
  // ---- 形 ----
  const group = new THREE.Group(); group.name = 'doutonbori';
  const [oV, oI, oG, oB, oT] = meta.off, chunks = [];
  function unpack(c, buf, oV, oI, add) {
    const n = c.nv, s16 = new Int16Array(buf, oV + c.v, n * 10), s8 = new Int8Array(buf, oV + c.v, n * 20), u8 = new Uint8Array(buf, oV + c.v, n * 20);
    const p = new Int16Array(n * 4), nr = new Int8Array(n * 4), uv = new Int16Array(n * 2), inf = new Uint8Array(n * 4), id = new Uint16Array(n * 2);
    for (let i = 0; i < n; i++) {
      const a = i * 10, b = i * 20;
      p[i * 4] = s16[a]; p[i * 4 + 1] = s16[a + 1]; p[i * 4 + 2] = s16[a + 2]; id[i * 2] = s16[a + 3] + add;
      for (let k = 0; k < 3; k++) nr[i * 4 + k] = s8[b + 8 + k];
      uv[i * 2] = s16[a + 6]; uv[i * 2 + 1] = s16[a + 7];
      for (let k = 0; k < 4; k++) inf[i * 4 + k] = u8[b + 16 + k];
    }
    return { p, nr, uv, inf, id, ix: new Uint16Array(buf, oI + c.i, c.ni) };
  }
  function chunkMesh(c, at_, par, shadow) {
    const g = geo(at_, c.mat), mn = new THREE.Vector3(...c.min), mx = new THREE.Vector3(...c.max);
    g.boundingBox = new THREE.Box3(mn, mx); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
    const m = new THREE.Mesh(g, mats[c.mat]); m.customDepthMaterial = depth; m.castShadow = shadow; m.receiveShadow = true; m.raycast = () => { };
    m.position.set(c.x || 0, 0, c.z || 0); m.updateMatrix(); m.matrixAutoUpdate = false; par.add(m);
  }
  for (const c of meta.chunks) { const at_ = unpack(c, buf, oV, oI, 0); chunks.push({ mat: c.mat, ...at_ }); chunkMesh(c, at_, group, true); }
  // まわりの町（見るだけ。当たり判定なし、影は落とさない）
  let around = null;
  if (aMeta) { around = new THREE.Group(); around.name = 'around'; for (const c of aMeta.chunks) chunkMesh(c, unpack(c, aBuf, 0, aMeta.io, N * 2), around, false); group.add(around); }
  function geo(a, mat) {
    const g = new THREE.BufferGeometry(), n16 = (x, s, nm) => { const q = new THREE.BufferAttribute(x, s, nm); return q; };
    g.setAttribute('position', n16(a.p, 4)); g.setAttribute('normal', n16(a.nr, 4, true));
    g.setAttribute('aUv', mat ? n16(a.uv, 2, true) : new THREE.BufferAttribute(Float32Array.from(a.uv, v => v / 256), 2));
    g.setAttribute('aInfo', n16(a.inf, 4)); g.setAttribute('aId', n16(a.id, 2)); g.setIndex(new THREE.BufferAttribute(a.ix, 1)); return g;
  }
  // ---- 川 ----
  const W = meta.water, wg = new THREE.BufferGeometry(), wp = new Float32Array(W.v.length / 2 * 3);
  for (let i = 0; i < W.v.length / 2; i++) { wp[i * 3] = W.v[i * 2]; wp[i * 3 + 1] = W.y; wp[i * 3 + 2] = W.v[i * 2 + 1]; }
  wg.setAttribute('position', new THREE.BufferAttribute(wp, 3)); wg.setIndex(W.i);
  const gl = new Uint8Array(256 * 2 * 4), [X0, Z0, X1, Z1] = meta.bounds;
  for (let i = 0; i < 256; i++) {
    const x = X0 + (i + .5) / 256 * (X1 - X0); let a = 1e9, b = -1e9;
    for (let k = 0; k < W.i.length; k++) { const p = W.i[k], q = W.i[k % 3 === 2 ? k - 2 : k + 1], x1 = W.v[p * 2], x2 = W.v[q * 2]; if ((x1 - x) * (x2 - x) > 0 || x1 === x2) continue; const z = W.v[p * 2 + 1] + (W.v[q * 2 + 1] - W.v[p * 2 + 1]) * (x - x1) / (x2 - x1); a = Math.min(a, z); b = Math.max(b, z); }
    for (let s = 0; s < 2; s++) { const o = (s * 256 + i) * 4; for (let k = 0; k < 3; k++) gl[o + k] = W.glow[(s * 256 + i) * 3 + k]; gl[o + 3] = ((a + b) / 2 + 20) / 40 * 255; }
  }
  const tGlow = new THREE.DataTexture(gl, 256, 2); tGlow.minFilter = tGlow.magFilter = THREE.LinearFilter; tGlow.needsUpdate = true;
  const wm = new THREE.ShaderMaterial({
    fog: true, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), tGlow: { value: tGlow }, uNight: uni.uNight, uTime: uni.uTime, uB: uni.uB, uSky: { value: new THREE.Color(0x9cc8e8) } },
    vertexShader: `varying vec3 vW; uniform vec4 uB; #include <fog_pars_vertex>
void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=position; vec4 mvPosition=viewMatrix*w; gl_Position=projectionMatrix*mvPosition; #include <fog_vertex>
#ifdef USE_FOG
vFogDepth+=1500.*smoothstep(330.,665.,length(max(max(uB.xy-w.xz,w.xz-uB.zw),0.)));
#endif
}`.replace(/ #include/g, '\n#include').replace('<fog_vertex>', '<fog_vertex>\n').replace('<fog_pars_vertex>', '<fog_pars_vertex>\n'),
    fragmentShader: `varying vec3 vW; uniform sampler2D tGlow; uniform float uNight,uTime; uniform vec3 uSky;
#include <common>
#include <fog_pars_fragment>
float n2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); vec4 h=fract(sin(vec4(dot(i,vec2(127.1,311.7)),dot(i+vec2(1,0),vec2(127.1,311.7)),dot(i+vec2(0,1),vec2(127.1,311.7)),dot(i+1.,vec2(127.1,311.7))))*43758.5453); return mix(mix(h.x,h.y,f.x),mix(h.z,h.w,f.x),f.y); }
void main(){
  vec3 v=normalize(vW-cameraPosition); float d=length(vW-cameraPosition), k=1./(1.+d*.02);
  vec2 q=vW.xz; vec2 r=vec2(n2(q*vec2(.5,1.3)+uTime*vec2(.35,.5))-.5, n2(q*vec2(.6,1.5)+17.-uTime*vec2(.3,.42))-.5)+.6*vec2(n2(q*2.7+uTime*.8)-.5,n2(q*3.1-uTime*.9)-.5)*k;
  vec3 n=normalize(vec3(r.x*.10,1.,r.y*.16)); vec3 R=reflect(v,n); R.y=abs(R.y)+.001;
  float gx=(vW.x-(${X0.toFixed(1)}))/${(X1 - X0).toFixed(1)}; float zc=texture2D(tGlow,vec2(gx,.5)).a*40.-20.;
  float side=R.z<0.?-1.:1.; float t=max(0.,(zc+side*15.-vW.z)/(R.z+side*1e-4)); float hx=vW.x+R.x*t, hy=R.y*t;
  vec4 g=texture2D(tGlow,vec2((hx-(${X0.toFixed(1)}))/${(X1 - X0).toFixed(1)},side<0.?.25:.75));
  float inB=smoothstep(.2,3.,hy)*(1.-smoothstep(18.,36.,hy)), sky=smoothstep(18.,40.,hy);
  float bands=.55+.45*n2(vec2(hx*.9,hy*.35));
  vec3 day=mix(vec3(.30,.31,.29)*bands+g.rgb*.22*inB,uSky,sky);
  vec3 ngt=mix(vec3(.02,.025,.05)+g.rgb*g.rgb*3.2*inB*bands,vec3(.03,.045,.10),sky);
  float fr=.10+.90*pow(1.-max(dot(-v,n),0.),3.);
  vec3 body=mix(vec3(.035,.085,.062),vec3(.008,.022,.035),uNight);
  gl_FragColor=vec4(mix(body,mix(day,ngt,uNight),clamp(fr+.16*uNight,0.,1.)),1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <fog_fragment>
}` });
  const water = new THREE.Mesh(wg, wm); water.name = 'water'; group.add(water);
  if (aMeta) {
    const v = aMeta.water.v, q = new Float32Array(v.length / 2 * 3), ge = new THREE.BufferGeometry(); for (let i = 0; i < v.length / 2; i++) { q[i * 3] = v[i * 2]; q[i * 3 + 1] = W.y; q[i * 3 + 2] = v[i * 2 + 1]; }
    ge.setAttribute('position', new THREE.BufferAttribute(q, 3)); ge.setIndex(aMeta.water.i); around.add(new THREE.Mesh(ge, wm));
  }

  // ---- 当たり判定と地面 ----
  const G = meta.ground, Gd = new Int16Array(buf, oG, G.nx * G.nz), Gb = new Int16Array(buf, oB, G.nx * G.nz), Gt = new Uint8Array(buf, oT, G.nx * G.nz);
  const KIND = ['lot', 'road', 'walk', 'street', 'riverwalk', 'water'], cl = (v, a, b) => v < a ? a : v > b ? b : v;
  const cellOf = (x, z) => cl(Math.round((z - G.z0) / G.step), 0, G.nz - 1) * G.nx + cl(Math.round((x - G.x0) / G.step), 0, G.nx - 1);
  /** 地面の高さ（m）。bridge:false で橋の下の高さ */
  function ground(x, z, o = {}) {
    const A = o.bridge === false ? Gd : Gb, fx = cl((x - G.x0) / G.step, 0, G.nx - 1.001), fz = cl((z - G.z0) / G.step, 0, G.nz - 1.001), i = Math.floor(fz) * G.nx + Math.floor(fx), u = fx % 1, v = fz % 1;
    const a = A[i], b = A[i + 1], c = A[i + G.nx], d = A[i + G.nx + 1];
    if (Math.max(a, b, c, d) - Math.min(a, b, c, d) > 25) return A[cellOf(x, z)] * U;   // 段差は近いほう
    return ((a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v) * U;
  }
  const kindAt = (x, z) => KIND[Gt[cellOf(x, z)]];
  const CS = 20, cells = new Map(), byId = [null];
  for (const o of objects) {
    byId[o.id] = o; if (!o.fp) continue; let a = 1e9, b = 1e9, c = -1e9, d = -1e9;
    for (const [x, z] of o.fp) { a = Math.min(a, x); b = Math.min(b, z); c = Math.max(c, x); d = Math.max(d, z); }
    o.box = [a, b, c, d]; o.top = o.y + o.h;
    for (let i = Math.floor(a / CS); i <= Math.floor(c / CS); i++)for (let j = Math.floor(b / CS); j <= Math.floor(d / CS); j++) { const k = i * 4096 + j; cells.has(k) ? cells.get(k).push(o) : cells.set(k, [o]); }
  }
  const solid = o => o.kind === 'building' || o.kind === 'tree';
  function dist2(fp, x, z) { // 建物の外側までの距離（中なら 0）と押し出す向き
    let ins = false, bd = 1e9, px = 0, pz = 0;
    for (let i = 0, j = fp.length - 1; i < fp.length; j = i++) {
      const [x1, z1] = fp[j], [x2, z2] = fp[i]; if ((z1 > z) !== (z2 > z) && x < (x2 - x1) * (z - z1) / (z2 - z1) + x1) ins = !ins;
      const dx = x2 - x1, dz = z2 - z1, t = cl(((x - x1) * dx + (z - z1) * dz) / (dx * dx + dz * dz || 1), 0, 1), qx = x1 + dx * t, qz = z1 + dz * t, d = Math.hypot(x - qx, z - qz); if (d < bd) { bd = d; px = qx; pz = qz; }
    }
    return { inside: ins, d: ins ? 0 : bd, edge: bd, px, pz };
  }
  /** 半径 r の円に触れる部品の一覧。y を渡すと、それより背の低いものは除く */
  function touching(x, z, r = 0, y = -1e9, filter = solid) {
    const out = [], seen = new Set();
    for (let i = Math.floor((x - r) / CS); i <= Math.floor((x + r) / CS); i++)for (let j = Math.floor((z - r) / CS); j <= Math.floor((z + r) / CS); j++)for (const o of cells.get(i * 4096 + j) || []) {
      if (seen.has(o) || o.hidden || o.top < y || !filter(o)) continue; seen.add(o);
      if (x + r < o.box[0] || x - r > o.box[2] || z + r < o.box[1] || z - r > o.box[3]) continue; const q = dist2(o.fp, x, z); if (q.d <= r) out.push(o);
    } return out;
  }
  /** 円がめり込まないように押し戻した位置を返す（歩くキャラ用） */
  function pushOut(x, z, r, y = -1e9) {
    let hit = null;
    for (let n = 0; n < 4; n++) {
      let moved = false;
      for (const o of touching(x, z, r, y)) { const q = dist2(o.fp, x, z), l = q.edge || 1e-4, s = q.inside ? -(l + r) : r - l; if (Math.abs(s) < 1e-3) continue; x += (x - q.px) / l * s; z += (z - q.pz) / l * s; hit = o; moved = true; }
      if (!moved) return { x, z, hit };
    }
    if (touching(x, z, r * .98, y).length) for (let R = r; R < 60; R += 2) for (let a = 0; a < 6.28; a += 2 / R) {  // 建物がすき間なく並ぶ所では、いちばん近い空き地へ
      const px = x + Math.cos(a) * R, pz = z + Math.sin(a) * R; if (!touching(px, pz, r, y).length) return { x: px, z: pz, hit };
    } return { x, z, hit };
  }
  /** 線が最初に当たる部品と地点。{object, point, distance} か null */
  function raycast(o, d, far = 2000, filter = q => q.kind !== 'tree' && q.kind !== 'lamp') {
    let best = null, bt = far; const h = Math.hypot(d.x, d.z);
    for (const b of objects) {
      if (b.hidden || !b.box || !filter(b)) continue; const cx = (b.box[0] + b.box[2]) / 2 - o.x, cz = (b.box[1] + b.box[3]) / 2 - o.z, R = Math.hypot(b.box[2] - b.box[0], b.box[3] - b.box[1]) / 2;
      if (h > 1e-6 && Math.abs(cx * d.z - cz * d.x) / h > R) continue;
      const y0 = b.kind === 'highway' ? b.y + 9 : b.y - 3, y1 = b.top, lx = o.x, lz = o.z;
      if (d.y < 0 && o.y > y1) { const t = (y1 - o.y) / d.y; if (t < bt && dist2(b.fp, lx + d.x * t, lz + d.z * t).inside) { bt = t; best = b; } }
      for (let i = 0, j = b.fp.length - 1; i < b.fp.length; j = i++) {
        const [x1, z1] = b.fp[j], [x2, z2] = b.fp[i], ex = x2 - x1, ez = z2 - z1, D = d.x * ez - d.z * ex; if (Math.abs(D) < 1e-9) continue;
        const t = ((x1 - lx) * ez - (z1 - lz) * ex) / D, s = ((x1 - lx) * d.z - (z1 - lz) * d.x) / D, y = o.y + d.y * t; if (t > 0 && t < bt && s >= 0 && s <= 1 && y >= y0 && y <= y1) { bt = t; best = b; }
      }
    }
    return best && { object: best, distance: bt, point: new THREE.Vector3(o.x + d.x * bt, o.y + d.y * bt, o.z + d.z * bt) };
  }
  // ---- 動かす・隠す・壊す ----
  const O = o => typeof o === 'number' ? byId[o] : o, dirty = () => { tParts.needsUpdate = true; town.changed = true; }, anim = new Map(), Q = new THREE.Quaternion(), AX = new THREE.Vector3();
  const town = {
    group, around, meta, objects, byId, uniforms: uni, water, bounds: meta.bounds, changed: true,
    buildings: objects.filter(o => o.kind === 'building'),
    ground, kindAt, touching, pushOut, raycast,
    hide(o) { o = O(o); o.hidden = true; P[at(o.id, 0) + 3] = 0; anim.delete(o); dirty(); },
    show(o) { this.reset(o); },
    /** pos=ずらす量[x,y,z]、quat=向き、scaleY=高さの倍率 */
    setTransform(o, { pos, quat, scaleY } = {}) { o = O(o); if (pos) put(o.id, 1, [...pos, 0]); if (quat) put(o.id, 2, quat.toArray ? quat.toArray() : quat); if (scaleY != null) { P[at(o.id, 0) + 3] = Math.max(scaleY, 1e-4); o.top = o.y + o.h * scaleY; o.scaleY = scaleY; } dirty(); },
    tint(o, c) { o = O(o); const k = new THREE.Color(c); put(o.id, 3, [k.r, k.g, k.b, P[at(o.id, 3) + 3]]); dirty(); },
    /** 明かりと看板の光。0 で消える */
    lights(o, v) { o = O(o); P[at(o.id, 3) + 3] = v; dirty(); },
    /** くずれて沈む。dir=たおれる向き {x,z} */
    collapse(o, { dir = null, time = 1.6, onEnd = null } = {}) { o = O(o); if (o.hidden || anim.has(o)) return false; const a = dir ? Math.atan2(dir.z, dir.x) : Math.random() * 6.28; anim.set(o, { t: 0, time, ax: Math.sin(a), az: -Math.cos(a), onEnd }); this.lights(o, 0); return true; },
    reset(o) { const f = q => { anim.delete(q); init(q); q.top = q.y + q.h; }; o == null ? objects.forEach(f) : f(O(o)); dirty(); },
    /** 1つだけ取り出した Mesh のまとまり（原点は足元の中心）。元の場所からは消える */
    detach(o) {
      o = O(o); const g = new THREE.Group(); g.name = 'part' + o.id; g.position.set(o.x, o.y, o.z);
      for (const [ci, st, cnt] of o.r) {
        const c = chunks[ci], map = new Map(), ix = new Uint16Array(cnt), ord = [];
        for (let i = 0; i < cnt; i++) { const v = c.ix[st + i]; if (!map.has(v)) { map.set(v, ord.length); ord.push(v); } ix[i] = map.get(v); }
        const n = ord.length, a = { p: new Int16Array(n * 4), nr: new Int8Array(n * 4), uv: new Int16Array(n * 2), inf: new Uint8Array(n * 4), id: new Uint16Array(n * 2), ix };
        ord.forEach((v, i) => { for (let k = 0; k < 4; k++) { a.p[i * 4 + k] = c.p[v * 4 + k]; a.nr[i * 4 + k] = c.nr[v * 4 + k]; a.inf[i * 4 + k] = c.inf[v * 4 + k]; } a.uv[i * 2] = c.uv[v * 2]; a.uv[i * 2 + 1] = c.uv[v * 2 + 1]; a.id[i * 2] = o.id + N; });
        const ge = geo(a, c.mat), r = Math.hypot(o.h + 8, (o.box ? Math.hypot(o.box[2] - o.box[0], o.box[3] - o.box[1]) : 10) + 8); ge.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, o.h / 2, 0), r); ge.boundingBox = new THREE.Box3(new THREE.Vector3(-r, -4, -r), new THREE.Vector3(r, r, r));
        const m = new THREE.Mesh(ge, mats[c.mat]); m.customDepthMaterial = depth; m.castShadow = m.receiveShadow = true; m.raycast = () => { }; g.add(m);
      }
      this.hide(o); return g;
    },
    /** 0=ひる 1=よる（窓・看板・川の光） */
    setNight(v) { uni.uNight.value = v; },
    setSky(c) { wm.uniforms.uSky.value.set(c); },
    /** 毎フレーム呼ぶ（看板の点めつ、川、くずれる動き） */
    update(dt) {
      uni.uTime.value += dt; if (!anim.size) return;
      for (const [o, a] of anim) {
        a.t += dt; const k = Math.min(1, a.t / a.time), e = k * k, sh = (1 - k) * .25 * Math.sin(a.t * 55);
        AX.set(a.ax, 0, a.az); Q.setFromAxisAngle(AX, e * .22); put(o.id, 1, [sh, -e * o.h * .12, sh * .6, 0]); put(o.id, 2, Q.toArray()); P[at(o.id, 0) + 3] = Math.max(.02, 1 - e * .97); o.top = o.y + o.h * (1 - e);
        if (k >= 1) { anim.delete(o); o.hidden = true; P[at(o.id, 0) + 3] = 0; a.onEnd && a.onEnd(o); }
      } dirty();
    },
    dispose() { group.traverse(m => m.geometry && m.geometry.dispose());[tFac, tSign, tParts, tGlow, ...mats, depth, wm].forEach(x => x.dispose()); }
  };
  if (opt.night != null) town.setNight(opt.night);
  return town;
}
