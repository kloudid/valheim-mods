"""Original Queen Poison Fang options. Run in Blender with -- --quick for proofs."""
import json
import sys
from pathlib import Path
from math import pi, sin, cos

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import first_hunt as F
import old_growth as E
from first_hunt import pipe
from old_growth import B, collar, lathe, cabochon, crystal
from old_growth_check import check_contact
import verify_vmesh

OUT = HERE.parent / "concepts" / "queen" / "hive"
WOOD, ROOT, GRAIN, DARK, METAL, EDGE, PATINA, BLACK, FIRE, GLOW, SHELL, RIDGE, HIDE, WRAP, BONE, TIP = range(16)
PALETTES = {
    "A": "35283d 51405d 79607a 241b2e 665874 c6abc4 463852 15131d "
         "c1ff55 62bd22 412453 914a89 26182a 683651 d6b589 fff2c9",
    "B": "352123 583434 945849 311c25 ae5b29 ffd27c 6d4035 23191d "
         "e2ff67 8aac20 873328 e26932 312125 794031 ce8b51 ffe199",
    "C": "18323b 265560 52847f 192033 689199 e0ffec 374660 121828 "
         "8dffdb 13b593 35285b 8762ab 192634 364970 136b60 8cf7c4",
}


def haft(key):
    lathe([(-1325,22),(-1110,18),(-910,17),(-660,18),(-420,19),(-220,18),
           (0,18),(220,19),(390,22),(480,25)],WOOD)
    # Diagonally cut leather strips, with no metal over the palm.
    for z in range(-180,181,30):
        F.m.loft([[(r*cos(a),r*sin(a),z+h+10*cos(a)) for a in (j*pi/5 for j in range(10))]
                  for r,h in [(17,-19),(21,-13),(21,12),(18,17)]],[HIDE,WRAP,HIDE])
    for z in [-1180,-1090,-395,-205,205,350]:
        collar(z,25,18)
    for z in [-1140,-215,215]:
        lathe([(z-5,21),(z+5,21)],GLOW)
    lathe([(365,33),(375,34)],GLOW)
    lathe([(-1405,1),(-1330,31),(-1290,35),(-1250,24),(-1200,18)],
          [BONE,SHELL,RIDGE,BLACK],8)
    collar(-1255,30,19)
    for s,a in [(-1,0),(1,pi)]:
        cabochon((0,31*s,-1305),13,28,6,GLOW,a)
        if key=="A":
            pipe([(s*13,0,-1286),(s*39,0,-1240),(s*26,0,-1166)],
                 [19,12,1],[SHELL,BONE],6)
        if key=="C":
            point([(-1355,0,4,5),(-1284,s*31,17,14),(-1203,s*55,1,1)],SHELL,EDGE,GLOW)
    if key=="B":
        for z in [-1316,-1262,-1208]:
            point([(z-41,-65,1,1),(z+11,-23,22,16),(z+54,0,12,10)],RIDGE,BONE,SHELL)
    lathe([(300,21),(400,34),(476,37),(515,18)],[DARK,SHELL,BLACK])
    collar(392,38,22)
    collar(422,40,14)


def point(rows,face,edge,spine):
    """Bevels on both faces. Each row gives height, lateral offset, half width and depth."""
    sections=[]
    for z,x,w,d in rows:
        sections.append([(x+w*i,d*j,z) for i,j in
                         [(1,0),(.72,.42),(.11,1),(-.11,1),(-.72,.42),
                          (-1,0),(-.72,-.42),(-.11,-1),(.11,-1),(.72,-.42)]])
    begin=len(F.m.tiles)
    F.m.loft(sections,face)
    for i in range(len(rows)-1):
        for j,tile in enumerate([edge,face,spine,face,edge]*2):
            F.m.tiles[begin+10*i+j]=tile


def widowbite():
    point([(450,0,25,21),(542,0,60,35),(625,0,40,29),(765,0,59,30),
           (870,0,38,23),(1027,0,1,1)],SHELL,BONE,GLOW)
    for s in (-1,1):
        # Hollow jaw silhouette with recurved ivory tips.
        pipe([(s*x,0,z) for x,z in [(7,460),(62,495),(102,558),(117,634),(101,707),(62,775)]],
             [30,38,33,25,16,1],[BLACK,SHELL,RIDGE,BONE,TIP],7)
        for i in range(3):
            z=442+i*51
            E.blade((s*27,0,z),(s*(53+i*9),0,-80),24,SHELL,rib=RIDGE)
        for f,a in [(-1,0),(1,pi)]:
            cabochon((s*73,f*30,535),13,23,8,GLOW,a,6)
    for f,a in [(-1,0),(1,pi)]:
        cabochon((0,31*f,548),57,100,22,BLACK,a,8)
        cabochon((0,48*f,548),39,74,20,GLOW,a,8)
        cabochon((0,65*f,548),13,57,7,FIRE,a)
        for z in [721,766,811]:
            cabochon((0,29*f,z),15,22,7,FIRE,a)


def broodthorn():
    point([(440,0,25,24),(549,4,86,42),(700,23,70,35),(834,39,50,28),
           (940,28,29,16),(1027,0,1,1)],SHELL,TIP,BLACK)
    for i in range(5):
        z=529+i*84
        x=[-43,-45,-27,-9,10][i]
        w=109-i*10
        point([(z-61,x-w,1,1),(z-4,x-w*.50,29,17),(z+40,x,45,27),
               (z+86,x+24,9,9)],RIDGE,BONE,DARK)
        for f,a in [(-1,0),(1,pi)]:
            y=[42,38,34,26,19][i]
            end=[7,16,24,35,35][i]
            pipe([(x-34,15*f,z),(x,28*f,z+27),(end,y*f,z+56)],
                 [1,9,5],GLOW,5)
            cabochon((end,y*f,z+56),11,17,7,FIRE,a,6)
    pipe([(10,0,451),(66,0,481),(97,0,562),(96,0,664),(82,0,751)],
             [24,25,24,16,1],[METAL,RIDGE,SHELL,TIP],6)
    for s in [-1,1]:
        crystal((0,39*s,503),44,66,18,0 if s<0 else pi)
    for z in [453,477]:
        collar(z,46,16,METAL,8)


def mistglass():
    point([(438,0,24,22),(571,0,51,30),(703,0,81,36),(805,0,64,27),
           (927,0,29,16),(1027,0,1,1)],BONE,TIP,FIRE)
    for s in [-1,1]:
        point([(340,s*139,1,1),(477,s*96,25,13),(553,s*62,41,23),
               (642,s*43,30,22),(710,s*17,8,11)],SHELL,EDGE,RIDGE)
        point([(478,s*113,1,1),(610,s*86,21,13),(698,s*62,20,19),
               (790,s*42,4,9)],METAL,EDGE,GLOW)
    for f,a in [(-1,0),(1,pi)]:
        cabochon((0,31*f,554),49,107,21,PATINA,a)
        crystal((0,49*f,554),34,74,11,a)
        for s in [-1,1]:
            pipe([(s*47,18*f,690),(s*29,28*f,762),(0,21*f,863)],
                 [2,6,1],GLOW,4)


OPTIONS = {"A": widowbite, "B": broodthorn, "C": mistglass}


def build_spear(key,folder,quick=False,previews=True):
    scene=bpy.context.scene
    for kind in ("meshes","renders","textures","icons"):
        (folder/kind).mkdir(parents=True,exist_ok=True)
    idx=list(OPTIONS).index(key)
    make=OPTIONS[key]
    F.m=F.Model()
    haft(key)
    make()
    E.style=key
    E.COLORS[key]=PALETTES[key]
    mat=E.texture(folder/"textures"/"poison_fang",351+idx)
    mat.node_tree.nodes["EmissionStrength"].outputs[0].default_value=2.2
    ob=F.m.object(key+" • poison_fang",mat,B.collection(key+"  /  "+make.__name__.title()),151)
    B.refresh()
    az=[-14,-13,-17][idx]
    if previews:
        E.shot(ob,folder/"renders"/"poison_fang.png",az,4,0,550 if quick else 1440,3 if quick else 18)
        scene.camera.data.ortho_scale=.90
        scene.camera.location=Vector((0,0,.63))+scene.camera.rotation_euler.to_matrix()@Vector((0,0,4))
        scene.render.resolution_x=scene.render.resolution_y=420 if quick else 960
        scene.render.filepath=str(folder/"renders"/"detail.png")
        bpy.ops.render.render(write_still=True)
    diag=folder/"renders"/"diagonal.png"
    E.shot(ob,diag,az,6,45,256 if quick else 512,3 if quick else 16)
    img=bpy.data.images.load(str(diag))
    img.scale(128,128)
    B.save_png(img,str(folder/"icons"/"poison_fang.png"))
    bpy.data.images.remove(img)
    icon=bpy.data.images.load(str(folder/"icons"/"poison_fang.png"))
    alpha=np.array(icon.pixels[:]).reshape(128,128,4)[:,:,3]
    assert alpha.max()==1 and alpha[[0,-1]].max()==alpha[:,[0,-1]].max()==0
    bpy.data.images.remove(icon)
    # Match the original spear's grip at the origin and its point along Unity -Z.
    ob.rotation_euler.x=-pi/2
    B.refresh()
    dest=folder/"meshes"/"poison_fang.vmesh"
    stats=B.export_vmesh(ob,str(dest))
    assert verify_vmesh.check(dest)
    pos,normals,uv,tangents,sub=B.read_vmesh(dest)
    assert all(np.isfinite(arr).all() for arr in (pos,normals,uv,tangents))
    # Probe from outside to measure the surface over the overlapping wraps.
    tree=BVHTree.FromPolygons(pos,sub[0],all_triangles=True)
    radii=[.03-tree.ray_cast((.03*cos(a),.03*sin(a),z),(-cos(a),-sin(a),0))[3]
           for z in np.linspace(-.05,.05,15) for a in np.arange(0,2*pi,.2)]
    assert min(radii)>.014 and max(radii)<.024
    lo,hi=stats["bounds"]
    assert abs(lo[2]+1.027)<.001 and abs(hi[2]-1.405)<.001
    ob.rotation_euler.x=0
    check_contact(ob.data)
    return ob,stats


def build():
    scene=E.studio()
    quick="--quick" in sys.argv
    root=HERE.parents[1]/"dist"/"FangProof" if quick else OUT
    report={}
    for idx,key in enumerate(OPTIONS):
        ob,stats=build_spear(key,root/key,quick)
        report[ob.name]=stats
        ob.location.x=(idx-1)*.55
    (root/"meshes.json").write_text(json.dumps(report,indent=2)+"\n")
    if not quick:
        save_scene(scene,root/"Hive.blend")
    return root,report


def save_scene(scene,path):
    for ob in scene.objects:
        ob.hide_render=False
        if ob.type in {"LIGHT","CAMERA"}:
            ob.hide_set(True)
    scene.camera.location=(0,-5,-.189)
    scene.camera.rotation_euler=(pi/2,0,0)
    scene.camera.data.ortho_scale=2.8
    scene.render.filepath="//overview.png"
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.shading.color_type="TEXTURE"
            space.overlay.show_overlays=False
            space.region_3d.view_rotation=Matrix.Rotation(pi/2,3,"X").to_quaternion()
            space.region_3d.view_location=(0,0,-.189)
            space.region_3d.view_distance=2.4
            space.region_3d.view_perspective="ORTHO"
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


if __name__=="__main__":
    build()
