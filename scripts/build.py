#!/usr/bin/env python3
"""Statik siteyi depo köküne üretir.

Girdiler: config/*.json, data/raw/*.json, data/content/*.json, data/history/*.json
Çıktılar: index.html (varsayılan dil), <dil>/index.html, <dil>/design/index.html (seçki), data/repos.json, .nojekyll
          (assets/ elle yazılır, build onu değiştirmez)

Kullanım: python3 scripts/build.py [--allow-missing]
  --allow-missing  yalnızca yerel deneme için: eksik dillerde Türkçe metni kullanır
"""
import html
import json
import posixpath
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://aselamt.github.io/ai-repo-atlas/"
REPO_URL = "https://github.com/aselamt/ai-repo-atlas"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def esc(s):
    return html.escape(str(s), quote=True)


def fmt_int(n, sep):
    return "{:,}".format(n).replace(",", sep)


def fmt_date(iso, t):
    y, m, d = iso.split("-")
    return t["date_format"].format(d=int(d), m=t["months"][int(m) - 1], y=y)


def star_history():
    files = sorted((ROOT / "data" / "history").glob("*.json"))
    return [(f.stem, load(f)) for f in files]


ALLOW_MISSING = "--allow-missing" in sys.argv


def collect():
    state = load(ROOT / "data" / "raw" / "_state.json")
    hist = star_history()
    prev = None
    for date, snap in reversed(hist):
        if date < state["date"]:
            prev = (date, snap)
            break
    repos = []
    for full in state["list"]:
        slug = full.replace("/", "__")
        raw = load(ROOT / "data" / "raw" / "{}.json".format(slug))
        content = load(ROOT / "data" / "content" / "{}.json".format(slug))
        if ALLOW_MISSING:
            for code in [l["code"] for l in load(ROOT / "config" / "languages.json")["languages"]]:
                content["i18n"].setdefault(code, content["i18n"]["tr"])
        gain = None
        if prev and full in prev[1]:
            gain = raw["stars"] - prev[1][full]
        repos.append({
            "repo": full,
            "owner": raw["owner"],
            "name": raw["name"],
            "url": raw["url"],
            "stars": raw["stars"],
            "gain": gain,
            "language": raw.get("language"),
            "topics": raw.get("topics", []),
            "pushed_at": raw.get("pushed_at"),
            "category": content["category"],
            "parts": content["parts"],
            "i18n": content["i18n"],
        })
    return state["date"], (prev[0] if prev else None), repos


def page(lang, langs, default, t, cats, updated, prev_date, repos):
    code = lang["code"]
    is_default = code == default
    prefix = "" if is_default else "../"
    canonical = SITE_URL if is_default else "{}{}/".format(SITE_URL, code)
    cat_name = {c["id"]: c[code] for c in cats}
    cat_order = [c["id"] for c in cats]

    alternates = []
    for l in langs:
        href = SITE_URL if l["code"] == default else "{}{}/".format(SITE_URL, l["code"])
        alternates.append('<link rel="alternate" hreflang="{}" href="{}">'.format(l["code"], href))
    alternates.append('<link rel="alternate" hreflang="x-default" href="{}">'.format(SITE_URL))

    lang_links = []
    for l in langs:
        if l["code"] == code:
            lang_links.append('<li><a href="./" aria-current="page" lang="{c}" hreflang="{c}">{n}</a></li>'.format(c=l["code"], n=esc(l["name"])))
        else:
            if is_default:
                href = "{}/".format(l["code"])
            elif l["code"] == default:
                href = "../"
            else:
                href = "../{}/".format(l["code"])
            lang_links.append('<li><a href="{h}" lang="{c}" hreflang="{c}">{n}</a></li>'.format(h=href, c=l["code"], n=esc(l["name"])))

    used = [c for c in cat_order if any(r["category"] == c for r in repos)]
    counts = {c: sum(1 for r in repos if r["category"] == c) for c in used}
    cat_opts = ['<option value="">{}</option>'.format(esc(t["all_categories"]))]
    cat_opts += ['<option value="{}">{} ({})</option>'.format(c, esc(cat_name[c]), counts[c]) for c in used]

    cards, data = [], []
    for i, r in enumerate(repos):
        tx = r["i18n"][code]
        if r["gain"] is None:
            gain_html = '<span class="gain gain-new">{}</span>'.format(esc(t["new_entry"])) if prev_date else ""
        else:
            sign = "+" if r["gain"] >= 0 else "−"
            gain_html = '<span class="gain" title="{}">{}{}</span>'.format(esc(t["gain_title"]), sign, fmt_int(abs(r["gain"]), t["thousands"]))
        lang_html = '<span class="lang" title="{}"><span class="dot" aria-hidden="true"></span>{}</span>'.format(esc(t["prog_language"]), esc(r["language"])) if r["language"] else ""
        cards.append(
            '<li class="card" data-i="{i}" data-cat="{cat}">'
            '<article aria-labelledby="t{i}">'
            '<p class="owner">{owner}</p>'
            '<h2 class="name" id="t{i}"><button type="button" class="open" data-i="{i}" aria-haspopup="dialog">{name}</button></h2>'
            '<p class="tag">{catname}</p>'
            '<p class="what">{what}</p>'
            '<p class="meta"><span class="stars"><svg aria-hidden="true" viewBox="0 0 16 16"><path d="M8 1.5l1.9 4.1 4.5.5-3.4 3 1 4.4L8 11.3l-4 2.2 1-4.4-3.4-3 4.5-.5z"/></svg>'
            '<span class="sr">{starsword}: </span>{stars}</span>{gain}{lang}</p>'
            '</article></li>'.format(
                i=i, cat=r["category"], owner=esc(r["owner"]), name=esc(r["name"]),
                catname=esc(cat_name[r["category"]]), what=esc(tx["what"]),
                starsword=esc(t["stars"]), stars=fmt_int(r["stars"], t["thousands"]),
                gain=gain_html, lang=lang_html,
            )
        )
        data.append({
            "i": i, "repo": r["repo"], "owner": r["owner"], "name": r["name"], "url": r["url"],
            "stars": r["stars"], "gain": r["gain"], "language": r["language"], "topics": r["topics"],
            "cat": r["category"], "what": tx["what"], "when": tx["when"],
            "rows": [[p, row["purpose"], row["example"]] for p, row in zip(r["parts"], tx["contents"])],
        })

    labels = {k: t[k] for k in ("count", "when_title", "contents_title", "col_part", "col_purpose", "col_example",
                                 "topics_title", "open_github", "close", "stars", "new_entry", "gain_title", "prog_language", "thousands")}
    labels["cats"] = cat_name
    payload = json.dumps({"t": labels, "repos": data, "hasPrev": bool(prev_date)}, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")

    font = "family=Inter:wght@400;500;600"
    if code == "ar":
        font += "&family=Noto+Sans+Arabic:wght@400;500;600"

    return """<!doctype html>
<html lang="{code}" dir="{dir}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {tagline_short}</title>
<meta name="description" content="{tagline}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{canonical}">
{alternates}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{font}&display=swap">
<link rel="stylesheet" href="{prefix}assets/style.css">
<link rel="icon" href="{prefix}assets/icon.svg" type="image/svg+xml">
<script>try{{var s=localStorage.getItem("theme");if(s)document.documentElement.dataset.theme=s}}catch(e){{}}</script>
</head>
<body>
<a class="skip" href="#main">{skip}</a>
<header class="site-head">
  <div class="wrap head-row">
    <p class="brand"><svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/></svg>{title}</p>
    <div class="head-tools">
      <nav aria-label="{language_label}"><ul class="langs">{lang_links}</ul></nav>
      <button type="button" class="theme" aria-pressed="false" aria-label="{theme_label}" title="{theme_label}"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></button>
    </div>
  </div>
  <div class="wrap intro">
    <h1>{tagline}</h1>
    <p class="intro-link"><a href="design/">{collection_link}<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg></a></p>
  </div>
</header>
<div class="controls">
  <div class="wrap controls-row">
    <div class="field field-search">
      <label for="q">{search_label}</label>
      <input id="q" type="search" placeholder="{search_placeholder}" autocomplete="off" spellcheck="false">
    </div>
    <div class="field">
      <label for="cat">{category_label}</label>
      <select id="cat">{cat_opts}</select>
    </div>
    <div class="field">
      <label for="sort">{sort_label}</label>
      <select id="sort">
        <option value="stars">{sort_stars}</option>
        <option value="gain">{sort_gain}</option>
        <option value="name">{sort_name}</option>
      </select>
    </div>
  </div>
</div>
<main id="main" class="wrap">
  <p class="count" id="count" role="status">{count}</p>
  <ul class="grid" id="grid">{cards}</ul>
  <div class="empty" id="empty" hidden>
    <p>{no_results}</p>
    <button type="button" class="btn" id="clear">{clear}</button>
  </div>
</main>
<footer class="site-foot">
  <div class="wrap foot-row">
    <p>{last_updated}: <time datetime="{updated}">{updated_h}</time></p>
    <p>{ai_note}</p>
    <p>{source}</p>
    <p><a href="{repo_url}">{repo_link}</a></p>
  </div>
</footer>
<dialog id="detail" aria-labelledby="d-title">
  <div class="d-inner">
    <header class="d-head">
      <div>
        <p class="owner" id="d-owner"></p>
        <h2 id="d-title"></h2>
        <p class="tag" id="d-cat"></p>
      </div>
      <button type="button" class="close" id="d-close" aria-label="{close}"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
    </header>
    <p class="what" id="d-what"></p>
    <p class="meta" id="d-meta"></p>
    <section aria-labelledby="d-when-h">
      <h3 id="d-when-h">{when_title}</h3>
      <p id="d-when"></p>
    </section>
    <section aria-labelledby="d-contents-h">
      <h3 id="d-contents-h">{contents_title}</h3>
      <table class="parts">
        <thead><tr><th scope="col">{col_part}</th><th scope="col">{col_purpose}</th><th scope="col">{col_example}</th></tr></thead>
        <tbody id="d-rows"></tbody>
      </table>
    </section>
    <section aria-labelledby="d-topics-h" id="d-topics-sec">
      <h3 id="d-topics-h">{topics_title}</h3>
      <ul class="topics" id="d-topics"></ul>
    </section>
    <p><a class="btn btn-primary" id="d-link" href="#">{open_github}<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg></a></p>
  </div>
</dialog>
<script id="data" type="application/json">{payload}</script>
<script src="{prefix}assets/app.js" defer></script>
</body>
</html>
""".format(
        code=code, dir=lang["dir"], title=esc(t["title"]), tagline=esc(t["tagline"]),
        tagline_short=esc(t["tagline"].split(":")[0].split("：")[0]),
        canonical=canonical, alternates="\n".join(alternates), font=font, prefix=prefix,
        skip=esc(t["skip"]), language_label=esc(t["language_label"]), lang_links="".join(lang_links),
        theme_label=esc(t["theme_label"]), search_label=esc(t["search_label"]),
        search_placeholder=esc(t["search_placeholder"]), category_label=esc(t["category_label"]),
        cat_opts="".join(cat_opts), sort_label=esc(t["sort_label"]), sort_stars=esc(t["sort_stars"]),
        sort_gain=esc(t["sort_gain"]), sort_name=esc(t["sort_name"]),
        count=esc(t["count"].format(n=len(repos))), cards="".join(cards),
        no_results=esc(t["no_results"]), clear=esc(t["clear"]), last_updated=esc(t["last_updated"]),
        updated=updated, updated_h=esc(fmt_date(updated, t)), ai_note=esc(t["ai_note"]),
        source=esc(t["source"]), repo_url=REPO_URL, repo_link=esc(t["repo_link"]), close=esc(t["close"]),
        when_title=esc(t["when_title"]), contents_title=esc(t["contents_title"]), col_part=esc(t["col_part"]),
        col_purpose=esc(t["col_purpose"]), col_example=esc(t["col_example"]),
        topics_title=esc(t["topics_title"]), open_github=esc(t["open_github"]), payload=payload,
        collection_link=esc(t["collection_link"]),
    )


def inline(text):
    """Kaçışlı metinde `kod` parçalarını <code> yapar."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", esc(text))


def lang_path(code, default, sub):
    base = "" if code == default else code + "/"
    return base + sub


def collection_page(lang, langs, default, t, doc, meta, updated):
    code = lang["code"]
    here = lang_path(code, default, "design/")
    depth = here.count("/")
    prefix = "../" * depth

    def rel(target):
        out = posixpath.relpath(target.rstrip("/") or ".", here.rstrip("/"))
        return "./" if out == "." else out + "/"

    canonical = SITE_URL + here
    alternates = ['<link rel="alternate" hreflang="{}" href="{}">'.format(l["code"], SITE_URL + lang_path(l["code"], default, "design/")) for l in langs]
    alternates.append('<link rel="alternate" hreflang="x-default" href="{}">'.format(SITE_URL + "design/"))
    lang_links = []
    for l in langs:
        if l["code"] == code:
            lang_links.append('<li><a href="./" aria-current="page" lang="{c}" hreflang="{c}">{n}</a></li>'.format(c=l["code"], n=esc(l["name"])))
        else:
            lang_links.append('<li><a href="{h}" lang="{c}" hreflang="{c}">{n}</a></li>'.format(
                h=rel(lang_path(l["code"], default, "design/")), c=l["code"], n=esc(l["name"])))
    home = rel(lang_path(code, default, ""))

    total = sum(len(g["repos"]) for g in doc["groups"])
    sections = []
    for g in doc["groups"]:
        cards = []
        for full in g["repos"]:
            m, tx = meta[full], doc["repos"][full]
            lang_html = '<span class="lang" title="{}"><span class="dot" aria-hidden="true"></span>{}</span>'.format(
                esc(t["prog_language"]), esc(m["language"])) if m.get("language") else ""
            cards.append(
                '<li class="card"><article aria-labelledby="c-{id}">'
                '<p class="owner">{owner}</p>'
                '<h3 class="name" id="c-{id}"><a href="{url}" class="ext" rel="noopener">{name}</a></h3>'
                '<p class="meta"><span class="stars"><svg aria-hidden="true" viewBox="0 0 16 16"><path d="M8 1.5l1.9 4.1 4.5.5-3.4 3 1 4.4L8 11.3l-4 2.2 1-4.4-3.4-3 4.5-.5z"/></svg>'
                '<span class="sr">{starsword}: </span>{stars}</span>{lang}</p>'
                '<dl class="story"><div><dt>{sc_t}</dt><dd>{sc}</dd></div><div><dt>{us_t}</dt><dd>{us}</dd></div></dl>'
                '</article></li>'.format(
                    id=esc(full.replace("/", "-").replace(".", "-")), owner=esc(m["owner"]), name=esc(m["name"]), url=esc(m["url"]),
                    starsword=esc(t["stars"]), stars=fmt_int(m["stars"], t["thousands"]), lang=lang_html,
                    sc_t=esc(t["scenario_title"]), sc=inline(tx["scenario"][code]),
                    us_t=esc(t["usage_title"]), us=inline(tx["usage"][code]),
                ))
        sections.append('<section class="group" aria-labelledby="g-{id}"><h2 id="g-{id}">{title}</h2><ul class="grid grid-story">{cards}</ul></section>'.format(
            id=esc(g["id"]), title=esc(g["title"][code]), cards="".join(cards)))

    font = "family=Inter:wght@400;500;600"
    if code == "ar":
        font += "&family=Noto+Sans+Arabic:wght@400;500;600"
    title = doc["title"][code]
    return """<!doctype html>
<html lang="{code}" dir="{dir}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {site}</title>
<meta name="description" content="{intro}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{canonical}">
{alternates}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{font}&display=swap">
<link rel="stylesheet" href="{prefix}assets/style.css">
<link rel="icon" href="{prefix}assets/icon.svg" type="image/svg+xml">
<script>try{{var s=localStorage.getItem("theme");if(s)document.documentElement.dataset.theme=s}}catch(e){{}}</script>
</head>
<body>
<a class="skip" href="#main">{skip}</a>
<header class="site-head">
  <div class="wrap head-row">
    <p class="brand"><svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/></svg>{site}</p>
    <div class="head-tools">
      <nav aria-label="{language_label}"><ul class="langs">{lang_links}</ul></nav>
      <button type="button" class="theme" aria-pressed="false" aria-label="{theme_label}" title="{theme_label}"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></button>
    </div>
  </div>
  <div class="wrap intro">
    <p class="intro-link back"><a href="{home}"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>{back_home}</a></p>
    <h1>{title}</h1>
    <p class="lede">{intro}</p>
    <p class="note">{note}</p>
  </div>
</header>
<main id="main" class="wrap">
  <p class="count">{count}</p>
  {sections}
</main>
<footer class="site-foot">
  <div class="wrap foot-row">
    <p>{last_updated}: <time datetime="{updated}">{updated_h}</time></p>
    <p>{ai_note}</p>
    <p><a href="{repo_url}">{repo_link}</a></p>
  </div>
</footer>
<script src="{prefix}assets/theme.js" defer></script>
</body>
</html>
""".format(
        code=code, dir=lang["dir"], title=esc(title), site=esc(t["title"]), intro=esc(doc["intro"][code]),
        note=esc(doc["note"][code]), canonical=canonical, alternates="\n".join(alternates), font=font, prefix=prefix,
        skip=esc(t["skip"]), language_label=esc(t["language_label"]), lang_links="".join(lang_links),
        theme_label=esc(t["theme_label"]), home=home, back_home=esc(t["back_home"]),
        count=esc(t["collection_count"].format(n=total)), sections="".join(sections),
        last_updated=esc(t["last_updated"]), updated=updated, updated_h=esc(fmt_date(updated, t)),
        ai_note=esc(t["ai_note"]), repo_url=REPO_URL, repo_link=esc(t["repo_link"]),
    )


def build_collections(langs, default, i18n):
    docs = []
    for f in sorted((ROOT / "data" / "collections").glob("*.json")):
        if not f.name.startswith("_"):
            docs.append(load(f))
    if not docs:
        return
    meta = load(ROOT / "data" / "collections" / "_meta.json")
    updated = meta["date"]
    for doc in docs:  # şimdilik tek seçki: design-ui, adres /design/
        for lang in langs:
            out = ROOT / lang_path(lang["code"], default, "design/index.html")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(collection_page(lang, langs, default, i18n[lang["code"]], doc, meta["repos"], updated), encoding="utf-8")
            print("yazıldı: {}".format(out.relative_to(ROOT)))


def main():
    cfg = load(ROOT / "config" / "languages.json")
    langs, default = cfg["languages"], cfg["default"]
    i18n = load(ROOT / "config" / "i18n.json")
    cats = load(ROOT / "config" / "categories.json")
    updated, prev_date, repos = collect()

    for lang in langs:
        out = ROOT / "index.html" if lang["code"] == default else ROOT / lang["code"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(lang, langs, default, i18n[lang["code"]], cats, updated, prev_date, repos), encoding="utf-8")
        print("yazıldı: {}".format(out.relative_to(ROOT)))

    build_collections(langs, default, i18n)

    (ROOT / "data" / "repos.json").write_text(json.dumps({
        "updated": updated,
        "previous": prev_date,
        "categories": cats,
        "repos": repos,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    print("yazıldı: data/repos.json, .nojekyll ({} depo)".format(len(repos)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
