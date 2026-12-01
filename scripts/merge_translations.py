#!/usr/bin/env python3
"""Çeviri parçalarını içerik dosyalarına birleştirir.

Çevirmenler her dil için data/content/_parts/<dil>/<sahip>__<depo>.json yazar:
  {"what": "...", "when": "...", "contents": [{"purpose": "...", "example": "..."}]}
Bu betik her parçayı data/content/<sahip>__<depo>.json içindeki i18n.<dil> alanına koyar
ve başarılı birleştirilen parçaları siler.

Kullanım: python3 scripts/merge_translations.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
PARTS = CONTENT / "_parts"
LANGS = [l["code"] for l in json.loads((ROOT / "config" / "languages.json").read_text(encoding="utf-8"))["languages"]]


def main():
    merged, problems = 0, []
    for lang_dir in sorted(p for p in PARTS.glob("*") if p.is_dir()):
        lang = lang_dir.name
        if lang not in LANGS:
            problems.append("bilinmeyen dil klasörü: {}".format(lang))
            continue
        for part in sorted(lang_dir.glob("*.json")):
            target = CONTENT / part.name
            if not target.exists():
                problems.append("{}: içerik dosyası yok".format(part.relative_to(ROOT)))
                continue
            try:
                block = json.loads(part.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                problems.append("{}: geçersiz JSON ({})".format(part.relative_to(ROOT), e))
                continue
            doc = json.loads(target.read_text(encoding="utf-8"))
            if len(block.get("contents", [])) != len(doc.get("parts", [])):
                problems.append("{}: satır sayısı parts ile uyuşmuyor".format(part.relative_to(ROOT)))
                continue
            slot = doc.setdefault("i18n", {}).setdefault(lang, {})
            slot.update({
                "what": block["what"], "when": block["when"],
                "contents": [{"purpose": r["purpose"], "example": r["example"]} for r in block["contents"]],
            })
            doc["i18n"] = {l: doc["i18n"][l] for l in LANGS if l in doc["i18n"]}
            target.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            part.unlink()
            merged += 1
        if lang_dir.exists() and not any(lang_dir.iterdir()):
            lang_dir.rmdir()
    if PARTS.exists() and not any(PARTS.iterdir()):
        PARTS.rmdir()
    print("{} çeviri birleştirildi.".format(merged))
    for p in problems:
        print("  - " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
