#!/usr/bin/env python3
"""Apply a plan made by abs_preview.py --plan to Audiobookshelf.

  ABS_TOKEN=... tools/abs_apply.py PLAN.json UNDO.jsonl [--url http://localhost:13378] [--only NAME] [--write]

Without --write it only checks. Old values are added to UNDO.jsonl before each change.
Entries that changed since the plan was made are skipped, and finished ones are not repeated.
"""
import argparse, html, json, os, sys, time, urllib.error, urllib.request
a = argparse.ArgumentParser(); a.add_argument("plan"); a.add_argument("undo"); a.add_argument("--url", default="http://localhost:13378"); a.add_argument("--only"); a.add_argument("--write", action="store_true"); a = a.parse_args()
def call(m, path, body=None):
    r = urllib.request.Request(a.url + "/api" + path, method=m, data=None if body is None else json.dumps(body).encode(), headers={"Authorization": "Bearer " + os.environ["ABS_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=40) as x: d = x.read()
    return json.loads(d) if d[:1] == b"{" else None
done = {json.loads(l)["id"] for l in open(a.undo)} if os.path.exists(a.undo) else set()
n = dict(ok=0, skipped=0, failed=0)
for p in json.load(open(a.plan)):
    if a.only and p["name"] != a.only or p["id"] in done: continue
    try:
        o = call("GET", "/authors/" + p["id"]); same = o["name"] == p["name"] and bool(o["imagePath"]) == p["had_image"] and html.unescape(o["description"] or "") == html.unescape(p["old_description"] or "")
        if not same: n["skipped"] += 1; print("skipped, changed since the plan:", p["name"]); continue
        if a.write:
            with open(a.undo, "a") as f: f.write(json.dumps({k: o.get(k) for k in ("id", "name", "asin", "description", "imagePath")}, ensure_ascii=False) + "\n")
            if p["photo"]:
                for i in range(3):
                    try: call("POST", f"/authors/{p['id']}/image", {"url": p["photo"]}); break
                    except urllib.error.HTTPError as e:
                        if i == 2: print("photo failed:", p["name"], e.code); n["failed"] += 1
                        else: time.sleep(8)
                time.sleep(1)
            elif p["remove_photo"]: call("DELETE", f"/authors/{p['id']}/image")
            if p["set"]: call("PATCH", "/authors/" + p["id"], p["set"])
        n["ok"] += 1
    except Exception as e: n["failed"] += 1; print("failed:", p["name"], type(e).__name__, getattr(e, "code", "")) 
    sys.stdout.flush()
print("DONE" if a.write else "CHECK ONLY", n)
