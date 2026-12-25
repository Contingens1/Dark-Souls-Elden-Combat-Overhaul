"""zgodnosc2.py FILE.ffx.xml ... - strict comparison with the vanilla effects: exact node classes per argument, classes of every data field, modifiers, parent of every call. Cache work/sygnatury2.json."""
import sys, json, collections, xml.etree.ElementTree as ET; from pathlib import Path
X="{http://www.w3.org/2001/XMLSchema-instance}type"; H=Path(__file__).resolve().parents[1]; C=H/"work/sygnatury2.json"
def key(n):
    t=n.get(X); return "A"+(n.get("ActionType") or n.findtext("ActionType") or "?") if t=="ActionCallNode" else "E"+(n.get("EffectID") or n.findtext("EffectID") or "?") if t=="EffectCallNode" else t
def walk(e,parent,slot,out):
    if e.tag=="FXNode" and e.get(X) in ("ActionCallNode","EffectCallNode"):
        k=key(e); q=e.find("Container/FXNodes"); kids=list(q) if q is not None else []
        out[("child of",f"{parent}[{slot}] = {k}")]+=1
        for i,c in enumerate(kids): out[("arg",f"{k}[{i}] {key(c)}")]+=1
        out[("count",f"{k} n={len(kids)}")]+=1
        for d in e.iter():
            if d.tag in ("Data","ActionData") and d.get(X): 
                for g in d: out[("field",f"{k}.{d.get(X)}.{g.tag}:{g.get(X) or 'text'}")]+=1
                break
        for m in e.findall("Container/Modifier")+e.findall("Modifier"): out[("modifier",f"{k} {m.get(X)}")]+=1
        for i,c in enumerate(kids): walk(c,k,i if k not in("A14","A87") else "*",out)
        return
    for c in e: walk(c,parent,slot,out)
def scan(p): o=collections.Counter(); walk(ET.fromstring(Path(p).read_text(encoding="utf-8-sig")),"root","",o); return o
if C.exists(): V={(k,s):n for k,s,n in json.loads(C.read_text())}
else:
    V=collections.Counter()
    for p in (H.parents[2]/"gemini/pi/tmp_dsr/xml").glob("*.ffx.xml"):
        try: V.update(scan(p))
        except ET.ParseError: pass
    C.write_text(json.dumps([[*k,n] for k,n in V.items()]))
seen=collections.defaultdict(list)
for p in sys.argv[1:]:
    for k,n in scan(p).items():
        if V.get(k,0)<3: seen[k].append(Path(p).name[5:9])
for k,f in sorted(seen.items()): print(k[0],k[1],"vanilla:",V.get(k,0),"in",len(f),f[:6])
