"""
Atölye yerleşimi - el krokisinden (ölçüler mm)
Kullanım:  python3 atolye_kroki_ciz.py   ->  cikti/atolye_kroki.dxf / .png
Orijin: sol alt iç köşe. X sağa (13616), Y yukarı (9015).
"""
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

EN, BOY, DUVAR = 13_616, 9_015, 250
CIKTI = Path(__file__).parent / "cikti"
DOSYA = "atolye_kroki"

# --- krokideki ölçüler
SOL_USTA = 1_400          # sol duvar -> usta
UST_BOSLUK = 1_200        # üst duvar -> üst sıra
USTA_W, USTA_H = 900, 2_000
CAPAK_GAP, CAPAK_W = 1_000, 300          # çapak eni krokide yok -> 300 varsayıldı
PROVA_GAP, PROVA_W, PROVA_H = 2_000, 950, 2_150   # prova eni okunamadı -> 950 varsayıldı
GAP1, MAK1_W, MAK1_H = 600, 550, 1_500
GAP2, MAK2_W, MAK2_H = 700, 600, 1_500
MAK2_X = 1_600                           # krokide ölçü yok -> tahmini
DOLAP_D = 500
DOLAP_UST_L, DOLAP_ALT_L = 4_589, 4_836
TEZGAH_D, TEZGAH_L = 620, 7_996
LAVABO_W, LAVABO_H = 460, 650
SOL_ALT_W, SOL_ALT_H = 1_850, 1_250      # sol alt kutu: ölçü yok -> tahmini

KAT = {"DUVAR": (8, "CONTINUOUS"), "ESYA": (5, "CONTINUOUS"), "DOLAP": (32, "CONTINUOUS"),
       "TEZGAH": (94, "CONTINUOUS"), "TESISAT": (150, "CONTINUOUS"), "BELIRSIZ": (30, "DASHED"),
       "OLCU": (7, "CONTINUOUS"), "OLCU-KONTROL": (1, "CONTINUOUS"), "YAZI": (7, "CONTINUOUS")}

doc = ezdxf.new("R2010", setup=True)
doc.units = ezdxf.units.MM
doc.header["$MEASUREMENT"] = 1
doc.header["$LUNITS"] = 2
doc.header["$LUPREC"] = 0
doc.header["$LTSCALE"] = 40
doc.styles.add("ARIAL", font="arial.ttf")
for ad, (r, lt) in KAT.items():
    doc.layers.add(ad, color=r, linetype=lt)
msp = doc.modelspace()
OV = {"dimtxt": 200, "dimasz": 150, "dimexe": 100, "dimexo": 120, "dimdec": 0,
      "dimgap": 70, "dimlfac": 1}


def yazi(t, x, y, h, layer="YAZI", al=TA.MIDDLE_CENTER, rot=0):
    msp.add_text(t, height=h, rotation=rot,
                 dxfattribs={"layer": layer, "style": "ARIAL"}).set_placement((x, y), align=al)


def kutu(x1, y1, x2, y2, layer, dolgu=None):
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    if dolgu is not None:
        h = msp.add_hatch(color=dolgu, dxfattribs={"layer": layer})
        h.paths.add_polyline_path(pts, is_closed=True)
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})


def eleman(x, y, w, h, layer, ad, alt=""):
    kutu(x, y, x + w, y + h, layer)
    cx, cy = x + w / 2, y + h / 2
    dik = h > w * 1.5
    th = min(220, (h if dik else w) * 0.8 / max(len(ad), 1) / 0.62)
    yazi(ad, cx, cy + (0 if dik else th * 0.6), th, layer, rot=90 if dik else 0)
    if alt:
        yazi(alt, cx + (th * 1.2 if dik else 0), cy - (0 if dik else th * 0.7), th * 0.7, layer,
             rot=90 if dik else 0)


def olcu(p1, p2, base, angle=0, layer="OLCU", txt="<>"):
    msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, text=txt, override=OV,
                       dxfattribs={"layer": layer}).render()


# --- duvarlar
kutu(-DUVAR, -DUVAR, EN + DUVAR, 0, "DUVAR", 8)
kutu(-DUVAR, BOY, EN + DUVAR, BOY + DUVAR, "DUVAR", 8)
kutu(-DUVAR, 0, 0, BOY, "DUVAR", 8)
kutu(EN, 0, EN + DUVAR, BOY, "DUVAR", 8)

# --- üst sıra: usta - çapak - prova
yu = BOY - UST_BOSLUK
ux = SOL_USTA
eleman(ux, yu - USTA_H, USTA_W, USTA_H, "ESYA", "USTA")
cx = ux + USTA_W + CAPAK_GAP
eleman(cx, yu - USTA_H, CAPAK_W, USTA_H, "ESYA", "ÇAPAK")
px = cx + CAPAK_W + PROVA_GAP
eleman(px, yu - PROVA_H, PROVA_W, PROVA_H, "ESYA", "PROVA (?)")

# --- sol kolon: makine - kutu
m1y = yu - USTA_H - GAP1
eleman(ux, m1y - MAK1_H, MAK1_W, MAK1_H, "ESYA", "MAKİNE (?)")
m2y = m1y - MAK1_H - GAP2
eleman(MAK2_X, m2y - MAK2_H, MAK2_W, MAK2_H, "ESYA", "(?)")
alt_bosluk = m2y - MAK2_H                       # hesaplanan (krokide 1700)

# --- sol alt kutu + lavabo
kutu(0, 0, SOL_ALT_W, SOL_ALT_H, "BELIRSIZ")
yazi("(?)", SOL_ALT_W / 2, SOL_ALT_H / 2, 250, "BELIRSIZ")
eleman(0, SOL_ALT_H, LAVABO_W, LAVABO_H, "TESISAT", "LAVABO")

# --- dolaplar, köşe modülleri, çalışma tezgâhı
tx = EN - TEZGAH_D
eleman(tx - DOLAP_UST_L, BOY - DOLAP_D, DOLAP_UST_L, DOLAP_D, "DOLAP", "DOLAP")
eleman(tx - DOLAP_ALT_L, 0, DOLAP_ALT_L, DOLAP_D, "DOLAP", "DOLAP")
kutu(tx, BOY - (BOY - DOLAP_D - TEZGAH_L), EN, BOY, "DOLAP")          # üst köşe modülü
kutu(tx, 0, EN, DOLAP_D, "DOLAP")                                   # alt köşe modülü
eleman(tx, DOLAP_D, TEZGAH_D, TEZGAH_L, "TEZGAH", "ÇALIŞMA TEZGÂHI")
# krokide duvar dışına taşan iki kutu (kapı / ek hacim ?)
kutu(500, BOY + DUVAR, 2_500, BOY + DUVAR + 1_000, "BELIRSIZ")
yazi("(?)", 1_500, BOY + DUVAR + 500, 250, "BELIRSIZ")
kutu(tx, BOY + DUVAR, EN, BOY + DUVAR + 1_000, "BELIRSIZ")
yazi("(?)", tx + TEZGAH_D / 2, BOY + DUVAR + 500, 200, "BELIRSIZ")

# --- ölçüler
olcu((0, -DUVAR), (EN, -DUVAR), (0, -1_300))
olcu((-DUVAR, 0), (-DUVAR, BOY), (-1_300, 0), 90)
olcu((0, yu - USTA_H - 300), (ux, yu - USTA_H - 300), (0, yu - USTA_H - 300))              # 1400
olcu((ux, yu), (ux + USTA_W, yu), (0, yu + 350))                                           # 900
olcu((ux + USTA_W, yu - 400), (cx, yu - 400), (0, yu - 400))                               # 1000
olcu((cx + CAPAK_W, yu - 400), (px, yu - 400), (0, yu - 400))                              # 2000
olcu((ux + USTA_W + 400, yu), (ux + USTA_W + 400, BOY), (ux + USTA_W + 400, 0), 90)        # 1200
olcu((ux, yu - USTA_H), (ux, yu), (ux - 350, 0), 90)                                       # 2000
olcu((px + PROVA_W, yu - PROVA_H), (px + PROVA_W, yu), (px + PROVA_W + 350, 0), 90)        # 2150
olcu((ux + 300, m1y), (ux + 300, yu - USTA_H), (ux + 1_100, 0), 90)                        # 600
olcu((ux + MAK1_W, m1y - MAK1_H), (ux + MAK1_W, m1y), (ux + MAK1_W + 450, 0), 90)          # 1500
olcu((ux, m1y - MAK1_H - 300), (ux + MAK1_W, m1y - MAK1_H - 300), (0, m1y - MAK1_H - 250)) # 550
olcu((MAK2_X + 300, m2y), (MAK2_X + 300, m1y - MAK1_H), (MAK2_X + 1_000, 0), 90)           # 700
olcu((MAK2_X + MAK2_W, m2y - MAK2_H), (MAK2_X + MAK2_W, m2y), (MAK2_X + MAK2_W + 450, 0), 90)  # 1500
olcu((MAK2_X, m2y - MAK2_H), (MAK2_X + MAK2_W, m2y - MAK2_H), (0, m2y - MAK2_H - 300))     # 600
olcu((MAK2_X + MAK2_W + 1_200, 0), (MAK2_X + MAK2_W + 1_200, alt_bosluk),
     (MAK2_X + MAK2_W + 1_200, 0), 90, layer="OLCU-KONTROL", txt="<> (krokide 1700)")
olcu((0, SOL_ALT_H + LAVABO_H + 200), (LAVABO_W, SOL_ALT_H + LAVABO_H + 200),
     (0, SOL_ALT_H + LAVABO_H + 250))                                                      # 460
olcu((LAVABO_W, SOL_ALT_H), (LAVABO_W, SOL_ALT_H + LAVABO_H), (LAVABO_W + 350, 0), 90)     # 650
olcu((tx - DOLAP_UST_L, BOY - DOLAP_D), (tx, BOY - DOLAP_D), (0, BOY - DOLAP_D - 400))     # 4589
olcu((tx - DOLAP_ALT_L, DOLAP_D), (tx, DOLAP_D), (0, DOLAP_D + 400))                       # 4836
olcu((tx - DOLAP_UST_L, BOY - DOLAP_D), (tx - DOLAP_UST_L, BOY), (tx - DOLAP_UST_L - 350, 0), 90)  # 500
olcu((tx - DOLAP_ALT_L, 0), (tx - DOLAP_ALT_L, DOLAP_D), (tx - DOLAP_ALT_L - 350, 0), 90)  # 500
olcu((tx, BOY - DOLAP_D - 300), (EN, BOY - DOLAP_D - 300), (0, BOY - DOLAP_D - 300))       # 620
olcu((EN + DUVAR, DOLAP_D), (EN + DUVAR, DOLAP_D + TEZGAH_L), (EN + 1_200, 0), 90)         # 7996

# --- başlık + notlar
yazi("ATÖLYE YERLEŞİM PLANI  (el krokisinden)", EN / 2, -2_700, 450)
notlar = [
    "Tüm ölçüler mm.  (?) işaretli elemanların adı / ölçüsü krokide okunamadı veya verilmedi.",
    f"Kontrol: sol kolon dikey ölçü toplamı 1200+2000+600+1500+700+1500+1700 = 9200 > 9015.  "
    f"Çizimde alt boşluk {alt_bosluk:.0f} mm alınmıştır (kırmızı ölçü).",
    f"Varsayımlar: çapak eni {CAPAK_W}, prova eni {PROVA_W}, alt makine X={MAK2_X}, "
    f"sol alt kutu {SOL_ALT_W}x{SOL_ALT_H}.",
]
for i, n in enumerate(notlar):
    yazi(n, EN / 2, -3_400 - i * 380, 210)

CIKTI.mkdir(exist_ok=True)
den = doc.audit()
if den.has_errors or den.has_fixes:
    raise SystemExit("DXF denetimi sorun buldu: " + "; ".join(e.message for e in den.errors + den.fixes))
doc.saveas(CIKTI / f"{DOSYA}.dxf")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

fig = plt.figure(figsize=(18, 14))
ax = fig.add_axes([0, 0, 1, 1])
Frontend(RenderContext(doc), MatplotlibBackend(ax),
         config=Configuration(background_policy=BackgroundPolicy.WHITE,
                              color_policy=ColorPolicy.COLOR, lineweight_scaling=0.8)).draw_layout(msp)
fig.savefig(CIKTI / f"{DOSYA}.png", dpi=130, facecolor="white")
print("Kaydedildi:", CIKTI / f"{DOSYA}.png", f"| alt boşluk = {alt_bosluk:.0f}")
