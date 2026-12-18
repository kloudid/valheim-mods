"""The Elder • three concept pairs, or --thornheart for the selected game art."""
import json
import sys
from math import cos, sin, pi, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bslib as B
import first_hunt as F
import verify_vmesh
from first_hunt import ring, pipe

OUT = HERE.parent / "concepts" / "elder" / "old_growth"
NAMES = {"A": "Thornheart", "B": "The Warden", "C": "Moonseed"}
TAU = 2*pi
BARK, ROOT, GRAIN, DARK, METAL, EDGE, PATINA, BLACK, SAP, LIME, MOSS, LEAF, GRIP, BIND, BONE, TIP = range(16)
COLORS = {
    "A": "573026 995432 c48549 311e22 985231 f0ad59 65372b 282028 "
         "a7f83c 60952a 415e24 86ad32 452025 903b28 e5c58b fff0b0",
    "B": "493127 845633 b3854d 231b1d b97735 ffd27b 357367 182f32 "
         "56ff8a 1b9452 245742 6db94b 283b36 518275 c2a668 ffeab1",
    "C": "695754 b7a186 f7deaa 342d39 6d91a3 e3effa 326479 182641 "
         "4efde2 168e91 145364 23a99a 182c47 35798e dbc698 fff6d8",
}


THORNHEART = ("423027 815338 a47e52 2a201e 886039 c59859 506054 302f29 "
              "92df58 619932 4b582b 87923d 432924 80432d bba16c e3c892")


def texture(prefix, seed, weathered=False, extra_glow=None):
    """Quantized bark ridges, worn alloy, sap & lichen. One draw per item."""
    colors = THORNHEART if weathered else COLORS[style]
    rgb = np.array([list(bytes.fromhex(c)) for c in colors.split()])/255.
    rng = np.random.default_rng(seed)
    base = np.empty((256,256,3))
    norm = np.empty_like(base)
    glow = np.zeros_like(base)
    y,x = np.indices((64,64))
    def noise(dx,dy):
        return rng.standard_normal((64//dy,64//dx)).repeat(dy,0).repeat(dx,1)
    for i, col in enumerate(rgb):
        r,c = divmod(i,4)
        tile = np.s_[r*64:r*64+64, c*64:c*64+64]
        grain = noise(2,2)*.065+noise(4,4)*.07+noise(8,8)*.06
        if i in (BARK,ROOT,GRAIN,DARK,BONE):
            a = (x+np.rint(2*np.sin(y//2*.26)+np.sin(x*.25+y*.09)).astype(int))%64
            grain += (noise(2,16)*.115 + noise(4,32)*.085)[y,a]
        if i in (METAL,EDGE,PATINA,TIP):
            grain = grain*.6+np.cos((x+2*y)//5*.75)*.10
        if i in (MOSS,LEAF):
            grain += noise(2,4)*.14
        if i in (GRIP,BIND):
            grain += (((x+y)%8)<2)*.15
        if i in (LIME,SAP):
            grain *= .55
            glow[tile] = col*(.95 if i==SAP else .47)
        elif extra_glow and i in extra_glow:
            grain *= .25
            glow[tile] = col*extra_glow[i]
        tint = np.broadcast_to(col,(64,64,3)).copy()
        if weathered:
            # Broad, chipped pixels stay readable at the player's camera distance.
            grain = grain[::2,::2].repeat(2,0).repeat(2,1)
            erosion = noise(4,4)*.45 + noise(8,8)*.6 + noise(16,16)*.36
            if i in (ROOT,BARK,GRAIN):
                tint[erosion>1.12] = rgb[MOSS]
                tint[erosion>1.73] = rgb[LEAF]
                cuts = noise(2,16)[y,a]
                grain[cuts>1.48] -= .34
                grain[cuts<-1.55] += .22
            elif i in (METAL,EDGE):
                tint[erosion>1.03] = rgb[PATINA]
                grain[erosion<-.85] -= .28
            elif i in (LIME,SAP):
                glow[tile] *= np.where(erosion>1.12,.25,.86)[...,None]
        grain = np.rint(grain*9)/9
        base[tile] = tint * (1+grain[...,None])
        dy,dx=np.gradient(grain*.68)
        normal=np.stack((-dx,-dy,np.ones_like(dy)),axis=2)
        norm[tile]=.5+.5*normal/np.linalg.norm(normal,axis=2,keepdims=True)
    maps=[]
    for key,arr in zip(("albedo","normal","emission"),(base,norm,glow)):
        path = str(prefix)+"_"+key+".png"
        im=bpy.data.images.new(prefix.stem+key,256,256,alpha=False,float_buffer=True)
        if key=="normal":
            im.colorspace_settings.name="Non-Color"
        else:
            arr=np.clip(arr,0,1)
            arr=np.where(arr<.04045,arr/12.92,((arr+.055)/1.055)**2.4)
        im.pixels.foreach_set(np.dstack([arr,np.ones((256,256))]).astype('f').ravel())
        B.save_png(im,path)
        bpy.data.images.remove(im)
        im=bpy.data.images.load(path)
        if key=="normal":
            im.colorspace_settings.name="Non-Color"
        im.pack()
        maps.append(im)
    mat=B.textured_material(style+" • "+prefix.name,*maps)
    for node in mat.node_tree.nodes:
        if node.type=="TEX_IMAGE":
            node.interpolation="Closest"
            if node.image==maps[0]:
                mat.node_tree.nodes.active=node
    mat.node_tree.nodes["EmissionStrength"].outputs[0].default_value=1.7 if weathered else 2.9
    return mat


def polar(r,a,z):
    return Vector((r*sin(a),-r*cos(a),z))


def lathe(rows,tiles,n=10,phase=0):
    return F.m.loft([ring(0,0,z,r,r,n,phase=phase) for z,r in rows], tiles)


def collar(z,r,h,metal=METAL,n=10):
    lathe([(z-h/2,r*.87),(z-h*.32,r),(z+h*.32,r),(z+h/2,r*.87)],
          [EDGE,metal,EDGE],n)


def cabochon(center,w,h,d,tile,a=0,n=4):
    center=Vector(center)
    def level(k,v):
        return [center+polar(w*k*cos(t),a+pi/2,h*k*sin(t))+polar(v,a,0)
                for t in (TAU*i/n for i in range(n))]
    F.m.loft([level(.8,-d*.85),level(1,0),level(.48,d*.8),level(.18,d)],
             [BLACK,tile,tile])


def crystal(center,w,h,d,a=0):
    cabochon(center,w,h,d,EDGE,a)
    cabochon(Vector(center)+polar(.66*d,a,0),w*.7,h*.73,d*.87,LIME,a)
    cabochon(Vector(center)+polar(1.25*d,a,0),w*.43,h*.49,d*.54,SAP,a)


def blade(start,delta,width,tile,normal=(0,-1,0),rib=None):
    # Folded pointed leaves or forged flanges with a raised midrib.
    start,delta=Vector(start),Vector(delta)
    side=Vector(normal).cross(delta).normalized()
    up=delta.cross(side).normalized()
    def section(t,r):
        mid=start+delta*t+up*(sin(t*pi)*width*.27)
        return [mid+width*r*k for k in [side,up*.46,-side,-up*.23]]
    rows=F.m.loft([section(0,.12),section(.38,1),section(.68,.79),section(1,.032)],tile)
    if rib is not None:
        pipe([F.m.v[q[1]] for q in rows],[width*.09,width*.105,width*.065,.6],rib,4)


def limb(points,radii,colors,n=7):
    # Alternating strips make the ridges follow each twist in the root.
    begin=len(F.m.tiles)
    pipe(points,radii,colors[0],n)
    for i in range(len(points)-1):
        for k in range(n):
            F.m.tiles[begin+i*n+k]=colors[k%len(colors)]


def haft(weathered=False):
    # Dimensions in mm in hand space. The centre of the leather wrap is
    # close to z=0. End caps keep clear of the palm during a swing.
    lathe([(-90,21),(-65,23),(110,22),(217,24),(390,22),(537,26),(700,39)],
          [DARK,ROOT,DARK,ROOT,ROOT,BARK],10)
    lathe([(-71,23),(134,23)],GRIP,8 if weathered else 10)
    for i in range(9):
        z=-68+i*22
        F.m.loft([ring(0,0,z+t,r,r,8 if weathered else 10,tilt=7) for t,r in [(0,23),(3,25),(19,25),(22,23)]],
                 [DARK,BIND if i%3==1 else GRIP,BIND],False)
    for z in (-70,135):
        collar(z,31,23)
    lathe([(-111,12),(-95,34),(-81,34),(-70,24)],[EDGE,PATINA,METAL],8)
    collar(-91,36,9)
    for a in (0,pi):
        cabochon(polar(33,a,-90),10,13,5,EDGE if weathered else SAP,a)
    collar(163,28,14,PATINA)
    collar(484,32,28)
    for j in range(3):
        a=TAU*j/3
        pts=[polar(22+5*t,a+t*3.8,169+t*343) for t in np.linspace(0,1,7 if weathered else 12)]
        limb(pts,np.linspace(4,12,len(pts)).tolist(),[ROOT,GRAIN,ROOT,BARK],5)
    if weathered:
        # Alternating rawhide lashings over the grain.
        for z in (185,418):
            for i in (-1,1):
                F.m.loft([ring(0,0,z+t,r,r,8,tilt=i*22) for t,r in
                          [(0,18),(1,35+i),(16,35+i),(17,18)]],[GRIP,BIND,GRIP],False)
        return
    if style=="B":
        for z in (182,205,451,465):
            collar(z,31,11,BLACK)
    elif style=="C":
        for z in (190,375,401):
            collar(z,30,12,BLACK)
        for a in (0,pi):
            crystal(polar(27,a,434),18,36,8,a)
    else:
        for z in (190,434):
            for i in range(3):
                # Turn the edges into the shaft, closing the binding around
                # the narrower portion of the handle above the leather grip.
                F.m.loft([ring(0,0,z+i*10+v,r,r,10,tilt=12)
                          for v,r in [(0,20),(0,31),(9,31),(9,20)]],
                         [GRIP,BIND,GRIP],False)


def thorn_mace():
    # Twisted split burl. Large forged thorns puncture two offset whorls.
    lathe([(487,24),(588,40),(638,89),(728,110),(798,86),(833,37)],
          [BARK,DARK,BARK,DARK,ROOT],11)
    for j in range(9):
        a=TAU*j/9
        lines=[(25,398,-1.08),(30,499,-.75),(38,568,-.48),(68,627,-.4),
               (106,680,-.26),(115,740,.04),(92,800,.33),(52,832,.40),(18,840,.75)]
        lines[0]=(23,354+29*(j%4),-1.24)
        p=[polar(r+6*sin(j*2+z),a+t,z) for r,z,t in lines]
        limb(p,[3,10,14,26,36,41,33,24,10],[BARK,ROOT,GRAIN,ROOT,BARK,DARK,ROOT])
        if j%3!=2:
            pipe([polar(r+dr,a+t,z) for (r,z,t),dr in zip(lines[2:8],(13,26,36,40,32,22))],
                 [1,4,7,6,5,1],SAP,5)
    for row in range(2):
        for j in range(5):
            a=(j+.5*row)*TAU/5+.21
            z=671+row*93
            vec=polar(1,a,(-.22 if not row else .55)).normalized()
            pt=polar(110,a,z)
            pipe([pt+vec*t for t in (-25,16,28,36)],[39,42,39,28],[PATINA,METAL,EDGE],8)
            pipe([pt+vec*t+Vector((0,0,b)) for t,b in [(23,0),(56,1),(91,11),(123,32)]],
                 [31,28,15,1],[METAL,BONE,TIP],6)
    pipe([(0,0,810),(0,0,856),(-9,0,892),(-22,0,924)],[49,36,21,1],[METAL,BONE,TIP],7)
    for z,r in [(849,44),(582,60),(605,69)]:
        collar(z,r,21)
    for j in range(8):
        a=j*TAU/8
        blade(polar(38,a,616),polar(58,a,-80+(j%2)*35),22,MOSS,polar(1,a,0),LEAF)


def thorn_roots(weathered=False):
    # Forked root with resin exposed at the break, and a leafy shoot.
    stem=[(-177,0,97),(-132,0,75),(-90,0,46),(-44,0,17),(8,0,-3)]
    limb(stem,[67,75,66,62,46],[ROOT,GRAIN,ROOT,BARK,ROOT,BARK],10)
    normal=Vector((-.67,-.64,.42)).normalized()
    base=Vector(stem[0])
    if weathered:
        # A splintered break with crooked growth rings and a split full of sap.
        u=normal.cross(Vector((0,0,1))).normalized()
        v=normal.cross(u)
        def cut(r,h):
            return [base+normal*(h+sin(i*2.4)*r*.13) +
                    (r*(1+.12*cos(i*3.1)))*(u*cos(i*TAU/11)+v*sin(i*TAU/11))
                    +u*(65-r)*.14 for i in range(11)]
        F.m.loft([cut(r,h) for r,h in [(60,-32),(67,19),(56,22),(42,24),(34,24),(17,25)]],
                 [BARK,GRAIN,BONE,GRAIN,ROOT])
        pipe([base+normal*27+u*x+v*y for x,y in [(-62,-9),(-31,-8),(-10,7),(8,5),(31,24)]],
             [1,5,6,4,1],SAP,4)
        for i in (1,5,7):
            p=cut(57,13)[i]
            pipe([p-normal*19,p,p+normal*(32+i*3)],[16,13,1],[ROOT,GRAIN],5)
    else:
        pipe([base+normal*t for t in (-32,18,22,25,27,30,32,33,34)],
             [57,67,53,46,41,31,26,16,13],[ROOT,BONE,GRAIN,ROOT,BONE,ROOT,SAP,DARK],10)
        pipe([base+normal*t for t in (32,37,42)],[14,12,7],[LIME,SAP],7)
    paths=[[(46,0,32),(89,0,78),(143,0,88),(178,0,65),(205,0,74)],
           [(61,19,3),(126,12,-13),(158,2,-57),(220,0,-57),(253,0,-30)],
           [(35,-18,-55),(94,-23,-87),(107,-14,-146),(144,0,-164),(174,0,-150)],
           [(-23,-16,-66),(-3,-19,-114),(-13,-14,-160),(6,-6,-191),(31,0,-196)]]
    for i,path in enumerate(paths):
        pts=[(-114,-28+i*13,51),(-54,-28+i*12,21),(0,-17,-4)]+path
        limb(pts,[25,35,33,28,20,14,8,1],[BARK,ROOT,GRAIN,ROOT,DARK])
        if weathered:
            # Keep the thin roots tangled in depth so they also read on the ground.
            q=Vector(pts[4])
            s=(-1)**i
            limb([q,q+Vector((24,-24,s*26)),q+Vector((57,-27,s*33)),
                  q+Vector((69,-20,s*58))],[11,9,5,1],[ROOT,BARK,GRAIN],5)
            fissure=[Vector(p)+Vector((0,-r,0)) for p,r in zip(pts[1:6],(33,32,27,20,13))]
            fissure.insert(3,fissure[2].lerp(fissure[3],.44)+Vector((4,0,7*s)))
            pipe(fissure,[1,4,4,3,3,1],SAP if i!=1 else LIME,4)
        else:
            pipe([Vector(p)+Vector((0,-r,0)) for p,r in zip(pts[1:6],(33,32,27,20,13))],
                 [1,6,5,3,1],SAP,5)
    for x,z,k in [(-101,82,1),(-80,14,-1),(83,60,1),(112,-76,-1),(173,-55,1)]:
        pipe([(x,0,z),(x+2,0,z+35*k),(x+21,0,z+63*k)],[21,14,1],[GRAIN,BONE])
    limb([(-123,-40,73),(-76,-62,40),(-33,-62,28),(15,-44,51),(53,-30,107)],
         [11,18,15,10,2],[BARK,ROOT,GRAIN])
    for pt,d in [((27,-40,67),(-51,4,89)),((41,-34,91),(60,-5,66)),((29,-42,71),(79,-11,4))]:
        blade(pt,d,27,LEAF,rib=MOSS if weathered else LIME)


def forged_thornheart():
    # A gnarled, slightly off-centre burl. Leave strips of moss in the grooves.
    lathe([(457,20),(567,34),(630,72),(704,108),(783,99),(842,48)],
          [BARK,DARK,MOSS,BARK,DARK],9)
    for j in range(8):
        a=TAU*j/8
        curve=[(24,365+36*(j%4),-1.24),(31,499,-.89),(42,584,-.56),
               (81,653,-.30),(101,712,-.05),(99,764,.20),(68,817,.39),(23,842,.6)]
        p=[polar(r+7*sin(j*2+z),a+t,z+9*cos(j+z)) for r,z,t in curve]
        limb(p,[3,12,18,31,36,38,31,12],[BARK,ROOT,GRAIN,ROOT,BARK,DARK],6)
        if j%3!=1:
            vein=[q+polar(w,a+t,0) for q,w,(_,_,t) in
                  zip(p[2:7],(17,31,34,36,30),curve[2:7])]
            vein.insert(3,vein[2].lerp(vein[3],.54)+polar(9,a+pi/2,0))
            pipe(vein,[1,4,5,4,3,1],SAP,4)
    # Square-forged thorns, with chipped bronze faces and dark, peened sockets.
    for row in range(2):
        for j in range(5):
            a=(j+.5*row)*TAU/5+.24+.055*sin(j*8)
            d=polar(1,a,(-.23 if row==0 else .54)+.08*cos(j)).normalized()
            p=polar(104,a,673+row*99+9*sin(4*j))
            pipe([p+d*t for t in (-20,27,36,40)],[39,40,37,28],[BLACK,PATINA,EDGE],6)
            tip=105+13*sin(j*3+row)
            pipe([p+d*t+Vector((0,0,k)) for t,k in [(27,0),(49,0),(tip-19,7),(tip,17)]],
                 [35,30,12,1],[METAL,BONE,TIP],4)
    pipe([(0,0,811),(0,0,855),(-7,0,883),(-21,0,922)],[43,36,25,2],[BLACK,METAL,BONE],5)
    collar(847,46,24,METAL,8)
    # A bronze ferrule with a forked root mark worked into the face.
    lathe([(524,43),(535,53),(588,66),(598,61)],[EDGE,METAL,PATINA],8)
    for z,r in [(536,56),(589,68)]:
        collar(z,r,12,BLACK,8)
    for j in range(8):
        a=j*TAU/8
        if j%2:
            cabochon(polar(60,a,562),10,10,7,EDGE,a,6)
        else:
            for tile,w,h in [(BLACK,5,0),(LIME,2.4,4)]:
                pipe([polar(r+h,a,z) for r,z in [(56,542),(60,562),(64,582)]],w,tile,4)
                for s in (-1,1):
                    pipe([polar(60+h,a,560),polar(60+h,a+s*.24,575)],w,tile,4)
        blade(polar(48,a,634),polar(60,a,-58+13*(j%3)),17,MOSS,polar(1,a,0))

def mask(z,y,forged):
    # Deep sockets beneath a V-shaped brow and a forked beard.
    wood,light=(METAL,EDGE) if forged else (ROOT,GRAIN)
    cabochon((0,y,z),94,99,22,BLACK,n=8)
    for s in (-1,1):
        def stroke(points,r,col,n=5):
            pipe([(s*x,y-d,z+h) for x,d,h in points],r,col,n)
        stroke([(12,30,5),(43,34,18),(72,25,25)],[4,13,2],SAP)
        stroke([(0,41,18),(40,39,39),(79,23,54),(100,0,90)],
               [15,24,17,2],wood)
        stroke([(3,55,22),(43,60,42),(84,37,57)],[4,6,2],light)
        stroke([(80,20,24),(68,34,-8),(36,36,-41),(25,20,-94)],
               [9,16,18,2],wood)
        stroke([(60,8,-12),(68,21,-57),(51,5,-95)],[11,14,2],light)
        stroke([(0,33,-29),(25,39,-58),(16,26,-123)],[19,14,1],wood)
    cabochon((0,y-44,z-8),17,45,16,light)
    crystal((0,y-28,z+60),20,32,13)


def warden_mace():
    # Squared shoulders and broad chamfered flanges around a bronze mask.
    lathe([(477,24),(568,45),(609,84),(648,107),(818,107),(854,80),(869,55)],
          [BLACK,PATINA,METAL,BLACK,METAL,PATINA],8,pi/8)
    for j in range(4):
        a=j*pi/2
        path=[polar(r,a+b,z) for r,z,b in [(28,327,-1.5),(32,434,-1.15),(43,520,-.7),
              (54,575,-.4),(79,611,-.1),(100,648,.16)]]
        limb(path,[2,10,17,22,28,31],[ROOT,BARK,GRAIN,ROOT,BARK])
    for a in (pi/3,2*pi/3,-pi/3,-2*pi/3):
        # Double bevel along each striking surface.
        def section(z,d,w):
            return [polar(x,a,z)+polar(y,a+pi/2,0) for x,y in
                    [(76,-w),(d-22,-w),(d,-w*.32),(d,w*.32),(d-22,w),(76,w)]]
        start=len(F.m.tiles)
        rows=[(600,107,14),(646,167,29),(666,178,30),(799,178,30),
              (819,169,29),(883,120,17),(901,112,3)]
        F.m.loft([section(*row) for row in rows],METAL)
        for j in range(len(rows)-1):
            for i,t in enumerate((PATINA,EDGE,METAL,EDGE,PATINA,BLACK)):
                F.m.tiles[start+j*6+i]=t if j not in (1,3) else BLACK
        for s in (-1,1):
            for h in (691,772):
                cabochon(polar(130,a,h)+polar(s*30,a+pi/2,0),10,12,6,EDGE,a+s*pi/2)
    for z,r,h,t in [(513,46,20,BLACK),(554,58,21,METAL),(599,84,28,PATINA),
                    (628,112,20,METAL),(836,115,21,METAL),(865,91,23,BLACK)]:
        collar(z,r,h,t,8)
    lathe([(870,67),(900,57),(917,37)],[PATINA,EDGE],8)
    collar(895,59,9,BLACK)
    for j in range(8):
        a=j*pi/4
        cabochon(polar(85,a,601),9,11,5,SAP,a)
    for s in (-1,1):
        limb([(s*27,-42,534),(s*61,-71,601),(s*91,-77,677),(s*98,-78,771),(s*80,-74,844)],
             [4,14,17,15,3],[GRAIN,ROOT,BARK])
    mask(739,-104,True)
    crystal((0,102,734),68,93,21,pi)


def warden_roots():
    # A face in the torn stump. Five roots grow from its beard.
    F.m.loft([ring(0,0,z,w,d,10,tilt=t) for z,w,d,t in
             [(-71,49,42,0),(-29,94,68,3),(57,102,72,-4),(143,91,66,9),
              (163,94,65,11),(156,75,50,10),(157,61,42,10),(153,36,24,10)]],
             [BARK,BARK,ROOT,BARK,GRAIN,BONE,LIME])
    for j in range(5):
        x=(j-2)*41
        p=[(x*.56,10,22),(x*.65,-7,-37),(x*1.28,-15,-84+abs(x)*.44),
           (x*1.68,5,-137+abs(x)*.43),(x*2.05+19,-8,-188+abs(x)*.74),
           (x*2.14+6,-16,-228+abs(x)*1.23)]
        limb(p,[29,32,27,19,10,1],[BARK,ROOT,GRAIN,ROOT])
        pipe([Vector(q)+Vector((0,-r,0)) for q,r in zip(p[1:],(31,26,19,10,1))],
             [1,4,3,2,1],SAP if j%2==0 else MOSS,4)
        s=-1 if j<2 else 1
        limb([p[3],Vector(p[3])+Vector((s*28,4,-4)),
              Vector(p[3])+Vector((s*47,6,14))],[12,8,1],[GRAIN,ROOT])
    for s in (-1,1):
        limb([(s*78,-2,-31),(s*129,5,20),(s*150,9,95),(s*179,6,125)],
             [30,23,15,2],[GRAIN,ROOT,BARK])
        limb([(s*133,2,36),(s*171,0,52),(s*203,-3,89)],[14,11,1],[ROOT,GRAIN])
        for i in range(3):
            blade((s*(12+24*i),-37,123),(s*(24+17*i),-8,68-11*i),21,MOSS,rib=LEAF)
    mask(53,-65,False)


def seed(z,scale):
    # Nested translucent-looking facets, dark at the foot, brightest inside.
    shape=[(-119,12),(-79,62),(-24,85),(30,80),(75,52),(129,5)]
    lathe([(z+h*scale,r*scale) for h,r in shape],[MOSS,LIME,LEAF,LIME,SAP],9)
    for i in range(9):
        a=(i+.5)*TAU/9
        pipe([polar(r*scale,a,z+h*scale) for h,r in shape],
             [2,5,4,4,3,1],LEAF,4)
        cabochon(polar(79*scale,a,z+3*scale),25*scale,61*scale,11*scale,SAP,a)


def moon_mace():
    seed(727,1.08)
    lathe([(472,27),(548,41),(622,85),(662,91)],[BLACK,PATINA,BLACK],9)
    for z,r in [(510,39),(536,46),(589,69),(612,85)]:
        collar(z,r,17,BLACK)
    for j in range(6):
        a=(j+.5)*TAU/6
        # Slender living ribs turn in around the seed, then fork into tines.
        line=[(29,-.57,421),(38,-.48,523),(62,-.27,593),(110,-.12,653),
              (134,0,713),(135,.1,763),(114,.23,816),(78,.33,859),(21,.39,889)]
        p=[polar(r,a+t,z) for r,t,z in line]
        limb(p,[2,9,19,28,28,25,19,14,3],[ROOT,GRAIN,BONE,ROOT,BARK,ROOT,GRAIN],7)
        pipe([polar(r+w,a+t,z) for (r,t,z),w in zip(line[2:8],[17,26,26,23,18,12])],
             [1,7,6,5,3,1],PATINA,5)
        pipe([polar(119,a,687),polar(158,a+.08,759),polar(171,a+.16,814),polar(154,a+.23,887)],
             [28,25,14,1],[BLACK,METAL,EDGE],6)
        crystal(polar(174,a+.08,756),16,31,9,a)
        blade(polar(69,a,605),polar(80,a,65),23,PATINA,polar(1,a+pi/2,0),EDGE)
    collar(878,54,27,BLACK)
    lathe([(883,43),(905,35),(935,3)],[METAL,EDGE],7)
    for a in (0,pi):
        crystal(polar(68,a,574),28,52,15,a)


def moon_roots():
    seed(40,.92)
    for j in range(6):
        a=(j+.5)*TAU/6
        line=[(172,-.8,-216+24*(j%3)),(143,-.48,-171),(74,-.15,-148),(39,0,-99),
              (55,.14,-49),(91,.23,9),(94,.24,70),(68,.21,123),(18,.08,165)]
        p=[polar(r,a+t,z) for r,t,z in line]
        limb(p,[1,8,17,25,24,19,17,12,2],[ROOT,BONE,GRAIN,ROOT,BARK,GRAIN])
        pipe([polar(r+w,a+t,z) for (r,t,z),w in zip(line[:6],(1,7,16,25,23,19))],
             [1,2,3,5,3,1],SAP,4)
        if j%2:
            limb([p[2],polar(119,a,-128),polar(153,a+.28,-107)], [10,7,1],[GRAIN,ROOT])
    for s in (-1,1):
        blade((s*13,-6,146),(s*87,12,59),30,LEAF,rib=SAP)
        blade((s*47,0,118),(s*83,14,22),21,MOSS,rib=GRIP)
    blade((0,2,148),(-16,-16,89),23,PATINA,rib=LEAF)

def studio():
    scene=B.reset_scene()
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.cycles.max_bounces=4
    scene.render.film_transparent=True
    scene.render.image_settings.color_mode="RGBA"
    scene.render.image_settings.color_depth="8"
    scene.render.resolution_percentage=100
    tree=bpy.data.node_groups.new("Sap light","CompositorNodeTree")
    scene.compositing_node_group=tree
    tree.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
    source=tree.nodes.new("CompositorNodeRLayers")
    glow=tree.nodes.new("CompositorNodeGlare")
    glow.inputs["Type"].default_value="Fog Glow"
    glow.inputs["Threshold"].default_value=1.12
    glow.inputs["Strength"].default_value=.38
    glow.inputs["Size"].default_value=.34
    out=tree.nodes.new("NodeGroupOutput")
    tree.links.new(source.outputs["Image"],glow.inputs["Image"])
    tree.links.new(glow.outputs["Image"],out.inputs["Image"])
    return scene


def shot(ob,path,az,el,roll,res,samples):
    scene=bpy.context.scene
    if not scene.camera:
        B.icon_scene([ob])
        for light in scene.objects:
            if light.type=="LIGHT":
                light.data.energy *= {"Key":1.72,"Fill":2.75,"Rim":4.4}[light.name]
        scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value=1.05
    B.hide_all_but([ob])
    camera=scene.camera
    rot=Matrix.Rotation(radians(az),3,'Z')@Matrix.Rotation(radians(90-el),3,'X')@Matrix.Rotation(radians(roll),3,'Z')
    camera.rotation_euler=rot.to_euler()
    p=np.array([rot.transposed()@v.co for v in ob.data.vertices])
    center=(p.min(0)+p.max(0))*.5
    center[2]+=4
    camera.location=rot@Vector(center)
    camera.data.ortho_scale=np.ptp(p,axis=0).max()*1.095
    scene.render.resolution_x=scene.render.resolution_y=res
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


def build():
    global style
    scene=studio()
    quick="--quick" in sys.argv
    production="--thornheart" in sys.argv
    root=HERE.parents[1]/"dist"/"ElderProofs" if quick else OUT
    if production:
        root=HERE/"elder"/"thornheart"
        if quick:
            root=HERE.parents[1]/"dist"/"ThornheartProof"
    report={}
    for idx,(style,label) in enumerate(NAMES.items()):
        if production and style!="A":
            continue
        coll=B.collection(style+"  /  "+label)
        folder=root if production else root/style
        def output(kind):
            if production and kind!="renders":
                base=root if quick else HERE.parents[1]/"BossSpoils"
                return base/"Assets"/kind/"elder"
            return folder/kind
        renders,meshes,icons,textures=map(output,("renders","meshes","icons","textures"))
        for directory in (renders,meshes,icons,textures):
            directory.mkdir(exist_ok=True,parents=True)
        for item in ("elder_roots","rootbound_mace"):
            mace=item=="rootbound_mace"
            F.m=F.Model()
            if mace:
                haft(production)
                make_head = forged_thornheart if production else [thorn_mace,warden_mace,moon_mace][idx]
                make_head()
            elif production:
                thorn_roots(weathered=True)
            else:
                [thorn_roots,warden_roots,moon_roots][idx]()
            mat=texture(textures/item,78+idx*10+int(mace),production)
            density=(168 if mace else 202) if production else (202 if mace else 252)
            ob=F.m.object(style+" • "+item,mat,coll,density)
            B.refresh()
            el=9 if mace else [18,12,7][idx]
            az=[-17,-14,-21][idx] if mace else [-17,-12,-21][idx]
            picture=renders/(item+".png")
            shot(ob,picture,az,el,23 if mace else 0,430 if quick else 960,3 if quick else 22)
            if mace and (production or not quick):
                picture=renders/"diagonal.png"
                shot(ob,picture,az,el,45,512,4 if quick else 15)
            img=bpy.data.images.load(str(picture))
            img.scale(128,128)
            B.save_png(img,str(icons/(item+".png")))
            bpy.data.images.remove(img)
            # Valheim's attachment runs along Unity +Z, the hand at zero.
            # Lay the drops face up and rest the lowest vertex on the ground.
            if mace:
                ob.rotation_euler.x=pi/2
            else:
                ob.rotation_euler.x=-pi/2
                ob.location.z=max(v.co.y for v in ob.data.vertices)
            B.refresh()
            dest=str(meshes/(item+".vmesh"))
            report[ob.name]=B.export_vmesh(ob,dest)
            if not production:
                assert verify_vmesh.check(dest)
            lo,hi=report[ob.name]["bounds"]
            if mace:
                assert abs(lo[2]+.111)<.002 and .90<hi[2]<.95
            else:
                assert abs(lo[1])<.0001
            ob.rotation_euler.x=0
            if production:
                ob.location=(.29,0,0) if mace else (-.29,0,.45)
                from old_growth_check import check
                check(style,item,meshes,icons)
            else:
                ob.location=((idx-1)*.72,0,0 if mace else 1.29)
    for ob in scene.objects:
        ob.hide_render=False
        if ob.type in {"LIGHT","CAMERA"}:
            ob.hide_set(True)
    center=.4 if production else .72
    scene.camera.location=(0,-5,center)
    scene.camera.rotation_euler=(pi/2,0,0)
    scene.camera.data.ortho_scale=1.3 if production else 2.15
    scene.render.filepath="//overview.png"
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.shading.color_type="TEXTURE"
            space.overlay.show_overlays=False
            space.region_3d.view_rotation=Matrix.Rotation(pi/2,3,"X").to_quaternion()
            space.region_3d.view_location=(0,0,center)
            space.region_3d.view_distance=1.1 if production else 1.73
            space.region_3d.view_perspective="ORTHO"
    (root/"meshes.json").write_text(json.dumps(report,indent=2)+"\n")
    if not quick:
        bpy.context.preferences.filepaths.save_version=0
        bpy.context.preferences.filepaths.file_preview_type='NONE'
        filename="Thornheart.blend" if production else "Old Growth.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(root/filename),compress=True)


if __name__=="__main__":
    build()
