// Piksel Ofis — 3B model görüntüleyici: Çizimci'nin verdiği parça tarifinden (JSON) renkli 3B model.
// three.js r128 (cdnjs) ile çizer; döndürme, patlatma ve montaj animasyonu, PNG ve WebM video çıktısı.
window.Model3D = (() => {
  const SRC = "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js";
  let loading = null, active = null;
  const load = () => window.THREE ? Promise.resolve(window.THREE) : (loading ||= new Promise((ok, no) => {
    const s = document.createElement("script"); s.src = SRC; s.onload = () => ok(window.THREE); s.onerror = () => { loading = null; no(new Error("3B kütüphanesi yüklenemedi")); }; document.head.append(s);
  }));
  const num = (v, d = 0) => { const n = +v; return isFinite(n) ? n : d; };
  const V3 = (a, d = [0, 0, 0]) => Array.isArray(a) ? [num(a[0], d[0]), num(a[1], d[1]), num(a[2], d[2])] : d.slice();
  const RAD = Math.PI / 180;
  const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

  function geometryOf(T, p) {
    const t = String(p.tip || "").toLowerCase();
    if (/^(profil|ekstruzyon|ekstrüzyon|sac|plaka)/.test(t)) {
      const sh = new T.Shape(); let first = true;
      for (const q of p.noktalar || []) {
        if (Array.isArray(q)) { first ? sh.moveTo(num(q[0]), num(q[1])) : sh.lineTo(num(q[0]), num(q[1])); first = false; }
        else if (q && q.yay) { const y = q.yay, c = V3(y.merkez), a1 = num(y.a1) * RAD, a2 = num(y.a2) * RAD; if (first) { sh.moveTo(c[0] + num(y.r) * Math.cos(a1), c[1] + num(y.r) * Math.sin(a1)); first = false; } sh.absarc(c[0], c[1], num(y.r), a1, a2, a2 < a1); }
      }
      for (const h of p.delikler || []) { const c = V3(h.merkez), r = num(h.r); if (r > 0) { const hp = new T.Path(); hp.absarc(c[0], c[1], r, 0, Math.PI * 2, true); sh.holes.push(hp); } }
      return new T.ExtrudeGeometry(sh, { depth: Math.max(.01, num(p.kalinlik, 1)), bevelEnabled: false, curveSegments: 32 });
    }
    if (/^(kutu|box|prizma)/.test(t)) { const b = V3(p.boyut, [10, 10, 10]); const g = new T.BoxGeometry(b[0], b[1], b[2]); g.translate(b[0] / 2, b[1] / 2, b[2] / 2); return g; }
    if (/^(silindir|boru|mil|cylinder|tube)/.test(t)) {
      const r = num(p.r, 5), ir = num(p.ic_r ?? p.icr, 0), s = new T.Shape(); s.absarc(0, 0, r, 0, Math.PI * 2, false);
      if (ir > 0 && ir < r) { const hp = new T.Path(); hp.absarc(0, 0, ir, 0, Math.PI * 2, true); s.holes.push(hp); }
      return new T.ExtrudeGeometry(s, { depth: Math.max(.01, num(p.h, 10)), bevelEnabled: false, curveSegments: 48 });
    }
    if (/^(koni|cone)/.test(t)) { const h = num(p.h, 10), g = new T.CylinderGeometry(num(p.r2, 0), num(p.r1 ?? p.r, 5), h, 48); g.rotateX(Math.PI / 2); g.translate(0, 0, h / 2); return g; }
    if (/^(kure|küre|sphere)/.test(t)) return new T.SphereGeometry(num(p.r, 5), 40, 24);
    if (/^(halka|torus)/.test(t)) return new T.TorusGeometry(num(p.r, 10), num(p.kesit_r ?? p.t, 2), 16, 64);
    return null;
  }
  function materialOf(T, p) {
    const c = new T.Color(/^#?[0-9a-f]{6}$/i.test(String(p.renk || "").replace("#", "")) ? "#" + String(p.renk).replace("#", "") : "#9aa4b1");
    const m = String(p.malzeme || "metal").toLowerCase();
    if (/cam|glass|şeffaf|seffaf/.test(m)) return new T.MeshStandardMaterial({ color: c, metalness: 0, roughness: .1, transparent: true, opacity: .35 });
    if (/plastik|kauçuk|kaucuk|lastik/.test(m)) return new T.MeshStandardMaterial({ color: c, metalness: 0, roughness: .55 });
    if (/boya|mat|beton|ahşap|ahsap/.test(m)) return new T.MeshStandardMaterial({ color: c, metalness: .05, roughness: .8 });
    return new T.MeshStandardMaterial({ color: c, metalness: .45, roughness: .32 });
  }

  // kap: içine tuval yerleşir. spec.parcalar dizisi. Dönen nesne: kontrol fonksiyonları.
  async function mount(box, spec, onInfo) {
    const T = await load();
    if (active && active.box !== box) active.sleep();
    const W = () => Math.max(260, box.clientWidth), H = () => Math.round(W() * .62);
    const renderer = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1)); renderer.setSize(W(), H());
    renderer.outputEncoding = T.sRGBEncoding;
    const scene = new T.Scene(); scene.background = new T.Color("#eef1f5");
    scene.add(new T.HemisphereLight(0xffffff, 0x8a93a3, .9));
    const d1 = new T.DirectionalLight(0xffffff, .9); d1.position.set(1, 2, 1.4); scene.add(d1);
    const d2 = new T.DirectionalLight(0xffffff, .35); d2.position.set(-1.5, .6, -1); scene.add(d2);
    const root = new T.Group(); root.rotation.x = -Math.PI / 2; scene.add(root); // tarif Z yukarı → three Y yukarı
    const parts = [];
    for (const p of Array.isArray(spec?.parcalar) ? spec.parcalar : []) {
      const g = geometryOf(T, p || {}); if (!g) continue;
      const mat = materialOf(T, p), mesh = new T.Mesh(g, mat), grp = new T.Group(); grp.add(mesh);
      const ed = new T.LineSegments(new T.EdgesGeometry(g, 28), new T.LineBasicMaterial({ color: new T.Color(mat.color).multiplyScalar(.45), transparent: mat.transparent, opacity: mat.transparent ? .5 : 1 }));
      grp.add(ed);
      const r = V3(p.donus); grp.rotation.set(r[0] * RAD, r[1] * RAD, r[2] * RAD);
      const base = new T.Vector3(...V3(p.konum)); grp.position.copy(base); root.add(grp);
      parts.push({ grp, base, mat, ed, spec: p, sira: num(p.sira, parts.length + 1), ex: p.patlat ? new T.Vector3(...V3(p.patlat)) : null });
    }
    if (!parts.length) { renderer.dispose(); throw new Error("Modelde parça yok"); }
    // hareket: {tip:"yol", noktalar:[[x,y,z]...], sure, adet, dongu} | {tip:"donme", eksen:[0,0,1], hiz:derece/sn} | {tip:"gitgel", vektor:[dx,dy,dz], sure}
    const movers = [];
    for (const q of parts.slice()) {
      const h = q.spec.hareket; if (!h || typeof h !== "object") continue;
      const tip = String(h.tip || "").toLowerCase(), n = Math.max(1, Math.min(80, num(h.adet, 1)));
      const P = (Array.isArray(h.noktalar) ? h.noktalar : []).filter(Array.isArray).map(a => new T.Vector3(...V3(a)));
      const L = [0]; for (let i = 1; i < P.length; i++) L.push(L[i - 1] + P[i].distanceTo(P[i - 1]));
      const q0 = q.grp.quaternion.clone(), ax = new T.Vector3(...V3(h.eksen, [0, 0, 1])).normalize();
      for (let i = 0; i < n; i++) {
        let g = q.grp; if (i) { g = q.grp.clone(); root.add(g); }
        movers.push({ g, q, tip, P, L, phase: i / n, sure: Math.max(.2, num(h.sure, 4)), dongu: h.dongu !== false, hiz: num(h.hiz, 90), ax, q0, vec: new T.Vector3(...V3(h.vektor, [0, 0, 20])) });
      }
      q.moving = true;
    }
    root.updateMatrixWorld(true);
    const bb = new T.Box3().setFromObject(root), size = bb.getSize(new T.Vector3()), center = bb.getCenter(new T.Vector3()), R = Math.max(size.x, size.y, size.z) || 1;
    // patlatma yönü verilmeyen parçalar için merkezden dışa doğru otomatik yön (tarif koordinatlarında)
    const cS = new T.Vector3(center.x, -center.z, center.y);
    for (const q of parts) if (!q.ex) { const b = new T.Box3().setFromObject(q.grp).getCenter(new T.Vector3()), c = new T.Vector3(b.x, -b.z, b.y).sub(cS); if (c.lengthSq() < 1e-6) c.set(0, 0, 1); q.ex = c.normalize().multiplyScalar(R * .45); }
    const grid = new T.GridHelper(R * 2.2, 22, 0xb8c0cc, 0xd5dbe3); grid.position.set(center.x, bb.min.y - .001, center.z); scene.add(grid);
    const cam = new T.PerspectiveCamera(35, W() / H(), R / 100, R * 50);
    let th = .78, ph = 1.05, dist = R * 2.05; const tgt = center.clone();
    const place = () => { cam.position.set(tgt.x + dist * Math.sin(ph) * Math.sin(th), tgt.y + dist * Math.cos(ph), tgt.z + dist * Math.sin(ph) * Math.cos(th)); cam.lookAt(tgt); };
    place();
    const cv = renderer.domElement; cv.style.cssText = "display:block;width:100%;height:auto;touch-action:none;cursor:grab"; box.textContent = ""; box.append(cv);
    // sürükle: döndür, tekerlek: yakınlaştır, iki parmak: yakınlaştır
    const pts = new Map(); let pinch = 0;
    cv.addEventListener("pointerdown", e => { cv.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); state.spin = false; cv.style.cursor = "grabbing"; });
    cv.addEventListener("pointermove", e => { if (!pts.has(e.pointerId)) return; const [x0, y0] = pts.get(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (pts.size === 2) { const [a, b] = [...pts.values()], dd = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) dist = Math.min(R * 12, Math.max(R * .6, dist * pinch / dd)); pinch = dd; }
      else { th -= (e.clientX - x0) * .008; ph = Math.min(3.05, Math.max(.08, ph - (e.clientY - y0) * .008)); } place(); });
    const up = e => { pts.delete(e.pointerId); pinch = 0; cv.style.cursor = "grab"; };
    cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
    cv.addEventListener("wheel", e => { e.preventDefault(); dist = Math.min(R * 12, Math.max(R * .6, dist * (e.deltaY > 0 ? 1.1 : .9))); place(); }, { passive: false });
    const an = spec.animasyon || {}, mode0 = String(an.tip || "dondur").toLowerCase();
    const state = { spin: !movers.length || /dondur/.test(mode0), mode: /patlat|explode/.test(mode0) ? "patlat" : /montaj|assembly/.test(mode0) ? "montaj" : "yok", t0: performance.now(), dur: Math.max(2, num(an.sure, 4)) * 1000, sel: -1 };
    const order = parts.slice().sort((a, b) => a.sira - b.sira);
    let raf = 0, last = performance.now(), alive = true;
    function frame(now) {
      if (!alive) return; raf = requestAnimationFrame(frame);
      const dt = Math.min(.05, (now - last) / 1000); last = now;
      if (state.spin) { th += dt * .45; place(); }
      const ph2 = ((now - state.t0) % (state.dur * 2)) / state.dur; // 0..2
      if (state.mode === "patlat") { const k = ease(ph2 < 1 ? ph2 : 2 - ph2); for (const q of parts) q.grp.position.copy(q.base).addScaledVector(q.ex, k); }
      else if (state.mode === "montaj") { const n = order.length, u = Math.min(1, ph2 / 1.6) * n; order.forEach((q, i) => { const k = 1 - ease(Math.min(1, Math.max(0, u - i))); q.grp.position.copy(q.base).addScaledVector(q.ex, k * 1.6); q.grp.visible = u > i - .02 || ph2 > 1.7; }); }
      else {
        for (const q of parts) { q.grp.position.copy(q.base); q.grp.visible = true; }
        const t = (now - state.t0) / 1000, run = state.motion !== false;
        for (const mv of movers) {
          const g = mv.g; g.visible = true;
          if (mv.tip === "yol" && mv.P.length > 1) {
            let u = run ? t / mv.sure + mv.phase : mv.phase; u = mv.dongu ? u - Math.floor(u) : Math.min(1, u);
            const d = u * mv.L[mv.L.length - 1]; let k = 1; while (k < mv.L.length - 1 && mv.L[k] < d) k++;
            const seg = mv.L[k] - mv.L[k - 1] || 1; g.position.copy(mv.P[k - 1]).lerp(mv.P[k], (d - mv.L[k - 1]) / seg);
          } else if (/donme|dönme|rotate/.test(mv.tip)) { g.quaternion.copy(mv.q0).multiply(new T.Quaternion().setFromAxisAngle(mv.ax, (run ? t : 0) * mv.hiz * RAD + mv.phase * Math.PI * 2)); }
          else if (/gitgel|git_gel|piston/.test(mv.tip)) { const k2 = .5 - .5 * Math.cos(((run ? t : 0) / mv.sure + mv.phase) * Math.PI * 2); g.position.copy(mv.q.base).addScaledVector(mv.vec, k2); }
        }
      }
      parts.forEach((q, i) => { q.mat.emissive && q.mat.emissive.setHex(i === state.sel ? 0x332200 : 0); });
      renderer.render(scene, cam);
    }
    raf = requestAnimationFrame(frame);
    const ro = new ResizeObserver(() => { renderer.setSize(W(), H()); cam.aspect = W() / H(); cam.updateProjectionMatrix(); }); ro.observe(box);
    const api = {
      box, parts: parts.map(q => ({ ad: String(q.spec.ad || "Parça"), renk: "#" + q.mat.color.getHexString(), malzeme: String(q.spec.malzeme || "metal") })),
      setMode(m) { state.mode = m; state.t0 = performance.now(); },
      get mode() { return state.mode; },
      toggleSpin() { state.spin = !state.spin; return state.spin; },
      hasMotion: movers.length > 0,
      toggleMotion() { state.motion = state.motion === false; if (state.motion) state.mode = "yok"; return state.motion; },
      reset() { th = .78; ph = 1.05; dist = R * 2.05; place(); state.mode = "yok"; },
      select(i) { state.sel = state.sel === i ? -1 : i; },
      png() { return new Promise(ok => cv.toBlob(ok, "image/png")); },
      async video(seconds) {
        const stream = cv.captureStream(30), types = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"], type = types.find(t => window.MediaRecorder && MediaRecorder.isTypeSupported(t));
        if (!type) throw new Error("Bu tarayıcı video kaydını desteklemiyor");
        const rec = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 4e6 }), chunks = [];
        rec.ondataavailable = e => e.data.size && chunks.push(e.data);
        const done = new Promise(ok => rec.onstop = ok); state.t0 = performance.now(); rec.start(250);
        await new Promise(ok => setTimeout(ok, (seconds || state.dur * 2 / 1000) * 1000)); rec.stop(); await done; stream.getTracks().forEach(t => t.stop());
        return new Blob(chunks, { type: "video/webm" });
      },
      dur: () => state.dur * 2 / 1000,
      sleep() { if (!alive) return; const img = new Image(); img.src = cv.toDataURL("image/png"); img.alt = "3B model (tıkla, canlandır)"; img.style.cssText = "display:block;width:100%;cursor:pointer"; img.onclick = () => onInfo && onInfo("wake"); box.textContent = ""; box.append(img); alive = false; cancelAnimationFrame(raf); ro.disconnect(); renderer.dispose(); renderer.forceContextLoss && renderer.forceContextLoss(); if (active === api) active = null; },
      get alive() { return alive; }
    };
    active = api;
    return api;
  }
  return { mount, load };
})();
