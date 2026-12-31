#!/usr/bin/env python3
"""Checks a day of Off the Cob.   usage: python3 -I tools/check_cob.py cob.json YYYY-MM-DD"""
import json,sys,re,pathlib
from urllib.parse import urlparse
H=pathlib.Path(__file__).resolve().parent;d=json.load(open(sys.argv[1],encoding="utf-8"));d=d["data"] if isinstance(d.get("data"),dict) else d;bad=[]
src=(H/"check.py").read_text();PAID=re.search(r'PAID="""(.*?)"""',src,re.S)[1].split();COPY=re.search(r'COPY="(.*?)"',src)[1].split()
def site(u,l):
    h=urlparse(str(u)).netloc.lower();return any(h==x or h.endswith("."+x) for x in l)
SUB=["How people work","The history behind now","Science and mysteries"];ANG=["What most people get wrong","An idea that changes how you think"]
if d.get("date")!=sys.argv[2]:bad.append("date is not today")
if not d.get("label"):bad.append("missing label")
R=d.get("reads") or []
if len(R)!=5:bad.append(f"{len(R)} reads, need 5")
f=H.parent/"data"/"cob.json";old=set()
if f.exists():
    c=json.loads(f.read_text(encoding="utf-8"));old={x["id"] for x in c.get("past") or [] if x.get("date")!=d.get("date")}
    if c.get("date")!=d.get("date"):old|={x["id"] for x in c.get("reads") or []}
for s in SUB:
    n=sum(x.get("subject")==s for x in R)
    if not 1<=n<=2:bad.append(f"{s}: {n} pieces, need 1 or 2")
for a in ANG:
    if sum(x.get("angle")==a for x in R)<2:bad.append(f"{a}: need at least 2 pieces")
ids=set()
for x in R:
    w=x.get("id","?")
    for k in("id","subject","angle","title","dek","min","body","gray","use","sources"):
        if not x.get(k):bad.append(f"{w}: missing {k}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*",w) or "-on-" in w or w in ids:bad.append(f"{w}: bad or repeated id")
    if w in old:bad.append(f"{w}: already ran on another day, pick a new topic")
    ids.add(w)
    if x.get("subject") not in SUB:bad.append(f"{w}: subject")
    if x.get("angle") not in ANG:bad.append(f"{w}: angle")
    if len(x.get("title",""))>80:bad.append(f"{w}: title over 80 characters")
    fl=x.get("flip")
    if x.get("angle")==ANG[0] and not(fl and fl.get("think") and fl.get("truth")):bad.append(f"{w}: needs flip with think and truth")
    B=x.get("body") or [];n=sum(len(p.split()) for b in B for p in b.get("p") or [])
    if not 4<=len(B)<=7:bad.append(f"{w}: body needs 4 to 7 parts")
    if not 750<=n<=1200:bad.append(f"{w}: body is {n} words, aim for 800 to 1,100")
    S=x.get("sources") or []
    if len(S)<3:bad.append(f"{w}: needs at least 3 sources")
    for b in B:
        if not isinstance(b.get("p"),list) or not b["p"]:bad.append(f"{w}: a body part has no paragraph list")
        if any(not isinstance(i,int) or i>=len(S) for i in b.get("s") or []):bad.append(f"{w}: bad source number")
    if not any(b.get("s") for b in B):bad.append(f"{w}: body parts need source numbers")
    for s in S:
        u=str(s.get("u"))
        if not s.get("n") or not u.startswith("https://"):bad.append(f"{w}: bad source {u}")
        if site(u,PAID) or site(u,COPY):bad.append(f"{w}: {u} is paywalled or a copy, find a free original")
if len(json.dumps(d,ensure_ascii=False,separators=(",",":")).encode())>200000:bad.append("too large")
print("OK" if not bad else "\n".join(bad));sys.exit(bool(bad))
