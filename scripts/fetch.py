#!/usr/bin/env python3
"""GitHub'dan en çok yıldız alan 100 yapay zekâ deposunu çeker.

Yerel `gh` oturumunu kullanır. Çıktılar:
  data/raw/<sahip>__<depo>.json   depo başına ham veri
  data/raw/_state.json            liste ve hash'ler (fark raporu için)
  data/history/<YYYY-MM-DD>.json  yıldız anlık görüntüsü
  data/report.json, data/report.md  fark raporu

Kullanım: python3 scripts/fetch.py [--limit 100]
          python3 scripts/fetch.py --pinned-only   (yalnızca config/pin.json'daki yeni depoları ekler;
                                                    diğer depolara ve yıldız geçmişine dokunmaz)

config/pin.json'daki depolar yıldız sırasına bakılmaksızın, ilk --limit depoya ek olarak listede kalır.
"""
import argparse
import base64
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config"
RAW = ROOT / "data" / "raw"
HISTORY = ROOT / "data" / "history"
STATE_FILE = RAW / "_state.json"

README_LIMIT = 20 * 1024
MAX_SKILLS = 80
STALE_DAYS = 365


def gh_api(path, params=None, allow_fail=False):
    cmd = ["gh", "api", "-X", "GET", path, "-H", "Accept: application/vnd.github+json"]
    for k, v in (params or {}).items():
        cmd += ["-f", "{}={}".format(k, v)]
    for attempt in range(4):
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode == 0:
            return json.loads(p.stdout) if p.stdout.strip() else None
        err = (p.stderr or "") + (p.stdout or "")
        if "rate limit" in err.lower() or "secondary" in err.lower():
            time.sleep(20 * (attempt + 1))
            continue
        if allow_fail:
            return None
        if attempt < 2 and ("502" in err or "504" in err or "timeout" in err.lower()):
            time.sleep(3)
            continue
        raise RuntimeError("gh api {} başarısız: {}".format(path, err.strip()[:300]))
    if allow_fail:
        return None
    raise RuntimeError("gh api {}: hız sınırı aşılamadı".format(path))


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def slug(full_name):
    return full_name.replace("/", "__")


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def pick(item):
    return {
        "full_name": item["full_name"],
        "owner": item["owner"]["login"],
        "name": item["name"],
        "url": item["html_url"],
        "description": item.get("description") or "",
        "stars": item["stargazers_count"],
        "language": item.get("language"),
        "topics": item.get("topics") or [],
        "pushed_at": item.get("pushed_at"),
        "updated_at": item.get("updated_at"),
        "default_branch": item.get("default_branch") or "main",
        "homepage": item.get("homepage") or "",
        "license": (item.get("license") or {}).get("spdx_id"),
        "fork": item.get("fork", False),
        "archived": item.get("archived", False),
    }


def search_candidates(topics, cutoff):
    found = {}
    for t in topics:
        q = "topic:{} fork:false archived:false pushed:>={}".format(t, cutoff)
        res = gh_api("search/repositories", {"q": q, "sort": "stars", "order": "desc", "per_page": "100"})
        items = res.get("items", [])
        print("  konu {:<24} {:>3} sonuç".format(t, len(items)))
        for it in items:
            found.setdefault(it["full_name"].lower(), pick(it))
        time.sleep(2.2)  # arama API'si: dakikada 30 istek
    return found


HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
HTML_H_RE = re.compile(r"<h([1-6])[^>]*>(.*?)</h\1>", re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")
MD_LINK_RE = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")


def clean_heading(s):
    s = MD_LINK_RE.sub(r"\1", s)
    s = TAG_RE.sub("", s)
    s = s.replace("`", "").replace("*", "").strip()
    return re.sub(r"\s+", " ", s)


def readme_headings(text):
    out = []
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = HEADING_RE.match(line)
        if m:
            h = clean_heading(m.group(2))
            if h:
                out.append(h)
    for m in HTML_H_RE.finditer(text):
        h = clean_heading(m.group(2))
        if h:
            out.append(h)
    seen, uniq = set(), []
    for h in out:
        if h not in seen:
            seen.add(h)
            uniq.append(h)
    return uniq[:300]


FRONT_RE = re.compile(r"^---\s*\n(.*?)\n---", re.S)


def skill_meta(text):
    m = FRONT_RE.match(text)
    name, desc = "", ""
    if m:
        for line in m.group(1).splitlines():
            if line.startswith("name:"):
                name = line[5:].strip().strip("\"'")
            elif line.startswith("description:"):
                desc = line[12:].strip().strip("\"'")
    return name, desc[:400]


def looks_like_skill_pack(meta, root_names):
    lower = {n.lower() for n in root_names}
    topics = set(meta["topics"])
    return bool(
        topics & {"agent-skills", "claude-skills", "skills", "claude-code-skills"}
        or "skills" in lower
        or ".claude" in lower
        or "skill.md" in lower
    )


def collect_repo(meta):
    full = meta["full_name"]
    contents = gh_api("repos/{}/contents".format(full), allow_fail=True) or []
    if isinstance(contents, dict):
        contents = []
    dirs = sorted(c["name"] for c in contents if c.get("type") == "dir")
    files = sorted(c["name"] for c in contents if c.get("type") != "dir")

    readme_full = ""
    rd = gh_api("repos/{}/readme".format(full), allow_fail=True)
    if rd and rd.get("content"):
        readme_full = base64.b64decode(rd["content"]).decode("utf-8", errors="ignore")
    readme_bytes = readme_full.encode("utf-8")[:README_LIMIT]
    readme = readme_bytes.decode("utf-8", errors="ignore")

    skills = []
    if looks_like_skill_pack(meta, dirs + files):
        tree = gh_api("repos/{}/git/trees/{}".format(full, meta["default_branch"]), {"recursive": "1"}, allow_fail=True)
        paths = [e["path"] for e in (tree or {}).get("tree", []) if e.get("type") == "blob" and e["path"].split("/")[-1] == "SKILL.md"]
        for p in sorted(paths)[:MAX_SKILLS]:
            f = gh_api("repos/{}/contents/{}".format(full, p), allow_fail=True)
            name, desc = "", ""
            if f and f.get("content"):
                name, desc = skill_meta(base64.b64decode(f["content"]).decode("utf-8", errors="ignore")[:4000])
            skills.append({"path": p, "name": name, "description": desc})
        if len(paths) > MAX_SKILLS:
            meta["skills_total"] = len(paths)

    raw = dict(meta)
    raw.update({
        "top_level_dirs": dirs,
        "top_level_files": files,
        "readme_headings": readme_headings(readme_full),
        "readme": readme,
        "skills": skills,
        "hash_readme": sha(readme_full),
        "hash_tree": sha("\n".join(["d:" + d for d in dirs] + ["f:" + f for f in files])),
        "fetched_at": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    return raw


def fetch_pinned(pins, skip):
    """pin.json'daki depoları (skip içinde olmayanları) GitHub'dan çeker."""
    metas = []
    for full in pins:
        if full.lower() in skip:
            continue
        item = gh_api("repos/{}".format(full), allow_fail=True)
        if not item:
            print("  UYARI: pin deposu bulunamadı: {}".format(full))
            continue
        m = pick(item)
        if m["archived"] or m["fork"]:
            print("  UYARI: {} arşivlenmiş ya da fork, yine de ekleniyor".format(full))
        print("  pin: {} ({} yıldız)".format(m["full_name"], m["stars"]))
        metas.append(m)
    return metas


def pinned_only():
    """Mevcut listeye yalnızca yeni pin depolarını ekler."""
    prev = load_json(STATE_FILE, None)
    if not prev:
        print("Önce tam bir `python3 scripts/fetch.py` çalıştır.")
        return 1
    pins = load_json(CONFIG / "pin.json", {}).get("repos", [])
    metas = fetch_pinned(pins, {f.lower() for f in prev["list"]})
    raws = [collect_repo(m) for m in metas]
    for r in raws:
        write_json(RAW / "{}.json".format(slug(r["full_name"])), r)
        prev["repos"][r["full_name"]] = {"hash_readme": r["hash_readme"], "hash_tree": r["hash_tree"]}
        prev["list"].append(r["full_name"])
    stars = {f: load_json(RAW / "{}.json".format(slug(f)), {}).get("stars", 0) for f in prev["list"]}
    prev["list"].sort(key=lambda f: -stars[f])
    write_json(STATE_FILE, prev)
    hist_file = HISTORY / "{}.json".format(prev["date"])
    hist = load_json(hist_file, {})
    for r in raws:
        hist[r["full_name"]] = r["stars"]
    write_json(hist_file, hist)
    added = [r["full_name"] for r in raws]
    write_json(ROOT / "data" / "report.json", {"date": prev["date"], "first_run": False, "added": added, "removed": [], "changed": []})
    lines = ["# Fark raporu — {} (yalnızca pin)".format(prev["date"]), "", "## Yeni giren ({})".format(len(added))]
    lines += ["- {}".format(a) for a in added] or ["- yok"]
    (ROOT / "data" / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--pinned-only", action="store_true")
    args = ap.parse_args()
    if args.pinned_only:
        return pinned_only()

    today = dt.date.today()
    cutoff = (today - dt.timedelta(days=STALE_DAYS)).isoformat()
    topics = load_json(CONFIG / "topics.json", [])
    include = [r.lower() for r in load_json(CONFIG / "include.json", {}).get("repos", [])]
    exclude = {r.lower() for r in load_json(CONFIG / "exclude.json", {}).get("repos", [])}

    print("Konu aramaları ({} konu)…".format(len(topics)))
    cands = search_candidates(topics, cutoff)
    for full in include:
        if full not in cands:
            item = gh_api("repos/{}".format(full), allow_fail=True)
            if item:
                cands[full] = pick(item)
                print("  include: {}".format(full))
            else:
                print("  UYARI: include deposu bulunamadı: {}".format(full))

    def keep(m):
        if m["full_name"].lower() in exclude or m["fork"] or m["archived"]:
            return False
        return (m["pushed_at"] or "")[:10] >= cutoff

    chosen = sorted((m for m in cands.values() if keep(m)), key=lambda m: -m["stars"])[: args.limit]
    pins = load_json(CONFIG / "pin.json", {}).get("repos", [])
    chosen += fetch_pinned(pins, {m["full_name"].lower() for m in chosen})
    print("{} aday, {} seçildi. Depo ayrıntıları çekiliyor…".format(len(cands), len(chosen)))

    with ThreadPoolExecutor(max_workers=6) as ex:
        raws = list(ex.map(collect_repo, chosen))

    prev = load_json(STATE_FILE, {"repos": {}, "list": []})
    prev_list = set(prev.get("list", []))
    new_list = [r["full_name"] for r in raws]
    added = [f for f in new_list if f not in prev_list]
    removed = sorted(prev_list - set(new_list))
    changed = []
    for r in raws:
        old = prev.get("repos", {}).get(r["full_name"])
        if not old:
            continue
        what = []
        if old.get("hash_readme") != r["hash_readme"]:
            what.append("readme")
        if old.get("hash_tree") != r["hash_tree"]:
            what.append("klasör")
        if what:
            changed.append({"repo": r["full_name"], "what": what})

    for r in raws:
        write_json(RAW / "{}.json".format(slug(r["full_name"])), r)
    for full in removed:
        p = RAW / "{}.json".format(slug(full))
        if p.exists():
            p.unlink()

    write_json(STATE_FILE, {
        "date": today.isoformat(),
        "list": new_list,
        "repos": {r["full_name"]: {"hash_readme": r["hash_readme"], "hash_tree": r["hash_tree"]} for r in raws},
    })
    write_json(HISTORY / "{}.json".format(today.isoformat()), {r["full_name"]: r["stars"] for r in raws})

    first_run = not prev_list
    report = {"date": today.isoformat(), "first_run": first_run, "added": added, "removed": removed, "changed": changed}
    write_json(ROOT / "data" / "report.json", report)
    lines = ["# Fark raporu — {}".format(today.isoformat()), ""]
    if first_run:
        lines.append("İlk çalıştırma: {} depo listeye girdi.".format(len(added)))
    else:
        lines.append("## Yeni giren ({})".format(len(added)))
        lines += ["- {}".format(a) for a in added] or ["- yok"]
        lines += ["", "## Listeden çıkan ({})".format(len(removed))]
        lines += ["- {}".format(a) for a in removed] or ["- yok"]
        lines += ["", "## Değişen ({})".format(len(changed))]
        lines += ["- {} ({})".format(c["repo"], ", ".join(c["what"])) for c in changed] or ["- yok"]
    (ROOT / "data" / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
