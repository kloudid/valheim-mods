"""Original Fader Emerald Flame Staff options. Run in Blender with -- --quick for proofs."""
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

OUT = HERE.parent / "concepts" / "fader" / "cinder_court"
WOOD, ROOT, EMERALD, DARK, METAL, EDGE, PATINA, BLACK, FIRE, GLOW, SHELL, RIDGE, HIDE, WRAP, BONE, TIP = range(16)
PALETTES = {
    "A": "291d1d 542d22 17df61 28191e 985329 f5b161 60392c 150f16 "
         "83ff62 0db645 33212b 833426 261419 763323 c89f71 ffedc0",
    "B": "2f2026 65382c 91522c 2b1921 b47529 fbd576 67362a 1b161e "
         "adff54 0aba49 641b24 bc3921 371522 962824 855034 ffc16a",
    "C": "15252c 284b51 48746a 19202e 77918a d3ede1 3b5362 101523 "
         "7fffad 0fb761 123d40 208569 131c26 285057 18695b 85d398",
}


def haft(key):
    lathe([(-854,22),(-732,24),(-560,20),(-386,21),(-187,20),(0,18),(190,20),
           (365,24),(510,28),(650,35),(732,24)],WOOD)
    for z in range(-148,149,27):
        F.m.loft([[(r*cos(t),r*sin(t),z+h+9*cos(t)) for t in (j*pi/5 for j in range(10))]
                  for r,h in [(18,-17),(22,-12),(22,11),(18,16)]],[HIDE,WRAP,HIDE])
    for z in [-722,-494,-170,170,385,530,604]:
        collar(z,26 if z<300 else 26+(z-300)*.045,22)
    for z in [-696,192,553]:
        collar(z,24 if z<300 else 37,12,GLOW)
    lathe([(-900,1),(-838,35),(-792,39),(-740,25)],[TIP,SHELL,METAL],8)
    collar(-789,39,15)
    for f,a in [(-1,0),(1,pi)]:
        cabochon((0,34*f,-822),14,31,9,GLOW,a)
        for z in [420,466,512]:
            cabochon((0,25*f,z),13,25,9,RIDGE,a)
    for s in [-1,1]:
        if key=="A":
            pipe([(s*18,0,-762),(s*46,0,-718),(s*40,0,-647)],[20,12,1],[BONE,TIP])
        elif key=="B":
            cabochon((s*26,0,-812),28,77,19,METAL,s*pi/2)
        else:
            E.blade((s*12,0,-807),(s*48,0,170),19,SHELL,rib=EDGE)
    # Twisted metal inlay spirals up the lower shaft.
    for i in range(2):
        pipe([((21+j*.09)*cos(t), (21+j*.09)*sin(t),-685+12*j)
              for j in range(16) for t in [i*pi+j*.48]],4,METAL,5)


def flame():
    # The flame core and tips have their own tile, independent of the skull's eyes.
    pipe([(0,0,802),(0,0,895),(14,0,949),(-16,0,1024),(23,0,1129)],
         [38,81,64,38,1],[GLOW,GLOW,GLOW,EMERALD],8)
    for f in [-1,1]:
        pipe([(0,37*f,834),(-7,69*f,905),(12,58*f,963),(-10,43*f,1028)],
             [9,45,22,1],EMERALD,6)
        pipe([(22*f,0,826),(78*f,0,891),(97*f,0,949),(66*f,0,1030+30*f)],
             [36,33,18,1],[GLOW,GLOW,EMERALD],6)


def cindermaw():
    flame()
    # A dragon skull beneath the raised horns. Hollow sockets and inset eyes
    # are repeated on the reverse so they read from the over-shoulder camera.
    lathe([(592,24),(651,56),(732,95),(799,98),(833,63)],[SHELL,ROOT,BONE,BONE],8)
    for s in [-1,1]:
        pipe([(s*x,0,z) for x,z in [(48,765),(116,813),(161,886),(177,979),(154,1082)]],
             [51,42,33,18,1],[SHELL,RIDGE,SHELL,TIP],7)
        pipe([(s*99,0,819),(s*148,0,835),(s*201,0,899)],
             [27,19,1],[METAL,BONE],6)
        for i in range(3):
            E.blade((s*(35+i*12),0,682+i*41),(s*(65+i*6),0,-116),32,SHELL,rib=RIDGE)
    for f,a in [(-1,0),(1,pi)]:
        cabochon((0,77*f,725),61,101,41,BONE,a,6)
        cabochon((0,111*f,683),48,35,18,TIP,a,6)
        for s in [-1,1]:
            cabochon((s*20,125*f,686),10,14,6,DARK,a,6)
            cabochon((s*52,83*f,754),36,37,23,BLACK,a,6)
            cabochon((s*51,104*f,751),16,12,8,FIRE,a)
            pipe([(s*10,95*f,757),(s*48,104*f,789),(s*119,56*f,824)],
                 [13,20,1],[TIP,BONE],6)
            pipe([(s*36,101*f,690),(s*39,110*f,648),(s*28,112*f,607)],
                 [15,11,1],TIP,5)
        cabochon((0,94*f,804),22,44,14,METAL,a)
        cabochon((0,106*f,805),11,26,6,GLOW,a)


def pyrewheel():
    # A forged solar wheel around an emerald cut to a point at each end.
    lathe([(573,33),(665,51),(734,72),(787,40),(867,15)],
          [METAL,SHELL,EDGE,METAL],8)
    lathe([(787,3),(867,71),(923,88),(971,65),(1050,2)],
          [GLOW,GLOW,GLOW,FIRE],8)
    for f,a in [(-1,0),(1,pi)]:
        cabochon((0,77*f,916),33,77,16,FIRE,a)
        cabochon((0,55*f,728),37,52,18,METAL,a)
        cabochon((0,69*f,728),23,34,10,GLOW,a)
    for rad,w,col in [(167,28,METAL),(142,8,EDGE),(188,8,EDGE)]:
        pipe([(rad*sin(k*pi/8),0,910+rad*cos(k*pi/8)) for k in range(17)],w,col,8)
    for i in range(12):
        t=i*pi/6
        def p(r,y=0):
            return (r*sin(t),y,910+r*cos(t))
        if i%3==0:
            pipe([p(124),p(170),p(226)],[2,37,1],[BLACK,RIDGE],6)
        for f,a in [(-1,0),(1,pi)]:
            cabochon(p(165,f*24),19,24,9,DARK,a)
            cabochon(p(165,f*31),9,13,6,GLOW,a)
    for s in [-1,1]:
        pipe([(s*19,0,616),(s*80,0,694),(s*150,0,739),(s*189,0,826)],
             [23,27,19,1],[DARK,RIDGE,EDGE],7)


def wyrmspire():
    # Two opposing sweeps of cold metal and jade wrap around the flame.
    # Long off-axis facets, with the fire running up the central seam.
    pipe([(0,0,783),(-18,0,896),(21,0,1015),(-6,0,1132)],
         [40,78,48,1],[SHELL,GLOW,GLOW],6)
    for f in [-1,1]:
        pipe([(0,45*f,833),(-14,71*f,903),(21,46*f,1015),(-6,0,1132)],
             [8,30,15,1],FIRE,5)
        pipe([(0,0,800),(73*f,0,911),(91*f,0,1043)],
             [31,32,1],[GLOW,TIP],5)
    lathe([(563,27),(630,52),(749,67),(820,56),(852,24)],[SHELL,PATINA,SHELL,METAL])
    for s in [-1,1]:
        for i in range(3):
            h=i*64
            pipe([(s*x,-s*y,z+h) for x,y,z in [(-30,26,602),(19,53,670),
                  (89,47,744),(142,16,817),(198-21*i,-12,887+48*i)]],
                 [17,44,36,20,1],[PATINA,SHELL,RIDGE,TIP],6)
            pipe([(s*x,-s*y,z+h) for x,y,z in [(10,89,662),(88,79,742),
                  (144,31,819),(198-21*i,-12,887+48*i)]],
                 [6,9,5,1],EDGE,5)
        pipe([(s*33,0,759),(s*99,0,863),(s*122,0,995),(s*79,0,1107)],
             [38,32,21,1],[SHELL,METAL,EDGE],6)
    for f,a in [(-1,0),(1,pi)]:
        crystal((0,78*f,713),39,90,20,a)


OPTIONS = {"A": cindermaw, "B": pyrewheel, "C": wyrmspire}


def build_staff(key,folder,quick=False,previews=True):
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
    mat=E.texture(folder/"textures"/"emerald_flame_staff",614+idx,
                  extra_glow={EMERALD:.84} if key=="A" else None)
    mat.node_tree.nodes["EmissionStrength"].outputs[0].default_value=2.75
    ob=F.m.object(key+" • emerald_flame_staff",mat,B.collection(key+"  /  "+make.__name__.title()),151)
    B.refresh()
    az=[-18,-14,-19][idx]
    if previews:
        E.shot(ob,folder/"renders"/"emerald_flame_staff.png",az,4,0,550 if quick else 1440,3 if quick else 18)
        scene.camera.data.ortho_scale=.80
        scene.camera.location=Vector((0,0,.78))+scene.camera.rotation_euler.to_matrix()@Vector((0,0,4))
        scene.render.resolution_x=scene.render.resolution_y=420 if quick else 960
        scene.render.filepath=str(folder/"renders"/"detail.png")
        bpy.ops.render.render(write_still=True)
    diag=folder/"renders"/"diagonal.png"
    E.shot(ob,diag,az,6,45,256 if quick else 512,3 if quick else 16)
    img=bpy.data.images.load(str(diag))
    img.scale(128,128)
    B.save_png(img,str(folder/"icons"/"emerald_flame_staff.png"))
    bpy.data.images.remove(img)
    icon=bpy.data.images.load(str(folder/"icons"/"emerald_flame_staff.png"))
    alpha=np.array(icon.pixels[:]).reshape(128,128,4)[:,:,3]
    assert alpha.max()==1 and alpha[[0,-1]].max()==alpha[:,[0,-1]].max()==0
    bpy.data.images.remove(icon)
    # Match the game grip at the origin and the flame socket at Unity +0.91 m.
    ob.rotation_euler.x=pi/2
    B.refresh()
    dest=folder/"meshes"/"emerald_flame_staff.vmesh"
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
    assert abs(lo[2]+.90)<.001 and 1.09<hi[2]<1.16
    ob.rotation_euler.x=0
    check_contact(ob.data)
    return ob,stats


def build():
    scene=E.studio()
    quick="--quick" in sys.argv
    root=HERE.parents[1]/"dist"/"StaffProof" if quick else OUT
    report={}
    for idx,key in enumerate(OPTIONS):
        ob,stats=build_staff(key,root/key,quick)
        report[ob.name]=stats
        ob.location.x=(idx-1)*.55
    (root/"meshes.json").write_text(json.dumps(report,indent=2)+"\n")
    if not quick:
        save_scene(scene,root/"Cinder Court.blend")
    return root,report


def save_scene(scene,path):
    for ob in scene.objects:
        ob.hide_render=False
        if ob.type in {"LIGHT","CAMERA"}:
            ob.hide_set(True)
    scene.camera.location=(0,-5,.115)
    scene.camera.rotation_euler=(pi/2,0,0)
    scene.camera.data.ortho_scale=2.35
    scene.render.filepath="//overview.png"
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.shading.color_type="TEXTURE"
            space.overlay.show_overlays=False
            space.region_3d.view_rotation=Matrix.Rotation(pi/2,3,"X").to_quaternion()
            space.region_3d.view_location=(0,0,.115)
            space.region_3d.view_distance=2.4
            space.region_3d.view_perspective="ORTHO"
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


if __name__=="__main__":
    build()
