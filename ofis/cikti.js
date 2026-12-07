// Piksel Ofis — çıktı üretici: Word (.docx), Excel (.xlsx), PDF, DXF (zip içinde), kod (zip).
// Harici kütüphane yok; hepsi tarayıcıda üretilir.
window.Cikti = (() => {
  const enc = new TextEncoder();
  const u8 = s => typeof s === "string" ? enc.encode(s) : s;
  const xe = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "");

  // ---------- ZIP (store, sıkıştırmasız) ----------
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  const crc32 = b => { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
  function zip(files) {
    const parts = [], cen = []; let off = 0;
    const d = new Date(), dt = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate(), tm = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1);
    for (const f of files) {
      const name = u8(f.name), data = u8(f.data), crc = crc32(data);
      const h = new DataView(new ArrayBuffer(30));
      h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true);
      h.setUint16(10, tm, true); h.setUint16(12, dt, true); h.setUint32(14, crc, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true);
      h.setUint16(26, name.length, true); h.setUint16(28, 0, true);
      parts.push(new Uint8Array(h.buffer), name, data);
      const c = new DataView(new ArrayBuffer(46));
      c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, 0, true);
      c.setUint16(12, tm, true); c.setUint16(14, dt, true); c.setUint32(16, crc, true); c.setUint32(20, data.length, true); c.setUint32(24, data.length, true);
      c.setUint16(28, name.length, true); c.setUint32(42, off, true);
      cen.push(new Uint8Array(c.buffer), name);
      off += 30 + name.length + data.length;
    }
    const csize = cen.reduce((n, p) => n + p.length, 0), e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, csize, true); e.setUint32(16, off, true);
    return new Blob([...parts, ...cen, new Uint8Array(e.buffer)]);
  }

  // ---------- Markdown → bloklar ----------
  const isRow = l => /^\s*\|.*\|\s*$/.test(l);
  const cells = l => l.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim());
  function parse(md) {
    const L = String(md).replace(/\r/g, "").split("\n"), out = []; let para = [];
    const flush = () => { if (para.length) { out.push({ t: "p", s: para.join(" ") }); para = []; } };
    for (let i = 0; i < L.length; i++) {
      const l = L[i];
      let m;
      if ((m = l.match(/^\s*```(\w*)/))) { flush(); const lang = m[1], buf = []; i++; while (i < L.length && !/^\s*```/.test(L[i])) buf.push(L[i++]); out.push({ t: "code", lang, s: buf.join("\n") }); continue; }
      if (isRow(l)) { flush(); const rows = []; while (i < L.length && isRow(L[i])) { const c = cells(L[i]); if (!c.every(x => /^:?-{2,}:?$/.test(x))) rows.push(c); i++; } i--; out.push({ t: "table", rows }); continue; }
      if ((m = l.match(/^(#{1,6})\s+(.*)/))) { flush(); out.push({ t: "h", lv: m[1].length, s: m[2] }); continue; }
      if (/^\s*([-*_])\s*\1\s*\1[\s\-*_]*$/.test(l)) { flush(); out.push({ t: "hr" }); continue; }
      if ((m = l.match(/^(\s*)([-*•]|\d+[.)])\s+(.*)/))) { flush(); out.push({ t: "li", num: /\d/.test(m[2]) ? m[2] : null, lv: Math.min(3, Math.floor(m[1].length / 2)), s: m[3] }); continue; }
      if (!l.trim()) { flush(); continue; }
      para.push(l.trim());
    }
    flush(); return out;
  }
  // **kalın** parçaları
  const runs = s => String(s).replace(/`([^`]+)`/g, "$1").replace(/\[([^\]]+)\]\(([^)]+)\)/g, "$1 ($2)").split(/(\*\*[^*]+\*\*)/).filter(Boolean).map(p => /^\*\*.*\*\*$/.test(p) ? { b: 1, s: p.slice(2, -2) } : { s: p.replace(/(^|\W)[*_]([^*_]+)[*_](?=\W|$)/g, "$1$2") });
  const plain = s => runs(s).map(r => r.s).join("");

  // ---------- Word ----------
  const dropTitle = (B, title) => (B[0] && B[0].t === "h" && plain(B[0].s).trim() === String(title).trim()) ? B.slice(1) : B;
  function docx(md, title) {
    const B = dropTitle(parse(md), title);
    const r = (s, o = {}) => runs(s).map(x => `<w:r><w:rPr>${o.font ? `<w:rFonts w:ascii="${o.font}" w:hAnsi="${o.font}" w:cs="${o.font}"/>` : ""}${x.b || o.b ? "<w:b/>" : ""}${o.color ? `<w:color w:val="${o.color}"/>` : ""}${o.sz ? `<w:sz w:val="${o.sz}"/><w:szCs w:val="${o.sz}"/>` : ""}</w:rPr><w:t xml:space="preserve">${xe(x.s)}</w:t></w:r>`).join("");
    const p = (inner, pPr = "") => `<w:p><w:pPr>${pPr}</w:pPr>${inner}</w:p>`;
    const bd = `<w:tblBorders>${["top", "left", "bottom", "right", "insideH", "insideV"].map(k => `<w:${k} w:val="single" w:sz="4" w:color="999999"/>`).join("")}</w:tblBorders>`;
    let body = p(r(title, { b: 1, sz: 36, color: "1F1D42" }), '<w:spacing w:after="120"/>') + p(r(new Date().toLocaleDateString("tr-TR"), { sz: 18, color: "777777" }), '<w:spacing w:after="240"/>');
    for (const b of B) {
      if (b.t === "h") body += p(r(b.s, { b: 1, sz: [0, 32, 28, 24, 22, 22, 22][b.lv], color: "1F4E79" }), '<w:keepNext/><w:spacing w:before="240" w:after="80"/>');
      else if (b.t === "p") body += p(r(b.s), '<w:spacing w:after="120"/>');
      else if (b.t === "li") body += p(r((b.num || "•") + "\t") + r(b.s), `<w:tabs><w:tab w:val="left" w:pos="${560 + b.lv * 360}"/></w:tabs><w:ind w:left="${560 + b.lv * 360}" w:hanging="300"/><w:spacing w:after="60"/>`);
      else if (b.t === "hr") body += p("", '<w:pBdr><w:bottom w:val="single" w:sz="6" w:color="999999"/></w:pBdr>');
      else if (b.t === "code" && /^(cizim|siparis|model3d|excel|akis|hafiza|takvim|grafik|liste)$/.test(b.lang)) continue;
      else if (b.t === "code") body += b.s.split("\n").map(l => p(r(l || " ", { font: "Consolas", sz: 18 }), '<w:shd w:val="clear" w:fill="F2F2F2"/><w:spacing w:after="0"/>')).join("") + p("");
      else if (b.t === "table") {
        const n = Math.max(...b.rows.map(x => x.length));
        body += `<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/>${bd}<w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>${"<w:gridCol/>".repeat(n)}</w:tblGrid>` +
          b.rows.map((row, i) => `<w:tr>${i === 0 ? "<w:trPr><w:tblHeader/></w:trPr>" : ""}${Array.from({ length: n }, (_, j) => `<w:tc><w:tcPr>${i === 0 ? '<w:shd w:val="clear" w:fill="DCE6F1"/>' : ""}</w:tcPr>${p(r(row[j] || "", { b: i === 0, sz: 20 }), '<w:spacing w:after="0"/>')}</w:tc>`).join("")}</w:tr>`).join("") + "</w:tbl>" + p("");
      }
    }
    const doc = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>${body}<w:sectPr><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>`;
    const styles = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="tr-TR"/></w:rPr></w:rPrDefault></w:docDefaults></w:styles>`;
    return zip([
      { name: "[Content_Types].xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>` },
      { name: "_rels/.rels", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>` },
      { name: "word/_rels/document.xml.rels", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>` },
      { name: "word/document.xml", data: doc },
      { name: "word/footer1.xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:pBdr><w:top w:val="single" w:sz="4" w:color="999999"/></w:pBdr><w:tabs><w:tab w:val="right" w:pos="9638"/></w:tabs></w:pPr><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:t xml:space="preserve">${xe(String(title).slice(0, 90))}</w:t></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:tab/><w:t xml:space="preserve">Sayfa </w:t></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:t>1</w:t></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:t xml:space="preserve"> / </w:t></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:instrText xml:space="preserve"> NUMPAGES </w:instrText></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:t>1</w:t></w:r><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="777777"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>` },
      { name: "word/styles.xml", data: styles }
    ]);
  }

  // ---------- Excel ----------
  const tablesOf = md => parse(md).filter(b => b.t === "table" && b.rows.length > 1);
  const num = v => { const s = String(v).trim().replace(/\s?(TL|₺|USD|EUR|\$|€|%|adet|m|mm|kg)$/i, ""); if (/^-?\d{1,3}(\.\d{3})+(,\d+)?$/.test(s)) return +s.replace(/\./g, "").replace(",", "."); if (/^-?\d+(,\d+)?$/.test(s)) return +s.replace(",", "."); if (/^-?\d+\.\d+$/.test(s)) return +s; return null; };
  const colName = i => { let s = ""; i++; while (i) { const m = (i - 1) % 26; s = String.fromCharCode(65 + m) + s; i = Math.floor((i - 1) / 26); } return s; };
  function xlsx(sheets) {
    const used = new Set();
    sheets = sheets.map((sh, i) => { let n = String(sh.ad || "Sayfa" + (i + 1)).replace(/[\[\]:*?\/\\]/g, " ").slice(0, 31).trim() || "Sayfa" + (i + 1); while (used.has(n.toLowerCase())) n = n.slice(0, 28) + "_" + i; used.add(n.toLowerCase()); return { ad: n, rows: sh.satirlar || [], h: sh.baslik | 0 }; });
    const sheetXml = sh => {
      const n = Math.max(1, ...sh.rows.map(r => r.length)), w = Array.from({ length: n }, (_, j) => Math.min(60, Math.max(8, ...sh.rows.map(r => String(r[j] ?? "").length + 2))));
      const H = sh.h, st = (i, j) => i === H ? ' s="1"' : i < H && (j === 0 || i === 0) ? ' s="2"' : "";
      return `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="${H + 1}" topLeftCell="A${H + 2}" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>${w.map((x, j) => `<col min="${j + 1}" max="${j + 1}" width="${x}" customWidth="1"/>`).join("")}</cols><sheetData>` +
        sh.rows.map((r, i) => `<row r="${i + 1}">${r.map((v, j) => { const ref = colName(j) + (i + 1), nv = i > H ? (typeof v === "number" ? v : num(plain(v ?? ""))) : null; return nv !== null && isFinite(nv) ? `<c r="${ref}"${st(i, j)}><v>${nv}</v></c>` : `<c r="${ref}" t="inlineStr"${st(i, j)}><is><t xml:space="preserve">${xe(plain(v ?? ""))}</t></is></c>`; }).join("")}</row>`).join("") +
        `</sheetData>${sh.rows.length > H + 1 ? `<autoFilter ref="A${H + 1}:${colName(n - 1)}${sh.rows.length}"/>` : ""}</worksheet>`;
    };
    const files = [
      { name: "[Content_Types].xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>${sheets.map((_, i) => `<Override PartName="/xl/worksheets/sheet${i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`).join("")}</Types>` },
      { name: "_rels/.rels", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>` },
      { name: "xl/workbook.xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>${sheets.map((s, i) => `<sheet name="${xe(s.ad)}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join("")}</sheets>${sheets.map((s, i) => s.rows.length > s.h + 1 ? `<definedNames><definedName name="_xlnm._FilterDatabase" localSheetId="${i}" hidden="1">'${xe(s.ad.replace(/'/g, "''"))}'!$A$${s.h + 1}:$${colName(Math.max(1, ...s.rows.map(r => r.length)) - 1)}$${s.rows.length}</definedName></definedNames>` : "").join("").replace(/<\/definedNames><definedNames>/g, "")}</workbook>` },
      { name: "xl/_rels/workbook.xml.rels", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${sheets.map((_, i) => `<Relationship Id="rId${i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet${i + 1}.xml"/>`).join("")}<Relationship Id="rId${sheets.length + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>` },
      { name: "xl/styles.xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFDCE6F1"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="3"><xf xfId="0"/><xf xfId="0" fontId="1" fillId="2" applyFont="1" applyFill="1"/><xf xfId="0" fontId="1" applyFont="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>` },
      ...sheets.map((s, i) => ({ name: `xl/worksheets/sheet${i + 1}.xml`, data: sheetXml(s) }))
    ];
    return zip(files);
  }

  // ---------- PDF (sayfalar tuvalde çizilir, JPEG olarak gömülür; Türkçe karakterler korunur) ----------
  async function pdf(md, title, opts = {}) {
    const B = dropTitle(parse(md), title), PW = 1240, PH = 1754, M = 100, CW = PW - 2 * M, pages = [];
    let c, x, y;
    const SANS = "Arial, Helvetica, sans-serif", MONO = "Consolas, 'Courier New', monospace";
    const newPage = () => { c = document.createElement("canvas"); c.width = PW; c.height = PH; x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, PW, PH); x.textBaseline = "top"; pages.push(c); y = M; };
    const need = h => { if (y + h > PH - M) newPage(); };
    const font = (sz, b, mono) => { x.font = `${b ? "bold " : ""}${sz}px ${mono ? MONO : SANS}`; };
    // satırlara böl (kalın parçalarla)
    const wrap = (s, sz, maxW, bAll) => {
      const words = []; for (const r of runs(s)) for (const w of r.s.split(/(\s+)/)) if (w) words.push({ w, b: r.b || bAll });
      const lines = [[]]; let lw = 0;
      for (const t of words) { font(sz, t.b); const ww = x.measureText(t.w).width; if (lw + ww > maxW && lines[lines.length - 1].length && t.w.trim()) { lines.push([]); lw = 0; } if (!lines[lines.length - 1].length && !t.w.trim()) continue; lines[lines.length - 1].push(t); lw += ww; }
      return lines;
    };
    const drawLines = (lines, sz, x0, lh, color = "#1a1a1a") => { for (const ln of lines) { need(lh); let xx = x0; for (const t of ln) { font(sz, t.b); x.fillStyle = color; x.fillText(t.w, xx, y); xx += x.measureText(t.w).width; } y += lh; } };
    newPage();
    font(44, 1); x.fillStyle = "#1F1D42"; drawLines(wrap(title, 44, CW, 1), 44, M, 54, "#1F1D42");
    font(22); x.fillStyle = "#777"; x.fillText(new Date().toLocaleDateString("tr-TR") + " · Piksel Ofis", M, y + 4); y += 44;
    x.fillStyle = "#1F4E79"; x.fillRect(M, y, CW, 3); y += 28;
    for (const b of B) {
      if (b.t === "h") { const sz = [0, 36, 31, 27, 25, 25, 25][b.lv]; y += 14; need(sz * 2.4); drawLines(wrap(b.s, sz, CW, 1), sz, M, sz * 1.3, "#1F4E79"); y += 8; }
      else if (b.t === "p") { drawLines(wrap(b.s, 24, CW), 24, M, 34); y += 14; }
      else if (b.t === "li") { const ind = M + 30 + b.lv * 30; need(34); font(24, !!b.num); x.fillStyle = "#1a1a1a"; x.fillText(b.num || "•", ind - 26, y); drawLines(wrap(b.s, 24, CW - (ind - M) - 10), 24, ind + 8, 34); y += 4; }
      else if (b.t === "hr") { need(20); x.fillStyle = "#bbb"; x.fillRect(M, y + 8, CW, 2); y += 24; }
      else if (b.t === "code" && /^(cizim|siparis|model3d|excel|akis|hafiza|takvim|grafik|liste)$/.test(b.lang)) continue;
      else if (b.t === "code") {
        font(19, 0, 1); const lines = []; for (const raw of b.s.split("\n")) { let l = raw.replace(/\t/g, "  "); while (x.measureText(l).width > CW - 30) { let k = l.length; while (k > 1 && x.measureText(l.slice(0, k)).width > CW - 30) k--; lines.push(l.slice(0, k)); l = l.slice(k); } lines.push(l); }
        y += 4; for (const l of lines) { need(26); x.fillStyle = "#f2f2f2"; x.fillRect(M, y, CW, 26); font(19, 0, 1); x.fillStyle = "#222"; x.fillText(l, M + 15, y + 3); y += 26; } y += 18;
      } else if (b.t === "table") {
        const n = Math.max(...b.rows.map(r => r.length)), sz = n > 6 ? 17 : 20, lh = sz * 1.35, pad = 8;
        font(sz); const want = Array.from({ length: n }, (_, j) => Math.max(...b.rows.map((r, i) => { font(sz, !i); return x.measureText(plain(r[j] || "")).width; })) + 2 * pad);
        const minW = Array.from({ length: n }, (_, j) => Math.min(CW / 3, Math.max(40, ...b.rows.map((r, i) => { font(sz, !i); return Math.max(0, ...plain(r[j] || "").split(/\s+/).map(w => x.measureText(w).width)); })) + 2 * pad));
        const minT = minW.reduce((a, v) => a + v, 0), extra = want.map((v, j) => Math.max(0, v - minW[j])), exT = extra.reduce((a, v) => a + v, 0) || 1;
        const ws = minT >= CW ? minW.map(v => v * CW / minT) : minW.map((v, j) => v + extra[j] / exT * Math.min(CW - minT, exT));
        const norm = CW / ws.reduce((a, v) => a + v, 0); for (let j = 0; j < n; j++) ws[j] *= norm;
        const drawRow = (r, head) => {
          const wr = ws.map((w, j) => wrap(r[j] || "", sz, w - 2 * pad, head)), h = Math.max(1, ...wr.map(l => l.length)) * lh + 2 * pad;
          need(h); let xx = M;
          if (head) { x.fillStyle = "#DCE6F1"; x.fillRect(M, y, CW, h); }
          for (let j = 0; j < n; j++) { let yy = y + pad; for (const ln of wr[j]) { let tx = xx + pad; for (const t of ln) { font(sz, t.b); x.fillStyle = "#1a1a1a"; x.fillText(t.w, tx, yy); tx += x.measureText(t.w).width; } yy += lh; } x.strokeStyle = "#999"; x.lineWidth = 1; x.strokeRect(xx + .5, y + .5, ws[j], h); xx += ws[j]; }
          y += h;
        };
        b.rows.forEach((r, i) => { if (i && y + lh * 2 + 16 > PH - M) { newPage(); drawRow(b.rows[0], 1); } drawRow(r, !i); });
        y += 20;
      }
    }
    const lead = (opts.lead || []).filter(l => l && l.canvas), tot = lead.length + pages.length;
    pages.forEach((p, i) => { const g = p.getContext("2d"); g.font = "18px " + SANS; g.fillStyle = "#999"; g.textBaseline = "alphabetic"; g.fillText((lead.length + i + 1) + " / " + tot, PW - M - 60, PH - 50); });
    const all = [...lead.map(l => ({ c: l.canvas, wpt: l.wmm / 25.4 * 72, hpt: l.hmm / 25.4 * 72 })), ...pages.map(c => ({ c, wpt: 595.28, hpt: 841.89 }))];
    // PDF birleştir
    const jpgs = await Promise.all(all.map(p => new Promise(ok => p.c.toBlob(b => b.arrayBuffer().then(a => ok(new Uint8Array(a))), "image/jpeg", .9))));
    const chunks = [], offs = []; let len = 0;
    const put = d => { d = u8(d); chunks.push(d); len += d.length; };
    put("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
    const obj = (id, body, stream) => { offs[id] = len; put(id + " 0 obj\n" + body + "\n"); if (stream) { put("stream\n"); put(stream); put("\nendstream\n"); } put("endobj\n"); };
    const np = all.length, kids = [];
    for (let i = 0; i < np; i++) kids.push((3 + i * 3) + " 0 R");
    obj(1, "<< /Type /Catalog /Pages 2 0 R >>");
    obj(2, `<< /Type /Pages /Kids [${kids.join(" ")}] /Count ${np} >>`);
    for (let i = 0; i < np; i++) {
      const pg = all[i], W = pg.wpt.toFixed(2), Hh = pg.hpt.toFixed(2), pid = 3 + i * 3, cid = pid + 1, iid = pid + 2, cs = `q ${W} 0 0 ${Hh} 0 0 cm /Im0 Do Q`;
      obj(pid, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${W} ${Hh}] /Resources << /XObject << /Im0 ${iid} 0 R >> >> /Contents ${cid} 0 R >>`);
      obj(cid, `<< /Length ${cs.length} >>`, cs);
      obj(iid, `<< /Type /XObject /Subtype /Image /Width ${pg.c.width} /Height ${pg.c.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpgs[i].length} >>`, jpgs[i]);
    }
    const n = 3 + np * 3, xref = len;
    put(`xref\n0 ${n}\n0000000000 65535 f \n` + offs.slice(1).map(o => String(o).padStart(10, "0") + " 00000 n \n").join(""));
    put(`trailer\n<< /Size ${n} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
    return new Blob(chunks, { type: "application/pdf" });
  }

  // ---------- DXF (R12 / AC1009) ----------
  const ACI = { beyaz: 7, siyah: 7, kirmizi: 1, "kırmızı": 1, sari: 2, "sarı": 2, yesil: 3, "yeşil": 3, cyan: 4, camgobegi: 4, mavi: 5, magenta: 6, mor: 6, gri: 8, turuncu: 30, kahverengi: 34 };
  const dtext = s => String(s).replace(/[^\x20-\x7e]/g, ch => "\\U+" + ch.codePointAt(0).toString(16).toUpperCase().padStart(4, "0"));
  const f = v => (Math.round((+v || 0) * 1e6) / 1e6).toString();
  function dxf(spec) {
    const ents = Array.isArray(spec?.nesneler) ? spec.nesneler : [], lay = new Map();
    for (const l of spec?.katmanlar || []) if (l && l.ad) lay.set(String(l.ad), { c: typeof l.renk === "number" ? l.renk : ACI[String(l.renk || "").toLowerCase()] || 7, lt: /center|aks/i.test(l.cizgi || l.ad) ? "CENTER" : /dash|kesik|gizli/i.test(l.cizgi || "") ? "DASHED" : "CONTINUOUS" });
    const L = [], P = (...a) => { for (let i = 0; i < a.length; i += 2) L.push(a[i], a[i + 1]); };
    let x0 = 1 / 0, y0 = 1 / 0, x1 = -1 / 0, y1 = -1 / 0; const grow = p => { if (Array.isArray(p) && isFinite(+p[0]) && isFinite(+p[1])) { x0 = Math.min(x0, +p[0]); y0 = Math.min(y0, +p[1]); x1 = Math.max(x1, +p[0]); y1 = Math.max(y1, +p[1]); } };
    const body = [], E = (...a) => body.push(...a);
    const layerOf = e => { const n = String(e.katman || "0"); if (!lay.has(n)) lay.set(n, { c: 7, lt: "CONTINUOUS" }); return n; };
    let count = 0;
    for (const e of ents) {
      const t = String(e?.tip || "").toLowerCase(), ly = layerOf(e);
      if (/cizgi|çizgi|line/.test(t) && e.p1 && e.p2) { E(0, "LINE", 8, ly, 10, f(e.p1[0]), 20, f(e.p1[1]), 30, 0, 11, f(e.p2[0]), 21, f(e.p2[1]), 31, 0); grow(e.p1); grow(e.p2); count++; }
      else if (/poly|dikdortgen|dikdörtgen|rect/.test(t)) {
        let pts = e.noktalar; if (!pts && e.p1 && e.p2) pts = [[e.p1[0], e.p1[1]], [e.p2[0], e.p1[1]], [e.p2[0], e.p2[1]], [e.p1[0], e.p2[1]]];
        if (Array.isArray(pts) && pts.length > 1) { const closed = e.kapali ?? /dikd|rect/.test(t); E(0, "POLYLINE", 8, ly, 66, 1, 10, 0, 20, 0, 30, 0, 70, closed ? 1 : 0); for (const p of pts) { E(0, "VERTEX", 8, ly, 10, f(p[0]), 20, f(p[1]), 30, 0); grow(p); } E(0, "SEQEND", 8, ly); count++; }
      }
      else if (/daire|circle/.test(t) && e.merkez && e.r) { E(0, "CIRCLE", 8, ly, 10, f(e.merkez[0]), 20, f(e.merkez[1]), 30, 0, 40, f(e.r)); grow([e.merkez[0] - e.r, e.merkez[1] - e.r]); grow([+e.merkez[0] + +e.r, +e.merkez[1] + +e.r]); count++; }
      else if (/yay|arc/.test(t) && e.merkez && e.r) { E(0, "ARC", 8, ly, 10, f(e.merkez[0]), 20, f(e.merkez[1]), 30, 0, 40, f(e.r), 50, f(e.a1 ?? 0), 51, f(e.a2 ?? 90)); grow([e.merkez[0] - e.r, e.merkez[1] - e.r]); grow([+e.merkez[0] + +e.r, +e.merkez[1] + +e.r]); count++; }
      else if (/yazi|yazı|text/.test(t) && e.p && e.metin != null) { E(0, "TEXT", 8, ly, 10, f(e.p[0]), 20, f(e.p[1]), 30, 0, 40, f(e.h || 250), 1, dtext(e.metin), 50, f(e.aci || 0)); grow(e.p); count++; }
      else if (/olcu|ölçü|dim/.test(t) && e.p1 && e.p2) {
        // ölçü: çizgi + uç işaretleri + yazı (patlatılmış ölçü)
        const [ax, ay] = e.p1.map(Number), [bx, by] = e.p2.map(Number), o = +(e.ofset ?? 500), dx = bx - ax, dy = by - ay, d = Math.hypot(dx, dy) || 1, nx = -dy / d, ny = dx / d;
        const A = [ax + nx * o, ay + ny * o], Bp = [bx + nx * o, by + ny * o], h = +(e.h || Math.max(100, d / 40)), tk = h * .6;
        E(0, "LINE", 8, ly, 10, f(ax), 20, f(ay), 30, 0, 11, f(A[0] + nx * tk), 21, f(A[1] + ny * tk), 31, 0);
        E(0, "LINE", 8, ly, 10, f(bx), 20, f(by), 30, 0, 11, f(Bp[0] + nx * tk), 21, f(Bp[1] + ny * tk), 31, 0);
        E(0, "LINE", 8, ly, 10, f(A[0]), 20, f(A[1]), 30, 0, 11, f(Bp[0]), 21, f(Bp[1]), 31, 0);
        for (const q of [A, Bp]) E(0, "LINE", 8, ly, 10, f(q[0] - (dx / d - nx) * tk / 1.4), 20, f(q[1] - (dy / d - ny) * tk / 1.4), 30, 0, 11, f(q[0] + (dx / d - nx) * tk / 1.4), 21, f(q[1] + (dy / d - ny) * tk / 1.4), 31, 0);
        const ang = Math.atan2(dy, dx) * 180 / Math.PI, a2 = ang > 90 || ang < -90 ? ang + 180 : ang, mx = (A[0] + Bp[0]) / 2 + nx * h * .4, my = (A[1] + Bp[1]) / 2 + ny * h * .4;
        E(0, "TEXT", 8, ly, 10, f(mx), 20, f(my), 30, 0, 40, f(h), 1, dtext(e.metin ?? (Math.round(d * 100) / 100).toString()), 50, f(a2), 72, 1, 11, f(mx), 21, f(my), 31, 0);
        grow(e.p1); grow(e.p2); grow(A); grow(Bp); count++;
      }
    }
    if (!isFinite(x0)) { x0 = y0 = 0; x1 = y1 = 1000; }
    const units = { mm: 4, cm: 5, m: 6, "inç": 1, inch: 1 }[String(spec?.birim || "mm").toLowerCase()] ?? 4;
    P(0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1009", 9, "$INSUNITS", 70, units, 9, "$EXTMIN", 10, f(x0), 20, f(y0), 30, 0, 9, "$EXTMAX", 10, f(x1), 20, f(y1), 30, 0, 9, "$LIMMIN", 10, f(x0), 20, f(y0), 9, "$LIMMAX", 10, f(x1), 20, f(y1), 9, "$LTSCALE", 40, f(Math.max(1, Math.max(x1 - x0, y1 - y0) / 400)), 0, "ENDSEC");
    P(0, "SECTION", 2, "TABLES");
    P(0, "TABLE", 2, "LTYPE", 70, 3,
      0, "LTYPE", 2, "CONTINUOUS", 70, 0, 3, "Solid line", 72, 65, 73, 0, 40, 0,
      0, "LTYPE", 2, "CENTER", 70, 0, 3, "Center ____ _ ____", 72, 65, 73, 4, 40, 2, 49, 1.25, 49, -0.25, 49, 0.25, 49, -0.25,
      0, "LTYPE", 2, "DASHED", 70, 0, 3, "Dashed __ __", 72, 65, 73, 2, 40, 0.75, 49, 0.5, 49, -0.25, 0, "ENDTAB");
    if (!lay.has("0")) lay.set("0", { c: 7, lt: "CONTINUOUS" });
    P(0, "TABLE", 2, "LAYER", 70, lay.size); for (const [n, v] of lay) P(0, "LAYER", 2, dtext(n).replace(/[<>\/\\":;?*|=`]/g, "_"), 70, 0, 62, v.c, 6, v.lt); P(0, "ENDTAB");
    P(0, "TABLE", 2, "STYLE", 70, 1, 0, "STYLE", 2, "STANDARD", 70, 0, 40, 0, 41, 1, 50, 0, 71, 0, 42, 2.5, 3, "txt", 4, "", 0, "ENDTAB");
    P(0, "ENDSEC", 0, "SECTION", 2, "ENTITIES");
    // katman adlarını tablo ile aynı biçime getir
    for (let i = 0; i < body.length; i += 2) if (body[i] === 8) body[i + 1] = dtext(body[i + 1]).replace(/[<>\/\\":;?*|=`]/g, "_");
    L.push(...body); P(0, "ENDSEC", 0, "EOF");
    let out = ""; for (let i = 0; i < L.length; i += 2) out += String(L[i]).padStart(3, " ") + "\r\n" + L[i + 1] + "\r\n";
    return { text: out, count };
  }

  // ---------- Excel FORM (başlık, bilgi alanları, biçimli tablolar, açılır listeler, notlar, imza) ----------
  // kitap: {sayfalar:[{ad, baslik, altbaslik, bilgiler:[[etiket,deger],...], tablolar:[{baslik, basliklar:[], satirlar:[[]], genislik:[], liste:{"Sütun adı":["Evet","Hayır"]}, bos_satir:n, toplam:["Sütun adı"]}], notlar:[], imza:["Hazırlayan","Onaylayan"]}]}
  function xlsxForm(book) {
    const sheetsIn = (Array.isArray(book?.sayfalar) ? book.sayfalar : []).filter(Boolean);
    if (!sheetsIn.length) throw new Error("Excel verisi boş");
    const used = new Set(), STY = { title: 6, sub: 12, hdr: 1, lbl: 2, val: 3, cell: 4, cellc: 5, sec: 7, note: 8, sigl: 9, sigb: 10, num: 11, tot: 13, totn: 14 };
    const cellStr = v => v == null ? "" : typeof v === "object" ? JSON.stringify(v) : String(v);
    const sheets = sheetsIn.map((sh, si) => {
      let name = String(sh.ad || sh.baslik || "Sayfa" + (si + 1)).replace(/[\[\]:*?\/\\]/g, " ").slice(0, 31).trim() || "Sayfa" + (si + 1);
      while (used.has(name.toLowerCase())) name = name.slice(0, 27) + " " + (si + 1); used.add(name.toLowerCase());
      const tabs = (Array.isArray(sh.tablolar) ? sh.tablolar : sh.tablo ? [sh.tablo] : []).filter(t => t && Array.isArray(t.basliklar) && t.basliklar.length);
      const info = (Array.isArray(sh.bilgiler) ? sh.bilgiler : []).filter(x => Array.isArray(x) && x.length);
      let nc = Math.max(4, ...tabs.map(t => t.basliklar.length));
      // sütun genişlikleri
      const w = Array.from({ length: nc }, () => 0);
      const t0 = tabs[0];
      for (let j = 0; j < nc; j++) {
        const given = t0 && Array.isArray(t0.genislik) ? +t0.genislik[j] : 0;
        if (given > 0) { w[j] = Math.min(80, Math.max(4, given)); continue; }
        let mx = 6; for (const t of tabs) { mx = Math.max(mx, cellStr(t.basliklar[j]).length + 2); for (const rr of t.satirlar || []) mx = Math.max(mx, Math.min(50, cellStr(rr?.[j]).length + 2)); }
        w[j] = Math.min(50, mx);
      }
      if (!tabs.length) { w[0] = Math.max(w[0], 22); for (let j = 1; j < nc; j++) w[j] = Math.max(w[j], 18); }
      if (info.length) { w[0] = Math.max(w[0], 12); const h2 = Math.floor(nc / 2); if (nc >= 6) w[h2] = Math.max(w[h2], 12); }
      const rows = [], merges = [], dv = [];
      let R = 0;
      const span = (c0, c1) => w.slice(c0, c1 + 1).reduce((a, v) => a + v, 0);
      const lines = (txt, chars) => String(txt).split("\n").reduce((n, l) => n + Math.max(1, Math.ceil(l.length / Math.max(4, chars * 1.05))), 0);
      const add = (cells, ht) => { R++; rows.push({ r: R, cells, ht }); return R; };
      const merge = (r0, c0, r1, c1) => { if (c1 > c0 || r1 > r0) merges.push(colName(c0) + r0 + ":" + colName(c1) + r1); };
      const full = (text, st, ht) => { const r0 = add([{ c: 0, v: text, s: st }, ...Array.from({ length: nc - 1 }, (_, k) => ({ c: k + 1, v: "", s: st === STY.sec ? STY.sec : st === STY.note ? 0 : 0 }))], ht); merge(r0, 0, r0, nc - 1); return r0; };
      if (sh.baslik) full(String(sh.baslik), STY.title, 26);
      if (sh.altbaslik) full(String(sh.altbaslik), STY.sub, 16);
      if (sh.baslik || sh.altbaslik) add([], 8);
      // bilgi alanları: sütun sayısı yeterliyse satır başına iki çift
      if (info.length) {
        const two = nc >= 6, half = Math.floor(nc / 2);
        for (let i = 0; i < info.length; i += two ? 2 : 1) {
          const cells = [], pairs = two ? [[info[i], 0, half - 1], [info[i + 1], half, nc - 1]] : [[info[i], 0, nc - 1]];
          let ht = 18;
          const lblEnd = (a, b) => { let e = a; while (e < b - 1 && span(a, e) < 10 && span(a, e + 1) <= 26) e++; return e; };
          for (const [pr, a, b] of pairs) {
            if (!pr) { for (let c = a; c <= b; c++) cells.push({ c, v: "", s: 0 }); continue; }
            const le = lblEnd(a, b);
            for (let c = a; c <= le; c++) cells.push({ c, v: c === a ? cellStr(pr[0]) : "", s: STY.lbl });
            for (let c = le + 1; c <= b; c++) cells.push({ c, v: c === le + 1 ? cellStr(pr[1]) : "", s: STY.val });
            ht = Math.max(ht, lines(cellStr(pr[1]), span(le + 1, b)) * 15 + 4, lines(cellStr(pr[0]), span(a, le)) * 15 + 4);
          }
          const r0 = add(cells, ht);
          for (const [pr, a, b] of pairs) if (pr) { const le = lblEnd(a, b); if (le > a) merge(r0, a, r0, le); if (b > le + 1) merge(r0, le + 1, r0, b); }
        }
        add([], 8);
      }
      // tablolar
      for (const t of tabs) {
        const hn = t.basliklar.length;
        if (t.baslik) full(String(t.baslik), STY.sec, 20);
        const hr = add(t.basliklar.map((h, c) => ({ c, v: cellStr(h), s: STY.hdr })).concat(Array.from({ length: nc - hn }, (_, k) => ({ c: hn + k, v: "", s: STY.hdr }))), Math.max(20, Math.max(...t.basliklar.map((h, c) => lines(cellStr(h), w[c]))) * 15 + 4));
        if (nc > hn) merge(hr, hn - 1, hr, nc - 1);
        const data = (Array.isArray(t.satirlar) ? t.satirlar : []).map(x => Array.isArray(x) ? x : [x]);
        const blanks = Math.min(200, Math.max(0, +t.bos_satir || 0));
        const r1 = R + 1;
        for (const row of [...data, ...Array.from({ length: blanks }, () => [])]) {
          let ht = 18; const cells = [];
          for (let c = 0; c < nc; c++) {
            const raw = c < hn ? row[c] : "", v = raw == null ? "" : raw, isN = typeof v === "number" || (c < hn && /^-?\d+([.,]\d+)?$/.test(String(v).trim()) && String(v).trim().length < 12);
            const last = c === hn - 1 && nc > hn, txt = cellStr(v);
            cells.push({ c, v: isN && txt !== "" ? Number(String(v).replace(",", ".")) : txt, s: isN ? (w[c] <= 12 ? STY.cellc : STY.num) : txt.length <= 3 ? STY.cellc : STY.cell });
            if (c < hn) ht = Math.max(ht, lines(txt, last ? span(c, nc - 1) : w[c]) * 15 + 4);
          }
          const rr = add(cells, ht); if (nc > hn) merge(rr, hn - 1, rr, nc - 1);
        }
        const r2 = R;
        if (t.liste && typeof t.liste === "object" && r2 >= r1) for (const [col, opts] of Object.entries(t.liste)) {
          const j = t.basliklar.findIndex(h => String(h).toLocaleLowerCase("tr") === String(col).toLocaleLowerCase("tr")); if (j < 0 || !Array.isArray(opts) || !opts.length) continue;
          const f = opts.map(o => String(o).replace(/[",]/g, " ")).join(",").slice(0, 250);
          dv.push(`<dataValidation type="list" allowBlank="1" showErrorMessage="0" sqref="${colName(j)}${r1}:${colName(j)}${r2}"><formula1>"${xe(f)}"</formula1></dataValidation>`);
        }
        if (Array.isArray(t.toplam) && t.toplam.length && r2 >= r1) {
          const cells = [{ c: 0, v: "TOPLAM", s: STY.tot }];
          for (let c = 1; c < nc; c++) { const want = c < hn && t.toplam.some(n => String(n).toLocaleLowerCase("tr") === String(t.basliklar[c]).toLocaleLowerCase("tr")); cells.push({ c, f: want ? `SUM(${colName(c)}${r1}:${colName(c)}${r2})` : null, v: "", s: want ? STY.totn : STY.tot }); }
          add(cells, 18);
        }
        add([], 10);
      }
      // notlar
      const notes = (Array.isArray(sh.notlar) ? sh.notlar : []).map(cellStr).filter(x => x.trim());
      if (notes.length) { full("NOTLAR", STY.sec, 18); for (const n of notes) { const rr = full(n, STY.note, lines(n, span(0, nc - 1)) * 15 + 4); } add([], 10); }
      // imza kutuları
      const sig = (Array.isArray(sh.imza) ? sh.imza : []).map(cellStr).filter(Boolean).slice(0, Math.min(4, nc));
      if (sig.length) {
        const k = sig.length, per = Math.floor(nc / k), groups = sig.map((_, i) => [i * per, i === k - 1 ? nc - 1 : (i + 1) * per - 1]);
        const lr = add(groups.flatMap(([a, b], i) => Array.from({ length: b - a + 1 }, (_, q) => ({ c: a + q, v: q ? "" : sig[i], s: STY.sigl }))), 18);
        const br = add(groups.flatMap(([a, b]) => Array.from({ length: b - a + 1 }, (_, q) => ({ c: a + q, v: q ? "" : "Ad Soyad:\nTarih:\nİmza:", s: STY.sigb }))), 62);
        for (const [a, b] of groups) if (b > a) { merge(lr, a, lr, b); merge(br, a, br, b); }
      }
      const totalW = w.reduce((a, v) => a + v, 0);
      return { name, nc, w, rows, merges, dv, land: totalW > 95, title: String(sh.baslik || name) };
    });
    const cellXml = (rn, cl) => { const ref = colName(cl.c) + rn, st = cl.s ? ` s="${cl.s}"` : "";
      if (cl.f) return `<c r="${ref}"${st}><f>${xe(cl.f)}</f></c>`;
      if (typeof cl.v === "number" && isFinite(cl.v)) return `<c r="${ref}"${st}><v>${cl.v}</v></c>`;
      if (cl.v === "" || cl.v == null) return `<c r="${ref}"${st}/>`;
      return `<c r="${ref}" t="inlineStr"${st}><is><t xml:space="preserve">${xe(cl.v)}</t></is></c>`; };
    const sheetXml = sh => `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr><sheetViews><sheetView workbookViewId="0" showGridLines="0"/></sheetViews><sheetFormatPr defaultRowHeight="15"/>` +
      `<cols>${sh.w.map((x, j) => `<col min="${j + 1}" max="${j + 1}" width="${x.toFixed(1)}" customWidth="1"/>`).join("")}</cols><sheetData>` +
      sh.rows.map(rw => `<row r="${rw.r}"${rw.ht ? ` ht="${Math.min(409, rw.ht)}" customHeight="1"` : ""}>${rw.cells.map(cl => cellXml(rw.r, cl)).join("")}</row>`).join("") + `</sheetData>` +
      (sh.merges.length ? `<mergeCells count="${sh.merges.length}">${sh.merges.map(m => `<mergeCell ref="${m}"/>`).join("")}</mergeCells>` : "") +
      (sh.dv.length ? `<dataValidations count="${sh.dv.length}">${sh.dv.join("")}</dataValidations>` : "") +
      `<printOptions horizontalCentered="1"/><pageMargins left="0.4" right="0.4" top="0.5" bottom="0.6" header="0.3" footer="0.3"/><pageSetup paperSize="9" orientation="${sh.land ? "landscape" : "portrait"}" fitToWidth="1" fitToHeight="0"/>` +
      `<headerFooter><oddFooter>${xe("&L&8" + sh.title.replace(/&/g, "&&").slice(0, 80) + "&R&8Sayfa &P / &N")}</oddFooter></headerFooter></worksheet>`;
    const B = "<border><left style=\"thin\"><color rgb=\"FF8C96A3\"/></left><right style=\"thin\"><color rgb=\"FF8C96A3\"/></right><top style=\"thin\"><color rgb=\"FF8C96A3\"/></top><bottom style=\"thin\"><color rgb=\"FF8C96A3\"/></bottom><diagonal/></border>";
    const styles = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">` +
      `<fonts count="6"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font><font><b/><sz val="15"/><color rgb="FF1F3864"/><name val="Calibri"/></font><font><sz val="10"/><color rgb="FF404040"/><name val="Calibri"/></font><font><i/><sz val="10"/><color rgb="FF595959"/><name val="Calibri"/></font></fonts>` +
      `<fills count="6"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1F4E79"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFDCE6F1"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFBDD7EE"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFF2F2F2"/></patternFill></fill></fills>` +
      `<borders count="2"><border/>${B}</borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="15">` +
      `<xf xfId="0"/>` +
      `<xf xfId="0" fontId="2" fillId="2" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>` +
      `<xf xfId="0" fontId="1" fillId="3" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>` +
      `<xf xfId="0" borderId="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>` +
      `<xf xfId="0" borderId="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>` +
      `<xf xfId="0" borderId="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="top" wrapText="1"/></xf>` +
      `<xf xfId="0" fontId="3" applyFont="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>` +
      `<xf xfId="0" fontId="1" fillId="4" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>` +
      `<xf xfId="0" fontId="5" applyFont="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>` +
      `<xf xfId="0" fontId="1" fillId="5" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>` +
      `<xf xfId="0" fontId="4" borderId="1" applyFont="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>` +
      `<xf xfId="0" borderId="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="top"/></xf>` +
      `<xf xfId="0" fontId="4" applyFont="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>` +
      `<xf xfId="0" fontId="1" fillId="3" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>` +
      `<xf xfId="0" fontId="1" fillId="3" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>` +
      `</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>`;
    return zip([
      { name: "[Content_Types].xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>${sheets.map((_, i) => `<Override PartName="/xl/worksheets/sheet${i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`).join("")}</Types>` },
      { name: "_rels/.rels", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>` },
      { name: "xl/workbook.xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>${sheets.map((s, i) => `<sheet name="${xe(s.name)}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join("")}</sheets></workbook>` },
      { name: "xl/_rels/workbook.xml.rels", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${sheets.map((_, i) => `<Relationship Id="rId${i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet${i + 1}.xml"/>`).join("")}<Relationship Id="rId${sheets.length + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>` },
      { name: "xl/styles.xml", data: styles },
      ...sheets.map((sh, i) => ({ name: `xl/worksheets/sheet${i + 1}.xml`, data: sheetXml(sh) }))
    ]);
  }

  // ---------- e-posta taslağı (.eml, Excel ekli, gönderilmemiş taslak olarak açılır) ----------
  const b64 = async blob => { const a = new Uint8Array(await blob.arrayBuffer()); let s = ""; for (let i = 0; i < a.length; i += 0x8000) s += String.fromCharCode.apply(null, a.subarray(i, i + 0x8000)); return btoa(s); };
  const b64s = s => b64(new Blob([s]));
  const wrap76 = s => s.replace(/.{1,76}/g, "$&\r\n");
  const hdr = async s => /^[\x20-\x7e]*$/.test(s) ? s : "=?UTF-8?B?" + await b64s(s) + "?=";
  async function eml({ to, subject, body, attach }) {
    const B = "----=_PikselOfis_" + Date.now().toString(36);
    let out = "To: " + String(to || "").replace(/[\r\n]/g, "") + "\r\nSubject: " + await hdr(String(subject || "").replace(/[\r\n]/g, " ")) +
      "\r\nX-Unsent: 1\r\nMIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary=\"" + B + "\"\r\n\r\n";
    out += "--" + B + "\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" + wrap76(await b64s(String(body || "").replace(/\r?\n/g, "\r\n")));
    for (const a of attach || []) out += "--" + B + "\r\nContent-Type: " + (a.type || "application/octet-stream") + "; name=\"" + a.name + "\"\r\nContent-Disposition: attachment; filename=\"" + a.name + "\"\r\nContent-Transfer-Encoding: base64\r\n\r\n" + wrap76(await b64(a.blob));
    return out + "--" + B + "--\r\n";
  }

  // ---------- kod blokları ----------
  const EXT = { lisp: "lsp", autolisp: "lsp", lsp: "lsp", python: "py", py: "py", scr: "scr", bash: "sh", sh: "sh", js: "js", javascript: "js", json: "json", markdown: "md", md: "md", csv: "csv", dxf: "dxf", vba: "bas", vb: "bas", sql: "sql", html: "html", xml: "xml" };
  const codeBlocks = md => parse(md).filter(b => b.t === "code" && b.s.trim() && b.lang !== "siparis" && b.lang !== "cizim" && b.lang !== "model3d" && b.lang !== "excel" && !/^(akis|hafiza|takvim|grafik|liste)$/.test(b.lang)).map((b, i) => ({ ext: EXT[b.lang.toLowerCase()] || "txt", s: b.s, i }));

  return { zip, parse, runs, docx, xlsx, xlsxForm, tablesOf, pdf, dxf, eml, codeBlocks, plain };
})();
