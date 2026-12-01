#!/usr/bin/env python3
"""data/content/ altındaki metinleri doğrular.

Denetlenenler:
  - listedeki her deponun içerik dosyası var mı, fazladan dosya var mı
  - şema doğru mu, tüm dillerde tüm alanlar dolu mu
  - kategori sabit listede mi
  - içindekiler 3-9 satır mı
  - her parça adı deponun üst düzey klasör/dosya listesinde, SKILL.md yollarında
    ya da README başlıklarında gerçekten geçiyor mu
  - data/collections/*.json seçkileri: tüm dillerde dolu mu, her depo bir grupta mı,
    _meta.json'da (fetch_collections.py çıktısı) yıldız bilgisi var mı

Kullanım: python3 scripts/validate.py   (hata varsa çıkış kodu 1)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
RAW = ROOT / "data" / "raw"

LANGS = [l["code"] for l in json.loads((ROOT / "config" / "languages.json").read_text(encoding="utf-8"))["languages"]]
CATEGORIES = {c["id"] for c in json.loads((ROOT / "config" / "categories.json").read_text(encoding="utf-8"))}
README_PREFIX = re.compile(r"^README\s*[›>:]\s*", re.I)
ANNOTATION = re.compile(r"\s*\([^)]*\)\s*$")


def norm(s):
    s = s.lower().strip().strip("/")
    s = re.sub(r"[^\w\s./-]", "", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def known_names(raw):
    exact = set()
    for n in raw.get("top_level_dirs", []) + raw.get("top_level_files", []):
        exact.add(norm(n))
    for sk in raw.get("skills", []):
        path = sk["path"]
        parts = path.split("/")
        # SKILL.md yolunun her öneki ve skill klasörünün adı geçerli sayılır
        for i in range(1, len(parts) + 1):
            exact.add(norm("/".join(parts[:i])))
        if len(parts) >= 2:
            exact.add(norm(parts[-2]))
        if sk.get("name"):
            exact.add(norm(sk["name"]))
    headings = [norm(h) for h in raw.get("readme_headings", [])]
    return exact, headings


def part_ok(part, exact, headings):
    bad = []
    for piece in [p.strip() for p in part.split(" / ")]:
        is_readme = bool(README_PREFIX.match(piece))
        name = norm(ANNOTATION.sub("", README_PREFIX.sub("", piece)))
        if not name:
            bad.append(piece)
            continue
        if not is_readme and name in exact:
            continue
        if name.lower() == "readme" or name.lower() == "readme.md":
            if "readme.md" in exact or any(e.startswith("readme") for e in exact):
                continue
        if any(name == h or name in h for h in headings):
            continue
        bad.append(piece)
    return bad


def filled(v):
    return isinstance(v, str) and v.strip() != ""


def check_collections(errors):
    cdir = ROOT / "data" / "collections"
    files = [f for f in sorted(cdir.glob("*.json")) if not f.name.startswith("_")]
    if not files:
        return
    meta_file = cdir / "_meta.json"
    meta = json.loads(meta_file.read_text(encoding="utf-8")).get("repos", {}) if meta_file.exists() else {}
    if not meta_file.exists():
        errors.append("seçki: data/collections/_meta.json yok (python3 scripts/fetch_collections.py çalıştır)")
    for f in files:
        where = "seçki {}".format(f.name)
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append("{}: geçersiz JSON ({})".format(where, e))
            continue
        for key in ("title", "intro", "note"):
            for lang in LANGS:
                if not filled((doc.get(key) or {}).get(lang)):
                    errors.append("{} [{}]: '{}' boş".format(where, lang, key))
        grouped = []
        for g in doc.get("groups", []):
            for lang in LANGS:
                if not filled((g.get("title") or {}).get(lang)):
                    errors.append("{} [{}]: grup '{}' başlığı boş".format(where, lang, g.get("id")))
            grouped += g.get("repos", [])
        repos = doc.get("repos", {})
        if len(grouped) != len(set(grouped)):
            errors.append("{}: aynı depo birden fazla grupta".format(where))
        if set(grouped) != set(repos):
            errors.append("{}: gruplardaki depolar ile 'repos' anahtarları uyuşmuyor: {}".format(
                where, ", ".join(sorted(set(grouped) ^ set(repos)))))
        for full, tx in repos.items():
            if full not in meta:
                errors.append("{}: {} için _meta.json bilgisi yok".format(where, full))
            for key in ("scenario", "usage"):
                for lang in LANGS:
                    if not filled((tx.get(key) or {}).get(lang)):
                        errors.append("{} {} [{}]: '{}' boş".format(where, full, lang, key))


def main():
    errors = []
    state = json.loads((RAW / "_state.json").read_text(encoding="utf-8"))
    expected = {f.replace("/", "__"): f for f in state["list"]}
    present = {p.stem: p for p in CONTENT.glob("*.json")}

    for slug in sorted(set(expected) - set(present)):
        errors.append("{}: içerik dosyası yok".format(expected[slug]))
    for slug in sorted(set(present) - set(expected)):
        errors.append("{}: listede olmayan depo için içerik dosyası (sil)".format(slug))

    for slug in sorted(set(expected) & set(present)):
        full = expected[slug]
        where = "{}".format(full)
        try:
            doc = json.loads(present[slug].read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append("{}: geçersiz JSON ({})".format(where, e))
            continue
        raw = json.loads((RAW / "{}.json".format(slug)).read_text(encoding="utf-8"))
        if doc.get("repo") != full:
            errors.append("{}: 'repo' alanı '{}' olmalı".format(where, full))
        if doc.get("category") not in CATEGORIES:
            errors.append("{}: bilinmeyen kategori '{}'".format(where, doc.get("category")))
        parts = doc.get("parts")
        if not isinstance(parts, list) or not (3 <= len(parts) <= 9) or not all(filled(p) for p in parts):
            errors.append("{}: 'parts' 3-9 dolu satır olmalı".format(where))
            parts = parts if isinstance(parts, list) else []
        exact, headings = known_names(raw)
        for p in parts:
            if filled(p):
                bad = part_ok(p, exact, headings)
                if bad:
                    errors.append("{}: parça depoda bulunamadı: {}".format(where, ", ".join(repr(b) for b in bad)))
        i18n = doc.get("i18n") or {}
        for lang in LANGS:
            block = i18n.get(lang)
            if not isinstance(block, dict):
                errors.append("{}: '{}' dili eksik".format(where, lang))
                continue
            for key in ("what", "when"):
                if not filled(block.get(key)):
                    errors.append("{} [{}]: '{}' boş".format(where, lang, key))
            rows = block.get("contents")
            if not isinstance(rows, list) or len(rows) != len(parts):
                errors.append("{} [{}]: 'contents' {} satır olmalı".format(where, lang, len(parts)))
                continue
            for i, row in enumerate(rows):
                if not isinstance(row, dict) or not filled(row.get("purpose")) or not filled(row.get("example")):
                    errors.append("{} [{}]: içindekiler satır {} eksik".format(where, lang, i + 1))
        extra = set(i18n) - set(LANGS)
        if extra:
            errors.append("{}: ayarlarda olmayan diller: {}".format(where, ", ".join(sorted(extra))))

    check_collections(errors)

    if errors:
        print("Doğrulama HATALI ({} sorun):".format(len(errors)))
        for e in errors:
            print("  - " + e)
        return 1
    print("Doğrulama tamam: {} depo, {} dil.".format(len(expected), len(LANGS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
