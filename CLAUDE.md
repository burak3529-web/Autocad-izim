# Sanal Ofis — Autocad-izim

Bu depo, AutoCAD çizim işleri için çalışan bir **sanal ofis** içerir. Ajanlar `.claude/agents/` klasöründedir.

## Ekip
| Ajan | Rol | Dosya değiştirir mi? |
|------|-----|----------------------|
| `ofis-muduru` | İşi parçalar, ekibe dağıtır | Hayır |
| `cizim-uzmani` | AutoLISP, .scr, DXF çizim üretimi | Evet |
| `yazilimci` | Genel kod, araç, otomasyon | Evet |
| `kod-denetcisi` | Kod/çizim scripti incelemesi | Hayır |
| `test-uzmani` | Test yazma ve doğrulama | Evet (sadece testler) |
| `dokuman-yazari` | README, kılavuz, rapor | Evet |
| `arastirmaci` | Web/depo araştırması | Hayır |
| `satinalma` | Müdüre bağlı; mekanik ve elektrik malzeme alımı, piyasa araştırması | Sadece `satinalma/` |
| `siparisci` | Satınalmaya bağlı; sipariş Excel'i, sipariş maili ve .eml taslağı hazırlar | Sadece `siparisler/` |
| `bakim` | Makine kullanım/bakım talimatı (Word), bakım planı, kontrol ve arıza formları (Excel) | Sadece `dokumanlar/` |
| `haberci` | Makine, enerji, yangın, deprem mevzuat değişikliklerini takip eder | Hayır |
| `enerji-muduru` | Fabrika enerji tasarrufu, kazan dairesi, buhar, basınçlı hava, geri ödeme hesapları | Sadece `enerji/` |

## İş akışı
Büyük işlerde sıra: `ofis-muduru` (plan) → üretici ajan (`cizim-uzmani` / `yazilimci`) → `kod-denetcisi` → `test-uzmani` → `dokuman-yazari`.
Birbirine bağlı olmayan adımlar paralel çalıştırılabilir. Küçük işler doğrudan ilgili ajana verilir.

## Dizin düzeni
- `cizimler/` — DXF/DWG çıktıları
- `lisp/` — AutoLISP rutinleri
- `scripts/` — AutoCAD .scr scriptleri ve yardımcı Python scriptleri
- `tests/` — testler
- `satinalma/` — satınalma karşılaştırma raporları ve teklif yazıları
- `siparisler/` — sipariş Excel'leri ve mail taslakları (.eml)
- `enerji/` — enerji etüt ve tasarruf raporları
- `dokumanlar/` — talimatlar (.docx), bakım planları ve formlar (.xlsx)

## Şirket hafızası ve takip
Piksel ofiste ODAM sekmesindeki makine envanteri, tedarikçi listesi ve şirket kuralları bütün ajanlara bağlam olarak verilir. TAKİP sekmesinde sipariş defteri ve bakım takvimi tutulur. Hepsi kullanıcının hesabına özel olarak eşitlenir.

## Çıktı biçimi
Kullanıcı tablo, form, liste, plan veya çizelge istediğinde her ajan biçimli **Excel (.xlsx)** üretir (başlık, bilgi alanları, renkli tablo başlığı, çerçeve, açılır listeler, imza kutuları, A4 baskı ayarı). Talimat, prosedür ve raporlar **Word (.docx)** olarak verilir (başlıklar, numaralı adımlar, tablolar, sayfa numarası).
- `ofis/` — piksel ofis arayüzü
