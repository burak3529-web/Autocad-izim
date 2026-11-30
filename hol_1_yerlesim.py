"""
HOL-1 mevcut durum yerleşimi - TASLAK (saha fotoğraflarından çıkarıldı)

Konumlar fotoğraflardan tahmindir (yaklaşık ±0.5-1 m). Ölçü alındıkça
aşağıdaki listelerde X/Y/EN/BOY değerleri güncellenip yeniden çalıştırılır.
Birim: mm.  Eksen: X = 17000 açıklık (aks 1 = dolu duvar, aks 2 = pencereli duvar)
               Y = 32000 boy (aks A = tüp kafesli kepenk ucu, aks E = asma katlı uç)
Kullanım:  python3 hol_1_yerlesim.py
"""
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

KOLON = 500
AKS_X = [0, 17_000]
AKS_Y = [0, 8_000, 16_000, 24_000, 32_000]
EN, BOY = AKS_X[-1], AKS_Y[-1]
DUVAR = 250
CIKTI = Path(__file__).parent / "cikti"
DOSYA = "hol_1_yerlesim"

# ------------------------------------------------------------ YERLEŞİM VERİSİ
# (kod, ad, x, y, en(X), boy(Y), katman, kesinlik)  kesinlik: "" = fotoğrafta net, "?" = teyit edilecek
ELEMANLAR = [
    # odalar / kapalı hacimler (ölçüler sahadan verildi)
    ("OF", "OFİS / USTA ODASI", 0, 0, 5_000, 4_000, "MIM-ODA", ""),
    ("MA", "MEKANİK ATÖLYE", 0, 4_000, 5_000, 5_000, "MIM-ATOLYE", ""),
    ("TA", "TÜP KAFESİ", 5_000, 0, 1_200, 1_200, "GAZ-TUP", ""),
    ("WC", "SOYUNMA ODASI + WC", 0, 25_800, 6_700, 6_200, "MIM-ODA", ""),
    ("DA", "DİNLENME ALANI", 6_700, 25_800, 3_000, 6_200, "MIM-ODA", ""),
    ("EA", "ELEKTRİK ATÖLYESİ", 14_600, 24_000, 2_400, 8_000, "MIM-ATOLYE", "?"),
    # makineler
    ("M-01", "Sütunlu Matkap", 11_300, 300, 600, 700, "MAK-MAKINE", ""),
    ("M-02", "Şerit Testere", 300, 16_300, 1_300, 1_500, "MAK-MAKINE", ""),
    ("M-03", "Makaralı Ünite", 12_300, 2_300, 3_500, 1_600, "MAK-MAKINE", "?"),
    ("M-04", "Hidrolik Ünite", 16_000, 2_000, 800, 1_000, "MAK-MAKINE", "?"),
    ("M-05", "Manometreli Test Tezgâhı", 15_800, 20_000, 1_200, 3_000, "MAK-MAKINE", "?"),
    ("M-06", "Raf + Pnömatik Ünite", 0, 23_800, 1_600, 1_900, "MAK-MAKINE", "?"),
    # tezgâh / masa
    ("T-01", "Tezgâh", 12_200, 200, 1_500, 800, "MAK-TEZGAH", ""),
    ("T-02", "Çalışma Masası", 10_500, 11_800, 3_000, 900, "MAK-TEZGAH", ""),
    ("T-03", "Makaralı Sehpa", 500, 13_600, 600, 2_700, "MAK-TEZGAH", ""),
    ("T-04", "Testere Çıkış Masası", 700, 17_800, 700, 3_600, "MAK-TEZGAH", ""),
    # dolap / raf
    ("D-01", "Kimyasal Madde Dolapları", 0, 18_300, 600, 5_300, "MAK-DEPO", ""),
    ("D-02", "Seyyar Takım Dolapları", 1_000, 9_200, 2_800, 800, "MAK-DEPO", "?"),
    ("D-03", "Raf (kaynak kabloları)", 16_200, 7_000, 800, 3_000, "MAK-DEPO", ""),
    ("D-06", "Profil Arabaları", 1_800, 23_300, 2_000, 2_300, "MAK-DEPO", "?"),
    ("D-07", "Atık Kutuları", 5_050, 2_600, 500, 2_200, "MAK-DEPO", "?"),
]
ETIKET_YON = {"M-01": "ust", "M-04": "alt"}                     # küçük elemanlarda ad yazısının yeri
KEPENKLER = [("A", 6_200, 9_400), ("E", 9_900, 13_100)]        # duvar, x1, x2  (3200 mm)
ACIL_KAPILAR = [("A", 9_600, 10_600), ("E", 13_200, 14_100)]
RUZGAR_KOLONU = [(10_900, 0)]                                   # A duvarındaki ara kolon (?)
ASPIRATORLER = [3_000, 9_500, 14_500, 21_000]                  # pencereli duvar, Y
PRIZLER = [(10_900, 450), (16_650, 6_500)]
YANGIN = [(5_350, 2_150)]
IC_KAPILAR = [(5_000, 1_250, 850)]                              # ofis kapısı: x, y, genişlik (x=5000 yüzünde)
PANO = []                                                      # yeri bilinmiyor
KAYNAK_ALANI = (9_800, 4_500, 15_500, 14_000)
FIKSTURLER = [(10_500, 5_200), (10_500, 8_800)]
# ana yol: iki kepengi birleştiren sarı şerit (sol ve sağ kenar çizgileri)
YOL_SOL = [(6_200, 0), (6_200, 14_000), (9_900, 18_500), (9_900, 32_000)]
YOL_SAG = [(9_400, 0), (9_400, 14_000), (13_100, 18_500), (13_100, 32_000)]

KATMANLAR = {
    "MIM-AKS": (1, "CENTER"), "MIM-KOLON": (8, "CONTINUOUS"), "MIM-DUVAR": (8, "CONTINUOUS"),
    "MIM-PENCERE": (4, "CONTINUOUS"), "MIM-KAPI": (30, "CONTINUOUS"), "MIM-ODA": (8, "CONTINUOUS"), "MIM-ATOLYE": (34, "CONTINUOUS"),
    "MIM-YOL": (40, "DASHED"), "MIM-BOLGE": (140, "DASHED"),
    "MAK-MAKINE": (5, "CONTINUOUS"), "MAK-TEZGAH": (94, "CONTINUOUS"), "MAK-DEPO": (32, "CONTINUOUS"),
    "GAZ-TUP": (30, "CONTINUOUS"), "ELK-TAVA": (6, "CONTINUOUS"), "ELK-PRIZ": (1, "CONTINUOUS"),
    "ELK-PANO": (1, "CONTINUOUS"), "MEK-ASPIRATOR": (3, "CONTINUOUS"), "YANGIN": (1, "CONTINUOUS"),
    "OLCU": (7, "CONTINUOUS"), "YAZI": (7, "CONTINUOUS"),
}

doc = ezdxf.new("R2010", setup=True)
doc.units = ezdxf.units.MM
doc.header["$MEASUREMENT"] = 1
doc.header["$LUNITS"] = 2
doc.header["$LUPREC"] = 0
doc.header["$LTSCALE"] = 60
doc.styles.add("ARIAL", font="arial.ttf")
for ad, (r, lt) in KATMANLAR.items():
    doc.layers.add(ad, color=r, linetype=lt)
msp = doc.modelspace()
OV = {"dimtxt": 280, "dimasz": 200, "dimexe": 150, "dimexo": 200, "dimdec": 0,
      "dimgap": 100, "dimlfac": 1, "dimpost": "<> mm"}


def yazi(t, x, y, h, layer="YAZI", al=TA.MIDDLE_CENTER, rot=0):
    msp.add_text(t, height=h, rotation=rot,
                 dxfattribs={"layer": layer, "style": "ARIAL"}).set_placement((x, y), align=al)


def kutu(x1, y1, x2, y2, layer, dolgu=None, lt=None):
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    if dolgu is not None:
        h = msp.add_hatch(color=dolgu, dxfattribs={"layer": layer})
        h.paths.add_polyline_path(pts, is_closed=True)
    at = {"layer": layer}
    if lt:
        at["linetype"] = lt
    msp.add_lwpolyline(pts, close=True, dxfattribs=at)


def olcu(p1, p2, base, angle=0):
    msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, override=OV,
                       dxfattribs={"layer": "OLCU"}).render()


# ------------------------------------------------------------ akslar, kolonlar
k = KOLON / 2
for i, x in enumerate(AKS_X):
    msp.add_line((x, -2_800), (x, BOY + 2_800), dxfattribs={"layer": "MIM-AKS"})
    for yy in (-3_500, BOY + 3_500):
        msp.add_circle((x, yy), 600, dxfattribs={"layer": "MIM-AKS"})
        yazi(str(i + 1), x, yy, 550, "MIM-AKS")
for j, y in enumerate(AKS_Y):
    msp.add_line((-2_800, y), (EN + 2_800, y), dxfattribs={"layer": "MIM-AKS"})
    for xx in (-3_500, EN + 3_500):
        msp.add_circle((xx, y), 600, dxfattribs={"layer": "MIM-AKS"})
        yazi("ABCDE"[j], xx, y, 550, "MIM-AKS")
for x in AKS_X:
    for y in AKS_Y:
        kutu(x - k, y - k, x + k, y + k, "MIM-KOLON", dolgu=250)
for x, y in RUZGAR_KOLONU:
    kutu(x - k, y - k, x + k, y + k, "MIM-KOLON", dolgu=252)
    yazi("kolon (?)", x, y + 700, 200, "MIM-KOLON")


# ------------------------------------------------------------ duvarlar (kapı boşluklu)
def duvar_y(y1, y2, bosluk):  # A / E duvarı, x boyunca
    cur = -DUVAR
    for a, b in sorted(bosluk) + [(EN + DUVAR, EN + DUVAR)]:
        if a > cur:
            kutu(cur, y1, a, y2, "MIM-DUVAR", dolgu=8)
        cur = b


for duvar, y1, y2 in (("A", -DUVAR, 0), ("E", BOY, BOY + DUVAR)):
    bos = [(a, b) for d, a, b in KEPENKLER + ACIL_KAPILAR if d == duvar]
    duvar_y(y1, y2, bos)
kutu(-DUVAR, 0, 0, BOY, "MIM-DUVAR", dolgu=8)
kutu(EN, 0, EN + DUVAR, BOY, "MIM-DUVAR", dolgu=8)
# şerit pencereler (aks 2 duvarı, üst seviye)
for a, b in zip(AKS_Y, AKS_Y[1:]):
    y1, y2 = a + 600, b - 600
    kutu(EN, y1, EN + DUVAR, y2, "MIM-PENCERE", dolgu=4)
yazi("ŞERİT PENCERE (üst seviye)", EN + 1_000, 12_000, 260, "MIM-PENCERE", rot=90)

for d, a, b in KEPENKLER:
    y = -DUVAR / 2 if d == "A" else BOY + DUVAR / 2
    msp.add_line((a, y), (b, y), dxfattribs={"layer": "MIM-KAPI", "lineweight": 70})
    ty = -1_100 if d == "A" else BOY + 1_100
    yazi(f"KEPENK {b - a} mm", (a + b) / 2, ty, 260, "MIM-KAPI")
for d, a, b in ACIL_KAPILAR:
    if d == "A":
        msp.add_arc((a, 0), b - a, 0, 90, dxfattribs={"layer": "MIM-KAPI"})
        msp.add_line((a, 0), (a, b - a), dxfattribs={"layer": "MIM-KAPI"})
        yazi("ACİL ÇIKIŞ", (a + b) / 2, -1_700, 220, "MIM-KAPI")
    else:
        msp.add_arc((a, BOY), b - a, 270, 360, dxfattribs={"layer": "MIM-KAPI"})
        msp.add_line((a, BOY), (a, BOY - (b - a)), dxfattribs={"layer": "MIM-KAPI"})
        yazi("ACİL ÇIKIŞ", (a + b) / 2, BOY + 1_700, 220, "MIM-KAPI")

# ------------------------------------------------------------ yol ve bölge
for yol in (YOL_SOL, YOL_SAG):
    msp.add_lwpolyline(yol, dxfattribs={"layer": "MIM-YOL", "lineweight": 50})
yazi("ANA YOL (?)", 7_800, 9_000, 330, "MIM-YOL", rot=90)
yazi("ANA YOL (?)", 11_500, 24_000, 330, "MIM-YOL", rot=90)
x1, y1, x2, y2 = KAYNAK_ALANI
kutu(x1, y1, x2, y2, "MIM-BOLGE")
yazi("KAYNAK / İMALAT ÇALIŞMA ALANI", (x1 + x2) / 2, y2 - 700, 330, "MIM-BOLGE")
yazi("(seyyar fikstür, masa ve kaynak makineleri)", (x1 + x2) / 2, y2 - 1_200, 230, "MIM-BOLGE")
for fx, fy in FIKSTURLER:  # temsili kaynak fikstürleri
    kutu(fx, fy, fx + 3_000, fy + 2_200, "MAK-TEZGAH", lt="DASHED")
    yazi("fikstür (seyyar)", fx + 1_500, fy + 1_100, 220, "MAK-TEZGAH")

# ------------------------------------------------------------ elemanlar
for kod, ad, x, y, w, h, lay, kes in ELEMANLAR:
    dolgu = 254 if lay == "MIM-ODA" else None
    kutu(x, y, x + w, y + h, lay, dolgu=dolgu)
    etiket = f"{kod}{' (?)' if kes else ''}"
    cx, cy = x + w / 2, y + h / 2
    th = max(150, min(300, w / 6, h / 3))
    if w >= 1_500 and h >= 900:
        yazi(etiket, cx, cy + th * 0.7, th, lay)
        yazi(ad, cx, cy - th * 0.6, min(th * 0.7, w * 0.9 / (0.62 * len(ad))), lay)
    elif h > w * 1.8:  # uzun ince eleman -> dik yazı
        t = f"{etiket} {ad}"
        yazi(t, cx, cy, min(220, w * 0.4, h * 0.9 / (0.62 * len(t))), lay, rot=90)
    else:
        yazi(etiket, cx, cy, min(200, h * 0.35, w * 0.3), lay)
        yon = ETIKET_YON.get(kod, "sag")
        if yon == "ust":
            yazi(ad, cx, y + h + 250, 190, lay)
        elif yon == "alt":
            yazi(ad, cx, y - 250, 190, lay)
        else:
            yazi(ad, x + w + 150, cy, 190, lay, TA.MIDDLE_LEFT)

for x, y, g in IC_KAPILAR:
    msp.add_arc((x, y), g, 0, 90, dxfattribs={"layer": "MIM-KAPI"})
    msp.add_line((x, y), (x + g, y), dxfattribs={"layer": "MIM-KAPI"})
    yazi("ofis kapısı", x + g + 150, y + 300, 180, "MIM-KAPI", TA.MIDDLE_LEFT)
# elektrik atölyesi üstü asma kat
msp.add_line((14_600, 24_000), (17_000, BOY), dxfattribs={"layer": "MIM-ATOLYE", "linetype": "DASHED"})
msp.add_line((14_600, BOY), (17_000, 24_000), dxfattribs={"layer": "MIM-ATOLYE", "linetype": "DASHED"})
yazi("ÜST KAT: TESİSAT", 15_800, 26_200, 200, "MIM-ATOLYE")
yazi("MALZEME DEPOSU", 15_800, 25_850, 200, "MIM-ATOLYE")

# ------------------------------------------------------------ tesisat (gözlenen)
tw = 150
msp.add_lwpolyline([(400 - tw, 400 - tw), (EN - 300, 400 - tw), (EN - 300, 400 + tw), (400 + tw, 400 + tw),
                    (400 + tw, BOY - 300), (400 - tw, BOY - 300)], close=True,
                   dxfattribs={"layer": "ELK-TAVA"})
yazi("KABLO TAVASI (duvar üstü, gözlenen)", 12_500, 1_500, 230, "ELK-TAVA")
yazi("KABLO TAVASI (gözlenen)", 950, 8_500, 200, "ELK-TAVA", rot=90)
msp.add_circle((400, 400), 350, dxfattribs={"layer": "ELK-TAVA"})
yazi("dikey iniş", 1_000, 1_250, 180, "ELK-TAVA", TA.MIDDLE_LEFT)
for x, y in PRIZLER:
    kutu(x - 200, y - 150, x + 200, y + 150, "ELK-PRIZ", dolgu=1)
    yazi("PRİZ", x, y + 400, 180, "ELK-PRIZ")
for kod, x, y, w, h in PANO:
    kutu(x, y, x + w, y + h, "ELK-PANO", dolgu=1)
    yazi("PANO (?)", x - 200, y + h / 2, 220, "ELK-PANO", TA.MIDDLE_RIGHT)
for y in ASPIRATORLER:
    msp.add_circle((EN - 450, y), 380, dxfattribs={"layer": "MEK-ASPIRATOR"})
    msp.add_line((EN - 830, y), (EN - 70, y), dxfattribs={"layer": "MEK-ASPIRATOR"})
    msp.add_line((EN - 450, y - 380), (EN - 450, y + 380), dxfattribs={"layer": "MEK-ASPIRATOR"})
    yazi("ASP", EN - 1_150, y, 200, "MEK-ASPIRATOR", TA.MIDDLE_RIGHT)
for x, y in YANGIN:
    msp.add_circle((x, y), 220, dxfattribs={"layer": "YANGIN"})
    h = msp.add_hatch(color=1, dxfattribs={"layer": "YANGIN"})
    h.paths.add_polyline_path([(x - 150, y - 150), (x + 150, y - 150), (x + 150, y + 150), (x - 150, y + 150)])
    yazi("YSC", x + 350, y, 180, "YANGIN", TA.MIDDLE_LEFT)

# ------------------------------------------------------------ ölçüler
olcu((0, BOY + k), (EN, BOY + k), (0, BOY + 3_200))
for a, b in zip(AKS_Y, AKS_Y[1:]):
    olcu((-k, a), (-k, b), (-1_500, 0), 90)
olcu((-k, 0), (-k, BOY), (-2_300, 0), 90)
# A duvarı: ofis - tüp alanı - kepenk
ka = KEPENKLER[0]
for p1, p2 in ((0, 5_000), (5_000, ka[1]), (ka[1], ka[2])):
    olcu((p1, -DUVAR), (p2, -DUVAR), (0, -2_400))
# E duvarı: soyunma/WC - dinlenme - kepenk
ke = KEPENKLER[1]
for p1, p2 in ((0, 6_700), (6_700, 9_700), (ke[1], ke[2])):
    olcu((p1, BOY + DUVAR), (p2, BOY + DUVAR), (0, BOY + 2_300))
# derinlikler (oda içinde)
olcu((4_600, 0), (4_600, 4_000), (4_600, 0), 90)
olcu((4_600, 4_000), (4_600, 9_000), (4_600, 0), 90)
olcu((0, 4_600), (5_000, 4_600), (0, 4_600))
olcu((14_600, 24_000), (17_000, 24_000), (0, 23_400))
olcu((16_700, 24_000), (16_700, BOY), (16_700, 0), 90)
olcu((6_300, 25_800), (6_300, BOY), (6_300, 0), 90)
olcu((9_550, 25_800), (9_550, BOY), (9_550, 0), 90)

# ------------------------------------------------------------ başlık, lejant, notlar
yazi("HOL-1  MEVCUT DURUM YERLEŞİMİ  -  TASLAK", EN / 2, -5_000, 600)
yazi("Saha fotoğraflarından çıkarılmıştır. (?) işaretli elemanlar ve tüm konumlar ölçü ile teyit edilmelidir. "
     "Tüm ölçüler mm.", EN / 2, -5_900, 250)

LX, ly = EN + 6_000, BOY
yazi("LEJANT", LX, ly, 450, al=TA.MIDDLE_LEFT)
for lay, ac in [("MIM-ODA", "Oda / kapalı hacim"), ("MAK-MAKINE", "Makine"), ("MAK-TEZGAH", "Tezgâh / masa"),
                ("MAK-DEPO", "Dolap / raf / kafes"), ("GAZ-TUP", "Gaz tüpü"), ("MIM-YOL", "Yürüyüş / forklift yolu"),
                ("MIM-BOLGE", "Çalışma bölgesi"), ("ELK-TAVA", "Kablo tavası"), ("ELK-PRIZ", "Priz kutusu"),
                ("MIM-ATOLYE", "Mekanik atölye"), ("ELK-PANO", "Elektrik panosu"), ("MEK-ASPIRATOR", "Duvar aspiratörü"), ("YANGIN", "Yangın söndürücü")]:
    ly -= 800
    msp.add_line((LX, ly), (LX + 2_000, ly), dxfattribs={"layer": lay, "lineweight": 50})
    yazi(f"{ac}   [{lay}]", LX + 2_400, ly, 260, al=TA.MIDDLE_LEFT)

ly -= 1_800
yazi("ELEMAN LİSTESİ", LX, ly, 450, al=TA.MIDDLE_LEFT)
for kod, ad, x, y, w, h, lay, kes in ELEMANLAR:
    ly -= 520
    yazi(f"{kod:5s} {ad}  ({w}x{h}){'  ?' if kes else ''}", LX, ly, 240, al=TA.MIDDLE_LEFT)

# ------------------------------------------------------------ kaydet
CIKTI.mkdir(exist_ok=True)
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

fig = plt.figure(figsize=(16, 17))
ax = fig.add_axes([0, 0, 1, 1])
Frontend(RenderContext(doc), MatplotlibBackend(ax),
         config=Configuration(background_policy=BackgroundPolicy.WHITE,
                              color_policy=ColorPolicy.COLOR, lineweight_scaling=0.8)).draw_layout(msp)
fig.savefig(CIKTI / f"{DOSYA}.png", dpi=110, facecolor="white")
ax.set_xlim(-4_500, EN + 4_500); ax.set_ylim(-6_500, BOY + 4_500)
fig.set_size_inches(14, 21)
fig.savefig(CIKTI / f"{DOSYA}_plan.png", dpi=110, facecolor="white")
print("Kaydedildi:", CIKTI / f"{DOSYA}.dxf")
