"""Freeze local review assets for Claude, separate from the test directories."""
import hashlib
import json
import ntpath
import sys
import zipfile
from pathlib import Path
from settings import (ROOT, WORK, PACK, HERE, VARIANTS, OUTPUTS, COMMON, ANI, CHR, REMO, MSB,
                      EVENT, active, require, digest)
from merge_sfx import WANTED
from sfbridge import load_soulsformats, read_binder

out=ROOT/'gemini/firesage-remo-v5'
mod=ROOT/'gemini/c3910_port/poc_mod/files'
snap=ROOT/'work/snapshots/firesage_poc_mod_S27_2026-12-13'
archive=out/'Firesage_S27_REMO_v5.zip'
index=out/'manifest.json'
different={1383,1384,1386,1387,1388}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def extract(sf,path):
    b=read_binder(sf.BND3,str(path))
    try:
        table={}
        for f in b.Files:
            key=int(f.ID)
            name=ntpath.basename(str(f.Name)).lower()
            if key not in WANTED and name not in WANTED.values():continue
            require(key not in table and WANTED.get(key)==name,"Collision "+name)
            table[key]=(str(f.Name),int(f.Flags),bytes(f.Bytes.ToArray()))
        require(table.keys()==WANTED.keys(),"Incomplete Firesage effects")
        return table
    finally:
        b.Dispose()

def export():
    sf=load_soulsformats()
    out.mkdir(exist_ok=True)
    require(not archive.exists() and not index.exists(),"Existing export, use --check")
    saved={}
    def add(name,data,source,**extra):
        require(name not in saved,"Duplicate file "+name)
        saved[name]=(data,dict(sha256=sha(data),size=len(data),source=source,**extra))
    def take(name,path):
        add(name,path.read_bytes(),path.relative_to(ROOT).as_posix())
    assets={}
    for variant in VARIANTS:
        folder=PACK/variant
        files=folder/'files'
        manifest=json.loads((folder/'manifest.json').read_text())
        for rel,h in manifest['inputs'].items():
            require(digest(active(mod,Path(rel)))==h,'Stale input '+rel)
            if (mod/rel).is_file():require(digest(snap/rel)==h,'Not S27 '+rel)
        for k in OUTPUTS:require(digest(files/k)==manifest['outputs'][str(k)],str(k))
        for k in (ANI,CHR,REMO,MSB,EVENT):
            name='scene/'+k.as_posix()
            if name in saved:require(digest(files/k)==saved[name][1]['sha256'],'Shared asset differs')
            else:take(name,files/k)
        take('evidence/'+variant+'/manifest.json',folder/'manifest.json')
        take('evidence/'+variant+'/firesage_v5_'+variant+'.toml',PACK/f'firesage_v5_{variant}.toml')
        assets[variant]=extract(sf,files/COMMON)
    a,b=VARIANTS
    require({k for k in WANTED if assets[a][k]!=assets[b][k]}==different,'Unexpected A/B change')
    for key,name in WANTED.items():
        for variant in (VARIANTS if key in different else ('shared',)):
            owner=a if variant=='shared' else variant
            internal,flags,data=assets[owner][key]
            add('sfx/'+variant+'/'+name,data,(PACK/owner/'files'/COMMON).relative_to(ROOT).as_posix(),
                binder_id=key,internal_path=internal,flags=flags)
    for name in ('settings','build','verify','compare_variants','framing','merge_sfx','patches','scene','ring','splinter'):
        take('v5/'+name+'.py',HERE/(name+'.py'))
    for stem in ('comparison','framing','check',*(f'{m}_{v}' for v in VARIANTS for m in ['build','verify','dry','merge'])):
        take('evidence/'+stem+'.log',HERE/(stem+'.log'))
    take('HANDOFF.md',out/'HANDOFF.md')
    note=(WORK/'HANDOFF.md').read_text(encoding='utf-8').split('## Archiwum v3 na S19')[0]
    add('technical.md',note.encode('utf-8'),'codex/firesage-remo/HANDOFF.md (v5)')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for name,(data,meta) in saved.items():z.writestr(name,data)
    record=dict(archive=archive.name,sha256=digest(archive),selected_variant="bogaty",
                merge_paths=["sfx/shared/","sfx/bogaty/"],files={k:v[1] for k,v in saved.items()})
    index.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

def check():
    record=json.loads(index.read_text(encoding='utf-8'))
    require(record["selected_variant"]=="bogaty" and record["merge_paths"]==["sfx/shared/","sfx/bogaty/"],"Wrong choice")
    require(sum(name.startswith(tuple(record["merge_paths"])) for name in record["files"])==20,"Merge entries")
    require(digest(archive)==record['sha256'],'ZIP checksum')
    with zipfile.ZipFile(archive) as z:
        require(sorted(z.namelist())==sorted(record['files']),'File list')
        for name,meta in record['files'].items():require(sha(z.read(name))==meta['sha256'],name)
        require(z.read('HANDOFF.md')==(out/'HANDOFF.md').read_bytes(),'Handoff changed')
        sf=load_soulsformats()
        for v in VARIANTS:
            source=extract(sf,PACK/v/'files'/COMMON)
            for key,name in WANTED.items():
                member='sfx/'+(v if key in different else 'shared')+'/'+name
                m=record['files'][member]
                require((m['internal_path'],m['flags'],z.read(member))==source[key],member)
            for k in (ANI,CHR,REMO,MSB,EVENT):
                require(sha(z.read('scene/'+k.as_posix()))==digest(PACK/v/'files'/k),str(k))
    print('Verified',len(record['files']),'files, 5 scene files and 20 binder entries per variant.')
    print(archive,archive.stat().st_size,record['sha256'])

if __name__=='__main__':
    if len(sys.argv)==1:export()
    else:require(sys.argv[1:]==['--check'],'Use --check')
    check()
