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

## İş akışı
Büyük işlerde sıra: `ofis-muduru` (plan) → üretici ajan (`cizim-uzmani` / `yazilimci`) → `kod-denetcisi` → `test-uzmani` → `dokuman-yazari`.
Birbirine bağlı olmayan adımlar paralel çalıştırılabilir. Küçük işler doğrudan ilgili ajana verilir.

## Dizin düzeni
- `cizimler/` — DXF/DWG çıktıları
- `lisp/` — AutoLISP rutinleri
- `scripts/` — AutoCAD .scr scriptleri ve yardımcı Python scriptleri
- `tests/` — testler
