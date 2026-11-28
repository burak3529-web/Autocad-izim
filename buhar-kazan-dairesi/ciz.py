# -*- coding: utf-8 -*-
"""
Doğalgazlı buhar kazan dairesi çizimi (DXF + PNG/PDF önizleme)

Kazan  : 4000 kg/h, 6 bar, 165 °C doymuş buhar, ekonomizerli
Degazör: platform üstünde (+3,50), kondens tankı platform altında
Pompalar: 2 x kondens (1+1 yedek), 2 x kazan besleme (1+1 yedek)

Çalıştırma:  python3 ciz.py   ->  buhar_kazan_dairesi.dxf / .png / .pdf
Birim: mm
"""
import math
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

doc = ezdxf.new("R2010", setup=True)
doc.header["$INSUNITS"] = 4  # mm
doc.header["$LTSCALE"] = 1
doc.styles.get("Standard").dxf.font = "arial.ttf"
msp = doc.modelspace()

# ---------------------------------------------------------------- katmanlar
LAYERS = {
    # ad: (ACI renk, true color, çizgi kalınlığı)
    "DUVAR":        (8, (60, 60, 60), 70),
    "EKIPMAN":      (7, None, 50),
    "PLATFORM":     (30, (150, 90, 0), 35),
    "GIZLI":        (9, (120, 120, 120), 25),
    "BUHAR":        (1, (220, 0, 0), 50),
    "BESLEME_SUYU": (5, (0, 70, 220), 50),
    "KONDENS":      (3, (0, 150, 0), 50),
    "YUMUSAK_SU":   (4, (0, 170, 200), 40),
    "DOGALGAZ":     (40, (230, 140, 0), 50),
    "BLOF":         (34, (140, 80, 20), 40),
    "BACA":         (8, (100, 100, 100), 50),
    "HAVA_ATM":     (9, (140, 140, 140), 25),
    "SINYAL":       (6, (200, 0, 200), 18),
    "VANA":         (7, None, 35),
    "YAZI":         (7, None, 25),
    "OLCU":         (8, (90, 90, 90), 18),
    "CERCEVE":      (7, None, 70),
}
for name, (aci, rgb, lw) in LAYERS.items():
    lay = doc.layers.add(name, color=aci)
    if rgb:
        lay.rgb = rgb
    lay.dxf.lineweight = lw

ds = doc.dimstyles.new("KAZAN")
ds.dxf.dimtxt = 180
ds.dxf.dimasz = 140
ds.dxf.dimexe = 80
ds.dxf.dimexo = 80
ds.dxf.dimgap = 50
ds.dxf.dimdec = 0
ds.dxf.dimtad = 1
ds.dxf.dimclrd = 8
ds.dxf.dimclre = 8

OX, OY = 0, 0  # aktif görünüş ofseti


def P(x, y):
    return (x + OX, y + OY)


def rect(x1, y1, x2, y2, layer="EKIPMAN", **kw):
    return msp.add_lwpolyline([P(x1, y1), P(x2, y1), P(x2, y2), P(x1, y2)],
                              close=True, dxfattribs={"layer": layer, **kw})


def pl(pts, layer, **kw):
    return msp.add_lwpolyline([P(*p) for p in pts], dxfattribs={"layer": layer, **kw})


def ln(x1, y1, x2, y2, layer, **kw):
    return msp.add_line(P(x1, y1), P(x2, y2), dxfattribs={"layer": layer, **kw})


def circ(x, y, r, layer="EKIPMAN", **kw):
    return msp.add_circle(P(x, y), r, dxfattribs={"layer": layer, **kw})


def txt(s, x, y, h=180, align=TA.MIDDLE_CENTER, layer="YAZI", rot=0, **kw):
    t = msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": layer, "style": "Standard", **kw})
    t.set_placement(P(x, y), align=align)
    return t


def mtxt(s, x, y, h=160, width=None, layer="YAZI"):
    m = msp.add_mtext(s, dxfattribs={"layer": layer, "char_height": h, "style": "Standard"})
    m.set_location(P(x, y))
    if width:
        m.dxf.width = width
    return m


def solid(pts, layer):
    pts = [P(*p) for p in pts]
    if len(pts) == 3:
        pts.append(pts[2])
    msp.add_solid(pts, dxfattribs={"layer": layer})


HID = {"linetype": "DASHED", "ltscale": 25}


def arrow(x, y, d, layer, s=200):
    """d: 'r','l','u','d' akış yönü oku (dolu üçgen)"""
    v = {"r": (1, 0), "l": (-1, 0), "u": (0, 1), "d": (0, -1)}[d]
    nx, ny = -v[1], v[0]
    tip = (x + v[0] * s / 2, y + v[1] * s / 2)
    b1 = (x - v[0] * s / 2 + nx * s / 3, y - v[1] * s / 2 + ny * s / 3)
    b2 = (x - v[0] * s / 2 - nx * s / 3, y - v[1] * s / 2 - ny * s / 3)
    solid([tip, b1, b2], layer)


def valve(x, y, o="h", kind="gate", s=200):
    """o: 'h' yatay hat, 'v' dikey hat. kind: gate | check | ball | sol | prv | relief"""
    a, b = s / 2, s / 3
    if o == "h":
        t1 = [(x - a, y - b), (x - a, y + b), (x, y)]
        t2 = [(x + a, y - b), (x + a, y + b), (x, y)]
    else:
        t1 = [(x - b, y - a), (x + b, y - a), (x, y)]
        t2 = [(x - b, y + a), (x + b, y + a), (x, y)]
    pl(t1 + [t1[0]], "VANA")
    pl(t2 + [t2[0]], "VANA")
    if kind == "check":
        solid(t1, "VANA")
    elif kind == "ball":
        circ(x, y, s / 6, "VANA")
    elif kind in ("sol", "prv"):
        # aktüatör
        if o == "h":
            ln(x, y, x, y + s * 0.7, "VANA")
            if kind == "sol":
                rect(x - s / 4, y + s * 0.7, x + s / 4, y + s * 1.2, "VANA")
                txt("S", x, y + s * 0.95, s * 0.35, layer="VANA")
            else:
                arc = msp.add_arc(P(x, y + s * 0.7), s / 3, 0, 180, dxfattribs={"layer": "VANA"})
                ln(x - s / 3, y + s * 0.7, x + s / 3, y + s * 0.7, "VANA")
        else:
            ln(x, y, x + s * 0.7, y, "VANA")
            rect(x + s * 0.7, y - s / 4, x + s * 1.2, y + s / 4, "VANA")
            txt("S" if kind == "sol" else "P", x + s * 0.95, y, s * 0.35, layer="VANA")


def relief(x, y, s=200):
    """emniyet ventili (dikey, yukarı tahliye)"""
    pl([(x - s / 3, y), (x + s / 3, y), (x, y + s / 2), (x - s / 3, y)], "VANA")
    pl([(x, y + s / 2), (x + s / 2, y + s / 2 + s / 3), (x + s / 2, y + s / 2 - s / 3), (x, y + s / 2)], "VANA")
    # yay
    pl([(x, y + s / 2), (x, y + s * 0.65), (x - s / 5, y + s * 0.75), (x + s / 5, y + s * 0.85),
        (x - s / 5, y + s * 0.95), (x, y + s * 1.05)], "VANA")


def strainer(x, y, s=200):
    pl([(x - s / 2, y), (x + s / 2, y)], "VANA")
    pl([(x - s / 2, y + s / 4), (x + s / 2, y + s / 4), (x + s / 4, y - s / 2), (x - s / 4, y - s / 2),
        (x - s / 2, y + s / 4)], "VANA")


def inst(x, y, tag, sx=None, sy=None):
    """gösterge balonu (PI, TI, LG...). sx,sy: hatta bağlandığı nokta"""
    if sx is not None:
        ln(sx, sy, x, y, "SINYAL")
    circ(x, y, 150, "VANA")
    txt(tag, x, y, 90, layer="VANA")


def pump(cx, cy, tag, r=280):
    """P&ID santrifüj pompa: emiş solda, basma üstte"""
    circ(cx, cy, r, "EKIPMAN")
    pl([(cx - r * 0.8, cy - r * 0.6), (cx - r * 1.1, cy - r * 1.15), (cx + r * 1.1, cy - r * 1.15),
        (cx + r * 0.8, cy - r * 0.6)], "EKIPMAN")
    ln(cx, cy + r, cx, cy + r, "EKIPMAN")
    pl([(cx, cy + r * 0.0), (cx - r * 0.45, cy - r * 0.45), (cx + r * 0.55, cy - r * 0.2), (cx, cy)], "EKIPMAN")
    txt(tag, cx, cy + r + 120, 105, align=TA.MIDDLE_LEFT if tag else TA.MIDDLE_CENTER) if tag else None


def dim(p1, p2, base, angle=0, text=None):
    d = msp.add_linear_dim(base=P(*base), p1=P(*p1), p2=P(*p2), angle=angle, dimstyle="KAZAN",
                           text=text if text else "<>", dxfattribs={"layer": "OLCU"})
    d.render()


def leader(tx, ty, ax, ay, s, h=150, align=TA.MIDDLE_LEFT):
    ln(tx, ty, ax, ay, "YAZI")
    circ(ax, ay, 30, "YAZI")
    txt(s, tx + (60 if align == TA.MIDDLE_LEFT else -60), ty, h, align=align)


def level(x, y, s, right=True):
    """kot işareti"""
    pl([(x, y), (x - 120, y + 160), (x + 120, y + 160), (x, y)], "OLCU")
    ln(x - 400, y, x + 400, y, "OLCU")
    txt(s, x + (180 if right else -180), y + 260, 160,
        align=TA.MIDDLE_LEFT if right else TA.MIDDLE_RIGHT, layer="OLCU")


# ===================================================================
#  1) YERLEŞİM PLANI
# ===================================================================
W, H, T = 20000, 12000, 300  # iç ölçü ve duvar kalınlığı
OX, OY = 0, 0

# duvarlar (kapı/menfez boşlukları bırakılarak)
outer = [(-T, -T), (W + T, -T), (W + T, H + T), (-T, H + T)]
rect(-T, -T, W + T, H + T, "DUVAR")
rect(0, 0, W, H, "DUVAR")
h = msp.add_hatch(color=8, dxfattribs={"layer": "DUVAR"})
h.paths.add_polyline_path([P(*p) for p in outer], is_closed=True)
h.paths.add_polyline_path([P(0, 0), P(W, 0), P(W, H), P(0, H)], is_closed=True)
h.set_pattern_fill("ANSI31", scale=25, color=8)

# kapı boşluklarını beyaz dolgu ile "aç"
def opening(x1, y1, x2, y2):
    hh = msp.add_hatch(dxfattribs={"layer": "DUVAR"})
    hh.rgb = (255, 255, 255)
    hh.paths.add_polyline_path([P(x1, y1), P(x2, y1), P(x2, y2), P(x1, y2)], is_closed=True)
    ln(x1, y1, x1, y2, "DUVAR")
    ln(x2, y1, x2, y2, "DUVAR")

# ana giriş: çift kanat 2000 mm, dışa açılır (alt duvar)
opening(1500, -T, 3500, 0)
ln(1500, -T, 1500, -T - 1000, "EKIPMAN"); ln(3500, -T, 3500, -T - 1000, "EKIPMAN")
msp.add_arc(P(1500, -T), 1000, 270, 360, dxfattribs={"layer": "EKIPMAN"})
msp.add_arc(P(3500, -T), 1000, 180, 270, dxfattribs={"layer": "EKIPMAN"})
txt("ANA GİRİŞ (dışa açılır, 2000 mm)", 2500, -T - 1300, 170)

# acil çıkış: sağ duvar, dışa açılır
opening(W, 9500, W + T, 10500)
ln(W + T, 9500, W + T + 1000, 9500, "EKIPMAN")
msp.add_arc(P(W + T, 9500), 1000, 0, 90, dxfattribs={"layer": "EKIPMAN"})
txt("ACİL ÇIKIŞ", W + T + 150, 10800, 170, align=TA.MIDDLE_LEFT)

# havalandırma menfezleri
opening(-T, 1500, 0, 3000)
for yy in range(1600, 3000, 150):
    ln(-T, yy, 0, yy + 100, "DUVAR")
txt("ALT HAVALANDIRMA", -T - 150, 2250, 160, align=TA.MIDDLE_RIGHT)
txt("(taze hava, döşeme +0,30)", -T - 150, 1950, 130, align=TA.MIDDLE_RIGHT)
opening(12000, H, 14000, H + T)
for xx in range(12100, 14000, 150):
    ln(xx, H, xx + 100, H + T, "DUVAR")
txt("ÜST HAVALANDIRMA (tavan seviyesi)", 13000, H + T + 250, 160)

# --- K-01 buhar kazanı  (brülör degazör tarafında, baca karşı uçta)
BX1, BX2, BY1, BY2 = 3000, 8500, 7000, 9200
BYC = (BY1 + BY2) / 2
rect(BX1, BY1, BX2, BY2)
rect(BX1 + 200, BY1 - 100, BX2 + 100, BY2 + 100, "GIZLI", **HID)  # kaide
for xx in (BX1 + 150, BX2 - 150):
    ln(xx, BY1, xx, BY2, "EKIPMAN")
# arka duman sandığı (sol)
rect(BX1 - 500, BY1 + 200, BX1, BY2 - 200)
# brülör (sağ, degazöre bakar)
rect(BX2, BYC - 400, BX2 + 1200, BYC + 400)
rect(BX2 + 400, BYC + 400, BX2 + 1000, BYC + 700)
txt("BR-01", BX2 + 600, BYC, 150)
txt("K-01  BUHAR KAZANI", (BX1 + BX2) / 2, BYC + 350, 220)
txt("4000 kg/h - 6 bar - 165 °C", (BX1 + BX2) / 2, BYC - 50, 170)
txt("3 geçişli alev-duman borulu", (BX1 + BX2) / 2, BYC - 380, 150)
# duman kanalı: kazan arkasından yatay, duvardan dışarı -> ekonomizer + baca (bina dışı)
rect(-T, BYC - 300, BX1 - 500, BYC + 300, "BACA")
txt("duman kanalı", 1100, BYC + 450, 120, layer="BACA")
arrow(1100, BYC, "l", "BACA", 220)
rect(-2600, BYC - 700, -1200, BYC + 700, "EKIPMAN")
pl([(-2600, BYC - 700), (-1200, BYC + 700)], "EKIPMAN")
pl([(-2600, BYC + 700), (-1200, BYC - 700)], "EKIPMAN")
circ(-1900, BYC, 300, "BACA")
circ(-1900, BYC, 360, "BACA")
txt("EKO-01 + B-01 BACA Ø600", -1900, BYC + 1250, 140)
txt("(bina dışında)", -1900, BYC + 1000, 120)
# kazan yan servis boşluğu
rect(BX1, BY1 - 2600, BX2, BY1 - 300, "GIZLI", **HID)
txt("kazan servis / bakım alanı", (BX1 + BX2) / 2, BY1 - 1450, 140, layer="GIZLI")

# --- SH-01 buhar kollektörü: kazan ile degazör/kondens tankı arasında, duvarda
SHX1, SHX2 = 9000, 11800
rect(SHX1, 10900, SHX2, 11150)
for xx in (9600, 10300, 11000):
    circ(xx, 11025, 90, "BUHAR")
txt("SH-01 BUHAR KOLLEKTÖRÜ DN200 (duvarda)", (SHX1 + SHX2) / 2, 11500, 170)
# kazan -> kollektör
pl([(8100, BY2), (8100, 10500), (9300, 10500), (9300, 10900)], "BUHAR")
valve(8100, 9700, "v")
arrow(8700, 10500, "r", "BUHAR")
# kollektör -> degazör ısıtma
pl([(SHX2, 11025), (12600, 11025), (12600, 8750)], "BUHAR")
arrow(12600, 10000, "d", "BUHAR")
txt("ısıtma buharı (PRV)", 12750, 10300, 120, align=TA.MIDDLE_LEFT)
# brülör önü

# --- Degazör platformu
PX1, PX2, PY1, PY2 = 12000, 17000, 6000, 9500
rect(PX1, PY1, PX2, PY2, "PLATFORM")
for xx in (PX1, PX2 - 200):
    for yy in (PY1, PY2 - 200):
        rect(xx, yy, xx + 200, yy + 200, "PLATFORM")
# ızgara taraması
hp = msp.add_hatch(color=30, dxfattribs={"layer": "PLATFORM"})
hp.paths.add_polyline_path([P(PX1, PY1), P(PX2, PY1), P(PX2, PY2), P(PX1, PY2)], is_closed=True)
hp.set_pattern_fill("ANSI37", scale=60, color=30)
hp.rgb = (230, 200, 160)
# degazör (üstte, düz çizgi)
DX1, DX2, DYC = 12500, 16000, 7950
rect(DX1, DYC - 800, DX2, DYC + 800)
circ(13200, DYC, 350)
txt("D-01 DEGAZÖR", 14900, DYC + 300, 200)
txt("5 m³ - 105 °C - 0,3 bar", 14900, DYC - 50, 150)
txt("PLATFORM +3,50", 14000, PY1 + 300, 160, layer="PLATFORM")
# kondens tankı (platform altında, gizli)
rect(12300, DYC - 700, 14800, DYC + 700, "GIZLI", **HID)
txt("T-01 KONDENS TANKI (kesikli, platform altında)", 14500, PY2 - 280, 130, layer="GIZLI")
# kondens pompaları (platform altında)
for i, (xx, tag) in enumerate(((15100, "P-101A"), (16000, "P-101B"))):
    rect(xx, 6250, xx + 700, 6700, "GIZLI", **HID)
    circ(xx + 175, 6475, 150, "GIZLI", **HID)
    txt(tag, xx + 350, 6900, 130, layer="GIZLI")
# merdiven
for yy in (6400, 7000):
    ln(PX2, yy, PX2 + 800, yy, "PLATFORM")
for xx in range(PX2 + 100, PX2 + 800, 150):
    ln(xx, 6400, xx, 7000, "PLATFORM")
txt("MERDİVEN", PX2 + 1050, 6700, 140, align=TA.MIDDLE_LEFT, layer="PLATFORM")

# --- P-201A/B kazan besleme pompaları
for yy, tag in ((4600, "P-201A"), (5300, "P-201B")):
    rect(11000, yy, 11800, yy + 450)
    rect(11100, yy + 50, 11450, yy + 400)
    circ(11625, yy + 225, 140)
    txt(tag, 10900, yy + 225, 140, align=TA.MIDDLE_RIGHT)
txt("besleme pompaları 1 asıl + 1 yedek", 11400, 4300, 130)
# emiş: degazörden
pl([(12700, DYC - 800), (12700, 5175), (12000, 5175)], "BESLEME_SUYU")
pl([(12000, 4825), (12000, 5525)], "BESLEME_SUYU")
pl([(11800, 4825), (12000, 4825)], "BESLEME_SUYU")
pl([(11800, 5525), (12000, 5525)], "BESLEME_SUYU")
arrow(12700, 6300, "d", "BESLEME_SUYU")
# basma: kazan altından arka uçtaki ekonomizere
pl([(11000, 4825), (10600, 4825), (10600, 5525), (11000, 5525)], "BESLEME_SUYU")
pl([(10600, 5525), (10600, 6300), (-700, 6300), (-700, BYC - 400), (-1200, BYC - 400)], "BESLEME_SUYU")
arrow(6000, 6300, "l", "BESLEME_SUYU")
txt("besleme suyu → ekonomizer", 6000, 6500, 120)

# --- BT-01 blöf tankı (kazan arka ucu)
circ(1300, 5300, 350)
txt("BT-01", 1300, 5300, 130)
txt("BLÖF TANKI", 1300, 4800, 120)
pl([(3200, BY1), (3200, 5300), (1650, 5300)], "BLOF")
arrow(2400, 5300, "l", "BLOF")

# --- NS-01 numune soğutucu
rect(800, 10400, 1150, 10750)
txt("NS-01", 975, 10950, 120)

# --- YS-01 yumuşatma
for xx in (18300, 19100):
    circ(xx, 2000, 350)
circ(18700, 3200, 420)
txt("YS-01 YUMUŞATMA (dubleks)", 18700, 1200, 150)
txt("tuz tankı", 18700, 3200, 120)
pl([(18300, 2350), (18300, 4300), (14000, 4300), (14000, DYC - 700)], "YUMUSAK_SU", **HID)
arrow(16000, 4300, "l", "YUMUSAK_SU")

# --- KD-01 kimyasal dozaj
circ(13200, 3000, 300)
rect(13600, 2850, 13900, 3150)
txt("KD-01 KİMYASAL DOZAJ", 13550, 2400, 130)

# --- MCC
rect(5500, 0, 8000, 600)
txt("MCC / ELEKTRİK - KUMANDA PANOSU", 6750, 900, 150)

# --- doğalgaz hattı (brülör degazör tarafında)
GX = 10300
pl([(GX, -T - 900), (GX, BYC - 100), (BX2 + 1200, BYC - 100)], "DOGALGAZ")
valve(GX, -T - 550, "v", "ball")
valve(GX, 1200, "v", "sol")
rect(GX - 150, 7000, GX + 150, 7900, "DOGALGAZ")
txt("gaz hattı", GX - 250, 7450, 100, rot=90)
arrow(GX, 3000, "u", "DOGALGAZ")
txt("DOĞALGAZ GİRİŞİ", GX + 250, -T - 600, 150, align=TA.MIDDLE_LEFT)
txt("ana kesme vanası dışarıda • ~300 Sm³/h", GX + 250, -T - 900, 120, align=TA.MIDDLE_LEFT)
circ(10000, 10400, 200, "SINYAL")
txt("GD", 10000, 10400, 120, layer="SINYAL")
txt("GAZ ALARM (tavan)", 9750, 10400, 120, align=TA.MIDDLE_RIGHT, layer="SINYAL")
pl([(10000, 10200), (10000, 9450), (10500, 9450), (10500, 1200), (GX + 250, 1200)], "SINYAL",
   linetype="DASHDOT", ltscale=20)

# --- kesit çizgisi
for xx, flip in ((-3600, 1), (W + T + 600, -1)):
    ln(xx, 6200, xx, 7200, "OLCU")
    arrow(xx, 6100, "u", "OLCU", 300)
    txt("A", xx, 7500, 300, layer="OLCU")

# --- ölçüler
dim((0, 0), (W, 0), (0, -2600))
dim((0, 0), (0, H), (-4300, 0), angle=90)
dim((0, BYC), (BX1 - 500, BYC), (0, BY2 + 600))
dim((BX2 + 1200, BYC), (12000, BYC), (0, 6700), text="<>")
dim((BX1, BY2), (BX2, BY2), (0, BY2 + 600))
dim((PX1, PY2), (PX2, PY2), (0, PY2 + 500))
dim((PX1, PY1), (PX1, PY2), (PX1 - 500, 0), angle=90)

txt("YERLEŞİM PLANI", W / 2, -4000, 420)
txt("Ölçek 1/50 (A1)   -   ölçüler mm", W / 2, -4550, 200)

# ===================================================================
#  2) TESİSAT AKIŞ ŞEMASI - YAN GÖRÜNÜŞ (A-A, şematik)
# ===================================================================
OX, OY = 0, -17500
ROOF = 8000

# zemin, duvar, çatı
rect(-T, -400, W + T, 0, "DUVAR")
hz = msp.add_hatch(color=8, dxfattribs={"layer": "DUVAR"})
hz.paths.add_polyline_path([P(-T, -400), P(W + T, -400), P(W + T, 0), P(-T, 0)], is_closed=True)
hz.set_pattern_fill("AR-CONC", scale=4, color=8)
rect(-T, 0, 0, ROOF, "DUVAR")
rect(W, 0, W + T, ROOF, "DUVAR")
rect(-T, ROOF, W + T, ROOF + 300, "DUVAR")
level(-3800, 0, "±0,00", right=False)
level(-3800, ROOF, "+8,00 tavan", right=False)

# --- kazan (brülör sağda / degazör tarafı, baca solda)
rect(3200, 0, 8300, 500, "EKIPMAN")
hk = msp.add_hatch(color=8, dxfattribs={"layer": "EKIPMAN"})
hk.paths.add_polyline_path([P(3200, 0), P(8300, 0), P(8300, 500), P(3200, 500)], is_closed=True)
hk.set_pattern_fill("AR-CONC", scale=2, color=8)
rect(3000, 500, 8500, 2700)
ln(3150, 500, 3150, 2700, "EKIPMAN"); ln(8350, 500, 8350, 2700, "EKIPMAN")
pl([(3500, 1150), (7900, 1150), (7900, 1650), (3500, 1650)], "GIZLI", **HID)
txt("K-01 BUHAR KAZANI", 5750, 2150, 220)
txt("4000 kg/h  •  6 bar  •  165 °C", 5750, 1850, 160)
txt("ocak (alev borusu)", 5700, 1400, 120, layer="GIZLI")
rect(2500, 1200, 3000, 2700)                         # arka duman sandığı
# brülör (sağ)
rect(8500, 1250, 9700, 1950)
rect(8900, 1950, 9500, 2350)
txt("BR-01", 9100, 1600, 150)
txt("brülör", 9200, 2150, 110)
# seviye göstergesi + PI
rect(8550, 2000, 8650, 2650, "VANA")
inst(9200, 2900, "LG", 8650, 2600)
inst(7600, 3300, "PI", 7600, 2700)
# buhar çıkışı + ana buhar vanası -> kollektör
rect(8000, 2700, 8200, 2950)
pl([(8100, 2950), (8100, 4400)], "BUHAR")
valve(8100, 3300, "v")
txt("ana buhar vanası", 8230, 3300, 95, align=TA.MIDDLE_LEFT)
arrow(8100, 4150, "u", "BUHAR")
# emniyet ventilleri
for xx in (6300, 6800):
    rect(xx - 80, 2700, xx + 80, 2850)
    relief(xx, 2850)
    pl([(xx + 100, 2950), (xx + 100, 3400)], "BUHAR")
    arrow(xx + 100, 3350, "u", "BUHAR", 150)
txt("emniyet ventilleri x2", 6550, 3600, 120)

# --- SH-01 buhar kollektörü: kazan ile degazör arasında, duvarda
rect(7800, 4400, 10400, 4650)
txt("SH-01 BUHAR KOLLEKTÖRÜ DN200", 9100, 4250, 120)
txt("(kazan-degazör arası duvarda)", 9100, 4800, 100)
for xx, s_, zt in ((8500, "PROSES-1", 6450), (9200, "PROSES-2", 6750), (9900, "YEDEK", 6450)):
    pl([(xx, 4650), (xx, 6300)], "BUHAR")
    valve(xx, 5300, "v")
    arrow(xx, 5900, "u", "BUHAR")
    txt(s_, xx, zt, 115)
inst(7700, 5300, "PI", 7900, 4650)
pl([(7900, 4400), (7900, 4100)], "KONDENS")
rect(7800, 3950, 8000, 4100, "VANA")
txt("KT", 7900, 4025, 80, layer="VANA")
txt("kondenstop", 7750, 4025, 95, align=TA.MIDDLE_RIGHT)

# degazör ısıtma buharı: kollektörden PRV ile (kısa hat)
pl([(10400, 4525), (10550, 4525), (10550, 6900), (12300, 6900), (12300, 4600), (12500, 4600)], "BUHAR")
valve(10550, 5600, "v")
strainer(10950, 6900)
valve(11400, 6900, "h", "prv")
valve(11850, 6900, "h")
txt("PRV-01  6 → 0,3 bar", 11400, 7350, 130)
txt("degazör ısıtma", 11400, 6650, 100)
arrow(12300, 5600, "d", "BUHAR")

# --- duman kanalı (yatay, duvardan geçer) + ekonomizer + baca (bina dışında)
rect(-1200, 1700, 2500, 2300, "BACA")
hw = msp.add_hatch(dxfattribs={"layer": "BACA"})
hw.rgb = (235, 235, 235)
hw.paths.add_polyline_path([P(-T, 1700), P(0, 1700), P(0, 2300), P(-T, 2300)], is_closed=True)
txt("duman kanalı", 1500, 2450, 110, layer="BACA")
arrow(1500, 2000, "l", "BACA", 220)
arrow(-700, 2000, "l", "BACA", 220)
txt("duvar geçişi", -150, 1500, 90, layer="BACA")
# ekonomizer (dış, köşede, dikey)
rect(-2600, 1200, -1200, 3300)
for yy in range(1400, 3200, 220):
    pl([(-2550, yy), (-1250, yy + 110)], "EKIPMAN")
for xx in (-2500, -1300):
    ln(xx, 0, xx, 1200, "EKIPMAN")
txt("EKO-01", -1900, 3100, 130)
txt("EKONOMİZER", -2700, 2600, 120, align=TA.MIDDLE_RIGHT)
txt("(bina dışı)", -2700, 2380, 100, align=TA.MIDDLE_RIGHT)
pl([(-1900, 1200), (-1900, 900)], "BLOF")
txt("drenaj", -1800, 950, 90, align=TA.MIDDLE_LEFT)
# baca (dış duvar boyunca, çatı üstü)
rect(-2200, 3300, -1600, 9800, "BACA")
pl([(-2350, 9900), (-1450, 9900)], "BACA")
pl([(-2350, 9900), (-1900, 10200), (-1450, 9900)], "BACA")
ln(-1900, 9800, -1900, 9900, "BACA")
txt("B-01 BACA Ø600", -1450, 9300, 140, align=TA.MIDDLE_LEFT)
txt("(dış duvar boyunca, paslanmaz, izoleli)", -1450, 9000, 110, align=TA.MIDDLE_LEFT)
txt("baca gazı ~130 °C", -1450, 8750, 110, align=TA.MIDDLE_LEFT)
for yy in (4500, 6000, 7500):
    arrow(-1900, yy, "u", "BACA", 220)
inst(-2900, 5000, "TI", -2200, 4800)

# besleme suyu: eko çıkış (alt, sıcak uç) -> kazan
pl([(-1200, 1400), (-500, 1400), (-500, 3000), (3600, 3000), (3600, 2700)], "BESLEME_SUYU")
valve(3600, 2850, "v", "check", 130)
arrow(1500, 3000, "r", "BESLEME_SUYU", 160)

# --- BT-01 blöf tankı (arka uç)
rect(1000, 300, 1700, 1500)
pl([(1050, 0), (1050, 300)], "EKIPMAN"); pl([(1650, 0), (1650, 300)], "EKIPMAN")
txt("BT-01", 1350, 1050, 130)
txt("blöf", 1350, 800, 110)
pl([(3100, 500), (3100, 250), (1850, 250), (1850, 900), (1700, 900)], "BLOF")
valve(2700, 250, "h", "ball", 160)
valve(2300, 250, "h", "gate", 160)
txt("dip blöf", 2500, 520, 100)
pl([(1350, 1500), (1350, 1650)], "HAVA_ATM")
arrow(1350, 1600, "u", "HAVA_ATM", 120)
txt("ATM. (dışarı)", 1450, 1580, 85, align=TA.MIDDLE_LEFT)

# --- platform
rect(12000, 3300, 17000, 3500, "PLATFORM")
for xx in (12000, 16800):
    rect(xx, 0, xx + 200, 3300, "PLATFORM")
ln(12000, 4600, 17000, 4600, "PLATFORM"); ln(12000, 4050, 17000, 4050, "PLATFORM")
for xx in range(12000, 17001, 1000):
    ln(xx, 3500, xx, 4600, "PLATFORM")
# merdiven
ln(17000, 0, 17000, 4600, "PLATFORM"); ln(17500, 0, 17500, 4600, "PLATFORM")
for zz in range(300, 3500, 300):
    ln(17000, zz, 17500, zz, "PLATFORM")
txt("degazör platformu +3,50", 14500, 3050, 130, layer="PLATFORM")

# --- D-01 degazör
for xx in (13000, 15100):
    rect(xx, 3500, xx + 400, 3800, "EKIPMAN")
rect(12500, 3800, 16000, 5400)
for xe, sg in ((12500, -1), (16000, 1)):
    pl([(xe + sg * 400 * math.cos(math.radians(a)), 4600 + 800 * math.sin(math.radians(a)))
        for a in range(-90, 91, 10)], "EKIPMAN")
rect(12850, 5400, 13550, 6500)                        # degazör kulesi
for zz in (5650, 5900, 6150):
    pl([(12900, zz), (13500, zz)], "GIZLI", **HID)
txt("D-01 DEGAZÖR", 14700, 4850, 190)
txt("depo 5 m³ • 0,3 bar • 105 °C", 14700, 4450, 140)
txt("degazör kulesi", 13200, 6700, 100)
# tahliye (vent)
pl([(13200, 6500), (13200, 8800)], "HAVA_ATM")
valve(13200, 7300, "v", "gate", 160)
arrow(13200, 8600, "u", "HAVA_ATM", 150)
txt("vent (çatıdan dışarı)", 13350, 8500, 110, align=TA.MIDDLE_LEFT)
# emniyet + göstergeler
relief(15500, 5400, 180)
txt("EV", 15800, 5600, 100)
inst(16450, 5700, "PI", 15900, 5400)
inst(16500, 4200, "TI", 16300, 4400)
rect(16100, 3900, 16200, 5300, "VANA")
txt("LG", 16150, 3750, 90, layer="VANA")

# --- T-01 kondens tankı (platform altı)
for xx in (12700, 14100):
    rect(xx, 0, xx + 300, 300, "EKIPMAN")
rect(12300, 300, 14800, 1700)
txt("T-01 KONDENS TANKI", 13550, 1150, 160)
txt("3 m³ atmosferik", 13550, 850, 120)
pl([(12600, 1700), (12600, 2400)], "HAVA_ATM")
arrow(12600, 2350, "u", "HAVA_ATM", 150)
txt("ATM.", 12600, 2550, 100)
inst(13100, 2600, "LT", 13100, 1700)
# taşma / drenaj
pl([(12300, 450), (12200, 450)], "KONDENS")

# kondens dönüşü (proses)
pl([(W + T + 600, 2300), (14400, 2300), (14400, 1700)], "KONDENS")
arrow(18500, 2300, "l", "KONDENS")
txt("PROSESTEN KONDENS DÖNÜŞÜ", W + T + 700, 2300, 150, align=TA.MIDDLE_LEFT)
# yumuşak su (takviye)
pl([(18300, 1800), (18300, 1950), (14000, 1950), (14000, 1700)], "YUMUSAK_SU")
valve(15000, 1950, "h", "sol", 160)
arrow(16500, 1950, "l", "YUMUSAK_SU", 160)
txt("takviye suyu (seviye kontrollü)", 15500, 2120, 100, align=TA.MIDDLE_LEFT)

# --- YS-01 yumuşatma
for xx in (18100, 18800):
    rect(xx - 250, 0, xx + 250, 1800)
rect(19300, 0, 19900, 1200)
txt("YS-01", 18450, 900, 130)
txt("tuz", 19600, 600, 100)
pl([(W + T + 600, 900), (19950, 900)], "YUMUSAK_SU")
txt("ŞEBEKE SUYU", W + T + 700, 900, 140, align=TA.MIDDLE_LEFT)
pl([(18100, 1800), (18100, 1950), (18300, 1950)], "YUMUSAK_SU")

# --- P-101A/B kondens pompaları
for cx, tag in ((15450, "P-101A"), (16350, "P-101B")):
    pump(cx, 600, tag)
# emiş kollektörü
pl([(14800, 450), (14950, 450), (14950, 150), (15900, 150)], "KONDENS")
for bx, cx in ((15000, 15450), (15900, 16350)):
    pl([(bx, 150), (bx, 600), (cx - 280, 600)], "KONDENS")
    valve(bx, 400, "v", "gate", 140)
# basma
for cx in (15450, 16350):
    pl([(cx, 880), (cx, 1350)], "KONDENS")
    valve(cx, 1080, "v", "check", 130)
pl([(15450, 1350), (16550, 1350), (16550, 6900), (13450, 6900), (13450, 6500)], "KONDENS")
valve(16550, 2900, "v")
arrow(16550, 4900, "u", "KONDENS")
arrow(14500, 6900, "l", "KONDENS")
txt("kondens → degazör", 14900, 7050, 110)

# --- P-201A/B kazan besleme pompaları
for cx, tag in ((10900, "P-201A"), (11600, "P-201B")):
    pump(cx, 600, tag, 260)
pl([(12800, 3800), (12800, 3100), (11950, 3100), (11950, 150), (10500, 150)], "BESLEME_SUYU")
valve(12800, 3600, "v", "gate", 160)
arrow(11950, 2000, "d", "BESLEME_SUYU")
for bx, cx in ((10500, 10900), (11200, 11600)):
    pl([(bx, 150), (bx, 600), (cx - 260, 600)], "BESLEME_SUYU")
    valve(bx, 400, "v", "gate", 130)
pl([(11400, 2400), (11950, 2400)], "SINYAL")
arrow(11800, 2400, "r", "SINYAL", 130)
txt("KD-01 dozaj", 11350, 2400, 100, align=TA.MIDDLE_RIGHT)
for cx in (10900, 11600):
    pl([(cx, 860), (cx, 1350)], "BESLEME_SUYU")
    valve(cx, 1080, "v", "check", 120)
# basma -> arka uçtaki ekonomizere (kollektör hattı üzerinden köprü ile)
pl([(11600, 1350), (10700, 1350), (10700, 3800), (8220, 3800)], "BESLEME_SUYU")
msp.add_arc(P(8100, 3800), 120, 0, 180, dxfattribs={"layer": "BESLEME_SUYU"})
pl([(7980, 3800), (-800, 3800), (-800, 2900), (-1200, 2900)], "BESLEME_SUYU")
valve(10700, 2900, "v")
arrow(10700, 3300, "u", "BESLEME_SUYU")
arrow(5000, 3800, "l", "BESLEME_SUYU", 160)
txt("besleme suyu ~105 °C → ekonomizer", 5000, 3950, 100)
inst(11100, 3500, "PI", 10700, 3400)

# --- doğalgaz hattı (brülör tarafı, degazöre bakar)
GXE = 10200
pl([(GXE, 300), (GXE, 1600), (9700, 1600)], "DOGALGAZ")
circ(GXE, 300, 60, "DOGALGAZ")
valve(GXE, 500, "v", "ball", 160)
valve(GXE, 900, "v", "sol", 160)
rect(9800, 1500, 10100, 1700, "DOGALGAZ")
txt("multibloc", 9950, 1820, 85)
inst(9950, 2700, "PS", 9950, 1700)
txt("DOĞALGAZ (ön duvardan)", 10100, 150, 100, align=TA.MIDDLE_RIGHT)
circ(10200, 7800, 200, "SINYAL")
txt("GD", 10200, 7800, 110, layer="SINYAL")
txt("gaz alarmı → selenoid", 10450, 7800, 100, align=TA.MIDDLE_LEFT, layer="SINYAL")
pl([(10200, 7600), (10200, 7300), (10400, 7300), (10400, 1020)], "SINYAL", linetype="DASHDOT", ltscale=20)

level(-3800, 3500, "+3,50", right=False)

txt("TESİSAT AKIŞ ŞEMASI  -  A-A YAN GÖRÜNÜŞ (şematik)", W / 2, -1300, 420)
txt("ölçeksiz, pompalar ve vanalar P&ID sembolü ile gösterilmiştir", W / 2, -1850, 200)

# ===================================================================
#  3) EKİPMAN LİSTESİ, NOTLAR, LEJANT, ANTET
# ===================================================================
OX, OY = 0, 0
TX = 23500
rows = [
    ("K-01", "Buhar kazanı, 3 geçişli alev-duman borulu, 4000 kg/h, 6 bar işletme, 165 °C doymuş buhar, ~2,6 MW", "1"),
    ("BR-01", "Doğalgaz brülörü, modülasyonlu, ~3,0 MW, ~300 Sm³/h, O2 trim opsiyon", "1"),
    ("EKO-01", "Ekonomizer, bina dışında baca dibinde (yatay duman kanalı sonrası), baca gazı ~240 → ~130 °C, besleme suyu 105 → ~135 °C", "1"),
    ("B-01", "Baca Ø600, dış duvar boyunca, paslanmaz, izoleli, çatıdan min. +1,5 m", "1"),
    ("D-01", "Termal degazör, kule + 5 m³ depo, 0,3 bar / 105 °C, platform +3,50", "1"),
    ("T-01", "Kondens tankı, atmosferik, 3 m³, paslanmaz, platform altında", "1"),
    ("P-101A/B", "Kondens transfer pompası, ~5 m³/h, ~25 mSS, 1 asıl + 1 yedek", "2"),
    ("P-201A/B", "Kazan besleme pompası, çok kademeli, ~5 m³/h, ~90 mSS, frekans kontrollü, 1 asıl + 1 yedek", "2"),
    ("SH-01", "Buhar kollektörü DN200, 3 çıkış + drenaj / kondenstop", "1"),
    ("PRV-01", "Basınç düşürücü 6 → 0,3 bar (degazör ısıtma buharı)", "1"),
    ("BT-01", "Blöf tankı Ø700, dip blöf (hızlı açılır vana) + yüzey (TDS) blöf", "1"),
    ("YS-01", "Dubleks yumuşatma cihazı + tuz tankı, ~2 m³/h", "1"),
    ("KD-01", "Kimyasal dozaj ünitesi (oksijen tutucu / pH), besleme hattına", "1"),
    ("NS-01", "Numune soğutucu (kazan suyu analizi)", "1"),
    ("GD-01", "Gaz alarm dedektörü + gaz selenoid vanası", "1"),
    ("MCC", "Elektrik / kumanda panosu", "1"),
]
y0 = H + 300
rect(TX, y0 - 600 - len(rows) * 420, TX + 14500, y0, "CERCEVE")
txt("EKİPMAN LİSTESİ", TX + 7250, y0 - 300, 260)
ln(TX, y0 - 600, TX + 14500, y0 - 600, "CERCEVE")
for i, (tag, desc, qty) in enumerate(rows):
    yy = y0 - 600 - i * 420
    ln(TX, yy - 420, TX + 14500, yy - 420, "YAZI")
    txt(tag, TX + 150, yy - 210, 150, align=TA.MIDDLE_LEFT)
    txt(desc, TX + 1700, yy - 210, 130, align=TA.MIDDLE_LEFT)
    txt(qty, TX + 14200, yy - 210, 150)
ln(TX + 1550, y0 - 600, TX + 1550, y0 - 600 - len(rows) * 420, "YAZI")
ln(TX + 13900, y0 - 600, TX + 13900, y0 - 600 - len(rows) * 420, "YAZI")

# lejant
LY = y0 - 600 - len(rows) * 420 - 600
rect(TX, LY - 4300, TX + 6900, LY, "CERCEVE")
txt("LEJANT", TX + 3450, LY - 300, 240)
leg = [("BUHAR", "Buhar"), ("BESLEME_SUYU", "Kazan besleme suyu"), ("KONDENS", "Kondens"),
       ("YUMUSAK_SU", "Yumuşak / takviye suyu"), ("DOGALGAZ", "Doğalgaz"), ("BLOF", "Blöf"),
       ("HAVA_ATM", "Atmosfere tahliye"), ("SINYAL", "Sinyal / kumanda")]
for i, (lay, s) in enumerate(leg):
    yy = LY - 750 - i * 430
    ln(TX + 300, yy, TX + 1600, yy, lay)
    txt(s, TX + 1900, yy, 140, align=TA.MIDDLE_LEFT)
# sembol lejantı
SX = TX + 7300
rect(SX, LY - 4300, TX + 14500, LY, "CERCEVE")
txt("SEMBOLLER", SX + 3600, LY - 300, 240)
syms = [("gate", "Sürgülü / kapama vanası"), ("check", "Çek valf"), ("ball", "Küresel vana"),
        ("sol", "Selenoid vana"), ("prv", "Basınç düşürücü"), ("str", "Pislik tutucu"),
        ("rel", "Emniyet ventili"), ("pmp", "Pompa")]
for i, (k, s) in enumerate(syms):
    yy = LY - 750 - i * 430
    x = SX + 600
    if k in ("gate", "check", "ball", "sol", "prv"):
        ln(x - 300, yy, x + 300, yy, "YAZI")
        valve(x, yy - (60 if k in ("sol", "prv") else 0), "h", k, 160)
    elif k == "str":
        strainer(x, yy, 160)
    elif k == "rel":
        relief(x, yy - 100, 160)
    else:
        pump(x, yy + 40, "", 130)
    txt(s, SX + 1200, yy, 140, align=TA.MIDDLE_LEFT)

# notlar
NY = LY - 4300 - 500
notes = (
    "NOTLAR\\P"
    "1. Ölçüler mm, kotlar m'dir. Ekipman ölçüleri 4 t/h sınıfı için tipik değerlerdir;\\P"
    "    kesin ölçüler seçilen üreticinin kataloğundan alınmalıdır.\\P"
    "2. Degazör +3,50 m platformdadır; besleme pompası NPSH değeri bu kota göre kontrol edilmelidir.\\P"
    "3. Tüm pompalar 1 asıl + 1 yedektir. Her pompada emiş vanası, basmada çek valf + vana vardır.\\P"
    "4. Kazan önünde brülör sökme ve duman borusu temizliği için servis alanı bırakılmıştır.\\P"
    "5. Doğalgaz: ana kesme vanası bina dışında; gaz alarm dedektörü selenoid vanayı kapatır.\\P"
    "    Alt (taze hava) ve üst (egzoz) havalandırma, gaz dağıtım şirketi şartnamesine göre boyutlandırılmalıdır.\\P"
    "6. Kazan dairesinde iki çıkış vardır, kapılar dışa açılır.\\P"
    "7. Duman kanalı kazan arkasından yatay çıkıp duvardan geçer; ekonomizer ve baca bina dışındadır (yağmur/donma korumalı).\\P"
    "8. Emniyet ventili ve vent tahliyeleri bina dışına, güvenli bir yere verilmelidir.\\P"
    "9. Blöf suyu soğutulmadan kanala verilmez (max. 40 °C).\\P"
    "10. Bu çizim ön tasarım / yerleşim çizimidir. İmalat ve onaydan önce\\P"
    "    yetkili makina mühendisi tarafından kontrol edilmelidir."
)
mtxt(notes, TX, NY, 150, width=14500)

# antet
AY = -5200
rect(TX, AY - 2600, TX + 14500, AY, "CERCEVE")
ln(TX, AY - 1000, TX + 14500, AY - 1000, "CERCEVE")
ln(TX + 9000, AY - 1000, TX + 9000, AY - 2600, "CERCEVE")
txt("DOĞALGAZLI BUHAR KAZAN DAİRESİ", TX + 7250, AY - 500, 330)
txt("Yerleşim planı + tesisat akış şeması", TX + 4500, AY - 1450, 180)
txt("4000 kg/h • 6 bar • 165 °C • ekonomizerli", TX + 4500, AY - 1850, 160)
txt("Degazör platform üstü / kondens tankı altı", TX + 4500, AY - 2250, 160)
txt("Çizim no: KD-001", TX + 9200, AY - 1400, 160, align=TA.MIDDLE_LEFT)
txt("Rev: 0 - Ön tasarım", TX + 9200, AY - 1800, 160, align=TA.MIDDLE_LEFT)
txt("Tarih: 28.11.2026", TX + 9200, AY - 2200, 160, align=TA.MIDDLE_LEFT)

# ===================================================================
OUT = "buhar_kazan_dairesi"
doc.saveas(OUT + ".dxf")
print("DXF yazıldı:", OUT + ".dxf")

# ---------------------------------------------------------------- önizleme
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, LineweightPolicy

fig = plt.figure()
ax = fig.add_axes([0, 0, 1, 1])
cfg = Configuration(background_policy=BackgroundPolicy.WHITE,
                    lineweight_policy=LineweightPolicy.RELATIVE, lineweight_scaling=1.2)
Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(msp, finalize=True)

views = {
    "tumu": (-5800, -19500, 38500, 13500),
    "plan": (-5800, -5000, 22200, 13000),
    "sema": (-5800, -19500, 25000, -7200),
}
with PdfPages(OUT + ".pdf") as pdf:
    for name, (x1, y1, x2, y2) in views.items():
        ax.set_xlim(x1, x2)
        ax.set_ylim(y1, y2)
        wmm, hmm = x2 - x1, y2 - y1
        fig.set_size_inches(16, 16 * hmm / wmm)
        fig.savefig(f"{OUT}_{name}.png", dpi=220 if name != "tumu" else 180, facecolor="white")
        pdf.savefig(fig, facecolor="white")
        print("PNG:", f"{OUT}_{name}.png")
