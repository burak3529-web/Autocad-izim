"""
POMPA DAİRESİ (YANGIN POMPA GRUBU) AKIŞ ŞEMASI - TASLAK
Saha fotoğraflarından çıkarıldı. Şematiktir, ölçekli değildir (A3 pafta, birim mm).

Pompalar (soldan sağa): P-01 dizel, P-02 elektrikli, P-03 jokey.
Mavi: emme (depodan), kırmızı: basma (yangın hattı).
Boru çapları, basınç ayarları ve depo bağlantı sayısı sahada teyit edilecek.
Kullanım:  python3 pompa_dairesi_akis.py
"""
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

CIKTI = Path(__file__).parent / "cikti"
DOSYA = "pompa_dairesi_akis"
CIKTI.mkdir(exist_ok=True)

doc = ezdxf.new("R2010", setup=True)
doc.units = ezdxf.units.MM
doc.header["$MEASUREMENT"] = 1
doc.header["$LUNITS"] = 2
doc.header["$LUPREC"] = 0
doc.header["$LTSCALE"] = 0.25
doc.styles.add("ARIAL", font="arial.ttf")

for ad, renk, lt in [
    ("BORU-EMME", 5, "Continuous"), ("BORU-BASMA", 1, "Continuous"),
    ("BORU-TEST", 6, "Continuous"), ("EKIPMAN", 7, "Continuous"),
    ("VANA", 7, "Continuous"), ("ENSTRUMAN", 4, "Continuous"),
    ("SINYAL", 3, "DASHED"), ("YAKIT-EGZOZ", 30, "DASHED"),
    ("YAZI", 7, "Continuous"), ("CERCEVE", 7, "Continuous"),
]:
    doc.layers.add(ad, color=renk, linetype=lt)
msp = doc.modelspace()

KALIN, ORTA, INCE = 70, 35, 18


# ------------------------------------------------------------ yardımcılar
def yazi(t, x, y, h=2.5, layer="YAZI", al=TA.MIDDLE_CENTER, rot=0):
    msp.add_text(t, height=h, rotation=rot,
                 dxfattribs={"layer": layer, "style": "ARIAL"}).set_placement((x, y), align=al)


def cizgi(pts, layer, lw=INCE):
    msp.add_lwpolyline(pts, dxfattribs={"layer": layer, "lineweight": lw})


def kapali(pts, layer, lw=INCE):
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer, "lineweight": lw})


def dolgu(pts, layer, renk=7):
    h = msp.add_hatch(color=renk, dxfattribs={"layer": layer})
    h.paths.add_polyline_path(pts, is_closed=True)


def kutu(x1, y1, x2, y2, layer="EKIPMAN", lw=ORTA):
    kapali([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], layer, lw)


def daire(x, y, r, layer="EKIPMAN", lw=ORTA, dolu=False):
    msp.add_circle((x, y), r, dxfattribs={"layer": layer, "lineweight": lw})
    if dolu:
        h = msp.add_hatch(color=7, dxfattribs={"layer": layer})
        h.paths.add_edge_path().add_arc((x, y), r, 0, 360)


def ok(x, y, yon, layer, s=3.0):
    """Akış oku; yon: 'u','d','l','r'."""
    v = {"u": (0, 1), "d": (0, -1), "l": (-1, 0), "r": (1, 0)}[yon]
    nx, ny = -v[1], v[0]
    uc = (x + v[0] * s / 2, y + v[1] * s / 2)
    a = (x - v[0] * s / 2 + nx * s / 3, y - v[1] * s / 2 + ny * s / 3)
    b = (x - v[0] * s / 2 - nx * s / 3, y - v[1] * s / 2 - ny * s / 3)
    dolgu([uc, a, b], layer)


# ---- hat üstü semboller (merkez x,y; dikey=True ise boru düşey) ----
S = 6.0  # vana boyu


def _rot(pts, x, y, dikey):
    return [(x + (py if not dikey else px), y + (px if not dikey else py)) for px, py in pts]


def papyon(x, y, dikey, dolu_giris=False):
    a = [(-S / 2, S / 2), (S / 2, S / 2), (0, 0)]
    b = [(-S / 2, -S / 2), (S / 2, -S / 2), (0, 0)]
    kapali(_rot(a, x, y, dikey), "VANA", ORTA)
    kapali(_rot(b, x, y, dikey), "VANA", ORTA)
    if dolu_giris:
        dolgu(_rot(b, x, y, dikey), "VANA")


def vana(tip, x, y, dikey=True):
    if tip == "surgulu":            # sürgülü (OS&Y) vana
        papyon(x, y, dikey)
        cizgi(_rot([(0, 0), (-S * 0.9, 0)], x, y, dikey), "VANA", INCE)
        cizgi(_rot([(-S * 0.9, -S * 0.35), (-S * 0.9, S * 0.35)], x, y, dikey), "VANA", ORTA)
    elif tip == "kelebek":          # kelebek vana
        papyon(x, y, dikey)
        cizgi(_rot([(-S * 0.55, 0), (S * 0.55, 0)], x, y, dikey), "VANA", ORTA)
    elif tip == "kuresel":          # küresel vana
        papyon(x, y, dikey)
        daire(x, y, 1.1, "VANA", INCE, dolu=True)
    elif tip == "cek":              # çek valf (alt/giriş üçgeni dolu)
        papyon(x, y, dikey, dolu_giris=True)


def kompansator(x, y, dikey=True):
    w, h = 3.6, 3.0
    kapali(_rot([(-w, -h), (w, -h), (w, h), (-w, h)], x, y, dikey), "VANA", INCE)
    for i in range(-2, 3):
        cizgi(_rot([(-w, i * 1.2), (w, i * 1.2)], x, y, dikey), "VANA", INCE)


def redüksiyon(x, y, dar_ust, eksantrik=False):
    """Dikey hatta redüksiyon; dar_ust=True ise üst taraf dar."""
    gen, dar, h = 4.2, 2.4, 3.5
    ust, alt = (dar, gen) if dar_ust else (gen, dar)
    if eksantrik:   # sol kenar düz
        pts = [(x - gen, y - h), (x - gen + 2 * alt, y - h), (x - gen + 2 * ust, y + h), (x - gen, y + h)]
    else:
        pts = [(x - alt, y - h), (x + alt, y - h), (x + ust, y + h), (x - ust, y + h)]
    kapali(pts, "VANA", ORTA)


def kor_flans(x, y, dikey):
    cizgi(_rot([(-4.5, 0), (4.5, 0)], x, y, dikey), "BORU-BASMA", 100)


def enstruman(x, y, kod, r=3.6):
    daire(x, y, r, "ENSTRUMAN", INCE)
    yazi(kod, x, y, 2.0, "ENSTRUMAN")


def pompa(x, y, r=8):
    daire(x, y, r, "EKIPMAN", KALIN)
    dolgu([(x, y + r * 0.75), (x - r * 0.6, y - r * 0.4), (x + r * 0.6, y - r * 0.4)], "EKIPMAN")


def dikey_hat(x, y1, y2, ogeler, layer, lw):
    """y1->y2 düşey boru, ogeler: [(y, yarı_boy, çizici)] — boru öğe aralarında kesilir."""
    ogeler = sorted(ogeler, key=lambda o: o[0])
    y = y1
    for oy, yb, f in ogeler:
        cizgi([(x, y), (x, oy - yb)], layer, lw)
        f()
        y = oy + yb
    cizgi([(x, y), (x, y2)], layer, lw)


# ------------------------------------------------------------ PAFTA
kutu(0, 0, 420, 297, "CERCEVE", INCE)
kutu(10, 10, 410, 287, "CERCEVE", KALIN)

Y_EMME, Y_BASMA = 72, 185
POMPALAR = [  # x, kod, ad1, ad2, tahrik, ana_pompa
    (130, "P-01", "DİZEL", "YANGIN POMPASI", "DİZEL MOTOR", True),
    (215, "P-02", "ELEKTRİKLİ", "YANGIN POMPASI", "ELEKTRİK MOTORU", True),
    (300, "P-03", "JOKEY POMPA", "(dikey çok kademeli)", "E. MOTOR", False),
]
Y_POMPA = 112

# ---- yangın suyu deposu
kutu(20, 66, 60, 205, "EKIPMAN", KALIN)
cizgi([(22, 192), (58, 192)], "BORU-EMME", INCE)
dolgu([(40, 192), (37.5, 196), (42.5, 196)], "BORU-EMME", 5)
yazi("YANGIN SUYU DEPOSU", 40, 130, 4.0, rot=90)
yazi("(betonarme)", 48, 130, 2.5, rot=90)

# ---- depo çıkışları -> emme kollektörü (mavi)
for yc in (Y_EMME, 105):
    cizgi([(60, yc), (67, yc)], "BORU-EMME", KALIN)
    vana("surgulu", 70, yc, dikey=False)
    cizgi([(73, yc), (82, yc)], "BORU-EMME", KALIN)
cizgi([(82, 105), (82, Y_EMME)], "BORU-EMME", KALIN)
cizgi([(82, Y_EMME), (322, Y_EMME)], "BORU-EMME", KALIN)
kor_flans(322, Y_EMME, dikey=False)
ok(100, Y_EMME, "r", "BORU-EMME")
yazi("EMME KOLLEKTÖRÜ", 175, Y_EMME - 6, 2.8, "BORU-EMME")
yazi("depo emiş bağlantıları", 70, 112, 2.0, al=TA.BOTTOM_CENTER)

# ---- basma kollektörü (kırmızı)
cizgi([(96, Y_BASMA), (360, Y_BASMA), (360, 258)], "BORU-BASMA", KALIN)
kor_flans(96, Y_BASMA, dikey=True)
yazi("BASMA KOLLEKTÖRÜ", 240, Y_BASMA + 3, 2.8, "BORU-BASMA", TA.BOTTOM_CENTER)
vana("surgulu", 360, 222)
enstruman(370, 205, "PI")
cizgi([(360, 205), (366.4, 205)], "ENSTRUMAN", INCE)
ok(360, 250, "u", "BORU-BASMA")
yazi("YANGIN TESİSATINA", 372, 262, 3.0, al=TA.BOTTOM_CENTER)
yazi("(HİDRANT / SPRİNKLER / DOLAP)", 372, 258, 2.0, al=TA.BOTTOM_CENTER)

# ---- test / depo dönüş hattı ("DEPO GİDİŞ")
cizgi([(345, Y_BASMA), (345, 217)], "BORU-TEST", ORTA)
vana("kelebek", 345, 220)
cizgi([(345, 223), (345, 272), (40, 272), (40, 205)], "BORU-TEST", ORTA)
ok(200, 272, "l", "BORU-TEST")
ok(40, 212, "d", "BORU-TEST")
yazi('TEST / DEPOYA DÖNÜŞ HATTI  ("DEPO GİDİŞ")', 200, 275, 2.5, "BORU-TEST", TA.BOTTOM_CENTER)

# ---- membran (genleşme) tankı
cizgi([(105, Y_BASMA), (105, 189)], "BORU-BASMA", ORTA)
vana("kuresel", 105, 192)
cizgi([(105, 195), (105, 199)], "BORU-BASMA", ORTA)
kapali([(100, 199), (110, 199), (111, 202), (111, 214), (110, 217), (100, 217), (99, 214), (99, 202)],
       "EKIPMAN", ORTA)
yazi("MEMBRAN", 105, 222, 2.2)
yazi("TANKI", 105, 219, 2.2)

# ---- pompa kolları
for x, kod, ad1, ad2, tahrik, ana in POMPALAR:
    lw = KALIN if ana else ORTA
    em_v = "kelebek" if ana else "kuresel"
    bs_v = "kelebek" if ana else "kuresel"
    # emme
    og_emme = [(86, 3, lambda x=x, t=em_v: vana(t, x, 86))]
    if ana:
        og_emme.append((97, 3.5, lambda x=x: redüksiyon(x, 97, dar_ust=True, eksantrik=True)))
    dikey_hat(x, Y_EMME, Y_POMPA - 8, og_emme, "BORU-EMME", lw)
    ok(x, 80, "u", "BORU-EMME", 2.5)
    pompa(x, Y_POMPA)
    # basma
    og_bas = [(152, 3, lambda x=x: vana("cek", x, 152)),
              (166, 3, lambda x=x, t=bs_v: vana(t, x, 166))]
    if ana:
        og_bas += [(126, 3.5, lambda x=x: redüksiyon(x, 126, dar_ust=False)),
                   (140, 3, lambda x=x: kompansator(x, 140))]
    dikey_hat(x, Y_POMPA + 8, Y_BASMA, og_bas, "BORU-BASMA", lw)
    ok(x, 176, "u", "BORU-BASMA", 2.5)
    # manometre
    cizgi([(x, 133), (x - 8, 133)], "ENSTRUMAN", INCE)
    enstruman(x - 11.6, 133, "PI")
    # tahrik
    cizgi([(x + 8, Y_POMPA), (x + 14, Y_POMPA)], "EKIPMAN", KALIN)
    kutu(x + 14, Y_POMPA - 8, x + 44, Y_POMPA + 8)
    yazi(tahrik, x + 29, Y_POMPA, 2.2)
    # etiket
    if ana:
        yazi(kod, x + 5, 160, 3.2, al=TA.LEFT)
        yazi(ad1, x + 5, 155.5, 2.3, al=TA.LEFT)
        yazi(ad2, x + 5, 152, 2.3, al=TA.LEFT)
    else:
        yazi(kod, x - 5, 160, 3.2, al=TA.RIGHT)
        yazi(ad1, x - 5, 155.5, 2.3, al=TA.RIGHT)
        yazi(ad2, x - 5, 152, 2.0, al=TA.RIGHT)

# ---- dizel yardımcıları
xd = 130
kutu(xd + 14, 82, xd + 40, 96)
yazi("YAKIT TANKI", xd + 27, 89, 2.2)
cizgi([(xd + 27, 96), (xd + 27, Y_POMPA - 8)], "YAKIT-EGZOZ", ORTA)
kutu(xd + 46, 84, xd + 60, 94)
yazi("AKÜ", xd + 53, 89, 2.2)
cizgi([(xd + 53, 94), (xd + 53, 100), (xd + 40, 100), (xd + 40, Y_POMPA - 8)], "SINYAL", INCE)
cizgi([(xd + 44, Y_POMPA + 4), (xd + 52, Y_POMPA + 4), (xd + 52, 250)], "YAKIT-EGZOZ", ORTA)
ok(xd + 52, 246, "u", "YAKIT-EGZOZ", 2.5)
yazi("EGZOZ -> DIŞARI", xd + 52, 252, 2.2, al=TA.BOTTOM_CENTER)

# ---- kumanda panoları, basınç şalterleri
PANOLAR = [  # x1, x2, ad, PS x, sinyal x (tahrik kutusu üstü)
    (108, 172, "DİZEL POMPA PANOSU", 150, 166),
    (198, 262, "ELEKTRİKLİ POMPA PANOSU", 237, 252),
    (282, 340, "JOKEY POMPA PANOSU", 318, 334),
]
for x1, x2, ad, xps, xs in PANOLAR:
    kutu(x1, 232, x2, 244, "EKIPMAN", ORTA)
    yazi(ad, (x1 + x2) / 2, 238, 2.4)
    cizgi([(xps, Y_BASMA), (xps, 202.4)], "ENSTRUMAN", INCE)
    enstruman(xps, 206, "PS")
    cizgi([(xps, 209.6), (xps, 232)], "SINYAL", INCE)
    cizgi([(xs, 232), (xs, Y_POMPA + 8)], "SINYAL", INCE)
yazi("PS: basınç şalteri (kollektörden algılar)", 120, 226, 2.0, al=TA.LEFT)

# ------------------------------------------------------------ LEJANT
LX, LY = 15, 55
yazi("LEJANT", LX, LY, 3.2, al=TA.LEFT)
lej = [
    (lambda x, y: cizgi([(x - 6, y), (x + 6, y)], "BORU-EMME", KALIN), "Emme hattı (depodan)"),
    (lambda x, y: cizgi([(x - 6, y), (x + 6, y)], "BORU-BASMA", KALIN), "Basma / yangın hattı"),
    (lambda x, y: cizgi([(x - 6, y), (x + 6, y)], "BORU-TEST", ORTA), "Test / depoya dönüş hattı"),
    (lambda x, y: cizgi([(x - 6, y), (x + 6, y)], "SINYAL", INCE), "Elektrik / kumanda sinyali"),
    (lambda x, y: cizgi([(x - 6, y), (x + 6, y)], "YAKIT-EGZOZ", ORTA), "Yakıt / egzoz"),
    (lambda x, y: vana("surgulu", x, y, False), "Sürgülü vana"),
    (lambda x, y: vana("kelebek", x, y, False), "Kelebek vana"),
    (lambda x, y: vana("kuresel", x, y, False), "Küresel vana"),
    (lambda x, y: vana("cek", x, y, False), "Çek valf (dolu taraf giriş)"),
    (lambda x, y: kompansator(x, y, False), "Kompansatör (lastik, gergili)"),
    (lambda x, y: enstruman(x, y, "PI"), "PI manometre / PS basınç şalteri"),
    (lambda x, y: kor_flans(x, y, True), "Kör flanş"),
]
for i, (f, t) in enumerate(lej):
    sx = LX + 8 + (i // 6) * 75
    sy = LY - 6 - (i % 6) * 6.3
    f(sx, sy)
    yazi(t, sx + 10, sy, 2.3, al=TA.LEFT)

# ---- çalışma basınçları tablosu
TX, TY = 172, 55
yazi("POMPA DEVREYE GİRME SIRASI (örnek - sahada teyit)", TX, TY, 2.8, al=TA.LEFT)
satirlar = [
    ("Pompa", "Devreye girer", "Durur"),
    ("P-03 Jokey", "7,0 bar", "7,5 bar (otomatik)"),
    ("P-02 Elektrikli", "6,5 bar", "elle durdurulur"),
    ("P-01 Dizel", "6,0 bar", "elle durdurulur"),
]
for i, (a, b, c) in enumerate(satirlar):
    y = TY - 7 - i * 6
    yazi(a, TX, y, 2.3, al=TA.LEFT)
    yazi(b, TX + 38, y, 2.3, al=TA.LEFT)
    yazi(c, TX + 62, y, 2.3, al=TA.LEFT)
cizgi([(TX, TY - 10), (TX + 115, TY - 10)], "YAZI", INCE)
yazi("Jokey hattaki küçük kaçakları karşılar; basınç düşmeye devam", TX, 23, 2.0, al=TA.LEFT)
yazi("ederse önce elektrikli, o yetmez ya da enerji yoksa dizel çalışır.", TX, 19.5, 2.0, al=TA.LEFT)

# ---- antet
kutu(300, 10, 410, 48, "CERCEVE", ORTA)
cizgi([(300, 36), (410, 36)], "CERCEVE", INCE)
cizgi([(300, 24), (410, 24)], "CERCEVE", INCE)
yazi("POMPA DAİRESİ - YANGIN POMPA GRUBU", 355, 42, 3.2)
yazi("AKIŞ ŞEMASI (mevcut durum taslağı)", 355, 39, 2.3, al=TA.TOP_CENTER)
yazi("Ölçeksiz şema  |  Pafta: A3", 355, 30, 2.3)
yazi("Kaynak: saha fotoğrafları 11.12.2026", 355, 17, 2.2)
yazi("Boru çapları / ayarlar sahada teyit edilecek", 355, 13, 2.0)

# ------------------------------------------------------------ KAYDET
denetim = doc.audit()
if denetim.has_errors or denetim.has_fixes:
    raise SystemExit("DXF denetimi sorun buldu: " + "; ".join(e.message for e in denetim.errors + denetim.fixes))
doc.saveas(CIKTI / f"{DOSYA}.dxf")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

fig = plt.figure(figsize=(16.5, 11.7))
ax = fig.add_axes([0, 0, 1, 1])
Frontend(RenderContext(doc), MatplotlibBackend(ax),
         config=Configuration(background_policy=BackgroundPolicy.WHITE,
                              color_policy=ColorPolicy.COLOR, lineweight_scaling=1.0)).draw_layout(msp)
fig.savefig(CIKTI / f"{DOSYA}.png", dpi=130, facecolor="white")
print("Kaydedildi:", CIKTI / f"{DOSYA}.dxf")
