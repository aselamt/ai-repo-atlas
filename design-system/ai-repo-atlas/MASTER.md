# AI Repo Atlas — tasarım sistemi (MASTER)

ui-ux-pro-max ile üretildi (`search.py "open source AI repository catalog directory minimal multilingual developer tool" --design-system --variance 3 --motion 2 --density 5`) ve açık/koyu temaya uyarlandı. Kullanıcı 2026-11-19'da onayladı. Uygulama: `assets/style.css`.

## Stil
Minimalism & Swiss Style: sade, bol boşluk, ızgara düzeni, gölgesiz, tek vurgu rengi (yıldız altını). Hareket düşük (yalnızca 150 ms renk/çerçeve geçişi), `prefers-reduced-motion` ile kapanır.

## Renkler
| Rol | Açık | Koyu |
|---|---|---|
| Zemin `--bg` | `#F8FAFC` | `#020617` |
| Kart `--surface` | `#FFFFFF` | `#0E1223` |
| İkinci yüzey `--surface-2` | `#F1F5F9` | `#151A2E` |
| Metin `--text` | `#0F172A` | `#F8FAFC` |
| İkincil metin `--muted` | `#475569` | `#94A3B8` |
| Çizgi `--border` / `--border-strong` | `#E2E8F0` / `#CBD5E1` | `#1E293B` / `#334155` |
| Vurgu `--accent` (üstünde `--on-accent`) | `#A16207` (`#FFFFFF`) | `#EAB308` (`#0F172A`) |
| Etiket `--accent-soft` (üstünde `--on-accent-soft`) | `#FEF3C7` (`#854D0E`) | `#2A2410` (`#FDE68A`) |

## Yazı
Inter 400/500/600; Arapçada Noto Sans Arabic. Boyutlar 12 · 13 · 14 · 15 · 17 · 24 · 24–36 (başlık, clamp). Satır aralığı 1.55.

## Boşluk ve köşe
4 px ölçek: 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64. Köşeler: kart 10 px, pencere 12 px, kontrol 8 px, etiket tam yuvarlak. Gölge yok.

## Düzen
Izgara: telefonda 1, 640 px'ten itibaren 2, 1024 px'ten itibaren 3, 1360 px'ten itibaren 4 sütun. En fazla 1320 px genişlik. Yalnızca mantıksal CSS özellikleri (rtl için).

## Erişilebilirlik
Metin kontrastı en az 4.5:1. Odak halkası 2 px vurgu rengi. Dokunma hedefleri en az 32–40 px. Pencere `<dialog>` + `showModal()`: Esc ile kapanır, kapanınca odak açan karta döner.
