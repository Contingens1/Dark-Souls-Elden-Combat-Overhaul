"""Adapt one real o4840 fracture island to the native s00801 SFX vertex layout."""
import numpy as np
from settings import GAME,require

def splinter(template,Binder,FLVER):
    b=Binder.from_path(GAME/'obj/o4840.objbnd.dcx')
    src=FLVER.from_bytes(next(e.data for e in b.entries if e.name=='o4840_1.flver')).meshes[0]
    buf=src.vertex_arrays[0].array
    mask=buf['bone_indices'][:,0]==8
    faces=src.triangulate_flver2()
    require(not (mask[faces].any(axis=1)^mask[faces].all(axis=1)).any(),"Fracture seam crosses bone")
    tri=(mask.cumsum()-1)[faces[mask[faces].all(axis=1)]].astype(np.uint32)
    island=buf[mask]
    require(len(island)==61 and len(tri)>25,"Recheck o4840 fragment 8")
    f=FLVER.from_bytes(template)
    m=f.meshes[0]
    require(len(f.meshes)==len(m.face_sets)==1,"SFX mesh changed")
    v=np.zeros(len(island),dtype=m.vertex_arrays[0].array.dtype)
    for k in ('position','normal','normal_w'):v[k]=island[k]
    v['color_0']=1
    # Box projection into the existing grit texture. No additional TPF.
    axes=v['position'][:,:2]
    v['uv_0']=.08+.84*(axes-axes.min(0))/np.ptp(axes,axis=0)
    m.vertex_arrays[0].array=v
    fs=m.face_sets[0]
    fs.is_triangle_strip=False
    fs.vertex_indices=tri
    f.refresh_bounding_boxes()
    data=bytes(f)
    mesh=FLVER.from_bytes(data).meshes[0]
    require(np.array_equal(mesh.vertex_arrays[0].array['position'],v['position']) and
            np.array_equal(mesh.triangulate_flver2(),tri),"Splinter round trip")
    print("s30046 wood mesh",len(island),"vertices",len(tri),"triangles")
    return data
