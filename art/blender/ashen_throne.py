"""Yagluth • three crowns. Run in Blender 5.3, with -- --quick for proofs."""
import json
import sys
from math import cos, sin, pi, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import first_hunt as F
import old_growth as E
from first_hunt import B, pipe
from first_hunt_fit import DUMPS
from old_growth import cabochon, crystal, polar
from old_growth_check import check_contact
import verify_vmesh

OUT=HERE.parent/"concepts"/"yagluth"/"ashen_throne"
QUICK="--quick" in sys.argv
ROOT=HERE.parents[1]/"dist"/"AshenThrone" if QUICK else OUT
TAU=2*pi
ART="yagluth_crown"
ASH, OCHRE, HORN, SOOT, ALLOY, EDGE, IRON, BLACK, FIRE, COAL, GLASS, FROST, LINING, VELVET, BONE, TIP=range(16)
PALETTES={
    "A":"58403b 9d5230 e69d55 301c1a b55d2a ffbe53 51505b 272633 "
        "ff9428 dc310a a13114 ef6625 321e22 7e3623 e8c390 ffd97a",
    "B":"6d4932 b58143 cca167 332221 b57835 f8c65d 77503a 291f25 "
        "ff3820 b41113 6d181c c63223 481820 8c2430 d9bd86 ffeabd",
    "C":"47385a 7872ac c1b0ff 24182e 6a799a d6e3ef 37415e 15182e "
        "62ffee 5160fa 482e90 9981ef 1e1c39 563876 a4dcec e1ffff",
}


def point(a,z,r=0,u=0):
    # Millimetres in the helmet socket. The front of the head faces -Y.
    return Vector(((111+r)*sin(a)+u*cos(a),8-(130+r)*cos(a)+u*sin(a),z))


def band(rows,tiles):
    # A rolled, hollow ellipse. Each row is (height, radial offset, front dip).
    loops=[[point(a,z-dip*max(0,cos(a))**5,r) for a in (TAU*i/24 for i in range(24))]
           for z,r,dip in rows]
    ids=[F.m.row(loop) for loop in loops]
    for a,b,t in zip(ids,ids[1:]+ids[:1],tiles,strict=True):
        F.m.join(a,b,t)


def plate(a,levels,tiles):
    # Faceted spear or petal. The midrib stands proud of both cutting edges.
    def cross(z,r,w,d,shift):
        return [point(a,z,r+v*d,shift+t*w) for t,v in
                [(0,1),(1,0),(.63,-.85),(-.63,-.85),(-1,0)]]
    F.m.loft([cross(*row) for row in levels],tiles)


def stud(a,z,r,w,t=EDGE):
    cabochon(point(a,z,r),w,w,w*.6,t,a,6)


def coalheart():
    band([(60,-10,10),(56,-1,11),(59,5,10),(67,6,10),(71,2,10),
          (99,1,5),(102,5,5),(109,4,6),(113,-2,6),(108,-13,5)],
         [BLACK,ALLOY,EDGE,IRON,BLACK,IRON,ALLOY,EDGE,IRON,LINING])
    # Each basalt tooth has an irregular broken tip, outlined in heated iron.
    for j in range(-5,7):
        a=j*pi/6
        h=[145,79,103,58,74,46,79][abs(j)]
        lean=[0,12,-5,7,10,-4,0][abs(j)]*(1 if j>0 else -1)
        w=34 if j==0 else 26
        def tooth(t,u,r):
            return point(a,96+h*t,5+t*19+r,u+lean*t)
        plate(a,[(87,1,w*.72,11,0),(112,6,w,14,0),
                 (96+h*.62,16,w*.67,10,lean*.4),(96+h*.87,21,w*.39,6,lean-w*.18),
                 (96+h,24,1,1,lean+2)],[ALLOY,BLACK,IRON,BLACK])
        pipe([tooth(.1,-w*.94,1),tooth(.62,-w*.65,0),tooth(.87,-w*.54,0),
              tooth(1,1,0)],[5,3,2,1],[ALLOY,ALLOY,EDGE],5)
        if j%2==0:
            pipe([tooth(.08,5,13),tooth(.36,-6,13),tooth(.52,6,12),
                  tooth(.72,-3,9),tooth(.93,1,3)],[4.5,4,3,2,1],[COAL,FIRE,COAL,FIRE],5)
            pipe([tooth(.36,-6,13),tooth(.44,-14,7),tooth(.59,-17,2)],[3,2,1],FIRE,4)
        if j!=0:
            cabochon(point(a,85,5),16,22,8,ALLOY,a)
            cabochon(point(a,85,11),11,16,6,BLACK,a)
            cabochon(point(a,85,16),5,10,3,FIRE,a)
        m=a+pi/12
        stud(m,83,3,6)
        plate(m,[(101,0,13,6,0),(118,2,11,6,0),(134+6*(j%2),5,1,1,0)],[ALLOY,EDGE])
    # A V of hammered copper frames the coal at the centre.
    for s in (-1,1):
        pipe([(0,-136,40),(s*27,-135,69),(s*45,-122,108),(s*46,-120,142)],
             [8,10,8,1],[EDGE,ALLOY,EDGE],5)
        pipe([(s*5,-141,127),(s*28,-139,146),(s*37,-132,183)],
             [9,8,1],[ALLOY,EDGE],5)
    cabochon((0,-139,91),38,59,14,BLACK)
    cabochon((0,-150,91),31,47,11,EDGE)
    cabochon((0,-159,91),25,39,10,GLASS)
    cabochon((0,-165,91),19,32,12,COAL)
    cabochon((0,-174,92),10,24,6,FIRE)


def bonefather():
    band([(62,-10,9),(56,1,9),(62,7,9),(69,7,9),(72,2,8),(98,2,8),
          (102,7,7),(111,7,7),(116,-2,6),(112,-13,5)],
         [IRON,ALLOY,EDGE,ALLOY,VELVET,ALLOY,EDGE,ALLOY,IRON,LINING])
    for j in range(14):
        a=TAU*j/14
        if j!=0:
            cabochon(point(a,84,4),16,19,7,ALLOY,a)
            cabochon(point(a,84,10),10,12,5,EDGE,a)
            cabochon(point(a,84,14),6,7,4,GLASS if j%2 else FIRE,a)
        stud(a+pi/14,85,2,5)
        if j not in (3,4,10,11):
            h=35 if j%2 else 53
            pipe([point(a,105,-1),point(a,116,0),point(a,116+h*.56,4),
                  point(a,116+h,1)],[16,14,9,1],[ALLOY,BONE,TIP],7)
    for s in (-1,1):
        # Thick trophy horns curl back inwards. Gilt ferrules follow the curve.
        path=[(s*98,-23,86),(s*133,-27,88),(s*173,-23,111),(s*205,-9,152),
              (s*210,7,194),(s*197,24,234),(s*162,44,270),(s*138,51,281)]
        pipe(path,[38,42,38,31,23,15,7,1],[IRON,OCHRE,HORN,BONE,BONE,TIP,TIP],9)
        for i,rad in [(0,44),(1,43),(3,31)]:
            p,q=Vector(path[i]),Vector(path[i+1])
            pipe([p.lerp(q,t) for t in (.08,.15,.47,.54)],
                 [rad-1,rad+1,rad,rad-2],[EDGE,ALLOY if i!=1 else VELVET,EDGE],9)
        cabochon((s*133,-67,90),27,27,12,ALLOY,0,8)
        crystal((s*133,-76,90),19,21,7)
        pipe([(s*74,-91,105),(s*85,-111,144),(s*78,-96,192)],
             [19,11,1],[HORN,TIP],6)
        pipe([(s*19,-124,118),(s*45,-129,135),(s*55,-114,168),(s*50,-91,198)],
             [14,12,8,1],[ALLOY,BONE,TIP],6)
    # A small animal skull rests on the band, above the player's brow.
    cabochon((0,-129,112),49,51,19,IRON,0,8)
    cabochon((0,-141,111),42,44,21,BONE,0,8)
    cabochon((0,-151,85),27,31,16,HORN,0,6)
    for s in (-1,1):
        cabochon((s*20,-155,104),17,15,8,BLACK,0,6)
        cabochon((s*20,-162,104),9,7,5,FIRE)
        pipe([(s*3,-163,109),(s*22,-155,123),(s*38,-148,129)],
             [7,9,2],TIP)
        pipe([(s*22,-151,84),(s*22,-157,67),(s*17,-152,41)],
             [9,7,1],[BONE,TIP],6)
        for i in (5,12):
            pipe([(s*i,-160,76),(s*i,-162,56+i*.35)],[5,3.5],TIP,5)
    cabochon((0,-167,85),7,11,4,SOOT)
    cabochon((0,-160,136),7,11,5,ALLOY)


def veilfire():
    band([(78,-11,16),(71,1,16),(77,6,16),(82,6,16),(85,2,16),
          (100,2,11),(105,5,11),(111,1,11),(109,-13,10)],
         [IRON,ALLOY,EDGE,ALLOY,BLACK,GLASS,ALLOY,EDGE,LINING])
    # Braided silver threads cross at amethysts around the sides and back.
    for j in range(12):
        a=j*pi/6
        for s in (-1,1):
            pts=[]
            for k in range(7):
                t=a+k*pi/36
                pts.append(point(t,93-13*max(0,cos(t))**5+s*12*sin(k*pi/6),5))
            pipe(pts,3.1,EDGE if s==1 else COAL,5)
        cabochon(point(a,93-13*max(0,cos(a))**5,8),9,17,6,ALLOY,a)
        cabochon(point(a,93-13*max(0,cos(a))**5,12),5,11,4,FIRE,a)
        if 3<=j<=9:
            h=66 if j%2 else 42
            plate(a,[(99,-1,12,9,0),(120,3,18,8,0),(106+h,8,1,1,0)],[IRON,GLASS])
            pipe([point(a,113,10),point(a,123,12),point(a,101+h,10)],[5,4,1],COAL,5)
    for s in (-1,1):
        # Three swept vanes at the temples. Their outer ridges catch the sky.
        for i in range(3):
            a=s*(.53+i*.35)
            h=127-25*i
            plate(a,[(86,0,16,8,0),(114,5,23,15,5*s),(114+h*.32,19,21,13,24*s),
                     (114+h*.68,31,14,9,46*s),(114+h,39,1,1,60*s)],
                  [IRON,GLASS,FROST,EDGE])
            pipe([point(a,97,12),point(a,119,20,6*s),point(a,114+h*.32,32,24*s),
                  point(a,114+h*.68,40,46*s),point(a,114+h,39,60*s)],
                 [6,5,4,3,1],[ALLOY,EDGE,EDGE,TIP],5)
            pipe([point(a,93,8),point(a,132,20,32*s),point(a,132+h*.47,27,58*s)],
                 [9,7,1],[ALLOY,FIRE],5)
        # A hollow pointed arch holds the spirit above the circlet.
        pipe([(0,-134,46),(s*33,-132,82),(s*48,-120,144),
              (s*30,-118,184),(0,-105,207)],[8,12,11,7,4],[EDGE,IRON,ALLOY,EDGE],6)
        pipe([(s*26,-132,66),(s*63,-119,94),(s*97,-85,137),(s*135,-57,180)],
             [6,9,7,1],[EDGE,ALLOY,EDGE],6)
        pipe([point(s*1.27,91,3),point(s*1.27,68,10),point(s*1.27,38,9)],
             [12,10,2],[ALLOY,EDGE],5)
        cabochon(point(s*1.27,55,15),8,19,6,FIRE,s*1.27)
    # A twisted, three-sided flame with a blue edge and mint core.
    pipe([(0,-124,86),(-7,-123,120),(2,-126,139),(10,-124,162),(3,-117,183)],
         [7,22,16,8,1],[GLASS,COAL,COAL,FIRE],5)
    pipe([(-4,-141,102),(-6,-144,124),(4,-141,140),(7,-133,156)],
         [3,11,6,1],FIRE,5)
    cabochon((0,-138,79),26,41,12,ALLOY)
    cabochon((0,-146,79),21,32,10,EDGE)
    cabochon((0,-155,79),16,26,8,GLASS)
    cabochon((0,-161,79),9,20,7,FIRE)


OPTIONS={"A":coalheart,"B":bonefather,"C":veilfire}


def reference(index):
    suffix="_1" if index else ""
    vertices,faces=[],[]
    for line in (DUMPS/f"player_head_in_helmet_space{suffix}.obj").read_text().splitlines():
        if line.startswith("v "):
            x,y,z=map(float,line.split()[1:4])
            vertices.append((x,-z,y))
        if line.startswith("f "):
            faces.append([int(c.split("/")[0])-1 for c in line.split()[1:]])
    mesh=bpy.data.meshes.new("Fit reference")
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    # The local OBJ export mirrors x. Orient the closed faces for the studio.
    if sum(p.center.dot(p.normal)*p.area for p in mesh.polygons)<0:
        mesh.flip_normals()
    clay=B.MaterialBuilder("Graphite")
    clay.set("Emission Color",(0,0,0))
    clay.set("Base Color",(.127,.117,.132))
    clay.set("Roughness",.74)
    mesh.materials.append(clay.mat)
    return B.link(bpy.data.objects.new("Reference",mesh))


def worn(root,scene):
    # Load local fit references only after saving the crowns.
    heads=[reference(i) for i in range(2)]
    for key in OPTIONS:
        ob=bpy.data.objects[key+" • "+ART]
        ob.location=(0,0,0)
        for name,az,el,idx in [("worn",-16,5,0),("alternate",31,7,1),("back",148,12,0)]:
            if QUICK and name=="back":
                continue
            B.hide_all_but([ob,heads[idx]])
            camera=scene.camera
            rot=Matrix.Rotation(radians(az),3,"Z")@Matrix.Rotation(radians(90-el),3,"X")
            camera.rotation_euler=rot.to_euler()
            camera.location=Vector((0,0,.071))+rot@Vector((0,0,4))
            camera.data.ortho_scale=.487
            scene.render.filepath=str(root/key/"renders"/(name+".png"))
            bpy.ops.render.render(write_still=True)


def build_crown(key,folder,production=False):
    idx=list(OPTIONS).index(key)
    make=OPTIONS[key]
    quick=QUICK and not production
    for sub in ("meshes","icons","textures","renders"):
        (folder/sub).mkdir(parents=True,exist_ok=True)
    F.m=F.Model()
    make()
    E.style=key
    E.COLORS[key]=PALETTES[key]
    mat=E.texture(folder/"textures"/ART,600+idx)
    mat.node_tree.nodes["EmissionStrength"].outputs[0].default_value=2.15
    for node in mat.node_tree.nodes:
        if node.type=="BSDF_PRINCIPLED":
            node.inputs["Roughness"].default_value=.42
            node.inputs["Metallic"].default_value=.18
    ob=F.m.object(key+" • "+ART,mat,B.collection(key+" / "+make.__name__.title()),302)
    B.refresh()
    if not production or all((DUMPS/f"player_head_in_helmet_space{s}.obj").is_file() for s in ("","_1")):
        F.check_head(ob,DUMPS)
    check_contact(ob.data)
    shot=folder/"renders"/(ART+".png")
    E.shot(ob,shot,-24,20,0,440 if quick else 1000,3 if quick else 24)
    image=bpy.data.images.load(str(shot))
    image.scale(128,128)
    icon=folder/"icons"/shot.name
    B.save_png(image,str(icon))
    bpy.data.images.remove(image)
    img=bpy.data.images.load(str(icon))
    alpha=np.array(img.pixels[:]).reshape(128,128,4)[:,:,3]
    assert alpha.max()==1 and max(alpha[[0,-1]].max(),alpha[:,[0,-1]].max())==0
    bpy.data.images.remove(img)
    path=folder/"meshes"/(ART+".vmesh")
    stats=B.export_vmesh(ob,str(path))
    assert verify_vmesh.check(path)
    pos,normals,uv,tan,subs=B.read_vmesh(path)
    assert all(np.isfinite(arr).all() for arr in (pos,normals,uv,tan))
    return ob,stats


def main():
    scene=E.studio()
    report={}
    for idx,key in enumerate(OPTIONS):
        ob,report_entry=build_crown(key,ROOT/key)
        report[ob.name]=report_entry
        ob.location.x=(idx-1)*.52
    (ROOT/"meshes.json").write_text(json.dumps(report,indent=2)+"\n")
    for ob in scene.objects:
        ob.hide_render=False
        if ob.type in ("LIGHT","CAMERA"):
            ob.hide_set(True)
    scene.camera.location=(0,-4,.15)
    scene.camera.rotation_euler=(pi/2,0,0)
    scene.camera.data.ortho_scale=1.6
    scene.render.filepath="//overview.png"
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            v=area.spaces.active
            v.shading.color_type="TEXTURE"
            v.overlay.show_overlays=False
            v.region_3d.view_rotation=Matrix.Rotation(pi/2,3,"X").to_quaternion()
            v.region_3d.view_location=(0,0,.14)
            v.region_3d.view_distance=1.38
            v.region_3d.view_perspective="ORTHO"
    if not QUICK:
        bpy.context.preferences.filepaths.save_version=0
        bpy.context.preferences.filepaths.file_preview_type="NONE"
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"Ashen Throne.blend"),compress=True)
    worn(ROOT,scene)


if __name__=="__main__":
    main()
