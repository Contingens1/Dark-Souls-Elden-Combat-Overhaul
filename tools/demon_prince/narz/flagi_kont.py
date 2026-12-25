"""flagi_kont.py FILE.ffx.xml ... - container flags against content. Rule read from vanilla: which action sits in each action slot decides the three flags of 2101 / 2023 / 2121. Prints vanilla exceptions and our nodes that break the rule."""
import sys, collections, xml.etree.ElementTree as ET; from pathlib import Path
X="{http://www.w3.org/2001/XMLSchema-instance}type"; R=collections.defaultdict(collections.Counter)
def rows(p):
    for m in ET.fromstring(Path(p).read_text(encoding="utf-8-sig")).iter("FXNode"):
        d=m.find("Container"); k=m.findtext("EffectID")
        if d is None or m.get(X)!="EffectCallNode" or k not in("2101","2023","2121"): continue
        q=d.find("FXNodes"); acts=tuple((i,"A"+c.get("ActionType")) for i,c in enumerate(q) if c.get(X)=="ActionCallNode")
        yield k,acts,"".join(d.get(f"UnkFlag{i}") for i in(1,2,3)),[ (i,c.get(X)) for i,c in enumerate(q) if (c.get(X) or "").startswith("Indexed")]
for p in (Path(__file__).resolve().parents[4]/"gemini/pi/tmp_dsr/xml").glob("*.ffx.xml"):
    try:
        for k,a,f,_ in rows(p): R[(k,a)][f]+=1
    except ET.ParseError: pass
if "--rule" in sys.argv:
    s=collections.defaultdict(collections.Counter)
    for (k,a),c in R.items():
        for i,t in a:
            for f,n in c.items(): s[(k,i,t)][f]+=n
    for k,v in sorted(s.items()):
        if len(s)>0 and sum(v.values())>5: print(*k,dict(v.most_common(4)))
bad=collections.defaultdict(list)
for p in [a for a in sys.argv[1:] if a.endswith(".xml")]:
    for k,a,f,_ in rows(p):
        v=R.get((k,a))
        if v is None: bad[("unknown mix",k,str([t for t in a if t[1]!="A0"]),f)].append(Path(p).name[7:10])
        elif f not in v: bad[("WRONG FLAG",k,str([t for t in a if t[1]!="A0"]),f,"vanilla",str(dict(v)))].append(Path(p).name[7:10])
for k,v in bad.items(): print(*k,"|",len(v),sorted(set(v))[:8])
