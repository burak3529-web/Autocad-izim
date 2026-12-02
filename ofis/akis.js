// Piksel Ofis — 2B akış / çalışma prensibi animasyonu.
// Çizimci'nin verdiği JSON tarifinden SMIL animasyonlu SVG üretir (ajan kodu çalıştırılmaz).
// Üretilen SVG tek başına da oynar: tarayıcıda açılan .svg / .html olarak indirilebilir.
window.Akis = (() => {
  const NS = "http://www.w3.org/2000/svg";
  const num = (v, d = 0) => { const n = +v; return isFinite(n) ? n : d; };
  const col = (c, d) => /^#[0-9a-f]{3,8}$/i.test(String(c || "")) ? String(c) : /^[a-z]{3,20}$/i.test(String(c || "")) ? String(c) : d;
  const pts = a => (Array.isArray(a) ? a : []).filter(p => Array.isArray(p) && p.length >= 2).map(p => [num(p[0]), num(p[1])]);
  const dOf = (P, closed) => P.length ? "M" + P.map(p => p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" L") + (closed ? " Z" : "") : "";
  const len = P => P.reduce((a, p, i) => i ? a + Math.hypot(p[0] - P[i - 1][0], p[1] - P[i - 1][1]) : 0, 0);

  function build(spec) {
    const W = Math.min(4000, Math.max(200, num(spec.genislik, 900))), H = Math.min(4000, Math.max(150, num(spec.yukseklik, 500)));
    const svg = document.createElementNS(NS, "svg");
    const at = (e, o) => { for (const k in o) if (o[k] != null) e.setAttribute(k, String(o[k])); return e; };
    const mk = (tag, o, parent) => { const e = at(document.createElementNS(NS, tag), o || {}); (parent || svg).append(e); return e; };
    at(svg, { xmlns: NS, viewBox: `0 0 ${W} ${H}`, width: W, height: H, "font-family": "Arial, Helvetica, sans-serif" });
    const defs = mk("defs");
    const arrowId = c => { const id = "ok" + c.replace(/[^0-9a-z]/gi, ""); if (!defs.querySelector("#" + id)) { const m = mk("marker", { id, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" }, defs); mk("path", { d: "M0 0 L10 5 L0 10 z", fill: c }, m); } return "url(#" + id + ")"; };
    mk("rect", { x: 0, y: 0, width: W, height: H, fill: col(spec.arkaplan, "#ffffff") });
    const text = (x, y, s, o = {}) => { const t = mk("text", { x, y, "font-size": num(o.boyut, 14), fill: col(o.renk, "#1f2933"), "text-anchor": o.hiza === "sol" ? "start" : o.hiza === "sag" ? "end" : "middle", "dominant-baseline": "middle", "font-weight": o.kalin ? "bold" : null }, o.parent); t.textContent = String(s); return t; };
    const anim = (tag, o, parent) => mk(tag, Object.assign({ repeatCount: "indefinite" }, o), parent);
    const paths = {};
    if (spec.baslik) text(16, 22, spec.baslik, { boyut: 18, kalin: 1, hiza: "sol" });

    for (const s of Array.isArray(spec.sekiller) ? spec.sekiller : []) {
      if (!s) continue; const t = String(s.tip || "").toLowerCase(), c = col(s.renk, "#9aa4b1"), k = col(s.kenar, "#37414d");
      if (/^(kutu|makine|rect)/.test(t)) {
        mk("rect", { x: num(s.x), y: num(s.y), width: num(s.w, 80), height: num(s.h, 50), rx: num(s.yaricap, 6), fill: c, stroke: k, "stroke-width": num(s.kalinlik, 2) });
        if (s.yazi) text(num(s.x) + num(s.w, 80) / 2, num(s.y) + num(s.h, 50) / 2, s.yazi, { boyut: s.boyut || 14, renk: s.yazi_renk || "#11181f", kalin: 1 });
      } else if (/^(daire|circle)/.test(t)) {
        mk("circle", { cx: num(s.x), cy: num(s.y), r: num(s.r, 20), fill: c, stroke: k, "stroke-width": num(s.kalinlik, 2) });
        if (s.yazi) text(num(s.x), num(s.y), s.yazi, { boyut: s.boyut || 13, kalin: 1 });
      } else if (/^(cizgi|çizgi|ok|line)/.test(t)) {
        const P = pts(s.noktalar); if (P.length < 2) continue; const cc = col(s.renk, "#37414d");
        const e = mk("path", { d: dOf(P), fill: "none", stroke: cc, "stroke-width": num(s.kalinlik, 2), "stroke-dasharray": s.kesik ? "8 6" : null, "stroke-linejoin": "round", "marker-end": (s.ok ?? /^ok/.test(t)) ? arrowId(cc) : null });
        if (s.akis) { at(e, { "stroke-dasharray": "10 8" }); anim("animate", { attributeName: "stroke-dashoffset", from: 0, to: -36, dur: (2 / Math.max(.1, num(s.akis.hiz ?? s.akis, 1))).toFixed(2) + "s" }, e); }
        if (s.id) paths[String(s.id)] = P;
      } else if (/^(boru|pipe|kanal|ray)/.test(t)) {
        const P = pts(s.noktalar); if (P.length < 2) continue; const w = num(s.kalinlik, 14), d = dOf(P);
        mk("path", { d, fill: "none", stroke: k, "stroke-width": w + 4, "stroke-linejoin": "round", "stroke-linecap": "round" });
        mk("path", { d, fill: "none", stroke: c === "#9aa4b1" ? "#d5dbe3" : c, "stroke-width": w, "stroke-linejoin": "round", "stroke-linecap": "round" });
        if (s.akis) { const a = typeof s.akis === "object" ? s.akis : {}; const f = mk("path", { d, fill: "none", stroke: col(a.renk, "#2e86de"), "stroke-width": Math.max(2, w * .45), "stroke-dasharray": `${w * .9} ${w * .7}`, "stroke-linecap": "round", "stroke-linejoin": "round" });
          anim("animate", { attributeName: "stroke-dashoffset", from: 0, to: -(w * 1.6) * (a.ters ? -1 : 1), dur: (0.6 / Math.max(.1, num(a.hiz, 1))).toFixed(2) + "s" }, f); }
        if (s.id) paths[String(s.id)] = P;
      } else if (/^(tank|depo|silo)/.test(t)) {
        const x = num(s.x), y = num(s.y), w = num(s.w, 80), h = num(s.h, 120), lv = Math.min(1, Math.max(0, num(s.seviye, .6)));
        const cid = "tk" + Math.random().toString(36).slice(2, 8), cp = mk("clipPath", { id: cid }, defs); mk("rect", { x, y, width: w, height: h, rx: 10 }, cp);
        mk("rect", { x, y, width: w, height: h, rx: 10, fill: "#f4f6f8" });
        const liq = mk("rect", { x, y: y + h * (1 - lv), width: w, height: h * lv + 2, fill: col(s.renk, "#2e86de"), "clip-path": `url(#${cid})`, opacity: .85 });
        if (s.seviye_min != null && s.seviye_max != null) { const a = y + h * (1 - num(s.seviye_min)), b = y + h * (1 - num(s.seviye_max)), dur = num(s.sure, 6) + "s";
          anim("animate", { attributeName: "y", values: `${a};${b};${a}`, dur }, liq); anim("animate", { attributeName: "height", values: `${y + h - a + 2};${y + h - b + 2};${y + h - a + 2}`, dur }, liq); }
        mk("rect", { x, y, width: w, height: h, rx: 10, fill: "none", stroke: k, "stroke-width": 2.5 });
        if (s.yazi) text(x + w / 2, y + h + 16, s.yazi, { boyut: 13, kalin: 1 });
      } else if (/^(konveyor|konveyör|bant|conveyor)/.test(t)) {
        const x = num(s.x), y = num(s.y), w = num(s.w, 300), h = num(s.h, 24), sp = Math.max(.1, num(s.hiz, 1));
        mk("rect", { x, y, width: w, height: h, rx: h / 2, fill: "#3c4650", stroke: "#1e252c", "stroke-width": 2 });
        const belt = mk("line", { x1: x + h / 2, y1: y + 3, x2: x + w - h / 2, y2: y + 3, stroke: "#9aa4b1", "stroke-width": 3, "stroke-dasharray": "14 10" });
        anim("animate", { attributeName: "stroke-dashoffset", from: 0, to: -24 * (s.ters ? -1 : 1), dur: (0.5 / sp).toFixed(2) + "s" }, belt);
        for (const cx of [x + h / 2, x + w - h / 2]) { const g = mk("g", {}); mk("circle", { cx, cy: y + h / 2, r: h / 2 - 3, fill: "#5d6d7e", stroke: "#1e252c" }, g); mk("line", { x1: cx - h / 2 + 4, y1: y + h / 2, x2: cx + h / 2 - 4, y2: y + h / 2, stroke: "#1e252c", "stroke-width": 2 }, g);
          anim("animateTransform", { attributeName: "transform", type: "rotate", from: `0 ${cx} ${y + h / 2}`, to: `${s.ters ? -360 : 360} ${cx} ${y + h / 2}`, dur: (1.2 / sp).toFixed(2) + "s" }, g); }
        if (s.id) paths[String(s.id)] = [[x + h / 2, y - num(s.yuk_yukseklik, 10)], [x + w - h / 2, y - num(s.yuk_yukseklik, 10)]];
        if (s.yazi) text(x + w / 2, y + h + 16, s.yazi, { boyut: 13, kalin: 1 });
      } else if (/^(disli|dişli|gear|fan|pervane|carki|çark)/.test(t)) {
        const x = num(s.x), y = num(s.y), r = num(s.r, 40), n = Math.max(4, Math.min(60, num(s.dis, /fan|pervane|çark|carki/.test(t) ? 4 : 14))), g = mk("g", {});
        if (/fan|pervane|çark|carki/.test(t)) { for (let i = 0; i < n; i++) { const a = i / n * 360; mk("path", { d: `M${x} ${y} Q ${x + r * .55} ${y - r * .35} ${x + r} ${y} Q ${x + r * .55} ${y + r * .25} ${x} ${y}`, fill: c, stroke: k, "stroke-width": 1.5, transform: `rotate(${a} ${x} ${y})` }, g); } mk("circle", { cx: x, cy: y, r: r * .16, fill: k }, g); }
        else { const P = []; for (let i = 0; i < n * 2; i++) { const a = i / (n * 2) * Math.PI * 2, rr = i % 2 ? r * .82 : r; const a1 = a - Math.PI / (n * 2) * .45, a2 = a + Math.PI / (n * 2) * .45; P.push([x + rr * Math.cos(a1), y + rr * Math.sin(a1)], [x + rr * Math.cos(a2), y + rr * Math.sin(a2)]); }
          mk("path", { d: dOf(P, true), fill: c, stroke: k, "stroke-width": 1.5 }, g); mk("circle", { cx: x, cy: y, r: r * .22, fill: "#fff", stroke: k, "stroke-width": 1.5 }, g); }
        const hz = num(s.hiz, 90); if (hz) anim("animateTransform", { attributeName: "transform", type: "rotate", from: `0 ${x} ${y}`, to: `${hz > 0 ? 360 : -360} ${x} ${y}`, dur: (360 / Math.abs(hz)).toFixed(2) + "s" }, g);
        if (s.yazi) text(x, y + r + 16, s.yazi, { boyut: 13, kalin: 1 });
      } else if (/^(lamba|led|isik|ışık)/.test(t)) {
        const e = mk("circle", { cx: num(s.x), cy: num(s.y), r: num(s.r, 10), fill: col(s.renk, "#2ecc71"), stroke: "#1e252c", "stroke-width": 1.5 });
        if (s.yanip_son) anim("animate", { attributeName: "opacity", values: "1;.15;1", dur: num(s.yanip_son, 1) + "s" }, e);
        if (s.yazi) text(num(s.x), num(s.y) + num(s.r, 10) + 14, s.yazi, { boyut: 12 });
      } else if (/^(piston|silindir)/.test(t)) {
        const x = num(s.x), y = num(s.y), w = num(s.w, 120), h = num(s.h, 40), st = num(s.strok, w * .6), dur = num(s.sure, 2) + "s";
        mk("rect", { x, y, width: w, height: h, rx: 4, fill: c, stroke: k, "stroke-width": 2 });
        const rod = mk("g", {}); mk("rect", { x: x + w * .25, y: y + h * .2, width: 10, height: h * .6, fill: "#5d6d7e" }, rod); mk("rect", { x: x + w * .25, y: y + h * .42, width: w * .9, height: h * .16, fill: "#c7ccd3", stroke: k }, rod);
        anim("animateTransform", { attributeName: "transform", type: "translate", values: `0 0;${st} 0;0 0`, dur }, rod);
        if (s.yazi) text(x + w / 2, y + h + 16, s.yazi, { boyut: 13, kalin: 1 });
      } else if (/^(yazi|yazı|text|etiket)/.test(t)) text(num(s.x), num(s.y), s.metin ?? s.yazi ?? "", s);
    }

    // hareketli nesneler: yol (id veya noktalar) boyunca, adet kadar kopya eşit aralıkla
    for (const m of Array.isArray(spec.hareketliler) ? spec.hareketliler : []) {
      if (!m) continue; const P = m.yol != null && paths[String(m.yol)] ? paths[String(m.yol)] : pts(m.noktalar); if (P.length < 2) continue;
      const dur = Math.max(.3, num(m.sure, 4)), n = Math.max(1, Math.min(60, num(m.adet, 1))), d = dOf(P), t = String(m.tip || "top").toLowerCase(), c = col(m.renk, "#e74c3c");
      for (let i = 0; i < n; i++) {
        const g = mk("g", {});
        if (/kutu|parca|parça|koli/.test(t)) { const w = num(m.w, 26), h = num(m.h, 18); mk("rect", { x: -w / 2, y: -h, width: w, height: h, rx: 3, fill: c, stroke: "#1e252c", "stroke-width": 1.5 }, g); }
        else if (/ok|arrow/.test(t)) mk("path", { d: "M-10 -6 L10 0 L-10 6 z", fill: c }, g);
        else { const r = num(m.r, 9); mk("circle", { cx: 0, cy: 0, r, fill: c, stroke: "#1e252c", "stroke-width": 1.2 }, g); mk("circle", { cx: -r * .35, cy: -r * .35, r: r * .3, fill: "#fff", opacity: .6 }, g); }
        if (m.yazi) text(0, -num(m.r, 9) - 10, m.yazi, { boyut: 11, parent: g });
        const am = anim("animateMotion", { path: d, dur: dur + "s", begin: (-(i * dur / n)).toFixed(2) + "s", rotate: /ok|arrow|kutu/.test(t) ? "auto" : null, keyPoints: m.dongu === false ? null : null }, g);
        if (m.dongu === false) { am.setAttribute("repeatCount", "1"); am.setAttribute("fill", "freeze"); }
      }
    }

    // adım açıklamaları: sırayla altta görünür
    const steps = (Array.isArray(spec.adimlar) ? spec.adimlar : []).map(a => typeof a === "string" ? { metin: a } : a).filter(a => a && a.metin);
    if (steps.length) {
      const T = Math.max(steps.length * 1.5, num(spec.adim_sure, 3) * steps.length);
      const bar = mk("rect", { x: 0, y: H - 40, width: W, height: 40, fill: "#1f2933", opacity: .88 });
      steps.forEach((a, i) => {
        const s0 = (a.zaman != null ? num(a.zaman) : i * T / steps.length) / T, s1 = (steps[i + 1]?.zaman != null ? num(steps[i + 1].zaman) / T : (i + 1) / steps.length);
        const tx = text(W / 2, H - 20, a.metin, { boyut: 15, renk: "#ffffff" }); tx.setAttribute("opacity", "0");
        const kt = s0 <= 0 ? `0;${Math.min(1, s1).toFixed(4)}` : `0;${s0.toFixed(4)};${Math.min(1, s1).toFixed(4)}`, vs = s0 <= 0 ? "1;0" : "0;1;0";
        if (s1 >= 1) anim("animate", { attributeName: "opacity", values: s0 <= 0 ? "1" : "0;1", keyTimes: s0 <= 0 ? "0" : `0;${s0.toFixed(4)}`, calcMode: "discrete", dur: T + "s" }, tx);
        else anim("animate", { attributeName: "opacity", values: vs, keyTimes: kt, calcMode: "discrete", dur: T + "s" }, tx);
      });
      bar.setAttribute("data-adim", String(steps.length));
    }
    return { svg, W, H };
  }

  function mount(box, spec) {
    const { svg, W, H } = build(spec);
    at2(svg, { width: "100%", height: "auto", style: "display:block;max-height:80vh" });
    box.textContent = ""; box.append(svg);
    return {
      svg, W, H,
      pause() { svg.pauseAnimations(); }, play() { svg.unpauseAnimations(); }, paused: () => svg.animationsPaused(),
      restart() { svg.setCurrentTime(0); svg.unpauseAnimations(); },
      svgText() { const c = svg.cloneNode(true); c.setAttribute("width", W); c.setAttribute("height", H); c.removeAttribute("style"); return '<?xml version="1.0" encoding="UTF-8"?>\n' + new XMLSerializer().serializeToString(c); },
      htmlText(title) { const t = String(title || "Akış animasyonu").replace(/[<>&]/g, ""); const c = svg.cloneNode(true); c.setAttribute("width", "100%"); c.removeAttribute("height"); c.removeAttribute("style");
        return `<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${t}</title><style>body{margin:0;background:#e9edf1;font-family:Arial,sans-serif}main{max-width:${W}px;margin:24px auto;padding:0 16px}h1{font-size:18px;color:#1f2933}svg{background:#fff;box-shadow:0 2px 10px rgba(0,0,0,.15)}button{font-size:14px;padding:6px 12px;margin:8px 4px 0 0}</style></head><body><main><h1>${t}</h1>${new XMLSerializer().serializeToString(c)}<div><button onclick="document.querySelector('svg').pauseAnimations()">Duraklat</button><button onclick="document.querySelector('svg').unpauseAnimations()">Oynat</button><button onclick="var s=document.querySelector('svg');s.setCurrentTime(0);s.unpauseAnimations()">Baştan</button></div></main></body></html>`; }
    };
  }
  const at2 = (e, o) => { for (const k in o) e.setAttribute(k, String(o[k])); };
  return { build, mount };
})();
