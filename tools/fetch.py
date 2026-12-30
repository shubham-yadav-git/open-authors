#!/usr/bin/env python3
"""Create author files from Wikidata and Wikimedia Commons.

  tools/fetch.py Q174152 Q892        add authors (existing files are kept)
  tools/fetch.py --refresh Q174152   rebuild a file from Wikidata

Only facts (CC0) come from Wikidata. A photo is kept only when Commons gives
a licence and a credit for it.
"""
import html, json, pathlib, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = "open-authors/0.1 (python urllib)"
LANGS = ["en", "mul", "hi", "ur", "bn", "mr", "ta", "te", "ml", "kn", "gu", "pa", "or", "as"]
FREE = re.compile(r"^(cc0|cc by(-sa)? |public domain|pd|attribution|gfdl|godl|ogl|no restrictions|kogl|copyrighted free use|fal)", re.I)

def api(host, **p):
    url = f"https://{host}/w/api.php?" + urllib.parse.urlencode({**p, "format": "json", "formatversion": 2, "maxlag": 5})
    for _ in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30))
            if "error" not in r: return r
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
        time.sleep(5)
    raise SystemExit("Wikimedia is limiting requests, try again later")

def entities(ids, props):
    out, ids = {}, sorted(set(ids))
    for i in range(0, len(ids), 50):
        out.update(api("www.wikidata.org", action="wbgetentities", ids="|".join(ids[i:i+50]), props=props, languages="|".join(LANGS))["entities"]); time.sleep(1)
    return out

def values(e, prop):
    c = [x for x in e.get("claims", {}).get(prop, []) if x["rank"] != "deprecated" and "datavalue" in x["mainsnak"]]
    c = [x for x in c if x["rank"] == "preferred"] or c
    return [x["mainsnak"]["datavalue"]["value"] for x in c]

def year(e, prop):
    for v in values(e, prop):
        if v["precision"] >= 9: return int(v["time"][:v["time"].index("-", 1)])

def label(e): return next((e["labels"][l]["value"] for l in ("en", "mul") if l in e.get("labels", {})), None)
def slug(s): return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")
def plain(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def photos(files):
    out, files = {}, sorted(files)
    for i in range(0, len(files), 40):
        r = api("commons.wikimedia.org", action="query", titles="|".join("File:" + f for f in files[i:i+40]), prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=500)
        back = {n["to"]: n["from"] for n in r["query"].get("normalized", [])}
        for p in r["query"]["pages"]:
            if not p.get("imageinfo"): continue
            ii = p["imageinfo"][0]; m = {k: plain(str(v["value"])) for k, v in ii["extmetadata"].items()}
            lic, credit = m.get("LicenseShortName", ""), m.get("Artist") or m.get("Credit") or ""
            credit = re.sub(r"^(Unknown author)( \1)+", r"\1", credit)  # Commons repeats this in hidden text
            url = ii.get("thumburl", "").split("?")[0]
            if FREE.match(lic) and credit and re.search(r"\.(jpe?g|png)$", url, re.I):
                out[back.get(p["title"], p["title"])[5:].replace("_", " ")] = dict(url=url, credit=credit[:200], license=lic, license_url=m.get("LicenseUrl") or None, source=ii["descriptionurl"])
        time.sleep(1)
    return out

def main():
    refresh = "--refresh" in sys.argv
    ids = [a for a in sys.argv[1:] if re.fullmatch(r"Q\d+", a)]
    have = {json.loads(f.read_text())["wikidata"]: f for f in (ROOT / "authors").glob("*.json")}
    if not refresh: ids = [i for i in ids if i not in have]
    ids = [i for i in ids if i not in have or not json.loads(have[i].read_text()).get("edited")]  # never overwrite hand edits
    if not ids: return print("nothing to add")
    E = entities(ids, "labels|aliases|descriptions|claims|sitelinks")
    linked = {v["id"] for e in E.values() for p in ("P800", "P27", "P106") for v in values(e, p)[:6]}
    L = {k: label(v) for k, v in entities(linked, "labels").items()}
    P = photos({v.replace("_", " ") for e in E.values() for v in values(e, "P18")[:1]})
    for q, e in E.items():
        name = label(e)
        if not name: print("no name:", q); continue
        aliases = {v["value"] for v in e["labels"].values()} | {a["value"] for l in ("en", "hi", "mul") for a in e["aliases"].get(l, [])}
        works = [L[v["id"]] for v in values(e, "P800")[:5] if L.get(v["id"])]
        nat = [L[v["id"]] for v in values(e, "P27")[:3] if L.get(v["id"])]; occ = [L[v["id"]] for v in values(e, "P106")[:4] if L.get(v["id"])]
        b, d = year(e, "P569"), year(e, "P570")
        desc = re.sub(r"\s*\([^)]*\d{3,4}[^)]*\)", "", e["descriptions"].get("en", {}).get("value", "")).strip(" .;")
        if len(desc) < 12: desc = ", ".join(occ) or desc
        bio = [desc[:1].upper() + desc[1:]] if desc else []
        yr = lambda y: f"{-y} BCE" if y < 0 else str(y)
        if b and d: bio.append(f"Born in {yr(b)}, died in {yr(d)}")
        elif b: bio.append(f"Born in {yr(b)}")
        if works: bio.append("Known for " + ", ".join(works))
        img = next((P.get(v.replace("_", " ")) for v in values(e, "P18")[:1]), None)
        wp = {l: "https://%s.wikipedia.org/wiki/%s" % (l, urllib.parse.quote(e["sitelinks"][l + "wiki"]["title"].replace(" ", "_"))) for l in ("en", "hi") if l + "wiki" in e["sitelinks"]}
        rec = dict(id=slug(name) or q.lower(), name=name, aliases=sorted(aliases - {name}), bio=". ".join(bio) + "." if bio else None, bio_license="CC0-1.0",
                   born=b, died=d, nationality=nat, occupations=occ, works=works, photo=img, wikidata=q, wikipedia=wp)
        f = have.get(q) or ROOT / "authors" / (rec["id"] + ".json")
        if f.exists() and q not in have: rec["id"] += "-" + q.lower(); f = ROOT / "authors" / (rec["id"] + ".json")
        f.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n")
    print("written", len(E), "with photo", sum(1 for f in (ROOT/"authors").glob("*.json") if json.loads(f.read_text())["photo"]))
if __name__ == "__main__": main()
