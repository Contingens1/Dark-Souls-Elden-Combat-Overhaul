"""Blender background audit of both saved camera paths at the nine fracture sites."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from scene import *
from settings import PACK,WORK,REMO
src=PACK/"umiarkowany/files"
msb=v.MSB.from_path(src/MSB)
boss=msb.find_entry_by_entity_id(1410400,allow_multiple=False)
base=v.to_blender(boss.translate)
arena=[p for p in msb.objects if p.name in OBJECTS]
trees=env(msb,arena,base,{18})
plan_splits(arena,base)
saved=v.RemoBND.from_path(src/REMO)
saved.load_remo_parts_from_msb(msb)
old=v.RemoBND.from_path(WORK/"poc_mod_v3_s20/files"/REMO)
rig=DummyPose(v.open_actor(src,BOSS)[2])
frames=v.actor_frames(saved,BOSS,CUTS[-1])
def margin(c,i,pt):
    frame=c.sibcam.full_camera_animation[i]
    pos=v.to_blender(frame.position)
    rot=v.to_blender(frame.rotation).to_quaternion()
    return camera_margin(pos,rot,c.sibcam.fov_keyframes[i].fov,np.array([pt]))
for b in (old,saved):
    c=b.cuts[-1]
    margins=[]
    for idx,(_,names) in BREAKS.items():
        for name in names:
            hit,pt=SITES[name]
            series=[margin(c,i,pt) for i in range(hit,hit+9)]
            margins.append(series)
            print("Site",name,hit,round(series[0],3),sum(x>0 for x in series))
    print("Locations in frame at impact and for nine samples",sum(x[0]>0 for x in margins),sum(min(x)>0 for x in margins))
    print("Camera travel from impact",sum((v.to_blender(q.position)-v.to_blender(p.position)).length for p,q in zip(c.sibcam.full_camera_animation[38:],c.sibcam.full_camera_animation[39:])))
for idx in (FRONT,*COALS):
    points=[rig.world(frames[i],rig.unique(idx))[0] for i in range(84,109)]
    drift=max((pt-points[0]).length for pt in points)
    print("Afterglow",idx,round(drift,3),round(margin(c,85,points[1]),3))
    require(drift<.15 and margin(c,85,points[1])>0,"Coal drift")
