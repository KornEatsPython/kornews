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
def piece(x,sub,lo,hi,parts,minsrc):
    w=x.get("id","?")
    for k in("id","subject","title","dek","min","body","gray","use","sources"):
        if not x.get(k):bad.append(f"{w}: missing {k}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*",w) or "-on-" in w or w in ids:bad.append(f"{w}: bad or repeated id")
    if w in old:bad.append(f"{w}: already ran on another day, pick a new topic")
    ids.add(w)
    if x.get("subject") not in sub:bad.append(f"{w}: subject must be one of {sub}")
    if len(x.get("title",""))>80:bad.append(f"{w}: title over 80 characters")
    fl=x.get("flip")
    if fl is not None and not(fl.get("think") and fl.get("truth")):bad.append(f"{w}: flip needs think and truth")
    B=x.get("body") or [];n=sum(len(p.split()) for b in B for p in b.get("p") or [])
    if not parts[0]<=len(B)<=parts[1]:bad.append(f"{w}: body needs {parts[0]} to {parts[1]} parts")
    if not lo<=n<=hi:bad.append(f"{w}: body is {n} words, needs {lo} to {hi}")
    S=x.get("sources") or []
    if len(S)<minsrc:bad.append(f"{w}: needs at least {minsrc} sources")
    for b in B:
        if not isinstance(b.get("p"),list) or not b["p"]:bad.append(f"{w}: a body part has no paragraph list")
        if any(not isinstance(i,int) or i>=len(S) for i in b.get("s") or []):bad.append(f"{w}: bad source number")
    if not any(b.get("s") for b in B):bad.append(f"{w}: body parts need source numbers")
    for s in S:
        if not s.get("n"):bad.append(f"{w}: source without a name")
        link(s.get("u"),w)
def link(u,w):
    u=str(u)
    if not u.startswith("https://"):bad.append(f"{w}: bad link {u}")
    if site(u,PAID) or site(u,COPY):bad.append(f"{w}: {u} is paywalled or a copy, find a free original")
for x in R:
    piece(x,SUB,750,1200,(4,7),3)
    if x.get("angle") not in ANG:bad.append(f"{x.get('id')}: angle")
    if x.get("angle")==ANG[0] and not x.get("flip"):bad.append(f"{x.get('id')}: needs flip with think and truth")
P=d.get("philosophy") or []
if len(P)!=2:bad.append(f"philosophy: {len(P)} reads, need 2")
for x in P:piece(x,["Philosophy"],430,950,(3,6),3)
M=d.get("mindfulness") or {};MR=M.get("reads") or []
if len(MR)!=2:bad.append(f"mindfulness: {len(MR)} reads, need 2")
for x in MR:piece(x,["Mindfulness"],280,650,(3,5),2)
X=M.get("exercise") or {}
for k in("id","title","dek","min","steps"):
    if not X.get(k):bad.append(f"exercise: missing {k}")
ST=X.get("steps") or [];tot=sum(q.get("sec") or 0 for q in ST)
if not 4<=len(ST)<=12:bad.append("exercise: needs 4 to 12 steps")
if not 90<=tot<=900:bad.append(f"exercise: {tot} quiet seconds in all, needs 90 to 900")
for q in ST:
    if not q.get("t") or not isinstance(q.get("sec"),int) or not 0<=q["sec"]<=180:bad.append("exercise: each step needs t and sec, a whole number from 0 to 180")
if X.get("id") in old:bad.append("exercise: already ran on another day")
Q=d.get("quotes") or {}
said={re.sub(r"\W+"," ",q.get("t","").lower()).strip() for q in (c.get("quoted") or [] if f.exists() else []) if q.get("date")!=d.get("date")}
for k in("stoic","spark"):
    q=Q.get(k) or {}
    for z in("t","who","from","note","u"):
        if not q.get(z):bad.append(f"quote {k}: missing {z}")
    if len(q.get("t","").split())>40:bad.append(f"quote {k}: over 40 words")
    if re.sub(r"\W+"," ",q.get("t","").lower()).strip() in said:bad.append(f"quote {k}: already used, pick another")
    link(q.get("u"),f"quote {k}")
if len(json.dumps(d,ensure_ascii=False,separators=(",",":")).encode())>200000:bad.append("too large")
print("OK" if not bad else "\n".join(bad));sys.exit(bool(bad))
