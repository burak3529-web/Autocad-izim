# Autocad-izim — Sanal Ofis

Claude Code ile çalışan, her biri farklı göreve sahip 12 ajanlık bir sanal ofis.

## Ekip
- 🧭 **ofis-muduru** — işi planlar, görevleri dağıtır
- 📐 **cizim-uzmani** — AutoCAD çizimleri (AutoLISP, .scr, DXF)
- 💻 **yazilimci** — genel kod ve otomasyon
- 🔍 **kod-denetcisi** — inceleme ve kalite kontrol
- 🧪 **test-uzmani** — test ve doğrulama
- 📝 **dokuman-yazari** — dokümantasyon
- 🔎 **arastirmaci** — araştırma
- 🔧 **satinalma** — müdüre bağlı; mekanik ve elektrik malzeme alımı ve piyasa araştırması
- 📦 **siparisci** — satınalmaya bağlı; sipariş Excel'i ve Excel ekli sipariş maili taslağı hazırlar
- 🔥 **enerji-muduru** — fabrika enerji tasarrufu, kazan dairesi, buhar, basınçlı hava, motorlar; tasarruf ve geri ödeme hesapları
- 🛠️ **bakim** — makine kullanım ve bakım talimatları (Word), bakım planı, kontrol ve arıza formları (Excel)
- 📰 **haberci** — makine, enerji, yangın ve deprem yönetmeliklerindeki değişiklikleri takip eder (her pazartesi sabahı otomatik tarama, piksel ofiste HABER sekmesi)

## Nasıl kullanılır
Claude Code'da bu depoyu açın ve ajanı adıyla çağırın:

```
ofis-muduru ajanını kullanarak 10x12 m'lik bir ofis katı planı için iş planı çıkar
```

```
cizim-uzmani ile 3+1 daire planını DXF olarak çiz
```

```
kod-denetcisi son değişiklikleri incelesin
```

Ajan adı vermezseniz Claude, işe en uygun ajanı açıklamalarına bakarak kendisi seçer.
Mevcut ajanları görmek için `/agents` komutunu kullanın.

## Piksel ofis çıktıları
`ofis/` arayüzünde her cevabın altında **WORD** (.docx), **PDF**, **EXCEL** (.xlsx), **DXF** (zip içinde) ve **KOD** (zip) butonları vardır. Dosyalar tarayıcıda üretilir (`ofis/cikti.js`). DXF çıktısı AutoCAD R12 formatındadır; katmanlar ve renkler korunur.

## Yeni ajan eklemek
`.claude/agents/` altına yeni bir `.md` dosyası ekleyin:

```markdown
---
name: ajan-adi
description: Bu ajan ne zaman kullanılmalı
tools: Read, Write, Edit, Bash
model: inherit
---

Ajanın talimatları...
```
