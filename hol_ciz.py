"""
Tek hol: kolon aks planı + enine (A-A) ve boyuna (B-B) kesit.
Ölçüler aşağıdaki AYARLAR bölümünden değiştirilir. Birim: mm.

Kullanım:  python3 hol_ciz.py
"""
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

# ======================================================== AYARLAR
KOLON = 500                  # kolon kesiti (kare) mm
ACIKLIK_X = 17_000           # yatay aks aralığı (merkezden merkeze)
KOLON_SAYISI_X = 2           # yatayda kolon sayısı (2 = tek açıklık)
ARALIK_Y = 8_000             # dikey aks aralığı (merkezden merkeze)
KOLON_SAYISI_Y = 5           # dikeyde kolon sayısı
MAKAS_ALTI = 4_000           # makas alt başlık kotu
MAHYA = 5_500                # en yüksek nokta (mahya) kotu
MAKAS_PANEL = 4              # her yarım makastaki panel sayısı
HOL_ADI = "HOL-1"

CIKTI = Path(__file__).parent / "cikti"
DOSYA = "hol_1"

# ======================================================== türetilen
AKS_X = [i * ACIKLIK_X for i in range(KOLON_SAYISI_X)]
AKS_Y = [j * ARALIK_Y for j in range(KOLON_SAYISI_Y)]
EN, BOY = AKS_X[-1], AKS_Y[-1]
HARF = "ABCDEFGHIJKLMNOPRSTUVYZ"

KATMANLAR = {"MIM-AKS": (1, "CENTER"), "MIM-KOLON": (8, "CONTINUOUS"),
             "STR-MAKAS": (5, "CONTINUOUS"), "STR-KOLON": (8, "CONTINUOUS"),
             "MIM-ZEMIN": (7, "CONTINUOUS"), "MIM-KESIT": (6, "DASHDOT"),
             "OLCU": (7, "CONTINUOUS"), "KOT": (3, "CONTINUOUS"), "YAZI": (7, "CONTINUOUS")}

doc = ezdxf.new("R2010", setup=True)
doc.units = ezdxf.units.MM
doc.header["$MEASUREMENT"] = 1   # metrik
doc.header["$LUNITS"] = 2        # ondalık
doc.header["$LUPREC"] = 0
doc.header["$LTSCALE"] = 60
doc.styles.add("ARIAL", font="arial.ttf")
for ad, (r, lt) in KATMANLAR.items():
    doc.layers.add(ad, color=r, linetype=lt)
msp = doc.modelspace()
OV = {"dimtxt": 300, "dimasz": 220, "dimexe": 150, "dimexo": 200, "dimdec": 0,
      "dimgap": 100, "dimpost": "<> mm", "dimlfac": 1}


def yazi(t, x, y, h, layer="YAZI", al=TA.MIDDLE_CENTER, rot=0):
    msp.add_text(t, height=h, rotation=rot,
                 dxfattribs={"layer": layer, "style": "ARIAL"}).set_placement((x, y), align=al)


def cizgi(p1, p2, layer, **kw):
    msp.add_line(p1, p2, dxfattribs={"layer": layer, **kw})


def kare(x1, y1, x2, y2, layer, dolu=True):
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    if dolu:
        h = msp.add_hatch(color=250, dxfattribs={"layer": layer})
        h.paths.add_polyline_path(pts, is_closed=True)
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})


def olcu(p1, p2, base, angle=0):
    msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, override=OV,
                       dxfattribs={"layer": "OLCU"}).render()


def kot(x, y, etiket, sag=True):
    """Kot sembolü (üçgen + yazı)."""
    s = 250
    msp.add_lwpolyline([(x, y), (x - s, y + s), (x + s, y + s)], close=True,
                       dxfattribs={"layer": "KOT"})
    cizgi((x, y + s), (x + (1800 if sag else -1800), y + s), "KOT")
    yazi(etiket, x + (300 if sag else -300), y + s + 250, 230, "KOT",
         TA.BOTTOM_LEFT if sag else TA.BOTTOM_RIGHT)


# ======================================================== PLAN
k = KOLON / 2
for i, x in enumerate(AKS_X):
    cizgi((x, -2_500), (x, BOY + 2_500), "MIM-AKS")
    for yy in (-3_200, BOY + 3_200):
        msp.add_circle((x, yy), 600, dxfattribs={"layer": "MIM-AKS"})
        yazi(str(i + 1), x, yy, 550, "MIM-AKS")
for j, y in enumerate(AKS_Y):
    cizgi((-2_500, y), (EN + 2_500, y), "MIM-AKS")
    for xx in (-3_200, EN + 3_200):
        msp.add_circle((xx, y), 600, dxfattribs={"layer": "MIM-AKS"})
        yazi(HARF[j], xx, y, 550, "MIM-AKS")
for x in AKS_X:
    for y in AKS_Y:
        kare(x - k, y - k, x + k, y + k, "MIM-KOLON")
# kolon dış yüzü hattı (bina dış sınırı)
msp.add_lwpolyline([(-k, -k), (EN + k, -k), (EN + k, BOY + k), (-k, BOY + k)], close=True,
                   dxfattribs={"layer": "MIM-ZEMIN", "linetype": "DASHED"})

# ölçüler: aks aralıkları + toplam + net
for a, b in zip(AKS_X, AKS_X[1:]):
    olcu((a, BOY + k), (b, BOY + k), (0, BOY + 1_300))
olcu((-k, BOY + k), (EN + k, BOY + k), (0, BOY + 2_100))
olcu((k, BOY / 2), (EN - k, BOY / 2), (0, BOY / 2 - 4_000 + 600)) if KOLON_SAYISI_X == 2 else None
for a, b in zip(AKS_Y, AKS_Y[1:]):
    olcu((-k, a), (-k, b), (-1_300, 0), 90)
olcu((-k, -k), (-k, BOY + k), (-2_100, 0), 90)
yazi("NET İÇ AÇIKLIK", EN / 2, BOY / 2 - 4_000 + 1_600, 250)

# kesit çizgileri
ay = (AKS_Y[1] + AKS_Y[2]) / 2 if KOLON_SAYISI_Y > 2 else BOY / 2
cizgi((-1_800, ay), (EN + 1_800, ay), "MIM-KESIT", lineweight=35)
for xx in (-1_800, EN + 1_800):
    yazi("A", xx, ay + 500, 500, "MIM-KESIT")
bx = EN / 2 if KOLON_SAYISI_X == 2 else (AKS_X[0] + AKS_X[1]) / 2
cizgi((bx, -4_200), (bx, BOY + 4_200), "MIM-KESIT", lineweight=35)
for yy in (-4_600, BOY + 4_600):
    yazi("B", bx + 500, yy, 500, "MIM-KESIT")

alan = (EN + KOLON) * (BOY + KOLON) / 1e6
yazi(f"{HOL_ADI}  -  KOLON AKS PLANI", EN / 2, -6_300, 600)
yazi(f"Aks: {EN} x {BOY} mm = {EN * BOY / 1e6:.0f} m²   |   "
     f"Dış: {EN + KOLON} x {BOY + KOLON} mm = {alan:.0f} m²   |   "
     f"Kolon {KOLON}x{KOLON}, {KOLON_SAYISI_X * KOLON_SAYISI_Y} adet", EN / 2, -7_200, 280)


# ======================================================== KESİT ÇİZİCİ
def makas(ox, oy, x1, x2):
    """x1-x2 arası üçgen makas (Pratt). ox,oy: kesit orijini (±0.00)."""
    L = x2 - x1
    n = MAKAS_PANEL * 2
    alt = [(ox + x1 + L * i / n, oy + MAKAS_ALTI) for i in range(n + 1)]
    ust = []
    for i in range(n + 1):
        t = i / n
        h = (MAHYA - MAKAS_ALTI) * (1 - abs(1 - 2 * t))
        ust.append((ox + x1 + L * t, oy + MAKAS_ALTI + h))
    msp.add_lwpolyline(alt, dxfattribs={"layer": "STR-MAKAS", "lineweight": 50})
    msp.add_lwpolyline(ust, dxfattribs={"layer": "STR-MAKAS", "lineweight": 50})
    for i in range(1, n):           # dikmeler
        cizgi(alt[i], ust[i], "STR-MAKAS")
    for i in range(1, n - 1):       # diyagonaller (ortaya doğru)
        if i < n / 2:
            cizgi(ust[i], alt[i + 1], "STR-MAKAS")
        else:
            cizgi(alt[i], ust[i + 1], "STR-MAKAS")
    return ust


# ---------- A-A enine kesit
AX, AY = EN + 12_000, BOY - 9_000
cizgi((AX - 2_500, AY), (AX + EN + 2_500, AY), "MIM-ZEMIN", lineweight=70)
for x in AKS_X:
    kare(AX + x - k, AY, AX + x + k, AY + MAKAS_ALTI, "STR-KOLON")
    cizgi((AX + x, AY - 1_000), (AX + x, AY + MAHYA + 800), "MIM-AKS")
for a, b in zip(AKS_X, AKS_X[1:]):
    ust = makas(AX, AY, a, b)
    egim = (MAHYA - MAKAS_ALTI) / ((b - a) / 2) * 100
    yazi(f"%{egim:.1f}", AX + a + (b - a) / 4, AY + MAKAS_ALTI + (MAHYA - MAKAS_ALTI) / 2 + 450,
         250, rot=0)
    olcu((AX + a, AY), (AX + b, AY), (0, AY - 1_300))
kot(AX + EN + 1_200, AY, "±0 mm")
kot(AX + EN + 1_200, AY + MAKAS_ALTI, f"+{MAKAS_ALTI} mm MAKAS ALTI")
kot(AX + EN + 1_200, AY + MAHYA, f"+{MAHYA} mm MAHYA")
olcu((AX - k, AY), (AX - k, AY + MAKAS_ALTI), (AX - 1_500, 0), 90)
olcu((AX - k, AY + MAKAS_ALTI), (AX - k, AY + MAHYA), (AX - 1_500, 0), 90)
olcu((AX - k, AY), (AX - k, AY + MAHYA), (AX - 2_400, 0), 90)
yazi("A-A ENİNE KESİT", AX + EN / 2, AY - 2_700, 600)

# ---------- B-B boyuna kesit (mahyadan)
BX, BY = EN + 12_000, BOY - 27_000
cizgi((BX - 2_500, BY), (BX + BOY + 2_500, BY), "MIM-ZEMIN", lineweight=70)
yuk = MAHYA if KOLON_SAYISI_X == 2 else MAKAS_ALTI
for y in AKS_Y:
    cizgi((BX + y, BY - 1_000), (BX + y, BY + MAHYA + 800), "MIM-AKS")
    # kesit düzleminde makas ortası (mahya dikmesi) görünür
    msp.add_lwpolyline([(BX + y - 150, BY + MAKAS_ALTI), (BX + y + 150, BY + MAKAS_ALTI),
                        (BX + y + 150, BY + MAHYA), (BX + y - 150, BY + MAHYA)], close=True,
                       dxfattribs={"layer": "STR-MAKAS"})
    # arkadaki kolon (görünüş, kesikli)
    msp.add_lwpolyline([(BX + y - k, BY), (BX + y + k, BY), (BX + y + k, BY + MAKAS_ALTI),
                        (BX + y - k, BY + MAKAS_ALTI)], close=True,
                       dxfattribs={"layer": "STR-KOLON", "linetype": "DASHED"})
cizgi((BX - k, BY + MAKAS_ALTI), (BX + BOY + k, BY + MAKAS_ALTI), "STR-MAKAS", lineweight=50)
cizgi((BX - 600, BY + MAHYA), (BX + BOY + 600, BY + MAHYA), "STR-MAKAS", lineweight=50)
yazi("MAHYA AŞIĞI", BX + BOY / 2, BY + MAHYA + 350, 250)
yazi("MAKAS ALT BAŞLIK HİZASI", BX + BOY / 2, BY + MAKAS_ALTI - 400, 250)
for j, y in enumerate(AKS_Y):
    yazi(HARF[j], BX + y, BY + MAHYA + 1_400, 450, "MIM-AKS")
    msp.add_circle((BX + y, BY + MAHYA + 1_400), 500, dxfattribs={"layer": "MIM-AKS"})
for a, b in zip(AKS_Y, AKS_Y[1:]):
    olcu((BX + a, BY), (BX + b, BY), (0, BY - 1_300))
olcu((BX + AKS_Y[0], BY), (BX + AKS_Y[-1], BY), (0, BY - 2_200))
kot(BX + BOY + 1_200, BY, "±0 mm")
kot(BX + BOY + 1_200, BY + MAKAS_ALTI, f"+{MAKAS_ALTI} mm")
kot(BX + BOY + 1_200, BY + MAHYA, f"+{MAHYA} mm")
yazi("B-B BOYUNA KESİT (MAHYA HİZASI)", BX + BOY / 2, BY - 3_400, 600)

# notlar
NX, NY = BX, BY - 5_500
for i, t in enumerate([
        "NOTLAR:  TÜM ÖLÇÜLER mm'DİR.",
        f"1. Kolonlar {KOLON}x{KOLON} mm, aks aralıkları merkezden merkeze verilmiştir.",
        f"2. Makas altı +{MAKAS_ALTI} mm, mahya +{MAHYA} mm. Makas tipi temsilidir,",
        "   gerçek makas geometrisi (dikme/diyagonal düzeni, başlık profilleri) sahada teyit edilmelidir.",
        "3. Vinç, asma tesisat ve tava güzergâhları için net yükseklik = makas altı kotudur."]):
    yazi(t, NX, NY - i * 550, 300, al=TA.MIDDLE_LEFT)

# ======================================================== kaydet + önizleme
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

fig = plt.figure(figsize=(20, 14))
ax = fig.add_axes([0, 0, 1, 1])
Frontend(RenderContext(doc), MatplotlibBackend(ax),
         config=Configuration(background_policy=BackgroundPolicy.WHITE,
                              color_policy=ColorPolicy.COLOR, lineweight_scaling=0.8)
         ).draw_layout(msp)
fig.savefig(CIKTI / f"{DOSYA}.png", dpi=120, facecolor="white")
ax.set_xlim(EN + 8_000, EN + 12_000 + EN + 5_000); ax.set_ylim(BOY - 13_000, BOY - 1_000)
fig.set_size_inches(16, 8.3)
fig.savefig(CIKTI / f"{DOSYA}_kesit.png", dpi=120, facecolor="white")
print(f"Kaydedildi: {CIKTI / (DOSYA + '.dxf')}  ve  .png")
