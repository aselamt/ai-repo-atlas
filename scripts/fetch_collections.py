#!/usr/bin/env python3
"""Seçki sayfalarındaki depoların yıldız ve dil bilgisini çeker.

Girdi : data/collections/<seçki>.json   (elle yazılan metinler)
Çıktı : data/collections/_meta.json     (depo başına yıldız, dil, adres)

Yerel `gh` oturumunu kullanır. Kullanım: python3 scripts/fetch_collections.py
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "collections"


def gh_repo(full):
    p = subprocess.run(["gh", "api", "repos/{}".format(full)], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("gh api repos/{} başarısız: {}".format(full, (p.stderr or p.stdout).strip()[:300]))
    return json.loads(p.stdout)


def main():
    wanted = []
    for f in sorted(DIR.glob("*.json")):
        if f.name.startswith("_"):
            continue
        for full in json.loads(f.read_text(encoding="utf-8"))["repos"]:
            if full not in wanted:
                wanted.append(full)
    meta = {}
    for full in wanted:
        d = gh_repo(full)
        meta[full] = {
            "owner": d["owner"]["login"],
            "name": d["name"],
            "url": d["html_url"],
            "stars": d["stargazers_count"],
            "language": d.get("language"),
            "archived": d.get("archived", False),
        }
        print("{}: {} yıldız".format(full, d["stargazers_count"]))
        if meta[full]["archived"]:
            print("  UYARI: {} arşivlenmiş".format(full))
    out = {"date": dt.date.today().isoformat(), "repos": meta}
    (DIR / "_meta.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("yazıldı: data/collections/_meta.json ({} depo)".format(len(meta)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
