// Piksel Ofis — teknik resim: çizim verisinden (JSON) ölçekli pafta üretir.
// Aynı pafta hem PDF'e (tuval, 300 dpi'a kadar) hem DXF'e (R12, gerçek model koordinatları) aktarılır.
window.Teknik = (() => {
  const PAPER = { A4: [297, 210], A3: [420, 297], A2: [594, 420], A1: [841, 594] };
  const SCALES = [[10, 1], [5, 1], [2, 1], [1, 1], [1, 2], [1, 2.5], [1, 5], [1, 10], [1, 20], [1, 25], [1, 50], [1, 100], [1, 200], [1, 250], [1, 500], [1, 1000], [1, 2000], [1, 5000]];
  const UNIT = { mm: 1, cm: 10, m: 1000 };
  const TB_W = 180, TB_H = 40; // antet (mm, kağıt üzerinde)
  const num = v => { const n = +v; return isFinite(n) ? n : 0; };
  const P = p => Array.isArray(p) && p.length >= 2 ? [num(p[0]), num(p[1])] : null;

  // katman → çizgi stili (kağıt mm)
  function style(name, spec, S) {
    const l = (spec.katmanlar || []).find(k => k && k.ad === name) || {};
    const s = String((l.cizgi || "") + " " + name).toLowerCase();
    if (/olcu|ölçü|dim/.test(s)) return S ? { lw: .25, dash: null, aci: 5, color: "#3d6db3", tcolor: "#222" } : { lw: .25, dash: null, aci: 3 };
    if (/aks|center|eksen|merkez/.test(s)) return { lw: .25, dash: [12, 3, 2, 3], aci: 1 };
    if (/gizli|hidden|dash|kesik/.test(s)) return { lw: .35, dash: [4, 2], aci: 2 };
    if (/yazi|yazı|text/.test(s)) return { lw: .25, dash: null, aci: S ? 7 : 4, color: S ? "#333" : undefined };
    if (/tarama|hatch|ince/.test(s)) return { lw: .18, dash: null, aci: 8 };
    if (/antet|cerceve|çerçeve/.test(s)) return { lw: .35, dash: null, aci: 7 };
    return { lw: .5, dash: null, aci: typeof l.renk === "number" ? l.renk : 7 };
  }

  // çizim verisinin model sınırları
  function extents(ents) {
    let x0 = 1 / 0, y0 = 1 / 0, x1 = -1 / 0, y1 = -1 / 0;
    const g = p => { if (p) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); } };
    for (const e of ents) {
      const t = String(e?.tip || "").toLowerCase(), c = P(e.merkez), r = num(e.r);
      if (c && r) { g([c[0] - r, c[1] - r]); g([c[0] + r, c[1] + r]); }
      if (/olcu|ölçü|dim/.test(t)) { const A = P(e.p1), B = P(e.p2), o = num(e.ofset), y = String(e.yon || "").toLowerCase(); g(A); g(B); if (A && B && o) { const dx = /^(y|dusey|düşey)$/.test(y) ? o : 0, dy = /^(x|yatay)$/.test(y) ? o : 0; g([A[0] + dx, A[1] + dy]); g([B[0] + dx, B[1] + dy]); } continue; }
      [e.p1, e.p2, e.p, e.konum].forEach(q => g(P(q)));
      (e.noktalar || []).forEach(q => g(P(q)));
    }
    return isFinite(x0) ? { x0, y0, x1, y1, w: x1 - x0, h: y1 - y0 } : null;
  }

  // pafta oluştur: tüm çıktılar model biriminde ilkel nesneler
  function sheet(spec, paperPref, stilPref) {
    const S = (stilPref || spec?.stil || "sunum") !== "antet";
    const ents = Array.isArray(spec?.nesneler) ? spec.nesneler : [];
    const ex = extents(ents);
    if (!ex) throw new Error("Çizimde geometri yok");
    const u = UNIT[String(spec.birim || "mm").toLowerCase()] || 1;
    const notes = S ? (Array.isArray(spec.notlar) ? spec.notlar : []).map(String).filter(x => x.trim()).slice(0, 6) : [];
    const lblH = S && ents.some(e => e && e.gorunus) ? 9 : 0, notesH = notes.length ? notes.length * 4.6 + 4 : 0;
    const area = pp => { const [W, H] = PAPER[pp]; return S ? { w: W - 24 - 36, h: H - 24 - 20 - lblH - notesH - 8 } : { w: W - 30 - 20, h: H - 20 - TB_H - 18 }; }; // ölçü/not payı için iç boşluk
    const pick = pp => { const a = area(pp); for (const [n, d] of SCALES) { const k = n / d; if (ex.w * u * k <= a.w && ex.h * u * k <= a.h) return { n, d, k, fill: Math.max(ex.w * u * k / a.w, ex.h * u * k / a.h) }; } const [n, d] = SCALES[SCALES.length - 1]; return { n, d, k: n / d, fill: 1 }; };
    let paper = paperPref && PAPER[paperPref] ? paperPref : null, sc;
    if (paper) sc = pick(paper);
    else if (S) { const k3 = pick("A3").k, target = Math.min(1, k3); paper = pick("A4").k >= target ? "A4" : "A3"; sc = pick(paper); }
    else for (const pp of ["A4", "A3", "A2", "A1"]) { sc = pick(pp); paper = pp; if (sc.fill >= .45) break; }
    const [PW, PH] = PAPER[paper];
    // model → kağıt: kağıt = (model - merkez)*u*k + alan merkezi
    const fx0 = 20, fy0 = 10, fx1 = PW - 10, fy1 = PH - 10;
    const ar = area(paper), acx = S ? 12 + ar.w / 2 + 6 : (fx0 + fx1) / 2, acy = S ? 12 + notesH + lblH + 4 + ar.h / 2 : (fy0 + TB_H + fy1) / 2 + 2;
    const mcx = (ex.x0 + ex.x1) / 2, mcy = (ex.y0 + ex.y1) / 2, m = 1 / (u * sc.k); // kağıt mm → model
    const toM = (px, py) => [(px - acx) * m + mcx, (py - acy) * m + mcy];
    const out = [], L = (a, b, ly) => out.push({ t: "line", a, b, ly });
    const txt = (p, hmm, s, ly, al = "l", rot = 0, b = false) => String(s).trim() && out.push({ t: "text", p, h: hmm * m, s: String(s), ly, al, rot, b });

    // --- çizim nesneleri
    for (const e of ents) {
      const t = String(e?.tip || "").toLowerCase(), ly = String(e.katman || "0");
      if (/^(not|isaret|işaret|leader)$/.test(t)) {
        const a = P(e.p), k = P(e.konum); if (!a || !k || e.metin == null) continue;
        const dl = Math.hypot(a[0] - k[0], a[1] - k[1]) || 1; L(a, k, "OLCU"); arrow(out, a, [(k[0] - a[0]) / dl, (k[1] - a[1]) / dl], m);
        const sd = k[0] >= a[0] ? 1 : -1, k2 = [k[0] + sd * 4 * m, k[1]]; L(k, k2, "OLCU");
        txt([k2[0] + sd * 1 * m, k2[1] - .9 * m], 2.5, e.metin, "OLCU", sd > 0 ? "l" : "r");
        continue;
      }
      if (/^(cizgi|çizgi|line)/.test(t)) { const a = P(e.p1), b = P(e.p2); if (a && b) L(a, b, ly); }
      else if (/poly|dikdortgen|dikdörtgen|rect/.test(t)) {
        let pts = (e.noktalar || []).map(P).filter(Boolean); const a = P(e.p1), b = P(e.p2);
        if (!pts.length && a && b) pts = [a, [b[0], a[1]], b, [a[0], b[1]]];
        if (pts.length > 1) out.push({ t: "pl", pts, closed: e.kapali ?? /dikd|rect/.test(t), ly });
      }
      else if (/daire|circle/.test(t)) { const c = P(e.merkez); if (c && num(e.r) > 0) out.push({ t: "circle", c, r: num(e.r), ly }); }
      else if (/^(yay|arc)/.test(t)) { const c = P(e.merkez); if (c && num(e.r) > 0) out.push({ t: "arc", c, r: num(e.r), a1: num(e.a1 ?? 0), a2: num(e.a2 ?? 90), ly }); }
      else if (/yazi|yazı|text|not/.test(t)) { const p = P(e.p); if (p && e.metin != null) txt(p, num(e.h) || 3.5, e.metin, ly, e.hiza === "orta" ? "c" : "l", num(e.aci)); }
      else if (/^(cap|çap|yaricap|yarıçap|radius|diameter)/.test(t)) {
        const c = P(e.merkez), r = num(e.r); if (!c || !r) continue;
        const dia = /^(cap|çap|diameter)/.test(t), an = num(e.aci ?? 45) * Math.PI / 180, ux = Math.cos(an), uy = Math.sin(an);
        const tip = [c[0] + ux * r, c[1] + uy * r], start = dia ? [c[0] - ux * r, c[1] - uy * r] : c, end = [tip[0] + ux * 8 * m, tip[1] + uy * 8 * m];
        L(start, end, "OLCU"); arrow(out, tip, [-ux, -uy], m); if (dia) arrow(out, start, [ux, uy], m);
        const s = e.metin ?? ((dia ? "Ø" : "R") + fmt(dia ? 2 * r : r));
        txt([end[0] + (ux >= 0 ? 1 : -1) * m, end[1] + 1 * m], 2.5, s, "OLCU", ux >= 0 ? "l" : "r");
      }
      else if (/olcu|ölçü|dim/.test(t)) {
        const A = P(e.p1), B = P(e.p2); if (!A || !B) continue;
        const yon = String(e.yon || "").toLowerCase();
        let d = yon === "x" || yon === "yatay" ? [1, 0] : yon === "y" || yon === "dusey" || yon === "düşey" ? [0, 1] : null;
        if (!d) { const l = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1; d = [(B[0] - A[0]) / l, (B[1] - A[1]) / l]; }
        const n = [-d[1], d[0]], ofs = e.ofset != null ? num(e.ofset) : 10 * m;
        const dot = (p, q) => p[0] * q[0] + p[1] * q[1];
        const val = Math.abs(dot([B[0] - A[0], B[1] - A[1]], d));
        if (val < 1e-9) continue;
        const A2 = [A[0] + n[0] * ofs, A[1] + n[1] * ofs], kB = ofs + dot([A[0] - B[0], A[1] - B[1]], n), B2 = [B[0] + n[0] * kB, B[1] + n[1] * kB];
        const sg = ofs >= 0 ? 1 : -1, ov = 2 * m * sg, gap = 1 * m * sg;
        L([A[0] + n[0] * gap, A[1] + n[1] * gap], [A2[0] + n[0] * ov, A2[1] + n[1] * ov], "OLCU");
        L([B[0] + n[0] * (kB >= 0 ? 1 : -1) * 1 * m, B[1] + n[1] * (kB >= 0 ? 1 : -1) * 1 * m], [B2[0] + n[0] * (kB >= 0 ? 2 : -2) * m, B2[1] + n[1] * (kB >= 0 ? 2 : -2) * m], "OLCU");
        L(A2, B2, "OLCU");
        const dir = [Math.sign(dot([B2[0] - A2[0], B2[1] - A2[1]], d)) * d[0], Math.sign(dot([B2[0] - A2[0], B2[1] - A2[1]], d)) * d[1]];
        arrow(out, A2, dir, m); arrow(out, B2, [-dir[0], -dir[1]], m);
        let ang = Math.atan2(d[1], d[0]) * 180 / Math.PI; if (ang > 90.01 || ang <= -90) ang += 180;
        const ar = ang * Math.PI / 180, up = [-Math.sin(ar), Math.cos(ar)];
        const mid = [(A2[0] + B2[0]) / 2 + up[0] * 1 * m, (A2[1] + B2[1]) / 2 + up[1] * 1 * m];
        txt(mid, 2.5, e.metin ?? fmt(val), "OLCU", "c", ang);
      }
    }

    const a = spec.antet || {}, today = new Date().toLocaleDateString("tr-TR");
    const scs = sc.n >= sc.d ? sc.n / sc.d + ":1" : "1:" + (sc.d / sc.n);
    if (S) {
      // görünüş adları: her görünüşün altında, ortalı
      const groups = new Map(); for (const e of ents) if (e && e.gorunus) { const g = String(e.gorunus); if (!groups.has(g)) groups.set(g, []); groups.get(g).push(e); }
      for (const [g, list] of groups) { const b = extents(list); if (b) txt([(b.x0 + b.x1) / 2, b.y0 - 7 * m], 2.6, g.toLocaleUpperCase("tr"), "YAZI", "c", 0, true); }
      const title = String(a.baslik || spec.baslik || "Teknik resim").toLocaleUpperCase("tr");
      txt(toM(12, PH - 12 - 5), 5, title, "YAZI", "l", 0, false);
      const sub = [a.malzeme, a.kalinlik ? "Sac: " + a.kalinlik : "", a.rev, "Birim: " + String(spec.birim || "mm"), "Görünüşler " + scs].filter(x => String(x || "").trim()).join(" | ");
      txt(toM(12, PH - 12 - 11.5), 2.6, sub, "YAZI");
      txt(toM(PW - 12, PH - 12 - 5), 2.3, [a.firma, a.cizen, a.tarih || today, a.no].filter(x => String(x || "").trim()).join(" · "), "YAZI", "r");
      notes.forEach((n, i) => txt(toM(12, 12 + (notes.length - 1 - i) * 4.6), 2.4, n, "YAZI"));
      return { prims: out, paper, PW, PH, scale: scs, k: sc.k, u, toPaper: (x, y) => [(x - mcx) / m + acx, (y - mcy) / m + acy], m, spec, stil: "sunum" };
    }

    // --- çerçeve ve antet (kağıt koordinatından modele)
    const rect = (x0, y0, x1, y1, ly) => out.push({ t: "pl", pts: [toM(x0, y0), toM(x1, y0), toM(x1, y1), toM(x0, y1)], closed: true, ly });
    out.push({ t: "pl", pts: [toM(fx0, fy0), toM(fx1, fy0), toM(fx1, fy1), toM(fx0, fy1)], closed: true, ly: "CERCEVE", lw: .7 });
    const tx = fx1 - TB_W, ty = fy0;
    rect(tx, ty, fx1, ty + TB_H, "ANTET");
    const hl = (y, x0 = tx, x1 = fx1) => L(toM(x0, y), toM(x1, y), "ANTET"), vl = (x, y0 = ty, y1 = ty + TB_H) => L(toM(x, y0), toM(x, y1), "ANTET");
    vl(tx + 50); vl(tx + 130); [10, 20, 30].forEach(dy => { hl(ty + dy, tx, tx + 50); hl(ty + dy, tx + 130, fx1); }); hl(ty + 10, tx + 50, tx + 130);
    const cell = (x, y, lbl, val) => { txt(toM(x + 1.5, y + 6.2), 1.8, lbl, "ANTET"); txt(toM(x + 1.5, y + 1.8), 3, val || "", "ANTET"); };
    cell(tx, ty + 30, "ÇİZEN", a.cizen); cell(tx, ty + 20, "KONTROL", a.kontrol); cell(tx, ty + 10, "TARİH", a.tarih || today); cell(tx, ty, "MALZEME", a.malzeme);
    txt(toM(tx + 51.5, ty + 36.2), 1.8, "RESİM ADI", "ANTET");
    const title = String(a.baslik || spec.baslik || "TEKNİK RESİM").toLocaleUpperCase("tr");
    txt(toM(tx + 90, ty + 22), title.length > 26 ? 4 : 5, title.slice(0, 40), "ANTET", "c");
    txt(toM(tx + 51.5, ty + 6.2), 1.8, "FİRMA", "ANTET"); txt(toM(tx + 51.5, ty + 1.8), 3, a.firma || "", "ANTET");
    cell(tx + 130, ty + 30, "ÖLÇEK", scs); cell(tx + 130, ty + 20, "BİRİM", String(spec.birim || "mm")); cell(tx + 130, ty + 10, "KAĞIT", paper); cell(tx + 130, ty, "RESİM NO", a.no);
    txt(toM(fx0 + 2, fy0 + 2), 2, "Ölçüler " + String(spec.birim || "mm") + " · Genel tolerans ISO 2768-m", "ANTET");

    return { prims: out, paper, PW, PH, scale: scs, k: sc.k, u, toPaper: (x, y) => [(x - mcx) / m + acx, (y - mcy) / m + acy], m, spec, stil: "antet" };
  }
  function arrow(out, tip, dir, m) {
    const l = 3 * m, w = .5 * m, b = [tip[0] + dir[0] * l, tip[1] + dir[1] * l], n = [-dir[1], dir[0]];
    out.push({ t: "solid", pts: [tip, [b[0] + n[0] * w, b[1] + n[1] * w], [b[0] - n[0] * w, b[1] - n[1] * w]], ly: "OLCU" });
  }
  const fmt = v => { const r = Math.round(v * 100) / 100; return String(r).replace(".", ","); };

  // tuvale çiz (dpi: nokta/inç)
  function render(sh, dpi, canvas) {
    const s = dpi / 25.4, W = Math.round(sh.PW * s), H = Math.round(sh.PH * s);
    const c = canvas || document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, W, H); x.lineCap = "round"; x.lineJoin = "round";
    const tp = p => { const q = sh.toPaper(p[0], p[1]); return [q[0] * s, H - q[1] * s]; };
    for (const p of sh.prims) {
      const st = style(p.ly, sh.spec, sh.stil === "sunum"), lw = (p.lw || st.lw) * s;
      x.strokeStyle = x.fillStyle = st.color || "#111"; x.lineWidth = Math.max(1, lw); x.setLineDash(st.dash ? st.dash.map(v => v * s) : []);
      x.beginPath();
      if (p.t === "line") { x.moveTo(...tp(p.a)); x.lineTo(...tp(p.b)); x.stroke(); }
      else if (p.t === "pl") { p.pts.forEach((q, i) => x[i ? "lineTo" : "moveTo"](...tp(q))); if (p.closed) x.closePath(); x.stroke(); }
      else if (p.t === "circle") { const [cx, cy] = tp(p.c); x.arc(cx, cy, p.r / sh.m * s, 0, Math.PI * 2); x.stroke(); }
      else if (p.t === "arc") { const [cx, cy] = tp(p.c); x.arc(cx, cy, p.r / sh.m * s, -p.a1 * Math.PI / 180, -p.a2 * Math.PI / 180, true); x.stroke(); }
      else if (p.t === "solid") { x.setLineDash([]); p.pts.forEach((q, i) => x[i ? "lineTo" : "moveTo"](...tp(q))); x.closePath(); x.fill(); }
      else if (p.t === "text") {
        const [tx, ty] = tp(p.p), hp = p.h / sh.m * s; x.save(); x.translate(tx, ty); x.rotate(-(p.rot || 0) * Math.PI / 180);
        x.fillStyle = st.tcolor || st.color || "#111"; x.font = `${p.b ? "bold " : ""}${Math.max(6, hp * 1.32)}px Arial, Helvetica, sans-serif`; x.textBaseline = "alphabetic"; x.textAlign = p.al === "c" ? "center" : p.al === "r" ? "right" : "left";
        x.fillText(p.s, 0, 0); x.restore();
      }
    }
    return c;
  }

  // PDF (tek sayfa, kağıt boyutunda, tuval JPEG olarak)
  async function pdf(sh, dpi = 250) {
    const c = render(sh, dpi), wpt = sh.PW / 25.4 * 72, hpt = sh.PH / 25.4 * 72;
    const jpg = await new Promise(ok => c.toBlob(b => b.arrayBuffer().then(a => ok(new Uint8Array(a))), "image/jpeg", .92));
    const enc = new TextEncoder(), chunks = [], offs = []; let len = 0;
    const put = d => { d = typeof d === "string" ? enc.encode(d) : d; chunks.push(d); len += d.length; };
    const obj = (id, body, stream) => { offs[id] = len; put(id + " 0 obj\n" + body + "\n"); if (stream) { put("stream\n"); put(stream); put("\nendstream\n"); } put("endobj\n"); };
    const cs = `q ${wpt.toFixed(2)} 0 0 ${hpt.toFixed(2)} 0 0 cm /Im0 Do Q`;
    put("%PDF-1.4\n");
    obj(1, "<< /Type /Catalog /Pages 2 0 R >>");
    obj(2, "<< /Type /Pages /Kids [3 0 R] /Count 1 >>");
    obj(3, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${wpt.toFixed(2)} ${hpt.toFixed(2)}] /Resources << /XObject << /Im0 5 0 R >> >> /Contents 4 0 R >>`);
    obj(4, `<< /Length ${cs.length} >>`, cs);
    obj(5, `<< /Type /XObject /Subtype /Image /Width ${c.width} /Height ${c.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpg.length} >>`, jpg);
    const xref = len;
    put("xref\n0 6\n0000000000 65535 f \n" + offs.slice(1).map(o => String(o).padStart(10, "0") + " 00000 n \n").join(""));
    put(`trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
    return new Blob(chunks, { type: "application/pdf" });
  }

  // DXF R12 (model koordinatları korunur; çerçeve ve antet ölçeğe göre büyütülmüş olarak eklenir)
  function dxf(sh) {
    const f = v => (Math.round(v * 1e6) / 1e6).toString();
    const t = s => String(s).replace(/[^\x20-\x7e]/g, ch => "\\U+" + ch.codePointAt(0).toString(16).toUpperCase().padStart(4, "0"));
    const ln = s => t(s).replace(/[<>\/\\":;?*|=`]/g, "_");
    const L = []; const E = (...a) => { for (let i = 0; i < a.length; i += 2) L.push(a[i], a[i + 1]); };
    const lays = new Map(); for (const p of sh.prims) if (!lays.has(p.ly)) lays.set(p.ly, style(p.ly, sh.spec, sh.stil === "sunum"));
    let x0 = 1 / 0, y0 = 1 / 0, x1 = -1 / 0, y1 = -1 / 0; const g = q => { x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0]); y1 = Math.max(y1, q[1]); };
    sh.prims.forEach(p => (p.pts || [p.a, p.b, p.c, p.p].filter(Boolean)).forEach(g));
    const units = { mm: 4, cm: 5, m: 6 }[String(sh.spec.birim || "mm").toLowerCase()] ?? 4;
    E(0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1009", 9, "$INSUNITS", 70, units, 9, "$EXTMIN", 10, f(x0), 20, f(y0), 30, 0, 9, "$EXTMAX", 10, f(x1), 20, f(y1), 30, 0,
      9, "$LIMMIN", 10, f(x0), 20, f(y0), 9, "$LIMMAX", 10, f(x1), 20, f(y1), 9, "$LTSCALE", 40, f(sh.m), 9, "$DIMSCALE", 40, f(sh.m), 0, "ENDSEC");
    E(0, "SECTION", 2, "TABLES", 0, "TABLE", 2, "LTYPE", 70, 3,
      0, "LTYPE", 2, "CONTINUOUS", 70, 0, 3, "Solid line", 72, 65, 73, 0, 40, 0,
      0, "LTYPE", 2, "CENTER", 70, 0, 3, "Center ____ _ ____", 72, 65, 73, 4, 40, 20, 49, 12, 49, -3, 49, 2, 49, -3,
      0, "LTYPE", 2, "DASHED", 70, 0, 3, "Dashed __ __", 72, 65, 73, 2, 40, 6, 49, 4, 49, -2, 0, "ENDTAB");
    if (!lays.has("0")) lays.set("0", { aci: 7, dash: null });
    E(0, "TABLE", 2, "LAYER", 70, lays.size);
    for (const [n, st] of lays) E(0, "LAYER", 2, ln(n), 70, 0, 62, st.aci || 7, 6, st.dash ? (st.dash.length > 2 ? "CENTER" : "DASHED") : "CONTINUOUS");
    E(0, "ENDTAB", 0, "TABLE", 2, "STYLE", 70, 1, 0, "STYLE", 2, "STANDARD", 70, 0, 40, 0, 41, 1, 50, 0, 71, 0, 42, 2.5, 3, "txt", 4, "", 0, "ENDTAB", 0, "ENDSEC");
    E(0, "SECTION", 2, "ENTITIES");
    for (const p of sh.prims) {
      const ly = ln(p.ly);
      if (p.t === "line") E(0, "LINE", 8, ly, 10, f(p.a[0]), 20, f(p.a[1]), 30, 0, 11, f(p.b[0]), 21, f(p.b[1]), 31, 0);
      else if (p.t === "pl") { E(0, "POLYLINE", 8, ly, 66, 1, 10, 0, 20, 0, 30, 0, 70, p.closed ? 1 : 0); for (const q of p.pts) E(0, "VERTEX", 8, ly, 10, f(q[0]), 20, f(q[1]), 30, 0); E(0, "SEQEND", 8, ly); }
      else if (p.t === "circle") E(0, "CIRCLE", 8, ly, 10, f(p.c[0]), 20, f(p.c[1]), 30, 0, 40, f(p.r));
      else if (p.t === "arc") E(0, "ARC", 8, ly, 10, f(p.c[0]), 20, f(p.c[1]), 30, 0, 40, f(p.r), 50, f(p.a1), 51, f(p.a2));
      else if (p.t === "solid") { const q = p.pts, d = q[3] || q[2]; E(0, "SOLID", 8, ly, 10, f(q[0][0]), 20, f(q[0][1]), 30, 0, 11, f(q[1][0]), 21, f(q[1][1]), 31, 0, 12, f(q[2][0]), 22, f(q[2][1]), 32, 0, 13, f(d[0]), 23, f(d[1]), 33, 0); }
      else if (p.t === "text") {
        E(0, "TEXT", 8, ly, 10, f(p.p[0]), 20, f(p.p[1]), 30, 0, 40, f(p.h), 1, t(p.s), 50, f(p.rot || 0));
        if (p.al === "c" || p.al === "r") E(72, p.al === "c" ? 1 : 2, 11, f(p.p[0]), 21, f(p.p[1]), 31, 0);
      }
    }
    E(0, "ENDSEC", 0, "EOF");
    let s = ""; for (let i = 0; i < L.length; i += 2) s += String(L[i]).padStart(3, " ") + "\r\n" + L[i + 1] + "\r\n";
    return s;
  }

  // Lazer kesim DXF'i: yalnızca KESIM (kesim hattı, delikler) ve BUKUM (büküm çizgileri) katmanları, 1:1, ölçü/yazı yok
  function laserDxf(spec) {
    const keep = e => /kesim|kesım|bukum|büküm/i.test(String(e?.katman || "")) && !/olcu|ölçü|dim|yazi|yazı|text|not|cap|çap|yaricap|yarıçap/i.test(String(e?.tip || ""));
    const ents = (spec.nesneler || []).filter(keep).map(e => Object.assign({}, e, { katman: /bukum|büküm/i.test(e.katman) ? "BUKUM" : "KESIM" }));
    const lay = [{ ad: "KESIM", renk: 7 }, { ad: "BUKUM", renk: 1, cizgi: "kesik" }];
    return window.Cikti.dxf({ birim: spec.birim || "mm", katmanlar: lay, nesneler: ents });
  }
  return { sheet, render, pdf, dxf, laserDxf, PAPER };
})();
