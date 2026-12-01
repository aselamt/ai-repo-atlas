# AI Repo Atlas

**Canlı site / Live site:** https://aselamt.github.io/ai-repo-atlas/

[Türkçe](#türkçe) · [English](#english)

---

## Türkçe

GitHub'da en çok yıldız alan 100 yapay zekâ deposunu kart görünümünde tanıtan, 6 dilli (Türkçe, İngilizce, Almanca, İspanyolca, Fransızca, Arapça) bir katalog. Her depo için şu bilgiler var: tek cümlelik açıklama, ne zaman işine yarayacağı ve deponun içinde gerçekten bulunan parçalar (klasör, skill ya da README bölümü) ile her parçanın ne işe yaradığı. Arama, kategori süzgeci ve sıralama (yıldız, son artış, ad) da var.

### Farkı ne?
[EvanLi/Github-Ranking](https://github.com/EvanLi/Github-Ranking) gibi sıralama projeleri her gün kendiliğinden güncellenen yıldız tabloları sunar. [Awesome-LLM](https://github.com/Hannibal046/Awesome-LLM) gibi listeler ise elle seçilmiş bağlantılardan oluşur. AI Repo Atlas yalnızca yapay zekâ depolarına odaklanır ve sıralamanın ötesine geçer. Her depo için "ne yapar, ne zaman işine yarar, içinde ne var" sorularını sade bir dille 6 dilde yanıtlar. İçindekiler bölümündeki her parça adı, deponun klasör listesinde, SKILL.md yollarında ya da README başlıklarında geçtiği doğrulanarak yazılır. Sitede son güncellemeden bu yana kazanılan yıldızlar da görünür.

### Nasıl güncelleniyor?
Otomatik güncelleme ve GitHub Actions yok. Güncellemeyi depo sahibi Claude Code ile elle yapar (`.claude/skills/guncelle/SKILL.md`):
1. `scripts/fetch.py` yerel `gh` oturumuyla GitHub Search API'de 17 yapay zekâ konusunu tarar. Fork'ları, arşivlenmiş depoları ve 1 yıldan uzun süredir güncellenmeyenleri eler, ardından ilk 100 depoyu seçer. Fark raporu yazar ve yıldız sayılarını `data/history/` altına kaydeder.
2. Yalnızca yeni ve değişen depoların metinleri yazılır. Listeden çıkan depoların metinleri silinir.
3. `scripts/validate.py` metinleri doğrular, `scripts/build.py` siteyi üretir.

**Tasarım ve arayüz seçkisi:** `/design/` sayfası (6 dilde), ana listeden bağımsız, elle seçilmiş 11 depoyu "senaryo + nasıl kullanılır" biçiminde anlatır. Metinleri `data/collections/design-ui.json` içindedir; yıldız sayıları `python3 scripts/fetch_collections.py` ile yenilenir.
4. Değişiklikler commit edilip push edilir. GitHub Pages `main` dalının kökünden yayın yapar.

### Yerelde çalıştırma
Python 3.9 veya üstü yeterli; ek paket gerekmez. Veri çekmek için [GitHub CLI](https://cli.github.com/) (`gh auth login`) gerekir.
```bash
python3 scripts/fetch.py        # veriyi çek (birkaç dakika sürer)
python3 scripts/validate.py     # metinleri doğrula
python3 scripts/build.py        # siteyi üret
python3 -m http.server 8765     # http://localhost:8765 adresinde aç
```

### Katkı: include / exclude
- **`config/include.json`:** Yapay zekâ deposu olduğu hâlde konu etiketi olmadığı için listeye girmeyen depoları buraya ekle (ör. `"anthropics/claude-code"`).
- **`config/exclude.json`:** Konu etiketi taşıdığı hâlde asıl işi yapay zekâ olmayan depoları buraya ekle.

Tek satırlık bir pull request yeterli. Bir sonraki güncellemede liste buna göre yeniden kurulur.

### Lisans
MIT. Depo açıklamaları yapay zekâyla hazırlandı; depoların kendi içerikleri kendi lisanslarına tabidir.

---

## English

A multilingual catalog (Turkish, English, German, Spanish, French, Arabic) that presents the 100 most-starred AI repositories on GitHub as cards. Each repository gets a one-sentence summary, a note on when it helps, and a list of the parts that actually exist in the repo (folders, skills or README sections) with what each one does. You can search, filter by category, and sort by stars, recent gain or name.

### What makes it different?
Ranking projects such as [EvanLi/Github-Ranking](https://github.com/EvanLi/Github-Ranking) publish star tables that refresh themselves daily. Lists such as [Awesome-LLM](https://github.com/Hannibal046/Awesome-LLM) are hand-picked collections of links. AI Repo Atlas covers only AI repositories and goes past the ranking. For every repo it answers "what does it do, when does it help, what's inside" in plain language, in six languages. Each part name in the "what's inside" section is checked against the repo's folder list, SKILL.md paths or README headings. The site also shows the stars each repo gained since the last update.

### How is it updated?
There is no automatic update and no GitHub Actions. The owner runs the update by hand with Claude Code (`.claude/skills/guncelle/SKILL.md`):
1. `scripts/fetch.py` queries the GitHub Search API for 17 AI topics through the local `gh` session. It drops forks, archived repos and repos with no push in the last year, then keeps the top 100. It writes a diff report and saves star counts under `data/history/`.
2. Only new and changed repositories get new text. Text for repos that left the list is deleted.
3. `scripts/validate.py` checks the content and `scripts/build.py` generates the site.

**Design and interface picks:** the `/design/` page (in 6 languages) presents 11 hand-picked repositories, independent of the main list, as "scenario + how to use it". Its text lives in `data/collections/design-ui.json`; refresh the star counts with `python3 scripts/fetch_collections.py`.
4. Changes are committed and pushed. GitHub Pages serves the root of the `main` branch.

### Run locally
Python 3.9+ with no extra packages. Fetching data needs the [GitHub CLI](https://cli.github.com/) (`gh auth login`).
```bash
python3 scripts/fetch.py        # fetch data (takes a few minutes)
python3 scripts/validate.py     # validate content
python3 scripts/build.py        # build the site
python3 -m http.server 8765     # open http://localhost:8765
```

### Contributing: include / exclude
- **`config/include.json`:** Add AI repositories that are missing because they have no matching topic tag (for example `"anthropics/claude-code"`).
- **`config/exclude.json`:** Add repositories that carry an AI topic but aren't really about AI.

A one-line pull request is enough. The list is rebuilt with your change at the next update.

### License
MIT. Repository descriptions were written with AI; each repository's own content is under its own license.
