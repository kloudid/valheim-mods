"""Original Bonemass Bone Sword options. Run in Blender with -- --quick for proofs."""
import json
import sys
from pathlib import Path
from math import pi, sin, cos

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import first_hunt as F
import old_growth as E
from first_hunt import pipe
from old_growth import B, collar, lathe, cabochon, crystal
from old_growth_check import check_contact
import verify_vmesh

OUT = HERE.parent / "concepts" / "bonemass" / "restless_dead"
# Reuse the 16-cell atlas layout and the pixel grain of the Elder collection.
UMBRA, MARROW, IVORY, PIT, BRONZE, GOLD, IRON, BLACK, FIRE, GLOW, SCALE, RUST, HIDE, WRAP, BONE, TIP = range(16)
PALETTES = {
    "A": "493a2a 99805a cfb685 302726 936337 e9b86b 4b5959 1f262b "
         "b3ff7c 549543 40553f 817c50 342420 754837 d8c695 fff1c8",
    "B": "52332c 926044 c88f55 321f23 93522f ef9953 595151 281e24 "
         "ffb44b b3401c 59432b 925337 2d2323 963729 c5a273 ffe1a3",
    "C": "443b41 837676 c2b9a5 30263f 54797e c7e1d6 435168 191d33 "
         "7bfff3 20969c 234059 527a83 202335 335263 cbc6b4 fff3d7",
}


def grip(key):
    lathe([(-78,20),(-52,19),(0,17),(58,20),(80,23)],HIDE)
    for i in range(6):
        z=-52+19*i
        r=18+abs(z)*.052
        F.m.loft([[(rad*sin(a),-rad*cos(a),z+h+5*sin(a)) for a in (j*pi/5 for j in range(10))]
                  for h,rad in [(-8,r-3),(-6,r+1),(6,r+1),(8,r-2)]], [HIDE,WRAP,HIDE])
    for z in (-63,60):
        collar(z,24,15)
    # Lobed pommel, hooked tusk or faceted drop.
    if key=="A":
        lathe([(-118,12),(-108,32),(-91,40),(-76,34),(-67,21)],[GOLD,BRONZE,IRON,GOLD])
        for s in (-1,1):
            cabochon((s*34,0,-89),18,16,22,BONE,0,7)
    elif key=="B":
        pipe([(0,0,-67),(0,0,-91),(27,0,-108),(68,0,-105),(89,0,-88)],
             [22,32,23,10,1],[BRONZE,MARROW,BONE,TIP],8)
    else:
        lathe([(-138,1),(-102,28),(-84,24),(-68,20)],[IRON,BRONZE,GOLD],6)
    for s,a in [(-1,0),(1,pi)]:
        crystal((0,s*(36 if key=='A' else 24),-93),13,17,6,a)


def forge(sections, finish):
    """Bevel, face, recessed fuller and raised centre. Mirror the decoration on the reverse."""
    last=None
    for z,x,w,d in sections:
        arc=[(1,0),(.79,.76),(.37,1),(.28,.68),(.09,.72),(0,.91)]
        arc+= [(-u,v) for u,v in arc[-2::-1]]
        arc+= [(u,-v) for u,v in arc[-2:0:-1]]
        row=F.m.row([(x+u*w,v*d,z) for u,v in arc])
        if last is None:
            F.m.face(finish[1],row[::-1])
        else:
            for i,t in enumerate((finish+finish[::-1])*2):
                j=(i+1)%len(row)
                F.m.face(t,[last[i],last[j],row[j],row[i]])
        last=row
    F.m.face(finish[1],last)


def deathmask(z):
    # Flattened nasal bridge and large inset eye sockets.
    for side,a in [(-1,0),(1,pi)]:
        cabochon((0,side*22,z+14),58,62,27,MARROW,a,8)
        cabochon((0,side*36,z+16),48,53,26,BONE,a,8)
        cabochon((0,side*46,z-21),31,25,16,IVORY,a,6)
        for s in (-1,1):
            for x in (6,18):
                pipe([(x*s,side*55,z-26),(x*s,side*54,z-51+x*.45)],[7,4],TIP,5)
            cabochon((s*22,side*56,z+10),16,17,7,BLACK,a,6)
            cabochon((s*21,side*62,z+9),9,7,4,FIRE,a)
            pipe([(s*4,side*60,z+20),(s*27,side*57,z+32),(s*42,side*46,z+32)],
                 [7,9,4],TIP,5)
        cabochon((0,side*62,z-9),7,11,4,PIT,a)


def graveward():
    forge([(72,0,63,18),(173,0,74,19),(243,0,61,17),(490,0,57,17),
           (715,0,51,15),(961,0,43,12),(1075,0,34,9),(1175,0,1,1)],
          [TIP,BONE,MARROW,BLACK,GLOW])
    # Bindrunes struck through the fuller.
    for side in (-1,1):
        for z,d in [(282,17),(382,17),(482,17),(582,16),(682,15),(782,14)]:
            def rune(points):
                pipe([(x,side*d*.95,z+h) for x,h in points],4.7,FIRE,5)
            rune([(0,-34),(0,34)])
            if z in (282,582):
                rune([(-18,23),(0,4),(18,23)])
            elif z in (382,682):
                rune([(-16,0),(0,21),(16,0),(0,-21),(-16,0)])
            else:
                rune([(-16,-10),(0,11),(16,-10)])
    for s in (-1,1):
        pipe([(s*7,0,89),(s*77,0,110),(s*122,0,128),(s*161,0,126),(s*191,0,91)],
             [34,27,24,18,4],[IRON,BRONZE,BONE,TIP],8)
        pipe([(s*65,0,102),(s*91,0,174),(s*88,0,218),(s*76,0,253)],
             [22,16,9,1],[MARROW,BONE,TIP],7)
        for side,a in [(-1,0),(1,pi)]:
            pipe([(s*32,side*24,113),(s*90,side*23,134),(s*131,side*18,146)],
                 [7,6,3],GOLD)
            crystal((s*104,side*23,121),15,16,6,a)
    deathmask(115)


def mirefang():
    # The back of the cleaver curves up like a jaw. The teeth grow in
    # opposing ranks from the blade and the knuckle guard.
    forge([(78,0,48,17),(175,0,56,20),(240,-6,55,20),(395,-18,59,18),
           (570,-21,70,18),(740,-14,85,18),(900,6,96,17),(973,21,104,17),
           (1034,47,89,14),(1112,100,51,9),(1175,163,1,1)],
          [TIP,MARROW,BRONZE,IRON,FIRE])
    for x,z,w in [(-52,269,44),(-69,366,54),(-76,470,66),(-78,583,76),
                   (-83,704,86),(-78,839,96),(-68,968,104)]:
        pipe([(x+12,0,z-20),(x-16,0,z),(x-w*.69,0,z+w*.47),(x-w,0,z+w*1.14)],
             [.43*w,.38*w,.21*w,1],[UMBRA,BONE,TIP],6)
        for side,a in [(-1,0),(1,pi)]:
            cabochon((x+5,side*(.38*w),z),w*.24,w*.24,7,UMBRA,a,7)
            cabochon((x+5,side*(.38*w+4),z),w*.12,w*.12,7,GOLD,a,6)
    for side,a in [(-1,0),(1,pi)]:
        for x,z,w in [(-6,254,53),(-19,436,62),(-21,573,71),(-11,773,86),(10,924,96)]:
            pipe([(x,side*16,z-20),(x+w*.47,side*17,z),(x+w*.64,side*13,z+44),
                  (x+w*.97,side*4,z+76)],[8,6,5,1],FIRE,5)
        for i in range(3):
            pipe([(-54,side*5,150+i*21),(-5,side*21,140+i*21),(54,side*4,130+i*21)],10,WRAP)
    pipe([(-146,0,175),(-117,0,129),(-76,0,94),(0,0,91),(85,0,101),(133,0,89),
          (149,0,22),(125,0,-26),(76,0,-57)],
         [1,17,28,37,28,21,15,9,1],[TIP,BONE,IRON,IRON,MARROW,IVORY,BONE,TIP],8)
    for x,z in [(83,101),(111,95),(136,68)]:
        pipe([(x,0,z),(x-7,0,z-29),(x-24,0,z-48)],[14,9,1],[BONE,TIP])
    for side,a in [(-1,0),(1,pi)]:
        for x in (-78,78):
            cabochon((x,side*21,96),22,20,9,BRONZE,a,6)
            cabochon((x,side*28,96),10,9,5,GOLD,a,6)
        cabochon((0,side*30,105),52,47,19,BRONZE,a,8)
        cabochon((0,side*44,105),41,38,12,BLACK,a,8)
        crystal((0,side*53,105),33,29,8,a)
        cabochon((0,side*66,105),5,14,4,PIT,a)


def wispwake():
    # Two curved ribs surround a floating-looking tongue of spirit fire.
    for s in (-1,1):
        forge([(84,0,35,17),(164,s*37,45,18),(268,s*68,38,15),
               (389,s*76,30,14),(541,s*53,30,14),(666,s*30,32,14),
               (800,s*20,25,11),(993,s*13,15,8),(1175,s*.6,1,1)],
              [TIP,IRON,GOLD,BLACK,GLOW])
        pipe([(s*6,0,95),(s*73,0,82),(s*129,0,66),(s*160,0,75),(s*186,0,112)],
             [30,25,19,13,1],[IRON,BRONZE,BONE,TIP],7)
        for i in range(3):
            x=53+i*30
            z=293-i*43
            pipe([(s*x,0,76),(s*(x+32),0,128),(s*(x+53),0,z-44),(s*(x+45),0,z)],
                 [19-i*2,16-i*2,10-i,1],[MARROW,BONE,TIP],7)
        for side in (-1,1):
            pipe([(s*104,side*16,74),(s*52,side*22,108),(0,side*19,194)],
                 [9,13,4],[GOLD,BONE],6)
            pipe([(s*76,side*19,83),(s*40,side*25,84),(0,side*26,122)],
                 [4,6,3],FIRE,5)
    forge([(104,0,9,10),(220,0,18,15),(300,-4,25,15),(371,8,14,11),
           (433,0,11,9),(499,-11,1,1)],[GLOW,FIRE,FIRE,TIP,FIRE])
    for side,a in [(-1,0),(1,pi)]:
        cabochon((0,side*22,125),44,67,20,BLACK,a)
        crystal((0,side*35,125),36,55,12,a)
        for z,w in [(672,20),(760,13),(826,8)]:
            cabochon((0,side*11,z),w,w*1.65,7,FIRE,a)


OPTIONS = {"A": graveward, "B": mirefang, "C": wispwake}


def build(selected=False):
    scene=E.studio()
    quick="--quick" in sys.argv and not selected
    root=HERE.parents[1]/"dist"/"SwordProof" if quick else OUT
    if selected:
        root=HERE.parents[1]/"dist"/"GravewardArt"
    report={}
    for idx,(key,make) in enumerate(OPTIONS.items()):
        if selected and key!="A":
            continue
        folder=root/key
        for kind in ("meshes","renders","textures","icons"):
            (folder/kind).mkdir(parents=True,exist_ok=True)
        F.m=F.Model()
        grip(key)
        make()
        E.style=key
        E.COLORS[key]=PALETTES[key]
        mat=E.texture(folder/"textures"/"bone_sword",351+idx)
        mat.node_tree.nodes["EmissionStrength"].outputs[0].default_value=2.2
        ob=F.m.object(key+" • bone_sword",mat,B.collection(key+"  /  "+make.__name__.title()),151)
        B.refresh()
        az=[-14,-13,-17][idx]
        E.shot(ob,folder/"renders"/"bone_sword.png",az,5,7,570 if quick else 1280,3 if quick else 24)
        diag=folder/"renders"/"diagonal.png"
        E.shot(ob,diag,az,6,45,256 if quick else 512,3 if quick else 16)
        img=bpy.data.images.load(str(diag))
        img.scale(128,128)
        B.save_png(img,str(folder/"icons"/"bone_sword.png"))
        bpy.data.images.remove(img)
        icon=bpy.data.images.load(str(folder/"icons"/"bone_sword.png"))
        alpha=np.array(icon.pixels[:]).reshape(128,128,4)[:,:,3]
        assert alpha.max()==1 and alpha[[0,-1]].max()==alpha[:,[0,-1]].max()==0
        bpy.data.images.remove(icon)
        # SwordIron's palm is at the origin, and the tip points along Unity +Z.
        ob.rotation_euler.x=pi/2
        B.refresh()
        dest=folder/"meshes"/"bone_sword.vmesh"
        report[ob.name]=B.export_vmesh(ob,str(dest))
        assert verify_vmesh.check(dest)
        pos,normals,uv,tangents,sub=B.read_vmesh(dest)
        assert all(np.isfinite(arr).all() for arr in (pos,normals,uv,tangents))
        # Probe from outside to measure the surface over the overlapping wraps.
        tree=BVHTree.FromPolygons(pos,sub[0],all_triangles=True)
        radii=[.03-tree.ray_cast((.03*cos(a),.03*sin(a),z),(-cos(a),-sin(a),0))[3]
               for z in np.linspace(-.05,.05,15) for a in np.arange(0,2*pi,.2)]
        assert min(radii)>.014 and max(radii)<.024
        lo,hi=report[ob.name]["bounds"]
        assert -.15<lo[2]<-.09 and 1.17<hi[2]<1.18
        ob.rotation_euler.x=0
        ob.location.x=0 if selected else (idx-1)*.49
    for ob in scene.objects:
        ob.hide_render=False
        if ob.type in {"LIGHT","CAMERA"}:
            ob.hide_set(True)
        if ob.type=="MESH":
            check_contact(ob.data)
    scene.camera.location=(0,-5,.52)
    scene.camera.rotation_euler=(pi/2,0,0)
    scene.camera.data.ortho_scale=1.54
    scene.render.filepath="//overview.png"
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.shading.color_type="TEXTURE"
            space.overlay.show_overlays=False
            space.region_3d.view_rotation=Matrix.Rotation(pi/2,3,"X").to_quaternion()
            space.region_3d.view_location=(0,0,.52)
            space.region_3d.view_distance=1.4
            space.region_3d.view_perspective="ORTHO"
    (root/"meshes.json").write_text(json.dumps(report,indent=2)+"\n")
    if not quick:
        bpy.context.preferences.filepaths.save_version=0
        bpy.context.preferences.filepaths.file_preview_type='NONE'
        bpy.ops.wm.save_as_mainfile(filepath=str(root/"Restless Dead.blend"),compress=True)
    return root,report


if __name__=="__main__":
    build()
