/* Tessera Mòrk's Place in 3D (concept grafico, non è la tessera ufficiale ARCI).
   Three.js servito dal sito, nessuna richiesta esterna. */
import * as THREE from 'three';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';

const BASE = new URL('./card/', import.meta.url).href;
const CW = 5.398, CH = 8.56, CT = 0.12, CR = 0.34;   // proporzioni ID-1, spessore leggermente accentuato

function roundedRect(w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}
function faceGeometry(w, h, r) {
  const g = new THREE.ShapeGeometry(roundedRect(w, h, r), 24);
  const p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / w + 0.5, p.getY(i) / h + 0.5);
  g.computeVertexNormals();
  return g;
}

/* Segnaposto: la grafica definitiva della tessera arriverà da Alfredo.
   Per inserirla: mettere card/front.webp e card/back.webp (1600x1009) e impostare ARTWORK = true. */
const ARTWORK = true;   // tessera ARCI 2026/2027 reale: verticale, retro senza sponsor
function placeholderTexture(side) {
  const c = document.createElement('canvas'); c.width = 1600; c.height = 1009;
  const g = c.getContext('2d');
  const grd = g.createLinearGradient(0, 0, 1600, 1009); grd.addColorStop(0, '#1a2c4a'); grd.addColorStop(1, '#0e1a2e');
  g.fillStyle = grd; g.fillRect(0, 0, 1600, 1009);
  g.strokeStyle = 'rgba(200,205,213,.55)'; g.setLineDash([22, 16]); g.lineWidth = 4; g.strokeRect(70, 70, 1460, 869);
  g.fillStyle = '#C8CDD5'; g.textAlign = 'center';
  g.font = '600 64px Inter, system-ui, sans-serif';
  g.fillText(side === 'front' ? 'Grafica della tessera' : 'Retro della tessera', 800, 470);
  g.font = '400 44px Inter, system-ui, sans-serif'; g.fillStyle = 'rgba(200,205,213,.7)';
  g.fillText('segnaposto · in arrivo', 800, 560);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
let texCache = null;
function loadTextures(maxAniso) {
  if (texCache) return texCache;
  if (!ARTWORK) { texCache = Promise.resolve([placeholderTexture('front'), placeholderTexture('back')]); return texCache; }
  const L = new THREE.TextureLoader();
  const ld = n => new Promise((ok, ko) => L.load(BASE + n, t => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = Math.min(8, maxAniso); ok(t); }, undefined, ko));
  texCache = Promise.all([ld('front.webp'), ld('back.webp')]);
  return texCache;
}

export function webglOk() {
  try {
    const c = document.createElement('canvas');
    return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl')));
  } catch (e) { return false; }
}

/* mode: 'hero' (ingresso, oscillazione, inclinazione col puntatore, trascinamento)
         'scroll' (rotazione legata allo scorrimento della sezione) */
export async function mountCard(host, { mode = 'hero', onInteract, scrollEl } = {}) {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = ARTWORK ? 0.9 : 1.05;
  const canvas = renderer.domElement;
  canvas.className = 'card-gl'; canvas.setAttribute('aria-hidden', 'true');

  const scene = new THREE.Scene();
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.035).texture; pm.dispose();

  const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 100);
  camera.position.set(0, 0, 21);

  const key = new THREE.DirectionalLight(0xdfe7ff, ARTWORK ? 1.1 : 2.4); key.position.set(-6, 6, 9); scene.add(key);
  const rim = new THREE.DirectionalLight(0x8fb2ff, 1.4); rim.position.set(7, -3, -4); scene.add(rim);
  const fill = new THREE.DirectionalLight(0xb8c8ff, ARTWORK ? 0.25 : 0.9); fill.position.set(2, -2, 12); scene.add(fill);

  const [fC, bC] = await loadTextures(renderer.capabilities.getMaxAnisotropy());
  const faceMat = c => new THREE.MeshPhysicalMaterial({
    map: c, color: ARTWORK ? 0xb4b4be : 0xffffff, metalness: ARTWORK ? 0.05 : 0.75, roughness: ARTWORK ? 0.62 : 0.38, clearcoat: ARTWORK ? 0.18 : 0.85, clearcoatRoughness: 0.25, envMapIntensity: ARTWORK ? 0.1 : 1.3 });

  const card = new THREE.Group();
  const bodyShape = roundedRect(CW, CH, CR), bev = 0.028;
  const body = new THREE.Mesh(
    new THREE.ExtrudeGeometry(bodyShape, { depth: CT - bev * 2, bevelEnabled: true, bevelThickness: bev, bevelSize: bev, bevelSegments: 5, curveSegments: 28 }),
    [new THREE.MeshPhysicalMaterial({ color: 0x241f4a, metalness: 0, roughness: 0.5 }),
     new THREE.MeshPhysicalMaterial({ color: ARTWORK ? 0xe9e9ee : 0xc3c9d2, metalness: ARTWORK ? 0.1 : 1, roughness: 0.35, clearcoat: 0.6, envMapIntensity: 1.2 })]);
  body.position.z = -(CT - bev * 2) / 2; card.add(body);
  const fg = faceGeometry(CW - 0.012, CH - 0.012, CR - 0.006);
  const front = new THREE.Mesh(fg, faceMat(fC)); front.position.z = CT / 2 + 0.0015; card.add(front);
  const back = new THREE.Mesh(fg, faceMat(bC)); back.rotation.y = Math.PI; back.position.z = -CT / 2 - 0.0015; card.add(back);
  scene.add(card);

  host.appendChild(canvas);

  // ----- dimensioni
  function resize() {
    const r = host.getBoundingClientRect(); if (!r.width) return;
    renderer.setSize(r.width, r.height, false);
    camera.aspect = r.width / r.height;
    const fit = Math.max(CW * 1.45 / camera.aspect, CH * 1.14);          // la carta occupa la larghezza disponibile
    camera.position.z = fit / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
    camera.updateProjectionMatrix(); draw();
  }

  // ----- movimento
  const st = { t: 0, px: 0, py: 0, tx: 0, ty: 0, drag: 0, dragV: 0, flip: 0, scroll: 0, intro: reduce || mode !== 'hero' ? 1 : 0, interacted: false };
  const cur = { rx: 0, ry: 0, rz: 0, z: 0 };
  const ease = t => 1 - Math.pow(1 - t, 3);
  function target() {
    const idle = reduce ? 0 : 1;
    let ry = -0.32 + Math.sin(st.t * 0.45) * 0.16 * idle + st.px * 0.45 + st.drag + st.flip;
    let rx = 0.16 + Math.sin(st.t * 0.33 + 1) * 0.06 * idle - st.py * 0.32;
    let rz = -0.06 + Math.sin(st.t * 0.27) * 0.02 * idle;
    if (mode === 'scroll') { const k = Math.min(1, Math.max(0, (st.scroll - 0.38) / 0.24)), fl = k * k * (3 - 2 * k);
      ry = -0.38 + (st.scroll - 0.5) * 0.5 + fl * Math.PI + st.px * 0.25 + st.drag + st.flip; rx = 0.14 + (st.scroll - 0.5) * 0.25 - st.py * 0.2; rz = -0.05; }
    const i = ease(st.intro);
    return { rx: rx * i + 0.9 * (1 - i), ry: ry * i - 1.6 * (1 - i), rz, z: -6 * (1 - i) };
  }
  function draw() {
    const tg = target(), k = st.dragging ? 0.35 : 0.085;
    for (const p of ['rx', 'ry', 'rz', 'z']) cur[p] += (tg[p] - cur[p]) * (st.intro < 1 ? 1 : k);
    card.rotation.set(cur.rx, cur.ry, cur.rz); card.position.z = cur.z;
    key.position.set(-6 + st.px * 9, 6 - st.py * 7, 9);          // il riflesso segue il puntatore
    renderer.render(scene, camera);
  }

  // ----- puntatore e tocco
  let lastX = 0, downX = 0, downY = 0, pid = null;
  function interacted(kind) { if (!st.interacted) { st.interacted = true; onInteract && onInteract(kind); } }
  addEventListener('pointermove', e => {
    if (e.pointerType === 'mouse') { st.px = e.clientX / innerWidth * 2 - 1; st.py = e.clientY / innerHeight * 2 - 1; }
  }, { passive: true });
  canvas.style.touchAction = 'pan-y';
  canvas.addEventListener('pointerdown', e => { pid = e.pointerId; lastX = downX = e.clientX; downY = e.clientY; st.dragging = false; });
  addEventListener('pointermove', e => {
    if (e.pointerId !== pid) return;
    const dx = e.clientX - lastX; lastX = e.clientX;
    if (!st.dragging && Math.abs(e.clientX - downX) > 8 && Math.abs(e.clientX - downX) > Math.abs(e.clientY - downY)) { st.dragging = true; canvas.setPointerCapture?.(pid); interacted('drag'); }
    if (st.dragging) st.drag += dx * 0.012;
  }, { passive: true });
  const up = e => {
    if (e.pointerId !== pid) return; pid = null;
    if (!st.dragging && e.type === 'pointerup') { st.flip += Math.PI; interacted('tap'); }   // tocco: gira la tessera
    // a fine trascinamento torna sul lato più vicino
    const turns = Math.round((st.drag + st.flip) / Math.PI); st.drag = turns * Math.PI - st.flip; st.dragging = false;
  };
  addEventListener('pointerup', up); addEventListener('pointercancel', up);
  if (window.DeviceOrientationEvent && mode === 'hero') {
    addEventListener('deviceorientation', e => { if (e.gamma == null) return; st.px = Math.max(-1, Math.min(1, e.gamma / 35)); st.py = Math.max(-1, Math.min(1, (e.beta - 45) / 45)); }, { passive: true });
  }

  // ----- scorrimento (sezione membership)
  function onScroll() {
    if (mode !== 'scroll' || !scrollEl) return;
    const r = scrollEl.getBoundingClientRect(), vh = innerHeight;
    st.scroll = Math.max(0, Math.min(1, (vh - r.top) / (r.height + vh)));
  }
  addEventListener('scroll', onScroll, { passive: true }); onScroll();

  // ----- ciclo: solo quando la tessera è visibile
  let visible = true, raf = 0, last = performance.now(), introStart = performance.now() + 150;
  function loop(now) {
    raf = 0; if (!visible || document.hidden) return;
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (!reduce) st.t += dt;
    if (st.intro < 1) st.intro = Math.min(1, Math.max(0, (now - introStart) / 1500));
    draw();
    raf = requestAnimationFrame(loop);
  }
  const kick = () => { if (!raf && visible) { last = performance.now(); raf = requestAnimationFrame(loop); } };
  new IntersectionObserver(es => { visible = es[0].isIntersecting; kick(); }, { rootMargin: '80px' }).observe(host);
  document.addEventListener('visibilitychange', kick);
  new ResizeObserver(resize).observe(host);
  resize();
  if (reduce) { st.intro = 1; draw(); }
  requestAnimationFrame(() => host.classList.add('gl-on'));
  kick();
  return { renderer, canvas };
}
