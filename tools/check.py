#!/usr/bin/env python3
"""Checks a KorNews edition before it is saved.   usage: python3 -I tools/check.py edition.json YYYY-MM-DD"""
import json,sys,re
from urllib.parse import urlparse
d=json.load(open(sys.argv[1],encoding="utf-8"));d=d["data"] if isinstance(d.get("data"),dict) else d;bad=[]
CATS=["Politics","Money","World","AI/Tech","Health","Science and Weather","Sports","Music","Movies","TV","Schools and Family","Good News"]
LIGHT=CATS[6:]
# Outlets that charge readers or limit free articles. A link to one needs "(subscription)" at the end of its name.
PAID="""nytimes.com wsj.com washingtonpost.com bloomberg.com ft.com economist.com theatlantic.com newyorker.com nymag.com vulture.com
reuters.com bbc.com bbc.co.uk cnn.com businessinsider.com forbes.com fortune.com barrons.com latimes.com bostonglobe.com chicagotribune.com
nationalreview.com thedispatch.com foreignpolicy.com foreignaffairs.com wired.com theverge.com technologyreview.com scientificamerican.com
statnews.com edweek.org rollingstone.com ajc.com postandcourier.com charlotteobserver.com heraldonline.com thestate.com newsobserver.com""".split()
MAXPAID=8
# Copies of other people's articles, and tools for getting around paywalls. Never link to these.
COPY="dnyuz.com archive.ph archive.is archive.today 12ft.io removepaywall.com removepaywalls.com paywallskipper.com".split()
def site(u,l):
    h=urlparse(str(u)).netloc.lower();return any(h==x or h.endswith("."+x) for x in l)
def need(o,ks,w):
    for k in ks:
        if not o.get(k):bad.append(f"{w}: missing {k}")
def url(u,w):
    if not str(u).startswith("https://"):bad.append(f"{w}: bad url {u}")
paid=set()
def links(o,w):
    if isinstance(o,dict):
        u=o.get("u")
        if u:
            if site(u,COPY):bad.append(f"{w}: {u} is a copy or paywall-bypass site, link the original outlet")
            if site(u,PAID):
                paid.add(u)
                if not str(o.get("n","")).endswith("(subscription)"):bad.append(f"{w}: {u} charges readers. Link a free page, or end its name with (subscription)")
        for k,v in o.items():links(v,o.get("id") or (w if isinstance(o.get("t"),str) else k))
    elif isinstance(o,list):
        for v in o:links(v,w)
links(d,"edition")
if len(paid)>MAXPAID:bad.append(f"{len(paid)} different paywalled pages, at most {MAXPAID}. Find free pages for some of these: "+" ".join(sorted(paid)))
if d.get("date")!=sys.argv[2]:bad.append("date is not today")
need(d,["label","published","headline","dek","numbers","stories","local","wire","debate"],"edition")
if len(d["numbers"])!=4:bad.append("need exactly 4 numbers")
for n in d["numbers"]:need(n,["label","value","note","u"],"number");url(n.get("u"),"number")
up=d.get("updates") or []
if not 9<=len(d["stories"])<=(32 if up else 24):bad.append("wrong number of stories")
have=[s.get("beat") for s in d["stories"]]
for b in ("Politics","Money","World","Home"):
    if b not in have:bad.append(f"no story for {b}")
for c in CATS:
    m=1 if c in("Music","Movies","TV") else 2
    if have.count(c)+sum(x.get("beat")==c for x in d["wire"])<m:bad.append(f"{c}: needs at least {m} item(s), counting stories and wire")
def words(s):return sum(len(p.split()) for x in s.get("deep") or [] for p in x.get("p") or [])
if not up and d.get("date","")>="2027-01-01":   # a new morning edition
    for b,m,k in (("Politics",4,2),("AI/Tech",3,2)):
        if have.count(b)<m:bad.append(f"{b}: needs at least {m} full stories")
        if sum(s.get("beat")==b and bool(s.get("deep")) for s in d["stories"])<k:bad.append(f"{b}: needs at least {k} stories with a deep dive")
    for b in ("Health","Science and Weather","Sports","Schools and Family","Good News"):
        if not have.count(b):bad.append(f"{b}: needs a full story")
    if len(d["stories"])<17:bad.append("a morning edition has 18 to 22 stories")
    if not d["stories"][0].get("deep"):bad.append("the lead story needs a deep dive")
if sum(bool(s.get("deep")) for s in d["stories"])>12:bad.append("at most 12 deep dives")
ids=set()
for s in d["stories"]:
    w=s.get("id","?");lt=s.get("beat") in LIGHT
    need(s,["id","beat","title","nut","simple","facts","sources"]+([] if lt else ["you","next_level"]),w)
    if s.get("beat") not in CATS+["Home"]:bad.append(f"{w}: unknown beat {s.get('beat')}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*",w) or w in ids or "-on-" in w:bad.append(f"{w}: bad or repeated id")
    ids.add(w)
    if s.get("sources") and all(site(x.get("u"),PAID) for x in s["sources"]):bad.append(f"{w}: every source is paywalled, add a free one")
    if s.get("rev"):
        need(s,["changed","at"],w)
        if not up:bad.append(f"{w}: has rev but the edition has no updates")
        if not isinstance(s["rev"],int):bad.append(f"{w}: rev must be a whole number")
    elif s.get("changed") or s.get("isNew"):bad.append(f"{w}: changed or isNew without rev")
    if s.get("deep"):
        if not 4<=len(s["deep"])<=7:bad.append(f"{w}: deep needs 4 to 7 parts")
        if not 450<=words(s)<=1300:bad.append(f"{w}: deep is {words(s)} words, aim for 600 to 1,000")
        if len(s["sources"])<5:bad.append(f"{w}: a deep dive needs at least 5 sources")
        for x in s["deep"]:
            need(x,["h","p"],w+" deep")
            if not isinstance(x.get("p"),list):bad.append(f"{w}: deep p must be a list of paragraphs")
            if not x.get("s") or any(not isinstance(i,int) or i>=len(s["sources"]) for i in x["s"]):bad.append(f"{w}: deep part '{x.get('h')}' needs valid source numbers in s")
    if not lt and not s.get("sides") and not s.get("agree"):bad.append(f"{w}: needs sides or agree")
    for k,v in (s.get("sides") or {}).items():
        if k not in("left","center","right"):bad.append(f"{w}: side {k}")
        for l in v.get("links") or bad.append(f"{w}: {k} has no link") or []:url(l["u"],w)
    for f in s["facts"]:
        if not f.get("s") or any(i>=len(s["sources"]) for i in f["s"]):bad.append(f"{w}: fact without a valid source")
    for x in s["sources"]:need(x,["n","u","lean"],w);url(x["u"],w)
    for x in s.get("cross") or []:url(x["u"],w)
    b=s.get("bars")
    if b:
        need(b,["title","items","note","u"],w+" bars");url(b.get("u"),w)
        for i in b["items"]:
            if not isinstance(i["value"],(int,float)) or not i.get("max"):bad.append(f"{w}: bar needs numeric value and max")
if [a.get("id") for a in d.get("local") or []]!=["charleston","rock-hill"]:bad.append("local: need charleston then rock-hill")
for a in d.get("local") or []:
    w="local "+a.get("id","?");need(a,["name","covers","weather","items"],w);need(a.get("weather") or {},["t","n","u"],w+" weather");url((a.get("weather") or {}).get("u"),w)
    if not 6<=len(a.get("items") or [])<=14:bad.append(f"{w}: need 6 to 14 items")
    for x in a.get("items") or []:need(x,["p","title","t","n","u"],w);url(x.get("u"),w)
for x in up:
    need(x,["at","t"],"updates")
    for i in x.get("ids") or []:
        if i not in ids:bad.append(f"updates: unknown story {i}")
for x in d["wire"]:
    need(x,["beat","t","n","u"],"wire");url(x.get("u"),"wire")
    if x.get("beat") not in CATS+["Home"]:bad.append(f"wire: unknown beat {x.get('beat')}")
if len(d["wire"])>46:bad.append("too many wire items")
for x in d.get("quiet") or []:
    if x.get("beat") not in CATS:bad.append(f"quiet: unknown beat {x.get('beat')}")
for x in d.get("blind") or []:
    need(x,["thin","title","t","why","basis","u","n"],"blind");url(x.get("u"),"blind")
    if x.get("thin") not in("left","right","both"):bad.append("blind: thin")
g=d["debate"];need(g,["q","yes","no","turns"],"debate")
if len(g["yes"])!=len(g["no"]):bad.append("debate: sides must have the same number of points")
size=len(json.dumps(d,ensure_ascii=False,separators=(",",":")).encode())
if size>250000:bad.append(f"too large: {size} bytes, at most 250000. Trim the longest older stories, or drop the least important quick hits")
print("OK" if not bad else "\n".join(bad));sys.exit(bool(bad))
