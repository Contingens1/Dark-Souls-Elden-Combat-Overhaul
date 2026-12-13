"""Blender background job. Author the three shots, then inspect the serialized REMO."""
import argparse
from math import radians, cos, sin
from pathlib import Path
import struct
import sys
import runpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from settings import (ROOT, GAME, MAP, MSB, BOSS, OBJECTS, SEAL, SCENE, require, FIRE, GROUND,
                      FILL, FRONT, RING_RADIUS, RING_FRAMES, BREAKS)
sys.path.insert(0,str(ROOT/"codex/hellkite-bridge-camera"))
import build_bridge_v2 as v
import bridge_v2_tae as cue
from bridge_v2_camera import verify_camera, camera_margin, obstruction
from bridge_v3_camera import orient
from bridge_v3_geometry import DummyPose
from bridge_v4_checks import Surface
from build_bridge_v3 import blend_pose

UP=Vector((0,0,1))
LENGTHS=(45,30,111)
CUTS=("cut0010","cut0020","cut0030")
DRAW=("h0018B1",)
IMPACT=38
WAVE=IMPACT
# Preserve S27 prop timing and velocity including the faster outer stretch.
FIRE_END=WAVE+RING_FRAMES
def wave_arrival(radius):
    return WAVE+round(min(radius,10.2)*21/10.2+max(0.,radius-10.2)*30/18)

def ease(t):
    t=min(max(t,0.),1.)
    return t*t*(3-2*t)

def root(p):
    return v.TRSTransform(p.translate,v.to_game(v.to_blender(p.rotate).to_quaternion()),p.scale)

def env(msb,arena,base,groups):
    cache,trees={},{}
    for p in [*msb.map_pieces,*arena]:
        if not p.model:continue
        obj=p.name.startswith("o")
        if not obj and not p.draw_groups.enabled_bits&groups:continue
        name=p.model.name
        if name not in cache:
            if obj:
                b=v.Binder.from_path(GAME/f"obj/{name}.objbnd.dcx")
                model=v.entry_named(b,name+".flver").to_binary_file(v.FLVER)
                require(len(model.bones)==1, "Expected root-only "+name)
            else:
                model=v.FLVER.from_path(GAME/f"map/{MAP}/{name}A14.flver.dcx")
            cache[name]=[(m.vertex_arrays[0].array["position"][:,[0,2,1]],m.triangulate_flver2())
                         for m in model.meshes if m.face_sets and not m.material.mat_def_path.lower().endswith("_edge.mtd")]
        rot=np.array(v.to_blender(p.rotate).to_matrix()).T
        t=np.array(v.to_blender(p.translate))
        scale=np.array(v.to_blender(p.scale))
        points,faces=[],[]
        for co,tri in cache[name]:
            verts=(co*scale)@rot+t
            if not len(verts) or np.any(verts.max(axis=0)<np.array(base)-36) or np.any(verts.min(axis=0)>np.array(base)+36):
                continue
            faces.extend((tri+len(points)).tolist())
            points.extend(verts.tolist())
        if faces:
            trees[p.name]=BVHTree.FromPolygons(points,faces,all_triangles=True)
            if obj:PROP[p.name]=(np.array(points),faces)
    require("m1100B1" in trees and "o4840_3002" in trees,"Missing floor or foreground tree")
    return trees

PROP={}
def motion(actor,spawn):
    idle,attack=[v.source_frames(actor,"a00_"+slot+".hkx",spawn) for slot in ("0000","3002")]
    require(len(idle)==91 and len(attack)==111,"Recheck staff timings for this animation set")
    # Hinge the skull and its descendants at the base of the neck. Negative X tips local -Z downward.
    head=next(b for b in actor[1].bones if b.name=="Head")
    def family(b):
        yield b.name
        for child in b.children:yield from family(child)
    first=[]
    for i,f in enumerate(idle[:45]):
        pose=f.bone_transforms.copy()
        pivot=pose["Head"].translation
        nod=v.Quaternion.from_axis_angle(v.Vector3((1,0,0)),radians(-21*(1-ease((i-5)/34))),radians=True)
        for name in family(head):
            bone=pose[name].copy()
            bone.rotation=nod@bone.rotation
            bone.translation=pivot+nod.rotate_vector(bone.translation-pivot)
            pose[name]=bone
        first.append(v.RemoPartAnimationFrame(f.root_motion,pose))
    # Ease back from the clip's 29 cm translation, then blend every joint onto the gameplay loop.
    for i in range(111):
        if i<9:attack[i]=blend_pose(idle[75+i],attack[i],i/8)
        if i>=77:
            attack[i].root_motion=v.TRSTransform.lerp(attack[i].root_motion,spawn,ease((i-77)/32))
        if i>=95:attack[i]=blend_pose(attack[i],idle[i-20],(i-95)/15)
    attack[-1]=idle[0]
    return (first,idle[45:75],attack),idle[0]

SITES={}
# Estimated residual fire patches (forward, lateral) in the newly cleared lane.
COALS={322:(11.8,2.1),338:(8.2,-2.35),324:(6.9,1.25),336:(10.5,-4.8)}
def plan_splits(arena,base):
    for p in arena:
        d=v.to_blender(p.translate)-base
        d.z=0
        # Art-directed estimates: break just below the middle of the visible wood.
        pts=PROP[p.name][0]
        center=Vector(pts.mean(0))
        center.z=.67*center.z+.33*float(pts[:,2].min())
        SITES[p.name]=(wave_arrival(d.length),center)
    for _,names in BREAKS.values():
        hits=[SITES[n][0] for n in names]
        require(all(y-x>=12 for x,y in zip(hits,hits[1:])),"Split points too close in time")

def front_position(idx,i,base,forward):
    if idx==FRONT:return base+UP*.19
    if idx in BREAKS:
        names=BREAKS[idx][1]
        last=SITES[names[0]][1]
        for n in names[1:]:
            hit,point=SITES[n]
            last=last.lerp(point,ease((i-hit+6)/5))
        return last
    r=max(.52,min(RING_RADIUS,min(21,i-WAVE)*10.2/21+max(0,i-WAVE-21)*.6))
    angle=FIRE[idx]
    side=Vector((-forward.y,forward.x,0))
    # Estimates. Concentrate more tongues on the visible forward arc as the ring expands.
    # Keep a continuous 360-degree ground rim underneath all of them.
    angle-=.54*ease((i-WAVE)/22)*sin(angle)
    point=base+UP*(.37+.11*sin(FIRE[idx]*5))+r*(forward*cos(angle)+side*sin(angle))
    if idx in COALS:
        d,x=COALS[idx]
        point=point.lerp(base+UP*.23+forward*d+side*x,ease((i-FIRE_END-2)/6))
    return point

def animate_front(frames,rig,surface,base,forward):
    require(not any(name in GROUND.values() for name,*_ in surface.influences),"Wave would deform skin")
    for idx,name in GROUND.items():
        slot=rig.unique(idx).attach_bone_index
        rot=v.Quaternion.from_matrix3(rig.bind[slot][1])
        for i in range(25,110):
            f=frames[i]
            stationary=idx==FRONT or idx in COALS
            weight=ease((i-24)/11)*(1-ease((i-(108 if stationary else 85))/(2 if stationary else 19)))
            if not weight:continue
            point=front_position(idx,i,base,forward)
            local=f.root_motion.inverse_transform_vector(v.to_game(point))
            target=v.TRSTransform(local,rot)
            f.bone_transforms[name]=v.TRSTransform.lerp(f.bone_transforms[name],target,weight)

def verify_front(cut,frames,rig,base,forward,trees):
    counts=[]
    errors=[]
    for i in range(WAVE,FIRE_END+1):
        cam=cut.sibcam.full_camera_animation[i]
        pos=v.to_blender(cam.position)
        rot=v.to_blender(cam.rotation).to_quaternion()
        fov=cut.sibcam.fov_keyframes[i].fov
        visible=0
        for idx in GROUND:
            if idx in BREAKS:continue
            point=rig.world(frames[i],rig.unique(idx))[0]
            errors.append((point-front_position(idx,i,base,forward)).length)
            if idx!=FRONT and camera_margin(pos,rot,fov,np.array([point]))>0 and not obstruction(pos,point,trees):
                visible+=1
        if WAVE+2<=i<FIRE_END:counts.append(visible)
    print("Wave max position error (m)",max(errors),"anchors in frame clear of static scenery",counts)
    # Spline compression of the longer tracks. Bound error to 0.4% of travel.
    require(max(errors)<.004*RING_RADIUS and min(counts)>0,"Check wave placement and framing")

def verify_dolly(cut,boxes,trees,targets,frames,rig,arena,saved):
    static={k:t for k,t in trees.items() if k not in OBJECTS}
    verify_camera(cut.sibcam,boxes,static,targets)
    roots={p.name:v.actor_frames(saved,p.name,cut.name) for p in arena}
    local={}
    for p in arena:
        xyz,faces=PROP[p.name]
        local[p.name]=(xyz-np.array(v.to_blender(p.translate)))@np.array(v.to_blender(p.rotate).to_matrix())
    reports=[]
    prev=None
    for i,cam in enumerate(cut.sibcam.full_camera_animation):
        pos=v.to_blender(cam.position)
        rot=v.to_blender(cam.rotation).to_quaternion()
        fov=cut.sibcam.fov_keyframes[i].fov
        props={}
        for name,(hit,center) in SITES.items():
            if i>=hit+6:continue
            if i<=hit:props[name]=trees[name]
            else:
                root_now=roots[name][i].root_motion
                mat=np.array(v.to_blender(root_now.rotation).to_matrix())
                pts=local[name]@mat.T+np.array(v.to_blender(root_now.translation))
                props[name]=BVHTree.FromPolygons(pts.tolist(),PROP[name][1],all_triangles=True)
        for target in targets[i]:
            err=obstruction(pos,target,props)
            require(not err,f"Moving prop blocks camera at {i}: {err}")
        if prev is not None and (pos-prev).length:
            require(not any(t.ray_cast(prev,(pos-prev).normalized(),(pos-prev).length)[0] is not None
                            for t in props.values()),f"Camera crosses prop at {i}")
        prev=pos
        for idx,(_,names) in BREAKS.items():
            for name in names:
                hit,pt=SITES[name]
                if hit<=i<=hit+4:
                    error=(rig.world(frames[i],rig.unique(idx))[0]-pt).length
                    require(error<.08,f"Wood burst misaligned at {name} frame {i}: {error}")
                if hit!=i:continue
                margin=camera_margin(pos,rot,fov,np.array([pt]))
                blocked=obstruction(pos,pt,{k:v for k,v in (static|props).items() if k!=name})
                reports.append((name,i,round(margin,3),blocked))
    print("Serialized wood breaks (name, frame, 16:9 margin, obstruction):",reports)
    require(len(reports)==9 and all(m>.04 and not b for _,_,m,b in reports),"Insufficient visible wood splits")

def butt(frame):
    joint=frame.root_motion@frame.bone_transforms["L_Hammer"]
    return v.to_blender(joint.transform_vector(v.Vector3((-.39,0,-.051))))

def shot(index,frames,surface,rig,base,forward):
    d0,d1,h0,h1,offset,fov=[(3.6,2.4,1.3,2.2,-1.5,54),(1.65,1.3,1.8,2,-.3,44),(6.8,11,1.6,4.7,-3,76)][index]
    side=Vector((-forward.y,forward.x,0))
    positions,aims,bounds,subjects,distances=[],[],[],[],[]
    for i,frame in enumerate(frames):
        verts=surface.at(frame)
        emblem=verts[-1229:]
        ring=Vector((emblem.min(axis=0)+emblem.max(axis=0))*.5)
        glow=rig.world(frame,rig.unique(SEAL))[0]
        distances.append((glow-ring).length)
        eyes=rig.world(frame,rig.unique(103))[0]
        u=i/(len(frames)-1)
        t=.6*u+.4*ease(u) if index!=2 else ease((i-3)/84)
        d=d0+(d1-d0)*t
        pos=base+forward*d+side*(offset*d/d0)+UP*(h0+(h1-h0)*t)
        if index==0:
            samples=[eyes,ring]
            box=np.array(samples)
            aim=eyes.lerp(ring,.36)
        elif index==1:
            samples=[ring]
            box=emblem
            aim=ring
        else:
            samples=[eyes,ring,butt(frame)+UP*.25,rig.world(frame,rig.unique(11))[0]]
            box=verts
            # Estimated dolly, constrained by sight lines to eyes, seal and staff.
            # Clear the near fork by 32 cm laterally. No jump in angle, FOV or velocity.
            t=ease((i-IMPACT)/40)
            pos=pos.lerp(base+forward*25-side*3.1+UP*4.2,t)
            pos+=side*.32*sin(3.14159265*min(1,max(0,(i-IMPACT)/20)))**2
            aim=base+UP*(2.35-.85*t)
        positions.append(pos)
        aims.append(aim)
        bounds.append(box)
        subjects.append(samples)
    print(f"{CUTS[index]} seal to ring centre: {min(distances):.3f}..{max(distances):.3f} m")
    require(.08<min(distances) and max(distances)<.23,"Light should be in front of the metal")
    return orient(positions,aims,radians(fov)),bounds,subjects

def entity(kind,model,instance):
    return struct.pack("<hhhbb8x",kind,model,instance,-1,-1)

def visibility(start,end,from_,to):
    return cue.RemoTAEEvent(160,start/30,end/30,struct.pack("<BB14x",from_,to))

def tree_tracks(arena,base,tae):
    # Vanilla 140100 and 140120 use type 160 on group (1, object model, instance).
    # All intact meshes have exactly one root. Tilt them outward as the front passes;
    # fade them in REMO. EMEVD hides the gameplay copies without spawning debris.
    tracks=[]
    hits=[]
    for p in arena:
        model,part=map(int,p.name[1:].split("_"))
        delta=v.to_blender(p.translate)-base
        delta.z=0
        distance=delta.length
        hit=wave_arrival(distance)
        require(hit+6<110 and distance<34,p.name)
        hits.append(hit)
        # The main limb snaps outwards while separate 3D fragments erupt from its core.
        direction=delta.normalized()
        axis=v.to_game(UP.cross(direction))
        frames=[]
        start=root(p)
        for i in range(111):
            f=start.copy()
            u=min(1.,max(0.,(i-hit)/6))
            if u>0:
                # The hanging tips must kick away from the floor, clear of the dolly.
                turn=(-10 if model==4611 else 38+part%5*4)
                q=v.Quaternion.from_axis_angle(axis,radians(turn*u**1.45),radians=True)
                f.rotation=q@start.rotation
                lift=1.35 if model==4611 else .50
                f.translation=start.translation+v.to_game(direction*(.88*u)+UP*(lift*u-.78*u*u))
            frames.append(f)
        tracks.append(v.RemoPartTracks(name=p.name,root_frames=frames))
        cues=[visibility(0,hit,255,255),visibility(hit,hit+6,255,0),visibility(hit+6,110,0,0)]
        if p.name in ("o4360_0014","o4840_3003","o4360_0013"):
            cues.append(cue.sound(hit,hit+3,3,model*100000))
        cue.add_group(tae,entity(1,model,part),cues)
    print(f"{len(tracks)} object tracks: wave arrival {min(hits)}..{max(hits)} of cut0030")
    return tracks

def actor_cues(tae):
    who=entity(0,3910,0)
    effect,sound=cue.effect,cue.sound
    for i,a in enumerate(tae.animations):
        stop=LENGTHS[i]-1
        # Reserve one slot per layer within a cut. Repeat persistent layers at the next cut.
        events=[effect(start if i==0 else 0,stop,200000000+fx,dummy,slot)
                for start,fx,dummy,slot in ((6,304,199,0),(12,303,103,1),(24,302,100,2),(32,301,11,3),(37,300,220,4))]
        events.append(effect(0,stop,200000315,FILL,8))
        if i==0:
            events+=[sound(5,8,5,7900),sound(24,27,5,21221)]
        elif i==1:
            events+=[effect(4,stop,200000312,SEAL,5),sound(3,6,5,21200)]
        else:
            # V1 recording: visible contact ~8.15 s. s7100 at 9.055 s + 60 ms attack.
            # Lead the visual by 8 frames to put the transient on contact.
            events+=[effect(0,stop,200000312,SEAL,5),effect(11,IMPACT,200000309,14,6),
                     sound(12,15,5,21200),sound(IMPACT-7,IMPACT-4,5,7702),
                     sound(IMPACT-8,IMPACT-5,5,7100),sound(IMPACT-4,IMPACT-1,5,20426),
                     effect(WAVE,FIRE_END,200000313,FRONT,7)]
            for slot,idx in enumerate(FIRE,9):
                events.append(effect(WAVE+1+slot%2,FIRE_END,200000314 if idx%2==0 else 200000318,idx,slot))
            for idx,(slot,names) in BREAKS.items():
                for j,name in enumerate(names):
                    hit=SITES[name][0]
                    end=SITES[names[j+1]][0]-1 if j+1<len(names) else hit+17
                    events.append(effect(hit,end,200000316,idx,slot))
            events.append(effect(FIRE_END+1,stop-1,200000317,FRONT,7))
            for idx in COALS:
                events.append(effect(FIRE_END+9,stop-1,200000317,idx,9+idx-320))
            for a1 in events:
                if a1.event_type!=cue.EFFECT:continue
                own=struct.unpack("<4i",a1.data)[2]
                require(own<32 and not any(a2 is not a1 and a2.event_type==cue.EFFECT and
                        struct.unpack("<4i",a2.data)[2]==own and a1.start_time<a2.end_time and
                        a2.start_time<a1.end_time for a2 in events),"Overlapping REMO effect slot")
        cue.add_group(a,who,[e for e in events if e.event_type==cue.SOUND])
        for e in events:
            if e.event_type==cue.EFFECT:cue.add_group(a,who,[e])
        a.event_groups.sort(key=lambda g:g.data!=who)
    for a in tae.animations:cue.order_events(a)

def check_audio():
    read_fev=runpy.run_path(str(ROOT/"tools/fsb4_tool.py"))["read_fev"]
    for bank,ids in (("main",[7100,7702,7900,20426,21200,21221]),("m14",[436000000,484000000])):
        path=GAME/f"sound/frpg_{bank}.fev"
        events,_=read_fev(str(path))
        names={n for n,layers in events if any(waves for _,waves in layers)}
        prefix="s" if bank=="main" else "o"
        require(path.with_suffix(".fsb").is_file() and all(f"{prefix}{i:09}" in names for i in ids),
                f"Missing audio in {path}")

def build(src,dst):
    check_audio()
    msb=v.MSB.from_path(src/MSB)
    boss=msb.find_entry_by_entity_id(1410400,allow_multiple=False)
    require(boss.name==BOSS and boss.draw_parent.name==DRAW[0],"Wrong MSB")
    groups=boss.draw_parent.display_groups.enabled_bits
    require(groups=={18},"Unexpected visibility groups")
    spawn=root(boss)
    base=v.to_blender(boss.translate)
    entry=v.to_blender(next(p for p in msb.regions if p.entity_id==1412416).translate)
    forward=entry-base
    forward.z=0
    forward.normalize()
    arena=[p for p in msb.objects if p.name in OBJECTS]
    require({p.name:p.entity_id for p in arena}==OBJECTS,"Wrong obstacle list")
    trees=env(msb,arena,base,groups)
    plan_splits(arena,base)
    actor=v.open_actor(src,BOSS)
    rig=DummyPose(actor[2])
    surface=Surface(actor[2])
    sequences,idle=motion(actor,spawn)
    animate_front(sequences[2],rig,surface,base,forward)
    bundle=v.RemoBND.new(f"scn{SCENE}")
    profiles=v.THSH["reference_hashes"]([GAME/f"remo/scn{n}.remobnd.dcx" for n in (140100,140120)])
    expected=[]
    # Populate the root tracks and the matching event groups together.
    from soulstruct.base.animations.tae import RemoTAEAnimation
    final=RemoTAEAnimation(animation_id=30)
    for index,(name,frames) in enumerate(zip(CUTS,sequences,strict=True)):
        samples,_,_=shot(index,frames,surface,rig,base,forward)
        tracks=[v.track_for(BOSS,actor[1],frames)]
        if index==2:
            tracks.extend(tree_tracks(arena,base,final))
        expected.append(tracks)
        v.add_shot(bundle,name,tracks,samples,DRAW,profiles,dst.parent)
    tae=bundle.get_tae()
    tae.animations[2]=final
    actor_cues(tae)
    bundle.set_tae(tae)
    payload=tae.to_bytes()
    bundle.write(dst)
    saved=v.RemoBND.from_path(dst)
    v.verify_hashes(saved,profiles)
    cue.verify_tae(saved,payload)
    require(tuple(c.name for c in saved.cuts)==CUTS,"Shot order")
    for cut,tracks,n in zip(saved.cuts,expected,LENGTHS,strict=True):
        require(set(cut.animation.get_root_bones_by_name())=={*DRAW,*(t.name for t in tracks)},"Part bindings")
        require(cut.sibcam.clip_frame_count==n,"SIBCAM length")
        v.check_actor(cut,tracks[0],len(actor[1].bones)-1)
    saved.load_remo_parts_from_msb(msb)
    for i,cut in enumerate(saved.cuts):
        decoded=v.actor_frames(saved,BOSS,cut.name)
        _,boxes,targets=shot(i,decoded,surface,rig,base,forward)
        if i<2:verify_camera(cut.sibcam,boxes,trees,targets)
        else:verify_dolly(cut,boxes,trees,targets,decoded,rig,arena,saved)
    for p in arena:
        obj=v.actor_frames(saved,p.name,CUTS[-1])
        require(len(obj)==111 and (v.to_blender(obj[0].root_motion.translation)-v.to_blender(p.translate)).length<.02,
                f"MSB mismatch for {p.name}")
    end=decoded[-1]
    verify_front(cut,decoded,rig,base,forward,{k:t for k,t in trees.items() if k not in OBJECTS})
    gap=(v.to_blender(end.root_motion.translation)-base).length
    cosine=abs(float(np.dot(end.root_motion.rotation.data,spawn.rotation.data)))
    require(gap<.002 and cosine>.99999,"End root does not match MSB")
    require(butt(decoded[37]).z>base.z-.02 and butt(decoded[38]).z<base.z,"Staff impact timing")
    error=np.linalg.norm(surface.at(end)-surface.at(idle),axis=1)
    print("Final MSB gap",gap,"yaw",boss.rotate.y,"idle vertex error median/max",np.median(error),error.max())
    require(error.max()<.05,"Idle pose mismatch")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--in",dest="src",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    from settings import WORK, REMO
    require(args.out.resolve().is_relative_to(WORK.resolve()) and args.out.name==REMO.name
            and not args.out.exists(),"Use an empty scene destination in the task folder")
    build(args.src,args.out)

