#!/usr/bin/env python3
"""Show what would change in Audiobookshelf. It never writes to Audiobookshelf.

  tools/abs_preview.py EXPORT.json OUT.html [--matches FILE] [--wrong FILE]

EXPORT is a list of {name, library, image, description, books}.
--matches  your own {"name": "wikidata id"} decisions, for shared names
--wrong    list of names whose present details belong to someone else
"""
import argparse, collections, html, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build import ROOT, norm
ROLE = re.compile(r"\s+-\s+(translator|editor|adaptation|introductions?|contributor|fore?wa?o?rd)$", re.I)
def main():
    a = argparse.ArgumentParser(); a.add_argument("export"); a.add_argument("out"); a.add_argument("--matches"); a.add_argument("--wrong"); a.add_argument("--plan"); a = a.parse_args()
    load = lambda p, d: json.loads(pathlib.Path(p).read_text()) if p else d
    A, X = (json.loads((ROOT / "dist" / f).read_text()) for f in ("authors.json", "index.json"))
    Q = {r.get("wikidata"): r for r in A.values()}; own, wrong, amb = load(a.matches, {}), set(load(a.wrong, [])), set(X["ambiguous"])
    out = collections.defaultdict(list)
    for e in load(a.export, []):
        if not e["books"] and e["name"] not in wrong: out["no books"].append((e, None, "")); continue
        n = norm(ROLE.sub("", e["name"])); ids = X["names"].get(n, []); r = why = None
        if own.get(e["name"]) in Q: r, why = Q[own[e["name"]]], "your own match"
        elif ids and n not in amb: r, why = A[ids[0]], "exact name"
        elif ids:
            t = [norm(b) for b in e["books"]]; hit = [i for i in ids if any(len(norm(w)) > 5 and norm(w) in b for w in A[i]["works"] for b in t)]
            if len(hit) == 1: r, why = A[hit[0]], "name and book"
        bad = e["name"] in wrong
        if r is None: out["clear" if bad and (e["image"] or e["description"]) else "shared name" if ids else "unknown"].append((e, None, "")); continue
        pic = r["photo"] and (bad or not e["image"]); txt = r["bio"] and (bad or not e["description"])
        out["replace" if bad else "fill" if pic or txt else "keep"].append((e, r, why + ": " + (" + ".join(filter(None, ["photo" if pic else "", "text" if txt else ""])) or "nothing new")))
    if a.plan:
        P = []
        for k in ("replace", "clear", "fill"):
            for e, r, _ in out[k]:
                bad, c = k != "fill", {}
                if bad: c = {"asin": None, "description": r["bio"] if r else None}
                elif r["bio"] and not e["description"]: c = {"description": r["bio"]}
                pic = r["photo"]["url"] if r and r["photo"] and (bad or not e["image"]) else None
                P.append(dict(id=e["id"], name=e["name"], action=k, had_image=e["image"], old_description=e["description"], photo=pic, remove_photo=bad and e["image"] and not pic, set=c))
        pathlib.Path(a.plan).write_text(json.dumps(P, ensure_ascii=False))
    T = [("replace", "Wrong person now: replace"), ("clear", "Wrong person now: clear, no record yet"), ("fill", "Empty now: fill in"), ("shared name", "Shared name: needs a decision"), ("keep", "Already filled: leave alone"), ("unknown", "Not in the database: leave alone"), ("no books", "No books: leave alone")]
    h = html.escape; b = ["<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Author preview</title><style>body{font:15px system-ui;margin:24px auto;max-width:1100px;padding:0 16px;color:#222;background:#fff}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:6px;text-align:left;vertical-align:top}img{width:64px;height:80px;object-fit:cover}small{color:#666}</style><h1>Author preview</h1><p>Nothing has been changed in Audiobookshelf.<p>"]
    b.append(" · ".join(f"{h(t)}: <b>{len(out[k])}</b>" for k, t in T))
    for k, t in T:
        if not out[k]: continue
        if k in ("unknown", "no books", "keep"): b.append(f"<details><summary><b>{h(t)} ({len(out[k])})</b></summary><p>" + "; ".join(sorted({h(e['name']) for e, _, _ in out[k]})) + "</details>"); continue
        b.append(f"<h2>{h(t)} ({len(out[k])})</h2><table><tr><th>Author<th>Now<th>New text<th>New photo</tr>")
        for e, r, w in sorted(out[k], key=lambda x: x[0]["name"]):
            p = r and r["photo"]; now = (e["description"] or "").strip()[:110] or "no text"
            b.append(f"<tr><td><b>{h(e['name'])}</b><br><small>{h(e['library'])}: {h((e['books'] or ['no books'])[0][:60])}<br>{h(w)}</small><td>{h(now)}<br><small>{'has a photo' if e['image'] else 'no photo'}</small><td>{h((r or {}).get('bio') or '-')}<td>" + (f"<img loading=lazy src='{h(p['url'])}'><br><small>{h(p['credit'][:40])}, {h(p['license'])}</small>" if p else "-"))
        b.append("</table>")
    pathlib.Path(a.out).write_text("\n".join(b)); print({k: len(out[k]) for k, _ in T}); print("clear:", [e["name"] for e, _, _ in out["clear"]]); print("replace:", [(e["name"], r["name"]) for e, r, _ in out["replace"]]); print("shared:", [e["name"] for e, _, _ in out["shared name"]])
if __name__ == "__main__": main()
