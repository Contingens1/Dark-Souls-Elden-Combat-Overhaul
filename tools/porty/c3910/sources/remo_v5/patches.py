"""Patch only the mage overlay. Never write into a source binder or its directory."""
import ntpath
from pathlib import Path
import sys
import struct
from dataclasses import replace
from tempfile import TemporaryDirectory
import subprocess
import xml.etree.ElementTree as ET
from settings import (ROOT, HERE, MAP, MSB, EVENT, CHR, ANI, COMMON, SEAL, BOSS, OBJECTS,
                      SCENE, FLAG, GROUND, FILL, require)
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"_strata/scripts/firesage_mage"), str(ROOT/"_strata/scripts"),
                str(ROOT.parent/"toolsy/soulstruct/src"), str(ROOT.parent/"toolsy/soulstruct-havok/src")]
import mage_package as mage
import build_firesage_aura_vfx as fx
from sfbridge import load_soulsformats, net_bytes, read_binder, read_file, to_memory
from soulstruct.containers import Binder
from soulstruct.darksouls1r.events import EMEVD
from soulstruct.flver import FLVER
from soulstruct.flver.dummy import Vector3
from importlib.util import module_from_spec, spec_from_file_location

sf = load_soulsformats()
spec = spec_from_file_location("intro_poc", ROOT/"codex/firesage-cutscene-poc/patch_event.py")
poc = module_from_spec(spec)
spec.loader.exec_module(poc)

def map_patch(src, dst):
    m = read_file(sf.MSB1, str(src))
    parts = {str(p.Name):p for p in m.Parts.Objects}
    boss = next(p for p in m.Parts.Enemies if p.EntityID == 1410400)
    require(str(boss.Name)==BOSS and str(boss.CollisionName)=="h0018B1", "Unexpected boss")
    for section in (m.Parts, m.Regions, m.Events):
        for p in section.GetEntries():
            if p.EntityID in OBJECTS.values():
                require(section == m.Parts and OBJECTS.get(str(p.Name))==p.EntityID, f"Collision: {p.EntityID}")
    for name,eid in OBJECTS.items():
        p = parts[name]
        require(str(p.ModelName)==name[:5] and p.EntityID in (-1,eid), f"Object mismatch: {name}")
        p.EntityID=eid
    dst.write_bytes(bytes(m.Write()))
    check=read_file(sf.MSB1,str(dst))
    require({str(o.Name):int(o.EntityID) for o in check.Parts.Objects if str(o.Name) in OBJECTS}==OBJECTS,
            "MSB round trip")
    require(bytes(check.Write())==dst.read_bytes(), "MSB changed on readback")

def event_patch(src, dst):
    events=EMEVD.from_path(src)
    intro=events.events[11415342]
    keys=lambda seq:[poc.instruction_key(i) for i in seq]
    # The vanilla constructor runs 11415342 on both the live and dead paths. Its RestartOnRest
    # prefix handles loads, bonfire rests and re-entry without replaying debris or touching fog.
    prefix=[f"SkipLinesIfFlagDisabled({len(OBJECTS)}, {FLAG})"]
    prefix.extend(f"DisableObject({obj})" for obj in OBJECTS.values())
    # REMO already shows the break. Hide the gameplay props on the first frame after
    # completion or skip, before enabling the AI. Multiplayer skips only the movie.
    intro_steps=["SkipLinesIfMultiplayer(2)",
                 f"PlayCutscene({SCENE}, cutscene_flags=0, player_id=10000)", "WaitFrames(1)",
                 f"EnableFlag({FLAG})"]
    body=[f"SkipLinesIfFlagEnabled({len(intro_steps)+1}, {FLAG})",
          f"SkipLinesIfClient({len(intro_steps)})",*intro_steps]
    body.extend(f"DisableObject({obj})" for obj in OBJECTS.values())
    def compile_list(lines):
        text="from soulstruct.darksouls1r.events import *\n@RestartOnRest(11415342)\ndef Event_11415342():\n    "+"\n    ".join(lines)+"\n"
        result=EMEVD.from_evs_string(text,map_name=MAP).events[11415342].instructions
        require(len(lines)==len(result),"EVS instruction expansion")
        return result
    lead, middle=compile_list(prefix),compile_list(body)
    expect=keys(lead)+poc.VANILLA[:13]+keys(middle)+poc.VANILLA[13:]
    require(keys(intro.instructions) in (poc.VANILLA,expect) and
            not any(i.event_arg_replacements for i in intro.instructions),"11415342 differs from known base")
    for eid,e in events.events.items():
        if eid==11415342:
            continue
        require(eid!=FLAG and not any(set(i.args_list).intersection({FLAG,SCENE,*OBJECTS.values()})
                                      for i in e.instructions),f"EMEVD ID collision in {eid}")
    if keys(intro.instructions)==poc.VANILLA:
        intro.instructions[13:13]=middle
        intro.instructions[:0]=lead
    require(keys(intro.instructions)==expect,"Incorrect event patch")
    wanted=poc.event_keys(events)
    events.write(dst)
    saved=EMEVD.from_path(dst)
    require(poc.event_keys(saved)==wanted and events.dcx_type==saved.dcx_type,"EMEVD round trip")
    # Execute every branch of the inserted blocks against the serialized opcodes.
    for seen in (False,True):
        for client,mp in ((False,False),(False,True),(True,True)):
            for block in (lead,middle):
                actual=saved.events[11415342].instructions
                n=0 if block is lead else len(lead)+13
                seq=keys(actual[n:n+len(block)])
                pc=0
                ran=[]
                while pc<len(seq):
                    cat,op,a=seq[pc]
                    pc+=1
                    if cat==1003 and op==1:
                        require(a[2:]==(0,FLAG),"Flag guard")
                        if seen==bool(a[1]):pc+=a[0]
                    elif cat==1003 and op==5:
                        if {1:client,2:mp}[a[1]]:pc+=a[0]
                    else:ran.append((cat,op,a))
                require(pc==len(seq),"Incorrect jump target")
                if block is lead:
                    require(ran==([(2005,3,(o,0)) for o in OBJECTS.values()] if seen else []),"Reload path")
                else:
                    expected=[] if mp or seen else [(2002,3,(SCENE,0,10000)),(1001,1,(1,))]
                    if not (seen or client):expected.append((2003,2,(FLAG,1)))
                    expected.extend((2005,3,(o,0)) for o in OBJECTS.values())
                    require(ran==expected,"Immediate local hide before gameplay")
    print("EMEVD verified: first entry, skip return, multiplayer host/client, reload, defeated prefix.")

def actor_patch(src,dst):
    b=Binder.from_path(src)
    ent=next(e for e in b.entries if e.name.lower()=="c3910.flver")
    model=FLVER.from_bytes(ent.data)
    ref=next(d for d in model.dummies if d.reference_id==6)
    require(len(model.meshes[-1].triangulate_flver2())==580,"Missing S15 seal")
    bone=next(i for i,bone in enumerate(model.bones) if bone.name=="Spine1")
    anchor=replace(ref,reference_id=SEAL,translate=Vector3((.025,2.18,-.385)),attach_bone_index=bone)
    # Model_Dmy is identity. Put each point at its bone's bind origin so the FK track
    # controls it exactly, like the staff glow that is visible on the recording.
    bind=model.get_bone_tree().get_bone_armature_space_transforms()
    require(ref.follows_attach_bone and model.bones[ref.parent_bone_index].name=="Model_Dmy","Dummy basis")
    anchors={SEAL:anchor,FILL:replace(ref,reference_id=FILL,translate=Vector3((-.52,2.52,-1.30)))}
    for idx,name in GROUND.items():
        slot=next(i for i,b in enumerate(model.bones) if b.name==name)
        require(not any(b.parent_bone_index==slot for b in model.bones),"Expected a leaf: "+name)
        anchors[idx]=replace(ref,reference_id=idx,translate=Vector3(tuple(bind[slot][0])),attach_bone_index=slot)
    existing=[d for d in model.dummies if d.reference_id in anchors]
    def matching(d):
        # FLVER stores single-precision positions and Dummy instances compare by identity.
        a=anchors[d.reference_id]
        return (d.attach_bone_index==a.attach_bone_index and d.parent_bone_index==a.parent_bone_index
                and d.follows_attach_bone==a.follows_attach_bone and d.use_upward_vector==a.use_upward_vector
                and tuple(d.forward)==tuple(a.forward) and tuple(d.upward)==tuple(a.upward)
                and all(abs(x-y)<1e-6 for x,y in zip(d.translate,a.translate,strict=True)))
    if existing:
        require(len(existing)==len(anchors) and {d.reference_id for d in existing}==anchors.keys()
                and all(map(matching,existing)),"Seal or ground dummy collision")
        dst.write_bytes(src.read_bytes())
    else:
        model.dummies.extend(anchors.values())
        ent.data=mage.keep_bone_bounds(ent.data,bytes(model))
        b.write(dst)
    rt=Binder.from_path(dst)
    f=FLVER.from_bytes(next(e.data for e in rt.entries if e.name.lower()=="c3910.flver"))
    require(len(f.dummies)==len(model.dummies) and len(f.meshes)==len(model.meshes) and
            sum(d.reference_id in anchors and matching(d) for d in f.dummies)==len(anchors),"FLVER anchor readback")
    require([(e.name,e.data) for e in b.entries]==[(e.name,e.data) for e in rt.entries],"CHRBND round trip")

def anim_patch(src,dst):
    def load(path):
        b=read_binder(sf.BND3,str(path))
        e=next(f for f in b.Files if ntpath.basename(str(f.Name)).lower()=="c3910.tae")
        return b,e,read_file(sf.TAE,e.Bytes)
    b,e,tae=load(src)
    wanted={}
    def snapshot(tae):
        return {int(a.ID):[(int(x.Type),round(float(x.StartTime),5),round(float(x.EndTime),5),
                            bytes(x.GetParameterBytes(False))) for x in a.Events] for a in tae.Animations}
    for a in tae.Animations:
        aid=int(a.ID)
        if aid==0:
            t,params,start,end=100,struct.pack("<iii",200000312,SEAL,6),0.,.1
        elif aid in range(2200,2204) or aid in range(2250,2254):
            t,params=101,struct.pack("<i",6)
            start,end=(.4,.5) if aid<2250 else (0.,.0333)
        else:
            continue
        found=[]
        for ev in a.Events:
            if int(ev.Type) not in (100,101,109,110):continue
            raw=bytes(ev.GetParameterBytes(False))
            if struct.unpack_from("<i",raw,8 if int(ev.Type) in (100,109) else 0)[0]==6:
                found.append((int(ev.Type),raw))
        if found:require(found==[(t,params)],f"Aura slot collision: {aid}")
        else:a.Events.Add(sf.TAE.Event(start,end,t,0,net_bytes(params),False))
        wanted[aid]=t
    require({0,2200,2250}<=wanted.keys(),"Missing idle/death clips")
    before=snapshot(tae)
    e.Bytes=to_memory(tae.Write())
    mage.copy_dcx(b,dst)
    b2,_,t2=load(dst)
    require(snapshot(t2)==before,"TAE events changed")
    b2.Dispose()
    print("Seal aura slot 6:",wanted)

def common_patch(src,dst,variant):
    from settings import VARIANTS, EXTRA
    from splinter import splinter
    from ring import tune_burst,check_burst,tune_front,check_front
    require(variant in VARIANTS,"Unknown FX variant")
    rich=variant=="bogaty"
    b=read_binder(sf.BND3,str(src))
    def names(bnd):
        return {ntpath.basename(str(f.Name)).lower():f for f in bnd.Files}
    original=names(b)
    def install(eid,name,data,source):
        require(EXTRA[eid]==name,"Unexpected asset ID")
        collision=[f for f in b.Files if f.ID==eid or ntpath.basename(str(f.Name)).lower()==name]
        if collision:
            require(len(collision)==1 and collision[0].ID==eid and name in original and
                    bytes(original[name].Bytes.ToArray())==data,f"Asset collision {name}")
        else:
            full=ntpath.join(ntpath.dirname(str(original[source].Name)),name)
            b.Files.Add(sf.BinderFile(sf.Binder.FileFlags.Flag1,eid,full,to_memory(net_bytes(data))))
    require("s00801.tpf" in original,"No grit texture")
    install(200096,"s30046.flver",splinter(bytes(original['s00801.flver'].Bytes.ToArray()),Binder,FLVER),"s00801.flver")
    def witchy(path):
        subprocess.run([str(fx.WITCHY_EXE),"--passive",str(path)],check=True,
                       cwd=path.parent,timeout=100)
    with TemporaryDirectory(dir=dst.parent) as tmp:
        folder=Path(tmp)
        for id_,donor in [(312,300),(313,306),(314,309),(315,300),(316,306),(317,306),(318,309)]:
            eid=1070+id_
            name=f"f{200000000+id_}.ffx"
            path=folder/f"source_{donor}_{id_}.ffx"
            path.write_bytes(bytes(original[f"f{200000000+donor}.ffx"].Bytes.ToArray()))
            witchy(path)
            tree=ET.parse(str(path)+".xml")
            root=tree.getroot()
            root.find("filename").text=name
            root.find("RootFXNode/EffectID").text=str(200000000+id_)
            changes=0
            if id_ in (313,316,317):
                tune_burst(root,original,fx,id_,rich)
                changes=4
            if id_ in (314,318):
                tune_front(root,fx,id_,rich)
                changes=2
            for el in root.iter():
                typ=el.get(fx.XSI,"")
                if id_ in (312,315):
                    # Preserve the FXR graph. Light the existing cracked metal without a visible sprite.
                    if typ=="ClusterAppearanceBillboardActionData71":
                        require(el.find("Scale1Y").get(fx.XSI)=="Empty","Expected linked axes")
                        for tag in ("Scale1X","Color2A"):
                            require(fx._scale_field(el.find(tag),0.),"Unexpected seal particle")
                    if typ=="ActionCallNode" and el.get("ActionType")=="35":
                        for node in el.findall("./Container/FXNodes/FXNode")[:3]:
                            require(node.get(fx.XSI)=="FloatNode","Light offset")
                            node.set("Value","0")
                    if typ=="ActionCallNode" and el.get("ActionType")=="24":
                        nodes=el.findall("./Container/FXNodes/FXNode")
                        for tick in nodes[0].findall("Ticks/ColorTick"):
                            if id_==312:
                                tick.attrib.update(R="1.11",G="0.29",B="0.06")
                            else:
                                tick.attrib.update(R="1.32",G="0.78",B="0.42")
                        for tick in nodes[2].findall("Ticks/FloatTick"):
                            tick.set("Value","0.53" if id_==312 else "6.8")
                        changes+=1
            require(changes>0,f"Unsupported effect donor {donor}")
            xml=folder/(name+".xml")
            tree.write(xml,encoding="utf-8",xml_declaration=True)
            witchy(xml)
            data=(folder/name).read_bytes()
            rt=folder/("verify_"+name)
            rt.write_bytes(data)
            witchy(rt)
            reread=ET.parse(str(rt)+".xml")
            require(reread.findtext("./RootFXNode/EffectID")==str(200000000+id_),
                    "FFX inner effect ID")
            if id_ in (313,316,317):check_burst(reread,fx,id_,rich)
            if id_ in (312,315):
                alpha=reread.findall(".//Color2A/Ticks/FloatTick")
                require(alpha and all(float(t.get("Value"))==0 for t in alpha),"Visible seal sprite")
                require(reread.find('.//FXNode[@ActionType="24"]') is not None,"Missing seal light")
            if id_ in (314,318):check_front(reread,fx)
            install(eid,name,data,"f200000304.ffx")
            print(name,eid,len(data),changes)
    order=sorted(b.Files,key=lambda f:int(f.ID))
    b.Files.Clear()
    for f in order:b.Files.Add(f)
    signature=lambda bnd:[(int(f.ID),str(f.Name),bytes(f.Bytes.ToArray())) for f in bnd.Files]
    expected=signature(b)
    mage.copy_dcx(b,dst)
    check=read_binder(sf.BND3,str(dst))
    require(signature(check)==expected,"SFX binder round trip")
    check.Dispose()

