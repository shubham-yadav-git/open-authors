#!/usr/bin/env python3
"""Check every author file, then write dist/authors.json and dist/index.json."""
import json, pathlib, re, sys, unicodedata
ROOT = pathlib.Path(__file__).resolve().parent.parent
def norm(s):
    s = unicodedata.normalize("NFKC", s).casefold()
    if re.search(r"[a-z]", s): s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return "".join(c for c in s if unicodedata.category(c)[0] in "LMN")
def main():
    recs, err, idx = [], [], {}
    for f in sorted((ROOT / "authors").glob("*.json")):
        try: r = json.loads(f.read_text())
        except ValueError as e: err.append(f"{f.name}: not valid JSON ({e})"); continue
        if r.get("id") != f.stem: err.append(f"{f.name}: id must be the file name")
        if not r.get("name"): err.append(f"{f.name}: name is missing"); continue
        p = r.get("photo")
        if p:
            for k in ("url", "credit", "license", "source"):
                if not p.get(k): err.append(f"{f.name}: photo needs {k}")
            if not re.match(r"https://.*\.(jpe?g|png)$", p.get("url") or "", re.I): err.append(f"{f.name}: photo must be an https .jpg or .png link")
        if r.get("bio") and len(r["bio"]) > 1500: err.append(f"{f.name}: bio is too long")
        recs.append(r)
        for n in {norm(n) for n in [r["name"], *r.get("aliases", [])]}:
            if n: idx.setdefault(n, []).append(r["id"])
    q = [r["wikidata"] for r in recs if r.get("wikidata")]
    err += [f"wikidata {x} is used twice" for x in {x for x in q if q.count(x) > 1}]
    shared = {norm(n) for n in json.loads((ROOT / "shared-names.json").read_text())}
    if err: print("\n".join(err)); sys.exit(1)
    amb = sorted({n for n, i in idx.items() if len(i) > 1} | (shared & set(idx)))
    (ROOT / "dist").mkdir(exist_ok=True)
    w = lambda n, o: (ROOT / "dist" / n).write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":"), sort_keys=True))
    w("authors.json", {r["id"]: r for r in recs}); w("index.json", {"names": idx, "ambiguous": amb})
    print(f"ok: {len(recs)} authors, {len(idx)} spellings, {len(amb)} shared names, {sum(bool(r.get('photo')) for r in recs)} photos")
if __name__ == "__main__": main()
