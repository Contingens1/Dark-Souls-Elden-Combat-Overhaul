"""Rehearse the S27 + REMO CommonEffects merge against a populated port binder."""
import argparse
import json
import ntpath
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from settings import ROOT, WORK, COMMON, digest, require, EXTRA

sys.path.insert(0,str(ROOT/"tools"))
from sfbridge import load_soulsformats, read_binder, net_bytes, to_memory

WANTED={1070+n:f"f{200000000+n}.ffx" for n in range(300,312)} | EXTRA

def signature(f):
    return int(f.ID),str(f.Name),int(f.Flags),bytes(f.Bytes.ToArray())

def merge(src, donor, dst):
    sf=load_soulsformats()
    existing=read_binder(sf.BND3,str(src))
    overlay=read_binder(sf.BND3,str(donor))
    try:
        by_id={int(f.ID):f for f in existing.Files}
        by_name={ntpath.basename(str(f.Name)).lower():f for f in existing.Files}
        require(len(by_id)==len(by_name)==len(existing.Files),"Duplicate port IDs or filenames")
        added=0
        for eid,name in WANTED.items():
            matches=[f for f in overlay.Files if int(f.ID)==eid or ntpath.basename(str(f.Name)).lower()==name]
            require(len(matches)==1 and int(matches[0].ID)==eid and
                    ntpath.basename(str(matches[0].Name)).lower()==name,"Missing or ambiguous source "+name)
            entry=matches[0]
            if eid in by_id or name in by_name:
                require(eid in by_id and signature(entry)==signature(by_id[eid]),"SFX collision "+name)
                continue
            existing.Files.Add(sf.BinderFile(entry.Flags,eid,str(entry.Name),to_memory(net_bytes(signature(entry)[3]))))
            added+=1
        ordered=sorted(existing.Files,key=lambda f:int(f.ID))
        existing.Files.Clear()
        for f in ordered:existing.Files.Add(f)
        expected=[signature(f) for f in existing.Files]
        existing.Write(str(dst))
        saved=read_binder(sf.BND3,str(dst))
        try:
            require([signature(f) for f in saved.Files]==expected and saved.Compression==existing.Compression,
                    "Binder round-trip mismatch")
        finally:
            saved.Dispose()
        print(f"CommonEffects: {len(by_id)} retained, {added} added, {len(expected)} total")
    finally:
        existing.Dispose()
        overlay.Dispose()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in",dest="src",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--overlay",type=Path,required=True)
    args=parser.parse_args()
    src=args.src.resolve()
    dst=args.out.resolve()
    donor=(args.overlay/"files"/COMMON).resolve()
    require(src.name==dst.name==COMMON.name and dst not in (src,donor)
            and dst.is_relative_to((WORK/"integration").resolve()),f"Use an isolated integration output: {src}, {dst}, {WORK}, {COMMON.name}")
    require(digest(donor)==json.loads((args.overlay/"manifest.json").read_text())["outputs"][str(COMMON)],
            "Stale intro donor")
    with TemporaryDirectory(dir=WORK) as tmp:
        first=Path(tmp)/"first.dcx"
        second=Path(tmp)/"second.dcx"
        merge(src,donor,first)
        merge(first,donor,second)
        require(digest(first)==digest(second),"Non-idempotent merge")
        require(not dst.exists() or digest(dst)==digest(first),"Refusing to overwrite a different staging file")
        dst.parent.mkdir(exist_ok=True,parents=True)
        if not dst.exists():dst.write_bytes(first.read_bytes())
        require(digest(dst)==digest(first),"Copy failed")
        print(dst,digest(dst))

if __name__=="__main__":main()
