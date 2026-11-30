# -*- coding: utf-8 -*-
"""
Doğalgazlı buhar kazan dairesi çizimi (DXF + PNG/PDF önizleme)

Kazan  : 4000 kg/h, 6 bar, 165 °C doymuş buhar, ekonomizerli
Degazör: platform üstünde (+3,00), kondens tankı altında - fotoğraflara göre (Omnikel + Riello RS 310)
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



def opening(x1, y1, x2, y2):
    hh = msp.add_hatch(dxfattribs={"layer": "DUVAR"})
    hh.rgb = (255, 255, 255)
    hh.paths.add_polyline_path([P(x1, y1), P(x2, y1), P(x2, y2), P(x1, y2)], is_closed=True)
    ln(x1, y1, x1, y2, "DUVAR")
    ln(x2, y1, x2, y2, "DUVAR")


def louver(x1, y1, x2, y2, vertical=False, step=150):
    """panjur (mavi) - duvar boşluğuna"""
    opening(x1, y1, x2, y2)
    if vertical:
        for yy in range(int(y1) + 50, int(y2), step):
            ln(x1, yy, x2, yy + 100, "YUMUSAK_SU")
    else:
        for xx in range(int(x1) + 50, int(x2), step):
            ln(xx, y1, xx + 100, y2, "YUMUSAK_SU")


def head(xe, yc, r, depth, sg, layer="EKIPMAN", vertical=False):
    """bombe kafa (yarım elips). sg: +1 sağa / yukarı, -1 sola / aşağı"""
    pts = []
    for a in range(-90, 91, 10):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts.append((yc + r * s_, xe + sg * depth * c) if vertical else (xe + sg * depth * c, yc + r * s_))
    pl(pts, layer)


def hjump(x1, x2, y, layer, jumps, r=120):
    """yatay hat, verilen x'lerde köprü (atlama) ile"""
    xs = sorted(jumps, reverse=x1 > x2)
    cur = x1
    for j in xs:
        a, b = (j - r, j + r) if x2 > x1 else (j + r, j - r)
        pl([(cur, y), (a, y)], layer)
        msp.add_arc(P(j, y), r, 0, 180, dxfattribs={"layer": layer})
        cur = b
    pl([(cur, y), (x2, y)], layer)


# ===================================================================
#  1) YERLEŞİM PLANI  (fotoğraflara göre)
# ===================================================================
W, H, T = 18500, 6500, 300
OX, OY = 0, 0

rect(-T, -T, W + T, H + T, "DUVAR")
rect(0, 0, W, H, "DUVAR")
h = msp.add_hatch(color=8, dxfattribs={"layer": "DUVAR"})
h.paths.add_polyline_path([P(-T, -T), P(W + T, -T), P(W + T, H + T), P(-T, H + T)], is_closed=True)
h.paths.add_polyline_path([P(0, 0), P(W, 0), P(W, H), P(0, H)], is_closed=True)
h.set_pattern_fill("ANSI31", scale=25, color=8)

# ana giriş: alt duvar, brülör önü (çift kanat 1800, dışa açılır)
DX1, DX2 = 9950, 11750
opening(DX1, -T, DX2, 0)
ln(DX1, -T, DX1, -T - 900, "EKIPMAN"); ln(DX2, -T, DX2, -T - 900, "EKIPMAN")
msp.add_arc(P(DX1, -T), 900, 270, 360, dxfattribs={"layer": "EKIPMAN"})
msp.add_arc(P(DX2, -T), 900, 180, 270, dxfattribs={"layer": "EKIPMAN"})
txt("ANA GİRİŞ", (DX1 + DX2) / 2, -T - 1150, 160)
txt("(çift kanat, dışa açılır)", (DX1 + DX2) / 2, -T - 1380, 110)
# acil çıkış: kazan yanı, alt duvar
opening(4300, -T, 5300, 0)
ln(4300, -T, 4300, -T - 1000, "EKIPMAN")
msp.add_arc(P(4300, -T), 1000, 270, 360, dxfattribs={"layer": "EKIPMAN"})
txt("ACİL ÇIKIŞ", 4800, -T - 1250, 150)
# havalandırma panjurları
louver(W, 3500, W + T, 5500, vertical=True)
txt("PANJUR", W + T + 200, 4600, 120, align=TA.MIDDLE_LEFT)
txt("(alt havalandırma)", W + T + 200, 4380, 100, align=TA.MIDDLE_LEFT)
louver(2500, H, 4500, H + T)
txt("ÜST HAVALANDIRMA", 3500, H + T + 220, 140)

# --- K-01 kazan: brülör degazöre bakar
BX1, BX2, BY1, BY2 = 2400, 8000, 1600, 4000
BYC = (BY1 + BY2) / 2
rect(BX1, BY1, BX2, BY2)
rect(BX1 + 200, BY1 - 80, BX2 - 200, BY2 + 80, "GIZLI", **HID)   # şase rayları
for xx in (BX1 + 150, BX2 - 150):
    ln(xx, BY1, xx, BY2, "EKIPMAN")
rect(2000, BY1 + 300, BX1, BY2 - 300)                               # arka duman sandığı
txt("K-01  BUHAR KAZANI", (BX1 + BX2) / 2, BYC + 350, 210)
txt("Omnikel • 4000 kg/h • 6 bar", (BX1 + BX2) / 2, BYC - 50, 160)
txt("3 geçişli alev-duman borulu", (BX1 + BX2) / 2, BYC - 380, 140)
rect(6800, BYC + 650, 7800, BYC + 850, "BUHAR")                    # üst manifold
for yy in (BY1 - 150, BY2 + 150):                                   # seviye şişeleri
    circ(7750, yy, 130, "VANA")
txt("LG", 7750, BY2 + 400, 100, layer="VANA")
# brülör + VFD + gaz kontrol hattı
rect(BX2, BYC - 450, BX2 + 1600, BYC + 450)
rect(BX2 + 300, BYC - 750, BX2 + 900, BYC - 450)                   # fan motoru
rect(BX2 + 200, BYC + 500, BX2 + 500, BYC + 900, "VANA")           # VFD
txt("VFD", BX2 + 350, BYC + 1050, 100)
txt("BR-01", BX2 + 800, BYC + 120, 150)
txt("Riello RS 310", BX2 + 800, BYC - 180, 110)
rect(BX2 + 700, BYC + 500, BX2 + 1400, BYC + 750, "DOGALGAZ")      # gaz kontrol hattı
# kimyasal bidonları, yangın tüpü, numune soğutucu
rect(8300, 150, 9900, 800, "EKIPMAN")
txt("kimyasal bidonları", 9100, 475, 110)
circ(12050, 450, 150, "EKIPMAN"); txt("YT", 12050, 450, 90)
rect(9300, 900, 9650, 1200); txt("NS-01", 9475, 1050, 80)

# --- ekonomizer: kazan arkasında yere oturan dikey kutu; kanal yatay girer/çıkar, duvardan dışarı
rect(1700, BYC - 300, 2000, BYC + 300, "BACA")
rect(600, BYC - 650, 1700, BYC + 650)
pl([(600, BYC - 650), (1700, BYC + 650)], "EKIPMAN")
pl([(600, BYC + 650), (1700, BYC - 650)], "EKIPMAN")
txt("EKO-01", 1150, BYC + 850, 120)
rect(-T, BYC - 300, 600, BYC + 300, "BACA")
arrow(150, BYC, "l", "BACA", 180)
rect(-1300, BYC - 500, -300, BYC + 500, "GIZLI", **HID)
pl([(-1300, BYC - 500), (-300, BYC + 500)], "GIZLI", **HID)
circ(-800, BYC, 300, "BACA"); circ(-800, BYC, 360, "BACA")
txt("B-01 BACA Ø600", -1400, BYC - 800, 120)
txt("(dışarıda, çelik kafes)", -1400, BYC - 1000, 100)
# kazan yan merdiveni (kazan üstüne çıkış)
for yy in (1150, 1500):
    ln(3000, yy, 4300, yy, "PLATFORM")
for xx in range(3100, 4300, 200):
    ln(xx, 1150, xx, 1500, "PLATFORM")
txt("kazan üstü merdiveni", 3650, 1000, 90, layer="PLATFORM")
# blöf tankı
circ(900, 800, 400)
txt("BT-01", 900, 800, 110)
pl([(2600, BY1), (2600, 800), (1300, 800)], "BLOF")
arrow(2000, 800, "l", "BLOF", 160)

# --- buhar ana hattı: manifold -> duvar boyunca yüksek kot -> kollektör
SHX1, SHX2, SHY = 10500, 13600, 5775
pl([(7300, BYC + 850), (7300, 6150), (10800, 6150), (10800, SHY + 125)], "BUHAR")
arrow(9000, 6150, "r", "BUHAR")
circ(8300, 6150, 130, "VANA"); txt("FT", 8300, 6150, 80, layer="VANA")
txt("buhar ana hattı (duvarda, yüksek kot)", 8400, 5900, 110)
# --- SH-01 kollektör (ayaklı, duvar önünde) - videoya göre ağız düzeni
rect(SHX1, SHY - 125, SHX2, SHY + 125)
rect(10950, SHY - 100, 11150, SHY + 100, "EKIPMAN")              # ayak
for xx, r_, lay in ((10800, 150, "BUHAR"), (11300, 150, "BUHAR"), (11750, 90, "BUHAR"),
                    (12100, 90, "VANA"), (12400, 90, "VANA"), (12900, 110, "BUHAR"), (13300, 110, "BUHAR")):
    circ(xx, SHY, r_, lay)
for xx in (12100, 12400):
    ln(xx - 90, SHY, xx + 90, SHY, "VANA")                         # kör flanş
txt("SH-01 KOLLEKTÖR (ayaklı)", (SHX1 + SHX2) / 2, SHY - 420, 120)
txt("giriş • P1 üretim + bypass • 2 kör • P2→degazör • P3→kondens t.", (SHX1 + SHX2) / 2, SHY - 620, 85)
# bypass (P1 vanası etrafından) -> üretim
pl([(11750, SHY + 90), (11750, 6050), (11300, 6050), (11300, SHY + 150)], "BUHAR")
txt("bypass", 11525, 6200, 80, layer="BUHAR")
# P2 -> degazör (PRV)
pl([(12900, SHY + 110), (12900, 6150), (16700, 6150), (16700, 2600)], "BUHAR")
txt("P2 → PRV → degazör", 14200, 6330, 90, layer="BUHAR")
# P3 -> kondens tankı
pl([(13300, SHY - 110), (13300, 5500), (15900, 5500), (15900, 5000)], "BUHAR", **HID)
txt("P3 → T-01", 14900, 5650, 80, layer="BUHAR")

# --- gaz hattı: çatıdan iniş, duvar boyunca, RMS duvarda, brülöre
GY = 6330
circ(10900, GY, 100, "DOGALGAZ")
txt("çatıdan", 10900, GY - 260, 90, layer="DOGALGAZ")
pl([(10800, GY), (9300, GY), (9300, BYC + 750)], "DOGALGAZ")
rect(9650, GY - 130, 10200, GY + 130, "DOGALGAZ")
txt("RMS", 9925, GY - 330, 100, layer="DOGALGAZ")
valve(10450, GY, "h", "ball", 160)
arrow(9300, 4800, "d", "DOGALGAZ")
circ(9900, 5000, 180, "SINYAL"); txt("GD", 9900, 5000, 100, layer="SINYAL")

# --- platform: degazör üstte, kondens tankı altta; sağ duvar dibinde (flaş buhar / vent direkt duvar dışına)
PX1, PX2, PY1, PY2 = 15200, 18200, 1100, 5900
rect(PX1, PY1, PX2, PY2, "PLATFORM")
hp = msp.add_hatch(color=30, dxfattribs={"layer": "PLATFORM"})
hp.paths.add_polyline_path([P(PX1, PY1), P(PX2, PY1), P(PX2, PY2), P(PX1, PY2)], is_closed=True)
hp.set_pattern_fill("ANSI37", scale=60, color=30)
hp.rgb = (230, 200, 160)
for xx in (PX1, PX2 - 150):
    for yy in (PY1, PY2 - 150):
        rect(xx, yy, xx + 150, yy + 150, "PLATFORM")
DXC = 16700
rect(DXC - 900, 1500, DXC + 900, 5600)
head(1500, DXC, 900, 300, -1, vertical=True)
head(5600, DXC, 900, 300, 1, vertical=True)
circ(DXC, 2200, 400)
txt("D-01 DEGAZÖR", DXC, 4300, 170)
txt("(üstte, +3,00)", DXC, 4000, 120)
rect(DXC - 1000, 1700, DXC + 1000, 5300, "GIZLI", **HID)
txt("T-01 KONDENS TANKI (altta)", DXC, 3300, 110, layer="GIZLI")
txt("PLATFORM +3,00", PX1 + 250, 3500, 110, layer="PLATFORM", rot=90)
# flaş buhar / vent hatları: duvardan dışarı
pl([(DXC, 2200), (W + T + 900, 2200)], "HAVA_ATM"); arrow(W + T + 700, 2200, "r", "HAVA_ATM", 180)
pl([(DXC + 1000, 3100), (W + T + 900, 3100)], "HAVA_ATM", **HID); arrow(W + T + 700, 3100, "r", "HAVA_ATM", 180)
txt("degazör vent / flaş buhar → dışarı", W + T + 1000, 2200, 100, align=TA.MIDDLE_LEFT)
txt("kondens tankı flaş buharı → dışarı", W + T + 1000, 3100, 100, align=TA.MIDDLE_LEFT)
# merdiven (platformun sol ucu)
for xx in (PX1 + 100, PX1 + 700):
    ln(xx, 300, xx, PY1, "PLATFORM")
for yy in range(400, PY1, 150):
    ln(PX1 + 100, yy, PX1 + 700, yy, "PLATFORM")
txt("MERDİVEN", PX1 + 400, 150, 90, layer="PLATFORM")
# KD-01 dozaj: kondens tankı ile uzun duvar arasında
rect(16200, 150, 17700, 800)
txt("KD-01 DOZAJ", 16950, 560, 110)
txt("(kondens tankı önü)", 16950, 330, 85)
pl([(16200, 475), (15950, 475), (15950, 950)], "SINYAL")

# --- pompa skidleri (degazör önünde)
SKX = 13700
for (y1, y2, tag, sub) in ((3700, 5300, "P-101A/B", "kondens"), (1500, 3100, "P-201A/B", "besleme")):
    rect(SKX, y1, SKX + 1000, y2)
    for yy in (y1 + 400, y2 - 400):
        circ(SKX + 500, yy, 230)
    rect(SKX + 50, (y1 + y2) / 2 - 90, SKX + 950, (y1 + y2) / 2 + 90, "EKIPMAN")
    txt(tag, SKX - 100, (y1 + y2) / 2 + 100, 120, align=TA.MIDDLE_RIGHT)
    txt(sub, SKX - 100, (y1 + y2) / 2 - 120, 100, align=TA.MIDDLE_RIGHT)
pl([(SKX + 1000, 4500), (DXC - 900, 4500)], "KONDENS"); arrow(15300, 4500, "r", "KONDENS", 160)
pl([(DXC - 900, 2300), (SKX + 1000, 2300)], "BESLEME_SUYU"); arrow(15100, 2300, "l", "BESLEME_SUYU", 160)
# besleme -> ekonomizer
pl([(SKX, 2300), (13300, 2300), (13300, 1300), (1600, 1300), (1600, BYC - 700)], "BESLEME_SUYU")
arrow(6000, 1300, "l", "BESLEME_SUYU")
txt("besleme suyu → ekonomizer", 6000, 1450, 100)

# --- MCC kabini (panjurlu, dışarıda)
rect(12000, -1800, 13800, -T, "EKIPMAN")
for xx in range(12100, 13800, 150):
    ln(xx, -1800, xx, -1600, "YUMUSAK_SU")
opening(12400, -T, 13400, 0)
txt("MCC / Siemens HMI", 12900, -1050, 120)
txt("kabini (panjurlu)", 12900, -1300, 100)

# --- yumuşatma (konum varsayım)
for xx in (13950, 14500):
    circ(xx, 750, 270)
rect(14850, 400, 15100, 1000)
txt("YS-01 (konum varsayım)", 14400, 1250, 90)
pl([(14500, 1020), (14500, 1150), (15900, 1150), (15900, 1700)], "YUMUSAK_SU", **HID)

# --- kesit işaretleri
for xx in (-2400, W + T + 700):
    ln(xx, 300, xx, 1100, "OLCU"); arrow(xx, 200, "u", "OLCU", 300); txt("A", xx, 1450, 300, layer="OLCU")
for yy in (-2300, H + T + 700):
    ln(10950, yy, 11650, yy, "OLCU"); arrow(11750, yy, "r", "OLCU", 300); txt("B", 10650, yy, 300, layer="OLCU")

# --- ölçüler
dim((0, 0), (W, 0), (0, -3000))
dim((0, 0), (0, H), (-3300, 0), angle=90)
dim((BX1, BY1), (BX2, BY1), (0, 900))
dim((BX2 + 1600, BYC), (13700, BYC), (0, BYC + 1300), text="<>")
dim((PX1, PY2), (PX2, PY2), (0, 6250))

txt("YERLEŞİM PLANI", W / 2, -4300, 420)
txt("fotoğraflara göre  -  ölçüler mm (tahmini)", W / 2, -4850, 200)

# ===================================================================
#  2) TESİSAT AKIŞ ŞEMASI - A-A (şematik)
# ===================================================================
OX, OY = 0, -17000
ROOF = 8000
WA = 24000
rect(-T, -400, WA + T, 0, "DUVAR")
hz = msp.add_hatch(color=8, dxfattribs={"layer": "DUVAR"})
hz.paths.add_polyline_path([P(-T, -400), P(WA + T, -400), P(WA + T, 0), P(-T, 0)], is_closed=True)
hz.set_pattern_fill("AR-CONC", scale=4, color=8)
rect(-T, 0, 0, ROOF, "DUVAR")
rect(WA, 0, WA + T, ROOF, "DUVAR")
rect(-T, ROOF, WA + T, ROOF + 300, "DUVAR")
for zz, s_ in ((0, "±0,00"), (3000, "+3,00 platform"), (ROOF, "+8,00 çatı")):
    level(-3800, zz, s_, right=False)

# --- kazan
rect(2600, 0, 7800, 120); rect(2600, 380, 7800, 500)               # şase
for xx in (2800, 5200, 7600):
    rect(xx - 60, 120, xx + 60, 380)
rect(2400, 500, 8000, 2900)
ln(2550, 500, 2550, 2900, "EKIPMAN"); ln(7850, 500, 7850, 2900, "EKIPMAN")
pl([(2900, 1200), (7500, 1200), (7500, 1750), (2900, 1750)], "GIZLI", **HID)
txt("K-01 BUHAR KAZANI (Omnikel)", 6000, 2350, 190)
txt("4000 kg/h • işletme 6,3 bar / 167 °C", 6000, 2050, 130)
txt("ocak", 5200, 1470, 110, layer="GIZLI")
rect(2000, 1100, 2400, 2900)                                        # duman sandığı
# kazan üstü manifold + göstergeler + emniyet ventilleri
rect(6400, 2900, 7800, 3150, "BUHAR")
inst(6600, 3700, "PI", 6600, 3150); inst(7600, 3700, "PI", 7600, 3150)
inst(7100, 3550, "PS", 7100, 3150)
for xx in (5600, 6000):
    rect(xx - 70, 2900, xx + 70, 3020)
    relief(xx, 3020, 170)
    pl([(xx + 85, 3100), (xx + 85, 3500)], "BUHAR")
    arrow(xx + 85, 3450, "u", "BUHAR", 130)
txt("emniyet ventilleri", 5800, 3700, 100)
rect(7900, 1700, 8000, 2700, "VANA")
inst(8500, 3300, "LG", 8000, 2700)
inst(3800, 3450, "QT", 3800, 2900)
txt("iletkenlik ~1100 µS/cm", 3800, 3200, 85)
# brülör + VFD
rect(8000, 900, 9600, 2000)
rect(8300, 2000, 8900, 2400)
txt("BR-01", 8800, 1450, 150)
txt("Riello RS 310", 8800, 1150, 100)
rect(9600, 900, 9850, 1700, "VANA"); txt("VFD", 9725, 1850, 90, layer="VANA")

# buhar ana hattı: manifold -> yukarı -> duvar boyunca -> kollektör
pl([(7000, 3150), (7000, 5300), (11000, 5300), (11000, 1400)], "BUHAR")
valve(7000, 3500, "v")
txt("ana buhar vanası", 7130, 4300, 90, align=TA.MIDDLE_LEFT)
circ(9000, 5300, 150, "VANA"); txt("FT", 9000, 5300, 85, layer="VANA")
txt("FT-01 debimetre (~2100 kg/h)", 9000, 5600, 100)
arrow(10200, 5300, "r", "BUHAR"); arrow(11000, 3000, "d", "BUHAR")
txt("buhar ana hattı (duvar boyunca)", 9000, 5000, 100)

# SH-01 kollektör (ayaklı, alçak kot) - videoya göre ağız düzeni
rect(10700, 1100, 13800, 1400)
head(10700, 1250, 150, 120, -1); head(13800, 1250, 150, 120, 1)
rect(11190, 0, 11310, 1100); circ(11250, 30, 1, "EKIPMAN"); rect(10950, 0, 11550, 50)
txt("SH-01 KOLLEKTÖR (ayaklı)", 12250, 850, 110)
# büyük vanalı ağızlar: giriş (kazandan) + PROSES-1
for xx in (11000, 11500):
    valve(xx, 1750, "v", "gate", 220)
    circ(xx, 2050, 130, "VANA")
txt("giriş", 11000, 2350, 85)
pl([(11500, 1400), (11500, 2900)], "BUHAR"); arrow(11500, 2600, "u", "BUHAR", 160)
txt("PROSES-1 → ÜRETİM", 11500, 3100, 100)
# bypass (küçük, dirsekli): P1 vanası etrafından üretim hattına
valve(11950, 1650, "v", "gate", 140); circ(11950, 1850, 80, "VANA")
pl([(11950, 1400), (11950, 2300), (11500, 2300)], "BUHAR")
txt("bypass", 12000, 2450, 80, align=TA.MIDDLE_LEFT)
# 2 kör flanş (yedek)
for xx in (12350, 12700):
    pl([(xx, 1400), (xx, 1650)], "BUHAR")
    rect(xx - 130, 1650, xx + 130, 1720, "VANA")
txt("2 x kör flanş", 12525, 1950, 75)
# PROSES-2 -> degazör (PRV) / PROSES-3 -> kondens tankı
for xx in (13100, 13500):
    valve(xx, 1750, "v", "gate", 160)
    circ(xx, 1950, 90, "VANA")
txt("P2", 13100, 1250, 85); txt("P3", 13500, 1250, 85)
pl([(13500, 1400), (13500, 2700)], "BUHAR")
hjump(13500, 16000, 2700, "BUHAR", [14200])
pl([(16000, 2700), (16000, 2300)], "BUHAR")
arrow(15000, 2700, "r", "BUHAR", 150)
txt("P3 → kondens tankı", 14900, 2850, 85)
# manometreler + basınç şalteri (uç)
inst(14000, 1900, "PI", 13800, 1300)
inst(13780, 2350, "PS", 13780, 1400)
# drenaj ayağı + kondenstop
pl([(11650, 1100), (11650, 300)], "KONDENS")
valve(11650, 700, "v", "gate", 120)
rect(11570, 300, 11730, 450, "VANA")
txt("drenaj / KT", 11800, 380, 80, align=TA.MIDDLE_LEFT)
# degazör ısıtma: kollektör küçük ağzından PRV
pl([(13100, 1400), (13100, 6900), (19300, 6900), (19300, 4600), (19500, 4600)], "BUHAR")
txt("P2 → degazör", 13250, 6000, 90, align=TA.MIDDLE_LEFT)
strainer(14200, 6900)
valve(14800, 6900, "h", "prv")
valve(15400, 6900, "h")
txt("PRV-01 → degazör ısıtma (P2)", 14800, 7350, 120)
arrow(17000, 6900, "r", "BUHAR")

# --- ekonomizer: kazan arkasında yere oturan dikey kutu
#     duman: duman sandığı -> yatay kanal -> EKO (yandan girer / öbür yandan çıkar) -> yatay kanal -> duvar -> dış baca
rect(1700, 2200, 2000, 2800, "BACA")
rect(600, 100, 1700, 3500)
rect(650, 0, 1650, 100)
for xx in (850, 1150, 1450):
    ln(xx, 300, xx, 3300, "GIZLI")
txt("EKO-01", 1150, 3250, 120)
txt("EKONOMİZER", 500, 3150, 105, align=TA.MIDDLE_RIGHT)
txt("(bina içi)", 500, 2950, 95, align=TA.MIDDLE_RIGHT)
inst(2600, 4300, "TI", 1700, 3300)
txt("su 108 → 125 °C", 2800, 4300, 90, align=TA.MIDDLE_LEFT)
arrow(1850, 2500, "l", "BACA", 180)
rect(-1100, 2200, 600, 2800, "BACA")
hw = msp.add_hatch(dxfattribs={"layer": "BACA"})
hw.rgb = (235, 235, 235)
hw.paths.add_polyline_path([P(-T, 2200), P(0, 2200), P(0, 2800), P(-T, 2800)], is_closed=True)
arrow(300, 2500, "l", "BACA", 180)
txt("duvar geçişi", -150, 2050, 80, layer="BACA")
rect(-1100, 1600, -500, 9800, "BACA")
pl([(-800, 1600), (-800, 1300)], "BLOF"); txt("drenaj", -700, 1350, 80, align=TA.MIDDLE_LEFT)
pl([(-1250, 9900), (-350, 9900)], "BACA")
pl([(-1250, 9900), (-800, 10200), (-350, 9900)], "BACA")
ln(-800, 9800, -800, 9900, "BACA")
for xx in (-1500, -100):
    ln(xx, 0, xx, 9500, "GIZLI")
for zz in range(0, 9500, 1500):
    ln(-1500, zz, -100, zz, "GIZLI")
    ln(-1500, zz, -100, min(zz + 1500, 9500), "GIZLI")
txt("B-01 BACA Ø600", -2000, 9300, 140, align=TA.MIDDLE_RIGHT)
txt("çelik kafes taşıyıcılı", -2000, 9000, 110, align=TA.MIDDLE_RIGHT)
for yy in (4500, 6500):
    arrow(-800, yy, "u", "BACA", 200)
# eko çıkış -> kazan
pl([(1700, 1750), (1880, 1750), (1880, 3000), (3000, 3000), (3000, 2900)], "BESLEME_SUYU")
valve(3000, 2950, "v", "check", 90)
# kazan üstü korkuluk + yan merdiven
for xx in range(2700, 7801, 1300):
    ln(xx, 2900, xx, 3900, "GIZLI")
ln(2700, 3900, 7800, 3900, "GIZLI")
pl([(3300, 0), (4100, 2900)], "PLATFORM"); pl([(3450, 0), (4250, 2900)], "PLATFORM")
for zz in range(300, 2900, 300):
    xa = 3300 + zz * 800 / 2900
    ln(xa, zz, xa + 150, zz, "PLATFORM")

# --- blöf tankı (önde)
hbt = msp.add_hatch(dxfattribs={"layer": "EKIPMAN"})
hbt.rgb = (255, 255, 255)
hbt.paths.add_polyline_path([P(750, 150), P(1450, 150), P(1450, 1150), P(750, 1150)], is_closed=True)
rect(750, 150, 1450, 1150)
txt("BT-01", 1100, 800, 110); txt("blöf", 1100, 560, 95)
pl([(2700, 500), (2700, 250), (2100, 250), (2100, 650), (1450, 650)], "BLOF")
valve(2450, 250, "h", "sol", 130)
txt("dip blöf (pnömatik)", 2400, 650, 80)
pl([(750, 1000), (450, 1000), (450, 1300)], "HAVA_ATM")
arrow(450, 1250, "u", "HAVA_ATM", 110)
txt("ATM.", 350, 1300, 85, align=TA.MIDDLE_RIGHT)

# --- doğalgaz (duvar boyunca gelir, RMS, brülör)
pl([(10800, 1900), (9950, 1900), (9950, 1450), (9600, 1450)], "DOGALGAZ")
circ(10800, 1900, 70, "DOGALGAZ")
rect(10150, 1780, 10550, 2020, "DOGALGAZ"); txt("RMS", 10350, 2170, 90, layer="DOGALGAZ")
valve(10680, 1900, "h", "ball", 130)
valve(9950, 1650, "v", "sol", 130)
txt("DOĞALGAZ", 10350, 2450, 95, layer="DOGALGAZ")
circ(10000, 7600, 180, "SINYAL"); txt("GD", 10000, 7600, 100, layer="SINYAL")
pl([(10000, 7420), (10000, 7200), (10250, 7200), (10250, 1650), (10100, 1650)], "SINYAL",
   linetype="DASHDOT", ltscale=20)

# --- sağ taraf: önceki şemanın degazör/tank/pompalar bölümü (+3500 kaydırılmış)
OX = 3500
DECK = 3000
rect(12000, DECK - 200, 17000, DECK, "PLATFORM")
for xx in (12000, 16800):
    rect(xx, 0, xx + 200, DECK - 200, "PLATFORM")
for zz in (DECK + 550, DECK + 1100):
    ln(12000, zz, 17000, zz, "PLATFORM")
for xx in range(12000, 17001, 1000):
    ln(xx, DECK, xx, DECK + 1100, "PLATFORM")
pl([(17000, DECK), (17800, 0)], "PLATFORM"); pl([(17150, DECK), (17950, 0)], "PLATFORM")
for zz in range(300, DECK, 300):
    xa = 17000 + (DECK - zz) * 800 / DECK
    ln(xa, zz, xa + 150, zz, "PLATFORM")
txt("platform +3,00", 15900, 2700, 110, layer="PLATFORM")
# degazör
for xx in (13000, 15100):
    rect(xx, DECK, xx + 400, DECK + 200)
rect(12500, DECK + 200, 16000, DECK + 1800)
head(12500, DECK + 1000, 800, 350, -1)
head(16000, DECK + 1000, 800, 350, 1)
rect(12850, DECK + 1800, 13550, DECK + 3000)
pl([(12850, DECK + 3000), (13050, DECK + 3250), (13350, DECK + 3250), (13550, DECK + 3000)], "EKIPMAN")
txt("D-01 DEGAZÖR (Omnikel)", 14700, DECK + 1150, 170)
txt("~106 °C", 14700, DECK + 750, 130)
pl([(13200, DECK + 3250), (13200, 8800)], "HAVA_ATM")
valve(13200, 7300, "v", "gate", 150)
arrow(13200, 8600, "u", "HAVA_ATM", 150)
txt("vent / flaş buhar → duvar dışına", 13350, 8500, 100, align=TA.MIDDLE_LEFT)
relief(15500, DECK + 1800, 170)
inst(16450, DECK + 2300, "PI", 15900, DECK + 1800)
rect(16100, DECK + 300, 16180, DECK + 1700, "VANA")
txt("LG", 16300, DECK + 1000, 90, layer="VANA")
# kondens tankı
for xx in (12700, 14100):
    rect(xx, 0, xx + 300, 300)
rect(12300, 300, 14800, 2300)
txt("T-01 KONDENS TANKI", 13550, 1450, 150)
txt("(Omnikel)", 13550, 1150, 110)
pl([(12600, 2300), (12600, 2650)], "HAVA_ATM"); arrow(12600, 2600, "u", "HAVA_ATM", 120)
inst(14300, 2600, "LT", 14300, 2300)
rect(12350, 600, 12430, 2000, "VANA")
# kondens dönüşü + takviye
pl([(WA - OX + T + 600, 2500), (14450, 2500), (14450, 2300)], "KONDENS")
arrow(18800, 2500, "l", "KONDENS")
txt("PROSESTEN KONDENS DÖNÜŞÜ", WA - OX + T + 700, 2500, 140, align=TA.MIDDLE_LEFT)
pl([(18300, 1800), (18300, 2150), (14100, 2150), (14100, 2300)], "YUMUSAK_SU")
valve(15100, 2150, "h", "sol", 140)
arrow(17000, 2150, "l", "YUMUSAK_SU", 140)
for xx in (18100, 18800):
    rect(xx - 250, 0, xx + 250, 1800)
rect(19300, 0, 19900, 1200)
txt("YS-01", 18450, 900, 120); txt("tuz", 19600, 600, 95)
pl([(WA - OX + T + 600, 900), (19950, 900)], "YUMUSAK_SU")
txt("ŞEBEKE SUYU", WA - OX + T + 700, 900, 130, align=TA.MIDDLE_LEFT)
pl([(18100, 1800), (18100, 2000), (18300, 2000)], "YUMUSAK_SU")
# kondens pompaları
for cx, tag in ((15450, "P-101A"), (16350, "P-101B")):
    pump(cx, 600, tag)
pl([(14800, 450), (14950, 450), (14950, 150), (15900, 150)], "KONDENS")
for bx, cx in ((15000, 15450), (15900, 16350)):
    pl([(bx, 150), (bx, 600), (cx - 280, 600)], "KONDENS")
    valve(bx, 400, "v", "gate", 130)
for cx in (15450, 16350):
    pl([(cx, 880), (cx, 1350)], "KONDENS")
    valve(cx, 1080, "v", "check", 120)
pl([(15450, 1350), (16550, 1350), (16550, 6400), (13450, 6400), (13450, DECK + 3000 + 80)], "KONDENS")
valve(16550, 2900, "v")
arrow(16550, 4600, "u", "KONDENS"); arrow(14500, 6400, "l", "KONDENS")
txt("kondens → degazör", 14900, 6550, 100)
# besleme pompaları
for cx, tag in ((10900, "P-201A"), (11600, "P-201B")):
    pump(cx, 600, tag, 260)
pl([(12800, DECK + 200), (12800, 2600), (11950, 2600), (11950, 150), (10500, 150)], "BESLEME_SUYU")
arrow(11950, 1800, "d", "BESLEME_SUYU")
for bx, cx in ((10500, 10900), (11200, 11600)):
    pl([(bx, 150), (bx, 600), (cx - 260, 600)], "BESLEME_SUYU")
    valve(bx, 400, "v", "gate", 120)
for cx in (10900, 11600):
    pl([(cx, 860), (cx, 1350)], "BESLEME_SUYU")
    valve(cx, 1080, "v", "check", 110)
txt("dikey çok kademeli, skid üzerinde, eş yaşlandırmalı", 11250, -700, 100)
txt("dikey çok kademeli, skid", 15900, -700, 100)
pl([(11400, 2000), (11950, 2000)], "SINYAL"); arrow(11800, 2000, "r", "SINYAL", 110)
txt("KD-01", 11350, 2000, 90, align=TA.MIDDLE_RIGHT)
inst(11100, 3400, "PI", 10700, 3300)
OX = 0
# besleme basma -> ekonomizer (köprülerle)
pl([(15100, 1350), (14200, 1350), (14200, 3800)], "BESLEME_SUYU")
valve(14200, 2400, "v")
arrow(14200, 3200, "u", "BESLEME_SUYU")
hjump(14200, 1500, 3800, "BESLEME_SUYU", [13100, 11000, 7000])
pl([(1500, 3800), (1500, 3500)], "BESLEME_SUYU")
arrow(6000, 3800, "l", "BESLEME_SUYU", 150)
txt("besleme suyu ~106 °C → ekonomizer", 9300, 3950, 100)

txt("TESİSAT AKIŞ ŞEMASI  -  A-A (şematik)", WA / 2, -1300, 420)
txt("ölçeksiz; pompalar ve vanalar P&ID sembolü ile gösterilmiştir", WA / 2, -1850, 200)

# ===================================================================
#  3) B-B GÖRÜNÜŞÜ: degazör tarafı (fotoğraf 1 yönü)
#     yatay eksen u = H - y (solda kollektör duvarı, sağda MCC kabini)
# ===================================================================
OX, OY = 0, -31500
rect(-T, -400, 6500 + T, 0, "DUVAR")
hb = msp.add_hatch(color=8, dxfattribs={"layer": "DUVAR"})
hb.paths.add_polyline_path([P(-T, -400), P(6500 + T, -400), P(6500 + T, 0), P(-T, 0)], is_closed=True)
hb.set_pattern_fill("AR-CONC", scale=4, color=8)
rect(-T, 0, 0, ROOF, "DUVAR")
rect(6500, 0, 6500 + T, ROOF, "DUVAR")
rect(-T, ROOF, 6500 + T, ROOF + 300, "DUVAR")
for zz, s_ in ((0, "±0,00"), (3000, "+3,00"), (ROOF, "+8,00")):
    level(-1300, zz, s_, right=False)
# MCC kabini
rect(6800, 0, 8600, 3000)
for zz in range(200, 2900, 150):
    ln(6850, zz, 8550, zz, "YUMUSAK_SU")
txt("MCC kabini", 7700, 3300, 120)
txt("(panjurlu, Siemens HMI)", 7700, 3080, 95)
# kollektör (uçtan görünüş) + ayak + çıkışlar
circ(725, 1200, 160)
rect(675, 0, 775, 1040); rect(450, 0, 1000, 60)
for xx, zz in ((600, 1750), (725, 1950), (850, 1750)):
    pl([(xx, 1360), (xx, 7200)], "BUHAR")
    circ(xx, zz, 110, "VANA")
arrow(725, 6800, "u", "BUHAR", 160)
txt("P1 üretim + bypass", 900, 7350, 95, align=TA.MIDDLE_LEFT)
circ(300, 5300, 150, "BUHAR")
pl([(300, 5150), (300, 1200), (565, 1200)], "BUHAR")
arrow(300, 3000, "d", "BUHAR", 160)
txt("kazandan", 450, 5300, 90, align=TA.MIDDLE_LEFT)
txt("SH-01 (uçtan)", 725, 820, 95)
# ısıtma buharı -> PRV -> degazör kubbesi
pl([(565, 1100), (450, 1100), (450, 7600), (3700, 7600), (3700, 5800), (3900, 5800)], "BUHAR")
valve(3700, 6700, "v", "prv", 220)
txt("P2 → PRV-01", 3550, 6700, 100, align=TA.MIDDLE_RIGHT)
# kondens tankı
for xx in (1600, 4100):
    rect(xx, 0, xx + 300, 300)
rect(1200, 300, 4800, 2300)
head(1200, 1300, 1000, 300, -1); head(4800, 1300, 1000, 300, 1)
rect(4650, 500, 4730, 2100, "VANA")
txt("T-01 KONDENS TANKI", 3000, 2080, 120)
# platform + korkuluk (kırmızı)
rect(600, 2800, 5400, 3000, "PLATFORM")
for xx in (600, 5250):
    rect(xx, 0, xx + 150, 2800, "PLATFORM")
for xx in range(600, 5401, 1200):
    ln(xx, 3000, xx, 4100, "GIZLI")
for zz in (3550, 4100):
    ln(600, zz, 5400, zz, "GIZLI")
# merdiven (sağ uç, eğimli)
pl([(5400, 3000), (6200, 0)], "PLATFORM"); pl([(5550, 3000), (6350, 0)], "PLATFORM")
for zz in range(300, 3000, 300):
    xa = 5400 + (3000 - zz) * 800 / 3000
    ln(xa, zz, xa + 150, zz, "PLATFORM")
# degazör + kubbe
for xx in (1400, 4100):
    rect(xx, 3000, xx + 400, 3200)
rect(900, 3200, 5000, 5000)
head(900, 4100, 900, 300, -1); head(5000, 4100, 900, 300, 1)
rect(1000, 3400, 1080, 4800, "VANA")
rect(3900, 5000, 4700, 6300)
pl([(3900, 6300), (4150, 6600), (4450, 6600), (4700, 6300)], "EKIPMAN")
pl([(4300, 6600), (4300, 8800)], "HAVA_ATM")
valve(4300, 7200, "v", "gate", 150)
arrow(4300, 8600, "u", "HAVA_ATM", 140)
txt("vent", 4450, 8550, 95, align=TA.MIDDLE_LEFT)
txt("D-01 DEGAZÖR", 2600, 4300, 150)
inst(5300, 5600, "PI", 4900, 5000)
# pompa skidleri
for (u1, u2, pa, pb, tag) in ((1200, 2800, 1600, 2400, "P-101A/B kondens"), (3400, 5000, 3800, 4600, "P-201A/B besleme")):
    rect(u1, 0, u2, 250)
    for c in (pa, pb):
        rect(c - 150, 250, c + 150, 900)
        rect(c - 180, 900, c + 180, 1450)
        rect(c - 120, 1450, c + 120, 1550)
        pl([(c + 150, 800), (c + 280, 800), (c + 280, 1650)], "EKIPMAN")
    rect(u1 + 100, 1650, u2 - 100, 1850)
    txt(tag, (u1 + u2) / 2, -650, 105)
# kondens: tank -> pompa -> degazör
pl([(1250, 500), (1150, 500), (1150, 400), (1450, 400)], "KONDENS")
pl([(2000, 1850), (2000, 3200)], "KONDENS"); arrow(2000, 2550, "u", "KONDENS", 150)
# besleme: degazör -> pompa -> eko
pl([(4200, 3200), (4200, 1850)], "BESLEME_SUYU"); arrow(4200, 2550, "d", "BESLEME_SUYU", 150)
circ(5150, 600, 90, "BESLEME_SUYU"); pl([(4780, 600), (5060, 600)], "BESLEME_SUYU")
txt("→ eko", 5280, 600, 90, align=TA.MIDDLE_LEFT)

txt("B-B GÖRÜNÜŞÜ - DEGAZÖR TARAFI", 3250, -1350, 300)
txt("(fotoğraf 1 yönü, ölçeksiz)", 3250, -1800, 160)

# ===================================================================
#  3b) PROSES AKIŞ DİYAGRAMI (blok)
# ===================================================================
OX, OY = 17000, -34500
BW, BHh = 2900, 1150


def box(cx, cy, t1, t2="", layer="EKIPMAN", w=BW):
    rect(cx - w / 2, cy - BHh / 2, cx + w / 2, cy + BHh / 2, layer)
    txt(t1, cx, cy + (180 if t2 else 0), 150)
    if t2:
        txt(t2, cx, cy - 200, 105)


def flow(pts, layer, label=None, lx=None, ly=None, align=TA.MIDDLE_CENTER, h=95):
    pl(pts, layer)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    d = "r" if x2 > x1 else "l" if x2 < x1 else "u" if y2 > y1 else "d"
    ax_, ay_ = x2 - {"r": 130, "l": -130}.get(d, 0), y2 - {"u": 130, "d": -130}.get(d, 0)
    arrow(ax_, ay_, d, layer, 200)
    if label:
        txt(label, lx, ly, h, align=align, layer="YAZI")


# bloklar
box(3800, 12000, "ŞEBEKE SUYU")
box(7600, 12000, "YS-01 YUMUŞATMA", "sertlik alınır")
box(7600, 9600, "T-01 KONDENS TANKI", "atmosferik, ön ısıtmalı")
box(7600, 7200, "P-101A/B", "kondens pompaları (1+1)")
box(7600, 4800, "D-01 DEGAZÖR", "~0,3 bar • ~106 °C")
box(7600, 2400, "P-201A/B", "besleme pompaları (1+1)")
box(3800, 2400, "EKO-01 EKONOMİZER", "su 108 → 125 °C")
box(0, 4800, "K-01 BUHAR KAZANI", "Omnikel 4 t/h")
box(0, 2400, "BR-01 BRÜLÖR", "Riello RS 310 + VFD")
box(0, 200, "RMS-01 + GAZ HATTI", "regülatör • selenoid • GD")
box(0, 7200, "SH-01 KOLLEKTÖR", "6,3 bar • 167 °C")
box(3800, 9600, "ÜRETİM (P1)", "buhar tüketicileri")
box(3800, 4800, "PRV-01", "6 → ~0,3 bar", w=2200)
box(3800, 200, "B-01 BACA", "çatıdan atmosfere")
box(-3800, 4800, "BT-01 BLÖF TANKI", "dip blöf (pnömatik)")
box(6500, 800, "KD-01", "kimyasal dozaj", w=1700)

# su / kondens hattı
flow([(5250, 12000), (6150, 12000)], "YUMUSAK_SU")
flow([(7600, 11425), (7600, 10175)], "YUMUSAK_SU", "takviye (yumuşak) su", 7750, 10800, TA.MIDDLE_LEFT)
flow([(7600, 9025), (7600, 7775)], "KONDENS", "kondens", 7750, 8400, TA.MIDDLE_LEFT)
flow([(7600, 6625), (7600, 5375)], "KONDENS", "", )
flow([(7600, 4225), (7600, 2975)], "BESLEME_SUYU", "~106 °C, O₂'si alınmış su", 7750, 3600, TA.MIDDLE_LEFT)
flow([(6150, 2400), (5250, 2400)], "BESLEME_SUYU", "~10 bar", 5700, 2580)
flow([(5900, 1375), (5900, 2400)], "SINYAL")
flow([(2350, 2400), (1800, 2400), (1800, 4500), (1450, 4500)], "BESLEME_SUYU", "125 °C", 1950, 3450, TA.MIDDLE_LEFT)
# buhar
flow([(0, 5375), (0, 6625)], "BUHAR", "FT-01 ~2100 kg/h", 150, 6000, TA.MIDDLE_LEFT)
flow([(0, 7775), (0, 9600), (2350, 9600)], "BUHAR", "P1 (+ bypass)", 1100, 9780)
flow([(1450, 7000), (3800, 7000), (3800, 5375)], "BUHAR", "P2", 2600, 7180)
flow([(4900, 4800), (6150, 4800)], "BUHAR", "ısıtma / degazasyon buharı", 5500, 5000, h=85)
flow([(1450, 7400), (5600, 7400), (5600, 9400), (6150, 9400)], "BUHAR", "P3 - ön ısıtma buharı", 3800, 7580)
flow([(5250, 9800), (6150, 9800)], "KONDENS", "kondens dönüşü", 5700, 10150, h=85)
# vent
flow([(9050, 4900), (10600, 4900)], "HAVA_ATM", "vent → atm. (O₂, CO₂)", 10700, 4900, TA.MIDDLE_LEFT)
# gaz + baca gazı
flow([(0, 775), (0, 1825)], "DOGALGAZ", "doğalgaz ~300 Sm³/h", 150, 1300, TA.MIDDLE_LEFT)
flow([(0, 2975), (0, 4225)], "DOGALGAZ", "yanma", 150, 3600, TA.MIDDLE_LEFT)
flow([(1450, 5100), (2600, 5100), (2600, 2975)], "BACA", "baca gazı", 2650, 5250, TA.MIDDLE_LEFT, 85)
flow([(3800, 1825), (3800, 775)], "BACA", "soğumuş baca gazı", 3950, 1300, TA.MIDDLE_LEFT, 85)
# blöf
flow([(-1450, 4800), (-2350, 4800)], "BLOF", "dip + yüzey blöf", -1900, 5150, h=75)
flow([(-3800, 4225), (-3800, 3200)], "BLOF", "soğutulup kanala", -3650, 3700, TA.MIDDLE_LEFT, 85)

txt("PROSES AKIŞ DİYAGRAMI - BUHAR KAZANI", 3800, 13500, 320)
txt("su → buhar → üretim → kondens döngüsü", 3800, 13050, 160)
txt("P3: kollektörden kondens tankına ÖN ISITMA buharı (direkt enjeksiyon) - tank suyunu ısıtır,", 3800, -900, 120)
txt("O₂/CO₂'nin bir kısmını önceden atar, degazörün buhar yükünü azaltır.", 3800, -1150, 120)
OX, OY = 0, 0

# ===================================================================
#  4) EKİPMAN LİSTESİ, LEJANT, NOTLAR, ANTET
# ===================================================================
OX, OY = 0, 0
TX = 30500
rows = [
    ("K-01", "Buhar kazanı Omnikel, 3 geçişli alev-duman borulu, 4000 kg/h, 6 bar (HMI: 6,3 bar / 167 °C)", "1"),
    ("BR-01", "Doğalgaz brülörü Riello RS 310, modülasyonlu, fan motoru frekans invertörlü (VFD)", "1"),
    ("EKO-01", "Ekonomizer, kazan arkasında yere oturan dikey kutu; duman yatay girer/çıkar; su 108 → 125 °C", "1"),
    ("B-01", "Baca Ø600, bina dışında, çelik kafes taşıyıcılı, çatıdan min. +1,5 m", "1"),
    ("D-01", "Termal degazör (Omnikel), kubbeli, platform +3,00, ~106 °C", "1"),
    ("T-01", "Kondens tankı (Omnikel), degazörün altında, platform altı", "1"),
    ("P-101A/B", "Kondens pompaları, dikey çok kademeli, skid üzerinde, 1 asıl + 1 yedek", "2"),
    ("P-201A/B", "Kazan besleme pompaları, dikey çok kademeli, skid üzerinde, 1+1, eş yaşlandırma", "2"),
    ("SH-01", "Kollektör (ayaklı): giriş, P1 üretim + bypass, P2 → degazör, P3 → kondens tankı, 2 kör, drenaj, PI+PS", "1"),
    ("PRV-01", "Basınç düşürücü, P2 hattı (degazör ısıtma buharı)", "1"),
    ("FT-01", "Buhar debimetresi (anlık kg/h + toplam kg)", "1"),
    ("QT-01", "Kazan suyu iletkenlik ölçümü / TDS (yüzey blöf kontrolü)", "1"),
    ("RMS-01", "Gaz basınç düşürme / regülatör + filtre, duvarda", "1"),
    ("BT-01", "Blöf tankı (dip blöf)", "1"),
    ("YS-01", "Yumuşatma cihazı + tuz tankı (konum varsayım)", "1"),
    ("KD-01", "Kimyasal dozaj ünitesi, kondens tankı ile uzun duvar arasında", "1"),
    ("GD-01", "Gaz alarm dedektörü + gaz selenoid vanası", "1"),
    ("MCC", "Kumanda panosu, Siemens SIMATIC HMI, panjurlu kabin", "1"),
]
y0 = H + 1500
RH = 420
rect(TX, y0 - 600 - len(rows) * RH, TX + 14500, y0, "CERCEVE")
txt("EKİPMAN LİSTESİ", TX + 7250, y0 - 300, 260)
ln(TX, y0 - 600, TX + 14500, y0 - 600, "CERCEVE")
for i, (tag, desc, qty) in enumerate(rows):
    yy = y0 - 600 - i * RH
    ln(TX, yy - RH, TX + 14500, yy - RH, "YAZI")
    txt(tag, TX + 150, yy - RH / 2, 150, align=TA.MIDDLE_LEFT)
    txt(desc, TX + 1700, yy - RH / 2, 125, align=TA.MIDDLE_LEFT)
    txt(qty, TX + 14200, yy - RH / 2, 150)
ln(TX + 1550, y0 - 600, TX + 1550, y0 - 600 - len(rows) * RH, "YAZI")
ln(TX + 13900, y0 - 600, TX + 13900, y0 - 600 - len(rows) * RH, "YAZI")

LY = y0 - 600 - len(rows) * RH - 600
rect(TX, LY - 4300, TX + 6900, LY, "CERCEVE")
txt("LEJANT", TX + 3450, LY - 300, 240)
leg = [("BUHAR", "Buhar"), ("BESLEME_SUYU", "Kazan besleme suyu"), ("KONDENS", "Kondens"),
       ("YUMUSAK_SU", "Yumuşak su / panjur"), ("DOGALGAZ", "Doğalgaz"), ("BLOF", "Blöf"),
       ("HAVA_ATM", "Atmosfere tahliye"), ("SINYAL", "Sinyal / kumanda")]
for i, (lay, s) in enumerate(leg):
    yy = LY - 750 - i * 430
    ln(TX + 300, yy, TX + 1600, yy, lay)
    txt(s, TX + 1900, yy, 140, align=TA.MIDDLE_LEFT)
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

NY = LY - 4300 - 500
notes = (
    "NOTLAR\\P"
    "1. Yerleşim, kazan dairesi fotoğraflarından çıkarılmıştır. Ölçüler tahminidir (mm);\\P"
    "    sahada ölçülerek düzeltilmelidir.\\P"
    "2. Kazan Omnikel 4 t/h, brülör Riello RS 310. Brülör degazör tarafına bakar;\\P"
    "    duman kanalı arkadan yatay çıkar, kazan arkasındaki dikey ekonomizerden geçer,\\P"
    "    arka duvardan dışarı çıkıp çelik kafes içindeki bacadan çatıya yükselir.\\P"
    "3. Degazör, kondens tankının üstünde +3,00 platformdadır; platform sağ duvarın dibindedir,\\P"
    "    degazör vent / flaş buharı ve kondens tankı flaş buharı borularla direkt duvar dışına atılır.\\P"
    "    Merdiven platformun sol ucunda; KD-01 dozaj kondens tankı ile uzun duvar arasındadır.\\P"
    "4. Pompalar iki skid üzerinde, dikey çok kademeli, 1 asıl + 1 yedek (eş yaşlandırma).\\P"
    "5. Buhar ana hattı kazan üstü manifolddan çıkar, duvar boyunca yüksek kottan\\P"
    "    degazör önündeki ayaklı kollektöre iner. Kollektör: giriş, P1 üretim hattı + bypass,\\P"
    "    P2 degazöre (PRV), P3 kondens tankına (ön ısıtma buharı), 2 yedek kör flanş, drenaj ayağı, 2 PI + PS.\\P"
    "6. Gaz hattı aynı duvar boyunca gelir; RMS regülatör duvardadır. Gaz alarmı selenoidi kapatır.\\P"
    "7. HMI işletme değerleri: 6,3 bar, 167 °C, ~2100 kg/h, iletkenlik ~1100 µS/cm.\\P"
    "8. Emniyet ventili ve vent tahliyeleri bina dışına verilmelidir.\\P"
    "9. Blöf suyu soğutulmadan kanala verilmez (max. 40 °C).\\P"
    "10. Bu çizim ön tasarım / mevcut durum çizimidir; yetkili mühendis kontrolü gerekir."
)
mtxt(notes, TX, NY, 150, width=14500)

AY = -26000
rect(TX, AY - 2600, TX + 14500, AY, "CERCEVE")
ln(TX, AY - 1000, TX + 14500, AY - 1000, "CERCEVE")
ln(TX + 9000, AY - 1000, TX + 9000, AY - 2600, "CERCEVE")
txt("DOĞALGAZLI BUHAR KAZAN DAİRESİ", TX + 7250, AY - 500, 330)
txt("Yerleşim planı • A-A akış şeması • B-B degazör görünüşü", TX + 4500, AY - 1450, 160)
txt("Omnikel 4000 kg/h • 6 bar • Riello RS 310 • ekonomizerli", TX + 4500, AY - 1850, 150)
txt("Degazör platformda / kondens tankı altında", TX + 4500, AY - 2250, 150)
txt("Çizim no: KD-001", TX + 9200, AY - 1400, 160, align=TA.MIDDLE_LEFT)
txt("Rev: 1 - Fotoğraflara göre", TX + 9200, AY - 1800, 160, align=TA.MIDDLE_LEFT)
txt("Tarih: 30.11.2026", TX + 9200, AY - 2200, 160, align=TA.MIDDLE_LEFT)

# ===================================================================
OUT = "buhar_kazan_dairesi"
doc.saveas(OUT + ".dxf")
print("DXF yazıldı:", OUT + ".dxf")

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
    "tumu": (-6500, -37000, 45500, 9000),
    "plan": (-4600, -5300, 24000, 8000),
    "sema": (-6500, -19500, 29500, -6300),
    "bb":   (-2500, -34000, 9500, -22000),
    "akis": (11000, -36500, 29800, -20200),
}
with PdfPages(OUT + ".pdf") as pdf:
    for name, (x1, y1, x2, y2) in views.items():
        ax.set_xlim(x1, x2)
        ax.set_ylim(y1, y2)
        fig.set_size_inches(16, 16 * (y2 - y1) / (x2 - x1))
        fig.savefig(f"{OUT}_{name}.png", dpi=200, facecolor="white")
        pdf.savefig(fig, facecolor="white")
        print("PNG:", f"{OUT}_{name}.png")
