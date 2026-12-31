#!/usr/bin/env python3
"""Puts KorNews data into this repo's data/ folder, where the website reads it.
usage: python3 -I tools/publish.py [--edition day.json ...] [--music music.json] [--movies movies.json] [--tv tv.json] [--cob cob.json]
Each input is one document as saved in the app (a {"data": ...} wrapper is fine). Writes nothing if any input is bad."""
import argparse, datetime as dt, json, pathlib, re, sys
D = pathlib.Path(__file__).resolve().parent.parent / "data"
KEEP = 60
def load(p):
    o = json.load(open(p, encoding="utf-8"))
    return o["data"] if isinstance(o.get("data"), dict) else o
def put(name, o): 
    f = D / name; f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
def have(name):
    f = D / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
def bad_links(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "u" and v and not str(v).startswith("https://"): yield v
            else: yield from bad_links(v)
    elif isinstance(o, list):
        for v in o: yield from bad_links(v)
a = argparse.ArgumentParser(); a.add_argument("--edition", action="append", default=[])
G = ("music", "movies", "tv")
for g in G: a.add_argument("--" + g)
a.add_argument("--cob")
a = a.parse_args(); now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
eds, gs, bad = [], {}, []
for p in a.edition:
    e = load(p); eds.append(e)
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", str(e.get("date"))): bad.append(f"{p}: date")
    if len(e.get("stories") or []) < 5 or not e.get("headline") or not e.get("label"): bad.append(f"{p}: not a full edition")
    bad += [f"{p}: link {u}" for u in bad_links(e)]
for g in G:
    if getattr(a, g):
        gs[g] = load(getattr(a, g)); bad += [f"{g}: link {u}" for u in bad_links(gs[g])]
        if not (gs[g].get("shows") or gs[g].get("theaters")): bad.append(f"{g}: looks empty")
cb = load(a.cob) if a.cob else None
if cb:
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", str(cb.get("date"))) or len(cb.get("reads") or []) != 5: bad.append("cob: needs a date and 5 reads")
    bad += [f"cob: link {u}" for u in bad_links(cb)]
if bad: sys.exit("NOT PUBLISHED\n" + "\n".join(bad))
strip = lambda o: {k: v for k, v in (o or {}).items() if k != "saved"}
for e in sorted(eds, key=lambda e: e["date"]):
    name = f"editions/{e['date']}.json"
    if strip(have(name)) == strip(e): continue
    e["saved"] = now; put(name, e); print("edition", e["date"], len(e["stories"]), "stories")
days = sorted((f.stem for f in (D / "editions").glob("*.json")), reverse=True)
for d in days[KEEP:]: (D / f"editions/{d}.json").unlink()
if days:
    put("latest.json", have(f"editions/{days[0]}.json"))
    put("index.json", [{k: e.get(k) for k in ("date", "label", "headline")} for e in (have(f"editions/{d}.json") for d in days[:KEEP])])
if gs:
    old = have("guides.json") or {}; new = {**strip(old), **gs}
    if new != strip(old): put("guides.json", {**new, "saved": now}); print("guides", ", ".join(gs))
def all_reads(c): return c["reads"] + (c.get("philosophy") or []) + ((c.get("mindfulness") or {}).get("reads") or [])
if cb:   # Off the Cob: one file a day, plus the newest one with a list of earlier reads
    prev = [have(f"cob/{f.stem}.json") for f in sorted((D / "cob").glob("*.json"), reverse=True) if f.stem < cb["date"]]
    cb["past"] = [{"date": c["date"], "id": x["id"], "title": x["title"], "subject": x["subject"]} for c in prev for x in all_reads(c)][:300]
    cb["quoted"] = [{"date": c["date"], "who": q["who"], "t": q["t"]} for c in prev for q in (c.get("quotes") or {}).values()][:300]
    pathlib.Path(a.cob).write_text(json.dumps(cb, ensure_ascii=False, indent=1), encoding="utf-8")
    cb["saved"] = now; put(f"cob/{cb['date']}.json", {k: v for k, v in cb.items() if k not in ("past", "quoted")})
    cur = have("cob.json")
    if not cur or cur["date"] <= cb["date"]: put("cob.json", cb)
    print("Off the Cob", cb["date"], "|", len(cb["past"]), "earlier reads")
print("OK. Latest edition:", days[0] if days else "none")
