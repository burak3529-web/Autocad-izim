# Fabrika Yerleşim ve Tesisat Çizimi

Excel'deki makine listesinden **AutoCAD'de açılan DXF** yerleşim ve tesisat planı üretir.

## Kullanım
```bash
pip install -r requirements.txt
python3 fabrika_ciz.py
```

## Girdi: `veri/makine_listesi.xlsx`
- **Makineler** sayfası: Kod, Ad, Bölüm, X_mm, Y_mm (sol alt köşe), En_mm, Boy_mm, Güç_kW, Pano, Hava, Su, Gaz (1/0)
- **Panolar** sayfası: Kod, Ad, X_mm, Y_mm, Eşzamanlılık katsayısı

Bina ölçüleri, akslar, bölgeler, kapılar ve tesisat güzergâhları `fabrika_ciz.py` dosyasının başındaki ayarlarda tanımlıdır.

## Çıktılar (`cikti/`)
| Dosya | İçerik |
|---|---|
| `fabrika_ornek.dxf` | Katmanlı plan (birim mm). Makineler öznitelikli blok: KOD, AD, GUC, PANO, HAVA, SU, GAZ |
| `fabrika_ornek.png` / `_detay.png` | Önizleme |
| `pano_yukleri.xlsx` | Pano bazında kurulu ve talep gücü, akım, şalter ve kablo ön hesabı |

## Katmanlar
`MIM-*` mimari (duvar, kolon, aks, kapı, bölge) · `MAK-*` makine ve raf · `ELK-*` pano, tava, besleme · `HAV-HAT` basınçlı hava · `SU-HAT` · `GAZ-HAT` · `OLCU` · `TABLO` · `ANTET`

## Kontroller
- Makine–kolon ve makine–makine çakışmaları çalıştırma sırasında **UYARI** olarak yazılır.
- Kablo kesitleri **ön hesaptır**. Gerilim düşümü, kısa devre ve döşeme koşulları ayrıca kontrol edilmelidir.

> Bu repodaki veri temsilidir; gerçek fabrika ölçüleri ve makineleri girildiğinde aynı araç gerçek planı üretir.
