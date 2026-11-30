"""
Fabrika yerleşim + tesisat planı üretici (ÖRNEK)

Girdi : veri/makine_listesi.xlsx  (Makineler + Panolar sayfaları)
Çıktı : cikti/fabrika_ornek.dxf   (AutoCAD'de açılır, birim: mm)
        cikti/fabrika_ornek.png   (önizleme)
        cikti/pano_yukleri.xlsx   (pano bazında güç / akım / kablo ön hesabı)

Kullanım:  python3 fabrika_ciz.py
"""
import math
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

KOK = Path(__file__).parent
VERI = KOK / "veri" / "makine_listesi.xlsx"
CIKTI = KOK / "cikti"

# ---------------------------------------------------------------- BİNA
BINA_EN, BINA_BOY = 120_000, 60_000          # mm
AKS_X = [i * 20_000 for i in range(7)]       # 1..7
AKS_Y = [j * 15_000 for j in range(5)]       # A..E
DUVAR = 250
KOLON = 600

BOLGELER = [  # ad, x1, y1, x2, y2
    ("HAMMADDE DEPO", 0, 0, 20_000, 45_000),
    ("TRAFO / AG PANO", 0, 45_000, 10_000, 60_000),
    ("KOMPRESÖR", 10_000, 45_000, 20_000, 60_000),
    ("PRES HATTI", 20_000, 30_000, 60_000, 60_000),
    ("TALAŞLI İMALAT", 20_000, 0, 60_000, 30_000),
    ("KAYNAK", 60_000, 30_000, 80_000, 60_000),
    ("BOYAHANE", 60_000, 0, 80_000, 30_000),
    ("MONTAJ", 80_000, 0, 100_000, 60_000),
    ("MAMUL DEPO / SEVKİYAT", 100_000, 0, 120_000, 60_000),
]
KAPILAR = [  # duvar, başlangıç, bitiş, etiket   (alt duvar: x aralığı)
    ("alt", 5_000, 10_000, "HAMMADDE KABUL 5x5m"),
    ("alt", 104_000, 109_000, "SEVKİYAT 5x5m"),
    ("alt", 112_000, 117_000, "SEVKİYAT 5x5m"),
    ("sol", 20_000, 22_000, "PERSONEL"),
]

# ---------------------------------------------------------------- TESİSAT
TAVA_Y = [15_000, 45_000]                    # yatay kablo tavaları (B ve D aksı)
TAVA_X1, TAVA_X2 = 5_000, 100_000
TAVA_DIKEY_X = 5_000                         # ADP'den inen dikey tava
HAVA_HALKA = (20_500, 16_000, 99_500, 44_000)  # basınçlı hava ring
SU_HAT = [(60_800, 0), (60_800, 18_500), (85_500, 18_500)]
GAZ_HAT = [(79_000, 0), (79_000, 11_000), (73_500, 11_000)]
GAZ_HAT2 = [(79_000, 11_000), (79_000, 18_000), (77_000, 18_000)]

TRAFO_KVA = 1600
COS_PHI, VERIM = 0.85, 0.90
SALTERLER = [6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250,
             315, 400, 500, 630, 800, 1000, 1250, 1600]
# Cu kablo, tavada, 3 yüklü damar, yaklaşık akım taşıma (A)
KABLO = [(2.5, 24), (4, 32), (6, 41), (10, 57), (16, 76), (25, 101), (35, 125),
         (50, 151), (70, 192), (95, 232), (120, 269), (150, 300), (185, 341), (240, 400)]
PE = {25: 16, 35: 16, 50: 25, 70: 35, 95: 50, 120: 70, 150: 70, 185: 95, 240: 120}
GRUPLAMA = 0.8

KATMANLAR = {  # ad: (renk ACI, çizgi tipi)
    "MIM-DUVAR": (8, "CONTINUOUS"), "MIM-KOLON": (8, "CONTINUOUS"),
    "MIM-AKS": (1, "CENTER"), "MIM-KAPI": (30, "CONTINUOUS"),
    "MIM-BOLGE": (140, "DASHED"), "MIM-BOLGE-YAZI": (140, "CONTINUOUS"),
    "MAK-MAKINE": (7, "CONTINUOUS"), "MAK-RAF": (9, "CONTINUOUS"),
    "ELK-PANO": (1, "CONTINUOUS"), "ELK-TAVA": (6, "CONTINUOUS"),
    "ELK-BESLEME": (1, "DASHED"), "HAV-HAT": (3, "CONTINUOUS"),
    "SU-HAT": (5, "CONTINUOUS"), "GAZ-HAT": (30, "DASHDOT"),
    "OLCU": (7, "CONTINUOUS"), "TABLO": (7, "CONTINUOUS"), "ANTET": (7, "CONTINUOUS"),
}


# ================================================================ yardımcılar
def akim(kw):
    return kw * 1000 / (math.sqrt(3) * 400 * COS_PHI * VERIM)


def kablo_sec(i):
    salter = next(s for s in SALTERLER if s >= i)
    gerekli = salter / GRUPLAMA
    for s, a in KABLO:
        if a >= gerekli:
            return salter, (f"5x{s:g}" if s <= 16 else f"3x{s:g}+{PE[s]}")
    n = math.ceil(gerekli / 341)
    return salter, f"{n}x(3x185+95)"


def yazi(msp, txt, x, y, h, layer, hizala=TextEntityAlignment.MIDDLE_CENTER, rot=0):
    t = msp.add_text(txt, height=h, rotation=rot, dxfattribs={"layer": layer, "style": "ARIAL"})
    t.set_placement((x, y), align=hizala)
    return t


def dikdortgen(msp, x1, y1, x2, y2, layer, kapali=True):
    return msp.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=kapali,
                              dxfattribs={"layer": layer})


def dolgu(msp, pts, layer, renk=None):
    h = msp.add_hatch(color=renk or 256, dxfattribs={"layer": layer})
    h.paths.add_polyline_path(pts, is_closed=True)


def tablo(msp, x, y_ust, basliklar, genislikler, satirlar, h=300, baslik=None):
    sh = h * 2.3
    y = y_ust
    toplam = sum(genislikler)
    if baslik:
        dikdortgen(msp, x, y - sh * 1.3, x + toplam, y, "TABLO")
        yazi(msp, baslik, x + toplam / 2, y - sh * 0.65, h * 1.4, "TABLO")
        y -= sh * 1.3
    for r, satir in enumerate([basliklar] + satirlar):
        cx = x
        dikdortgen(msp, x, y - sh, x + toplam, y, "TABLO")
        for g, v in zip(genislikler, satir):
            msp.add_line((cx, y), (cx, y - sh), dxfattribs={"layer": "TABLO"})
            yazi(msp, str(v), cx + 150, y - sh / 2, h, "TABLO", TextEntityAlignment.MIDDLE_LEFT)
            cx += g
        y -= sh
    return y


# ================================================================ veri
def veri_oku():
    wb = load_workbook(VERI, data_only=True)

    def sayfa(ad):
        ws = wb[ad]
        rows = list(ws.iter_rows(values_only=True))
        return [dict(zip(rows[0], r)) for r in rows[1:] if r[0]]

    return sayfa("Makineler"), sayfa("Panolar")


def cakisma_kontrol(makineler):
    uyarilar = []
    kolonlar = [(x, y) for x in AKS_X for y in AKS_Y]
    for m in makineler:
        x1, y1 = m["X_mm"], m["Y_mm"]
        x2, y2 = x1 + m["En_mm"], y1 + m["Boy_mm"]
        for kx, ky in kolonlar:
            if x1 - 500 < kx < x2 + 500 and y1 - 500 < ky < y2 + 500:
                uyarilar.append(f"{m['Kod']} kolona çok yakın / çakışıyor ({kx},{ky})")
    for i, a in enumerate(makineler):
        for b in makineler[i + 1:]:
            if (a["X_mm"] < b["X_mm"] + b["En_mm"] and b["X_mm"] < a["X_mm"] + a["En_mm"] and
                    a["Y_mm"] < b["Y_mm"] + b["Boy_mm"] and b["Y_mm"] < a["Y_mm"] + a["Boy_mm"]):
                uyarilar.append(f"{a['Kod']} ile {b['Kod']} çakışıyor")
    return uyarilar


# ================================================================ çizim
def ciz():
    makineler, panolar = veri_oku()
    for u in cakisma_kontrol(makineler):
        print("UYARI:", u)

    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$LTSCALE"] = 200
    doc.styles.add("ARIAL", font="arial.ttf")
    for ad, (renk, lt) in KATMANLAR.items():
        doc.layers.add(ad, color=renk, linetype=lt)
    msp = doc.modelspace()

    # --- akslar
    for i, x in enumerate(AKS_X):
        msp.add_line((x, -3000), (x, BINA_BOY + 3000), dxfattribs={"layer": "MIM-AKS"})
        for yy in (-4000, BINA_BOY + 4000):
            msp.add_circle((x, yy), 900, dxfattribs={"layer": "MIM-AKS"})
            yazi(msp, str(i + 1), x, yy, 900, "MIM-AKS")
    for j, y in enumerate(AKS_Y):
        msp.add_line((-3000, y), (BINA_EN + 3000, y), dxfattribs={"layer": "MIM-AKS"})
        for xx in (-4000, BINA_EN + 4000):
            msp.add_circle((xx, y), 900, dxfattribs={"layer": "MIM-AKS"})
            yazi(msp, "ABCDE"[j], xx, y, 900, "MIM-AKS")

    # --- dış duvarlar (kapı boşluklu)
    def duvar_parca(x1, y1, x2, y2):
        dolgu(msp, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)], "MIM-DUVAR", 8)
        dikdortgen(msp, x1, y1, x2, y2, "MIM-DUVAR")

    def bosluklu(bas, bit, bosluklar):
        parcalar, cur = [], bas
        for g1, g2 in sorted(bosluklar):
            parcalar.append((cur, g1)); cur = g2
        parcalar.append((cur, bit))
        return parcalar

    alt = [(k[1], k[2]) for k in KAPILAR if k[0] == "alt"]
    sol = [(k[1], k[2]) for k in KAPILAR if k[0] == "sol"]
    for a, b in bosluklu(-DUVAR, BINA_EN + DUVAR, alt):
        duvar_parca(a, -DUVAR, b, 0)
    duvar_parca(-DUVAR, BINA_BOY, BINA_EN + DUVAR, BINA_BOY + DUVAR)
    for a, b in bosluklu(0, BINA_BOY, sol):
        duvar_parca(-DUVAR, a, 0, b)
    duvar_parca(BINA_EN, 0, BINA_EN + DUVAR, BINA_BOY)
    # iç duvarlar: trafo + kompresör odası
    for a, b in bosluklu(0, 20_000, [(7_000, 8_500), (16_500, 18_000)]):
        duvar_parca(a, 45_000, b, 45_200)
    duvar_parca(10_000, 45_200, 10_200, BINA_BOY)
    duvar_parca(19_800, 45_200, 20_000, BINA_BOY)

    for duvar, a, b, et in KAPILAR:
        if duvar == "alt":
            msp.add_line((a, -DUVAR / 2), (b, -DUVAR / 2), dxfattribs={"layer": "MIM-KAPI", "lineweight": 50})
            yazi(msp, et, (a + b) / 2, -1500, 500, "MIM-KAPI")
        else:
            msp.add_arc((0, a), b - a, 0, 90, dxfattribs={"layer": "MIM-KAPI"})
            yazi(msp, et, 400, (a + b) / 2, 350, "MIM-KAPI", TextEntityAlignment.MIDDLE_LEFT)

    # --- kolonlar
    k = KOLON / 2
    for x in AKS_X:
        for y in AKS_Y:
            pts = [(x - k, y - k), (x + k, y - k), (x + k, y + k), (x - k, y + k)]
            dolgu(msp, pts, "MIM-KOLON", 250)

    # --- bölgeler
    for ad, x1, y1, x2, y2 in BOLGELER:
        dikdortgen(msp, x1 + 300, y1 + 300, x2 - 300, y2 - 300, "MIM-BOLGE")
        yy = y2 - 2500 if ad not in ("TRAFO / AG PANO", "KOMPRESÖR") else y1 + 900
        yazi(msp, ad, (x1 + x2) / 2, yy, 1000 if x2 - x1 > 10_000 else 600, "MIM-BOLGE-YAZI")

    # --- raflar
    for rx in (2_500, 8_500, 14_500):
        for (ry1, ry2) in ((17_000, 29_000), (31_000, 43_000)):
            dikdortgen(msp, rx, ry1, rx + 2_200, ry2, "MAK-RAF")
            msp.add_line((rx + 1_100, ry1), (rx + 1_100, ry2), dxfattribs={"layer": "MAK-RAF"})
    for rx in (102_500, 107_000, 111_500, 116_000):
        dikdortgen(msp, rx, 17_000, rx + 2_200, 43_000, "MAK-RAF")
        msp.add_line((rx + 1_100, 17_000), (rx + 1_100, 43_000), dxfattribs={"layer": "MAK-RAF"})
    yazi(msp, "RAF SİSTEMİ (2x1100)", 8_000 + 1_100, 16_200, 400, "MAK-RAF")
    yazi(msp, "RAF SİSTEMİ (2x1100)", 109_000, 16_200, 400, "MAK-RAF")

    # --- makine blokları (öznitelikli)
    for m in makineler:
        w, h = m["En_mm"], m["Boy_mm"]
        bad = f"MAK_{w}x{h}"
        if bad not in doc.blocks:
            blk = doc.blocks.new(bad)
            blk.add_lwpolyline([(0, 0), (w, 0), (w, h), (0, h)], close=True, dxfattribs={"layer": "0"})
            th = min(450, h / 4, w / 5)
            for tag, dy, hh, gizli in (("KOD", h / 2 + th * 0.8, th, False),
                                       ("AD", h / 2 - th * 0.3, th * 0.55, False),
                                       ("GUC", h / 2 - th * 1.1, th * 0.55, False),
                                       ("PANO", 0, th * 0.5, True), ("HAVA", 0, th * 0.5, True),
                                       ("SU", 0, th * 0.5, True), ("GAZ", 0, th * 0.5, True)):
                a = blk.add_attdef(tag, (w / 2, dy), dxfattribs={"height": hh, "style": "ARIAL",
                                                                  "flags": 1 if gizli else 0})
                a.set_placement((w / 2, dy), align=TextEntityAlignment.MIDDLE_CENTER)
        ref = msp.add_blockref(bad, (m["X_mm"], m["Y_mm"]), dxfattribs={"layer": "MAK-MAKINE"})
        ref.add_auto_attribs({
            "KOD": m["Kod"], "AD": m["Ad"] if w >= 2500 else "", "GUC": f"{m['Güç_kW']:g} kW",
            "PANO": m["Pano"], "HAVA": "VAR" if m["Hava"] else "YOK",
            "SU": "VAR" if m["Su"] else "YOK", "GAZ": "VAR" if m["Gaz"] else "YOK"})

    # --- trafo + ADP
    dikdortgen(msp, 1_500, 48_500, 5_500, 51_500, "ELK-PANO")
    msp.add_line((1_500, 48_500), (5_500, 51_500), dxfattribs={"layer": "ELK-PANO"})
    msp.add_line((1_500, 51_500), (5_500, 48_500), dxfattribs={"layer": "ELK-PANO"})
    yazi(msp, f"TR-1  {TRAFO_KVA} kVA", 3_500, 47_800, 400, "ELK-PANO")
    dolgu(msp, [(1_000, 55_000), (6_000, 55_000), (6_000, 55_800), (1_000, 55_800)], "ELK-PANO", 1)
    yazi(msp, "ADP - ANA DAĞITIM PANOSU", 3_500, 56_500, 380, "ELK-PANO")
    yazi(msp, "OG HÜCRE", 3_500, 58_700, 380, "ELK-PANO")
    dikdortgen(msp, 1_000, 58_000, 6_000, 59_400, "ELK-PANO")

    # --- tali panolar
    pano_xy = {}
    for p in panolar:
        x, y = p["X_mm"], p["Y_mm"]
        dolgu(msp, [(x, y), (x + 1_200, y), (x + 1_200, y + 400), (x, y + 400)], "ELK-PANO", 1)
        yazi(msp, p["Kod"], x + 600, y + 900 if y > 30_000 else y - 500, 450, "ELK-PANO")
        pano_xy[p["Kod"]] = (x + 600, y + 200)

    # --- kablo tavaları
    tw = 300
    for y in TAVA_Y:
        dikdortgen(msp, TAVA_X1, y - tw, TAVA_X2, y + tw, "ELK-TAVA")
    dikdortgen(msp, TAVA_DIKEY_X - tw, TAVA_Y[0] - tw, TAVA_DIKEY_X + tw, 55_000, "ELK-TAVA")
    yazi(msp, "KABLO TAVASI 600x100 (h=+6.00)", 60_000 - 10_000, TAVA_Y[1] + 800, 450, "ELK-TAVA")
    yazi(msp, "KABLO TAVASI 600x100 (h=+6.00)", 60_000 - 10_000, TAVA_Y[0] - 900, 450, "ELK-TAVA")
    # ADP -> TP-6 besleme
    tp6 = pano_xy.get("TP-6")
    if tp6:
        msp.add_lwpolyline([(6_000, 55_400), (8_000, 55_400), (8_000, 59_000), (tp6[0], 59_000), tp6],
                           dxfattribs={"layer": "ELK-BESLEME"})

    # --- makine beslemeleri (tava -> makine)
    for m in makineler:
        cx = m["X_mm"] + m["En_mm"] / 2 - 300
        cy = m["Y_mm"] + m["Boy_mm"] / 2
        if m["Pano"] == "TP-6":
            px, py = pano_xy["TP-6"]
            msp.add_lwpolyline([(cx, m["Y_mm"] + m["Boy_mm"]), (cx, py)], dxfattribs={"layer": "ELK-BESLEME"})
            continue
        ty = min(TAVA_Y, key=lambda t: abs(t - cy))
        kenar = m["Y_mm"] + m["Boy_mm"] if ty > cy else m["Y_mm"]
        msp.add_line((cx, kenar), (cx, ty), dxfattribs={"layer": "ELK-BESLEME"})
        msp.add_circle((cx, kenar), 120, dxfattribs={"layer": "ELK-BESLEME"})

    # --- basınçlı hava
    x1, y1, x2, y2 = HAVA_HALKA
    msp.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True,
                       dxfattribs={"layer": "HAV-HAT", "const_width": 120})
    msp.add_lwpolyline([(14_000, 52_000), (14_000, 44_000), (x1, 44_000)],
                       dxfattribs={"layer": "HAV-HAT", "const_width": 120})
    dikdortgen(msp, 16_000, 47_500, 17_600, 49_100, "HAV-HAT")
    msp.add_circle((16_800, 48_300), 700, dxfattribs={"layer": "HAV-HAT"})
    yazi(msp, "TANK 3000L", 16_800, 46_800, 300, "HAV-HAT")
    yazi(msp, "BASINÇLI HAVA HALKA HATTI DN80 - 7 bar", 30_000, y1 + 700, 450, "HAV-HAT")
    yazi(msp, "BASINÇLI HAVA HALKA HATTI DN80 - 7 bar", 70_000, y2 - 800, 450, "HAV-HAT")
    for m in makineler:
        if not m["Hava"]:
            continue
        cx = m["X_mm"] + m["En_mm"] / 2 + 300
        cy = m["Y_mm"] + m["Boy_mm"] / 2
        hy = min((y1, y2), key=lambda t: abs(t - cy))
        kenar = m["Y_mm"] + m["Boy_mm"] if hy > cy else m["Y_mm"]
        msp.add_line((cx, kenar), (cx, hy), dxfattribs={"layer": "HAV-HAT"})
        dolgu(msp, [(cx - 180, hy - 180), (cx + 180, hy - 180), (cx + 180, hy + 180), (cx - 180, hy + 180)],
              "HAV-HAT", 3)

    # --- su
    msp.add_lwpolyline(SU_HAT, dxfattribs={"layer": "SU-HAT", "const_width": 100})
    yazi(msp, "ŞEBEKE SUYU DN50", 60_800 + 300, 1_500, 400, "SU-HAT", TextEntityAlignment.MIDDLE_LEFT)
    for m in makineler:
        if m["Su"]:
            cx = m["X_mm"] + m["En_mm"] / 2
            kenar = m["Y_mm"] if m["Y_mm"] > SU_HAT[1][1] else m["Y_mm"] + m["Boy_mm"]
            msp.add_line((cx, SU_HAT[1][1]), (cx, kenar), dxfattribs={"layer": "SU-HAT"})
    # --- doğalgaz
    msp.add_lwpolyline(GAZ_HAT + [(73_500, 9_000)], dxfattribs={"layer": "GAZ-HAT", "const_width": 100})
    msp.add_lwpolyline(GAZ_HAT2 + [(77_000, 20_000)], dxfattribs={"layer": "GAZ-HAT", "const_width": 100})
    dikdortgen(msp, 78_300, 300, 79_700, 1_300, "GAZ-HAT")
    yazi(msp, "RMS-B", 79_000, 800, 300, "GAZ-HAT")
    yazi(msp, "DOĞALGAZ DN50", 79_300, 4_000, 400, "GAZ-HAT", TextEntityAlignment.MIDDLE_LEFT, rot=90)

    # --- ölçüler
    ov = {"dimtxt": 700, "dimasz": 500, "dimexe": 300, "dimexo": 400, "dimdec": 0, "dimgap": 200, "dimlfac": 1}
    for a, b in zip(AKS_X, AKS_X[1:]):
        msp.add_linear_dim(base=(0, -7_000), p1=(a, -DUVAR), p2=(b, -DUVAR), override=ov,
                           dxfattribs={"layer": "OLCU"}).render()
    msp.add_linear_dim(base=(0, -10_000), p1=(0, -DUVAR), p2=(BINA_EN, -DUVAR), override=ov,
                       dxfattribs={"layer": "OLCU"}).render()
    for a, b in zip(AKS_Y, AKS_Y[1:]):
        msp.add_linear_dim(base=(-7_000, 0), p1=(-DUVAR, a), p2=(-DUVAR, b), angle=90, override=ov,
                           dxfattribs={"layer": "OLCU"}).render()
    msp.add_linear_dim(base=(-10_000, 0), p1=(-DUVAR, 0), p2=(-DUVAR, BINA_BOY), angle=90, override=ov,
                       dxfattribs={"layer": "OLCU"}).render()

    # ============================================================ hesaplar + tablolar
    makine_satir, pano_ozet = [], []
    for m in makineler:
        i = akim(m["Güç_kW"])
        s, k = kablo_sec(i)
        m["_I"], m["_S"], m["_K"] = i, s, k
        makine_satir.append([m["Kod"], m["Ad"], m["Bölüm"], f"{m['Güç_kW']:g}", m["Pano"],
                             f"{i:.0f}", f"{s}A", k, "X" if m["Hava"] else "",
                             "X" if m["Su"] else "", "X" if m["Gaz"] else ""])
    toplam_talep = 0
    for p in panolar:
        kurulu = sum(m["Güç_kW"] for m in makineler if m["Pano"] == p["Kod"])
        talep = kurulu * p["Eşzamanlılık"]
        toplam_talep += talep
        i = akim(talep)
        s, k = kablo_sec(i)
        pano_ozet.append([p["Kod"], p["Ad"], f"{kurulu:g}", f"{p['Eşzamanlılık']:.1f}",
                          f"{talep:.0f}", f"{i:.0f}", f"{s}A", k])
    kva = toplam_talep / COS_PHI
    pano_ozet.append(["", "TOPLAM", f"{sum(m['Güç_kW'] for m in makineler):g}", "",
                      f"{toplam_talep:.0f}", f"{akim(toplam_talep):.0f}",
                      f"TR yük: %{kva / TRAFO_KVA * 100:.0f}", f"{kva:.0f} kVA / {TRAFO_KVA}"])

    TX = 130_000
    y = tablo(msp, TX, BINA_BOY + 4_000,
              ["Kod", "Makine", "Bölüm", "kW", "Pano", "I(A)", "Şalter", "Kablo (Cu)", "Hava", "Su", "Gaz"],
              [1_800, 6_000, 2_600, 1_400, 1_500, 1_400, 1_700, 3_200, 1_300, 1_000, 1_000],
              makine_satir, h=300, baslik="MAKİNE LİSTESİ")
    y = tablo(msp, TX, y - 2_500,
              ["Pano", "Açıklama", "Kurulu kW", "ks", "Talep kW", "I(A)", "Şalter", "Besleme kablosu"],
              [1_500, 6_500, 2_200, 1_200, 2_200, 1_600, 2_800, 5_900],
              pano_ozet, h=300, baslik="PANO YÜK TABLOSU (ÖN HESAP)")
    notlar = [f"cosφ={COS_PHI}, η={VERIM}, 400V 3~; Cu kablo, tavada, gruplama faktörü {GRUPLAMA}.",
              "Kesitler ön hesaptır: gerilim düşümü, kısa devre ve döşeme şartları ayrıca kontrol edilmeli."]
    for n in notlar:
        y -= 700
        yazi(msp, n, TX, y, 280, "TABLO", TextEntityAlignment.MIDDLE_LEFT)

    # lejant
    LX, ly = TX, y - 2_500
    yazi(msp, "LEJANT", LX, ly, 500, "TABLO", TextEntityAlignment.MIDDLE_LEFT)
    for lay, aciklama in [("MIM-AKS", "Aks çizgisi"), ("MIM-BOLGE", "Bölge sınırı"),
                          ("MAK-MAKINE", "Makine (öznitelikli blok)"), ("MAK-RAF", "Raf"),
                          ("ELK-TAVA", "Kablo tavası"), ("ELK-BESLEME", "Makine / pano beslemesi"),
                          ("HAV-HAT", "Basınçlı hava hattı ve bağlantı"), ("SU-HAT", "Şebeke suyu"),
                          ("GAZ-HAT", "Doğalgaz")]:
        ly -= 900
        msp.add_line((LX, ly), (LX + 3_000, ly), dxfattribs={"layer": lay, "lineweight": 50})
        yazi(msp, f"{aciklama}   [{lay}]", LX + 3_500, ly, 300, "TABLO", TextEntityAlignment.MIDDLE_LEFT)
    ly -= 900
    dolgu(msp, [(LX, ly - 200), (LX + 1_200, ly - 200), (LX + 1_200, ly + 200), (LX, ly + 200)], "ELK-PANO", 1)
    yazi(msp, "Elektrik panosu   [ELK-PANO]", LX + 3_500, ly, 300, "TABLO", TextEntityAlignment.MIDDLE_LEFT)

    # antet
    AX, AY, AW, AH = TX, -12_000, 24_000, 9_000
    dikdortgen(msp, AX, AY, AX + AW, AY + AH, "ANTET")
    for yy in (AY + 6_000, AY + 3_500):
        msp.add_line((AX, yy), (AX + AW, yy), dxfattribs={"layer": "ANTET"})
    msp.add_line((AX + 12_000, AY), (AX + 12_000, AY + 3_500), dxfattribs={"layer": "ANTET"})
    yazi(msp, "ÖRNEK FABRİKA", AX + AW / 2, AY + 7_900, 900, "ANTET")
    yazi(msp, "GENEL YERLEŞİM VE TESİSAT PLANI", AX + AW / 2, AY + 6_800, 550, "ANTET")
    yazi(msp, "ÖRNEK ÇİZİMDİR - ÖLÇÜLER TEMSİLİDİR", AX + AW / 2, AY + 4_750, 450, "ANTET")
    yazi(msp, "Ölçek: 1/500 (A1)   Birim: mm", AX + 6_000, AY + 2_300, 380, "ANTET")
    yazi(msp, "Pafta: 01   Rev: 00", AX + 6_000, AY + 1_100, 380, "ANTET")
    yazi(msp, "Hazırlayan: Makine-Enerji Müd.", AX + 18_000, AY + 2_300, 380, "ANTET")
    yazi(msp, "Tarih: 29.11.2026", AX + 18_000, AY + 1_100, 380, "ANTET")

    # ============================================================ kaydet
    CIKTI.mkdir(exist_ok=True)
    dxf_yol = CIKTI / "fabrika_ornek.dxf"
    denetim = doc.audit()
    if denetim.has_errors or denetim.has_fixes:
        raise SystemExit("DXF denetimi sorun buldu: " + "; ".join(e.message for e in denetim.errors + denetim.fixes))
    doc.saveas(dxf_yol)
    excel_rapor(makine_satir, pano_ozet)
    png_yol = onizleme(doc)
    print(f"DXF : {dxf_yol}\nPNG : {png_yol}\nXLSX: {CIKTI / 'pano_yukleri.xlsx'}")
    print(f"Toplam kurulu: {sum(m['Güç_kW'] for m in makineler):g} kW, talep: {toplam_talep:.0f} kW, "
          f"trafo yükü: %{kva / TRAFO_KVA * 100:.0f}")


def excel_rapor(makine_satir, pano_ozet):
    wb = Workbook()
    ws = wb.active; ws.title = "Pano Yükleri"
    ws.append(["Pano", "Açıklama", "Kurulu kW", "Eşzamanlılık", "Talep kW", "Akım (A)", "Şalter", "Besleme kablosu"])
    for r in pano_ozet: ws.append(r)
    ws2 = wb.create_sheet("Makine Beslemeleri")
    ws2.append(["Kod", "Makine", "Bölüm", "kW", "Pano", "Akım (A)", "Şalter", "Kablo (Cu)", "Hava", "Su", "Gaz"])
    for r in makine_satir: ws2.append(r)
    for s in (ws, ws2):
        for c in s[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="305496")
        for col in s.columns:
            s.column_dimensions[col[0].column_letter].width = max(9, max(len(str(c.value or "")) for c in col) + 2)
    wb.save(CIKTI / "pano_yukleri.xlsx")


def onizleme(doc):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    fig = plt.figure(figsize=(30, 13))
    ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.COLOR,
                        lineweight_scaling=0.6)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(doc.modelspace())
    yol = CIKTI / "fabrika_ornek.png"
    fig.savefig(yol, dpi=110, facecolor="white")
    # detay: pres + talaşlı imalat bölgesi
    ax.set_xlim(18_000, 62_000); ax.set_ylim(-2_000, 61_000)
    fig.set_size_inches(16, 22)
    fig.savefig(CIKTI / "fabrika_ornek_detay.png", dpi=110, facecolor="white")
    plt.close(fig)
    return yol


if __name__ == "__main__":
    ciz()
