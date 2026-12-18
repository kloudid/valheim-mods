"""The First Hunt. Run with Blender 5.3 in background. See first_hunt/README.md."""
import json
import os
import sys
import tempfile
from math import sin, cos, pi, atan2, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bslib as B
import eikthyr_worn as W
import verify_vmesh

OUT = HERE.parent / "concepts" / "eikthyr" / "first_hunt"
SETS = {"A": "Hartwood", "B": "Stormcrest", "C": "Duskveil"}
ITEMS = ["hide", "hood", "tunic", "pants"]
# Each 64px tile has its own material. The grain is quantised in clusters
# to keep individual pixels readable even under trilinear sampling.
(HIDE, SHADE, EDGE, GOLD, CLOTH, FUR, TUFT, BONE,
 ARC, BELT, FOLD, INK, RIM, GEM, LIGHT, TARNISH) = range(16)
COLORS = {
    "A": "995134 653228 cf7d48 e1a552 33625a c59866 e6c597 ffdfa9 "
         "79ecff 462823 204446 1d141a eebb76 20606a fff4d2 97501f",
    "B": "384e7b 21304e 6389ac b9d7ea a9c8db 99afc4 e4edf6 d8e4ee "
         "46dbff 452e30 617797 0e1426 edbd73 195896 fcfafa 66799a",
    "C": "235957 133638 45877a f6b853 a52a35 303641 4d5760 eeca91 "
         "5bf9ec 342025 611e32 120e1c ee8040 126060 ffe8a5 a95725",
}
TAU = pi * 2


def palette():
    return np.array([list(bytes.fromhex(x)) for x in COLORS[style].split()]) / 255.


def atlas(prefix, seed):
    rng = np.random.default_rng(seed)
    base = np.empty((256, 256, 3))
    glow = np.zeros_like(base)
    normal = np.empty_like(base)
    for slot, color in enumerate(palette()):
        i, j = divmod(slot, 4)
        rect = np.s_[64*i:64*i+64, 64*j:64*j+64]
        def blocks(w, h):
            return np.repeat(np.repeat(rng.normal(size=(64//h, 64//w)), h, 0), w, 1)
        grain = blocks(2, 2)*.08 + blocks(4, 4)*.065 + blocks(8, 8)*.06
        y, x = np.indices((64, 64))
        if slot in (FUR, TUFT, BONE):
            grain = blocks(2, 8)*.12 + blocks(4, 16)*.09 + blocks(2, 2)*.05
            grain = grain[y, (x + np.floor(2*np.sin(y*.2)).astype(int)) % 64]
        elif slot in (GOLD, TARNISH, RIM, LIGHT):
            grain = grain*.6 + np.sin((x+y)//4*.74)*.12
        elif slot in (HIDE, SHADE, EDGE, BELT):
            # Broken, stepped scars in the hide
            for _ in range(24):
                u, v = rng.integers(64, size=2)
                for k in range(rng.integers(2, 7)):
                    grain[(v+k//2)%64, (u+k)%64] -= .21
                    grain[(v+1+k//2)%64, (u+k)%64] += .2
        elif slot == ARC:
            grain *= .35
            glow[rect] = color * [.28, .79, .96]
        grain = np.round(grain*10)/10
        base[rect] = color * (1 + grain[..., None])
        dy, dx = np.gradient(grain * .52)
        n = np.stack([-dx, -dy, np.ones_like(dx)], -1)
        normal[rect] = .5 + .5*n/np.linalg.norm(n, axis=2, keepdims=True)

    images = []
    for role, data in zip(("albedo", "normal", "emission"), (base, normal, glow)):
        img = bpy.data.images.new(prefix.name + "_" + role, 256, 256, alpha=False, float_buffer=True)
        if role == "normal":
            img.colorspace_settings.name = "Non-Color"
        else:
            data = np.clip(data, 0, 1)
            data = np.where(data < .04045, data/12.92, ((data+.055)/1.055)**2.4)
        img.pixels.foreach_set(np.dstack([data, np.ones((256,256))]).astype('f').ravel())
        path = str(prefix) + "_" + role + ".png"
        B.save_png(img, path)
        bpy.data.images.remove(img)
        img = bpy.data.images.load(path)
        if role == "normal":
            img.colorspace_settings.name = "Non-Color"
        img.pack()
        images.append(img)
    mat = B.textured_material(style + " • " + prefix.name, *images)
    for node in mat.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.interpolation = "Closest"
            if node.image == images[0]:
                mat.node_tree.nodes.active = node
    mat.node_tree.nodes["EmissionStrength"].outputs[0].default_value = 3.45
    return mat


# Build directly in millimetres, with flat normals. Each component keeps
# connected geometry for linked selection and hand editing in Blender.
class Model:
    def __init__(self):
        self.v, self.f, self.tiles = [], [], []
        self.smooth_faces = set()
        self.region, self.regions = "body", []

    def row(self, points):
        start = len(self.v)
        self.v.extend(points)
        self.regions.extend([self.region] * (len(self.v)-start))
        return list(range(start, len(self.v)))

    def face(self, tile, indices):
        self.f.append(indices)
        self.tiles.append(tile)

    def join(self, a, b, tile, skip=()):
        for i in range(len(a)):
            if i not in skip:
                j = (i+1) % len(a)
                self.face(tile, [a[i], a[j], b[j], b[i]])

    def loft(self, rings, tiles, caps=True):
        rows = [self.row(q) for q in rings]
        if isinstance(tiles, int):
            tiles = [tiles]*(len(rows)-1)
        for a, b, t in zip(rows, rows[1:], tiles, strict=False):
            self.join(a, b, t)
        if caps:
            self.face(tiles[0], rows[0][::-1])
            self.face(tiles[-1], rows[-1])
        return rows

    def object(self, name, material, coll, density):
        used = sorted(set(i for face in self.f for i in face))
        index = {a:b for b,a in enumerate(used)}
        self.v = [self.v[i] for i in used]
        self.regions = [self.regions[i] for i in used]
        self.f = [[index[i] for i in face] for face in self.f]
        me = bpy.data.meshes.new(name)
        verts = np.array(self.v) * .001
        me.from_pydata(verts, [], self.f)
        me.validate()
        me.update()
        uv = me.uv_layers.new()
        for poly, tile in zip(me.polygons, self.tiles, strict=True):
            poly.use_smooth = poly.index in self.smooth_faces
            # Box projection with padding. Reuse the same grain across
            # adjacent facets without stretching it along the antlers.
            axes = [0, 1, 2]
            axes.pop(np.argmax(np.abs(poly.normal)))
            xy = verts[list(poly.vertices)][:, axes] * density
            mid = (xy.min(0) + xy.max(0))*.5
            delta = xy - mid
            space = np.maximum(0, 27 - np.abs(delta).max(0))
            xy = delta * min(1, 27/max(1, np.abs(delta).max())) + 32 + np.clip(mid % 48 - 24, -space, space)
            xy += [64*(tile % 4), 64*(tile//4)]
            for li, p in zip(poly.loop_indices, xy):
                uv.data[li].uv = p / 256.
        ob = B.link(bpy.data.objects.new(name, me), coll)
        me.materials.append(material)
        return ob


def ring(x, y, z, w, d, n=12, tilt=0, dip=0, phase=0):
    return [(x+w*sin(a), y-d*cos(a), z + tilt*sin(a) - dip*max(0, cos(a))**5)
            for a in (TAU*i/n+phase for i in range(n))]


def stack(x, y, rows, tiles, n=12, caps=True):
    return m.loft([ring(x, y, z, w, d, n, *rest) for z,w,d,*rest in rows], tiles, caps)


def band(x, y, z, w, d, h, tile, tilt=0, dip=0, n=12):
    # Fold both edges into the garment so there are no paper-thin belts.
    lip = min(21, w*.26)
    stack(x, y, [(z-h/2,w-lip,d-lip,tilt,dip),(z-h/2,w,d,tilt,dip),
                 (z+h/2,w,d,tilt,dip),(z+h/2,w-lip,d-lip,tilt,dip)], tile, n, False)


def pipe(path, radii, tile, n=6):
    points = [Vector(p) for p in path]
    if isinstance(radii, (float,int)):
        radii = [radii]*len(path)
    rings = []
    axis = Vector((0,-1,0))
    for i, (p,r) in enumerate(zip(points, radii, strict=True)):
        t = (points[min(i+1,len(path)-1)] - points[max(i-1,0)]).normalized()
        if abs(t.dot(axis)) > .98:
            axis = t.orthogonal()
        axis = (axis - t*t.dot(axis)).normalized()
        side = t.cross(axis)
        rings.append([tuple(p+r*(cos(k*TAU/n)*axis+sin(k*TAU/n)*side)) for k in range(n)])
    m.loft(rings, tile)


def front_depth(x,z,default):
    surface = BVHTree.FromPolygons(m.v,m.f)
    hit = surface.ray_cast((x,-600,z),(0,1,0))[0]
    return hit.y if hit else default


def gem(x,y,z,w,h,tile=ARC,n=4,depth=None):
    d = depth or min(w,h)*.52
    def outline(s,v):
        return [(x+w*s*cos(a),y+v,z+h*s*sin(a)) for a in (TAU*k/n for k in range(n))]
    anchor = max(d*.5, min(max(14,d*2.5),front_depth(x,z,y)-y+3))
    m.loft([outline(.81,anchor),outline(1,0),outline(.53,-d)],tile)


def brooch(x,y,z,r,n=4):
    gem(x,y,z,r*1.18,r*1.25,TARNISH,n,r*.22)
    gem(x,y-r*.2,z,r,r*1.1,GOLD,n,r*.24)
    gem(x,y-r*.41,z,r*.72,r*.81,GEM,n,r*.18)
    gem(x,y-r*.6,z,r*.36,r*.64,ARC,4,r*.17)


def ruff(x,y,z,w,d,h,count,dip=0):
    # Layered, pointed locks. Vary length and angle around the neck.
    for i in range(count):
        a = TAU*i/count
        length = h*(.92+.17*sin(i*13.3))
        cz = z - dip*max(0,cos(a))**5
        reach = (w+d)*pi/count*.63
        def lock(rad, dz, size, sweep):
            return [(x+sin(a)*(w+rad+v)+cos(a)*(u+sweep),
                     y-cos(a)*(d+rad+v)+sin(a)*(u+sweep),cz+dz)
                    for u,v in [(0,size*.55),(-size,0),(0,-size*.87),(size,0)]]
        m.loft([lock(h*.28,-length,.7,reach*.45),lock(h*.18,-length*.32,reach,0),
                lock(-h*(.25 if w==220 else .13),h*.22,reach*.8,0)], [FUR if i%3 else TUFT, TUFT if i%3 else FUR])


def stag(x, y, z, scale):
    # A split antler bindrune with a suspended lozenge
    surface = BVHTree.FromPolygons(m.v,m.f)
    def point(u,v):
        px,pz = x+s*u*scale,z+v*scale
        hit = surface.ray_cast((px,-600,pz),(0,1,0))[0]
        return (px, (hit.y if hit else y) - scale*.029, pz)
    for s in (-1,1):
        for branch in [[(0,0),(.55,.33),(.66,.77)],[(.55,.33),(.99,.5),(.98,.87)]]:
            pipe([point(u,v) for u,v in branch],
                 [scale*.071,scale*.066,scale*.023],ARC,4)
    y = point(0,-.29)[1] - .022*scale
    gem(x,y,z-.29*scale,.24*scale,.42*scale,GOLD)
    gem(x,y-.095*scale,z-.26*scale,.126*scale,.26*scale,ARC)


def stormcrest_cowl():
    # A soft ridge above the brow, broad temples and a plain back.
    # The lower edge rests on the tunic. Shift the nape back toward the
    # spine and keep the side panels inside the shoulder plates.
    profile = [(-158,155,155,46),(-153,146,151,40),(-140,130,144,29),
               (-116,119,140,16),(-89,114,137,8),(-57,113,135,4),
               (-22,114,134,5),(14,117,134,4),(44,118,133,3),
               (66,116,131,2),(84,112,128,1),(105,104,120,0),
               (125,93,105,-2),(140,78,87,-5),(150,57,65,-9),
               (156,34,42,-13),(159,14,18,-16)]
    # Place the opening explicitly so the cheeks curve into the brow
    # without pulling the folds on the sides of the hood forward.
    cheeks = [(92,-69,-167),(93,-76,-158),(94,-87,-141),
              (92,-99,-117),(88,-101,-89),(86,-98,-57),
              (87,-94,-22),(88,-96,14),(87,-100,42),
              (82,-107,61),(71,-115,78)]
    rows = []
    for j,(z,w,d,y) in enumerate(profile):
        row = ring(0,y,z,w,d,24)
        for i,(xx,yy,zz) in enumerate(row):
            a = TAU*i/24
            zz -= 21*max(0,cos(a))**3*max(0,1-j/3)
            # Carry the rise of the opening over the crown like folded cloth.
            zz += 7*max(0,cos(a))**3*max(0,1-abs(j-12)/4)
            # Shallow folds taper out as the leather rounds the skull.
            fold = 1 + .012*cos(8*a)*max(0,1-j/7)
            row[i] = (xx*fold,y+(yy-y)*fold,zz)
        rows.append(row)
    for s in (-1,1):
        for j,(x,y,z) in enumerate(cheeks):
            rows[j][3*s] = (s*x,y,z)
        rows[10][2*s],rows[10][s] = (s*49,-123,91),(s*26,-129,99)
        rows[11][s],rows[11][2*s] = (s*27,-118,117),(s*52,-106,111)
    rows[10][0], rows[11][0] = (0,-132,103),(0,-122,120)
    return rows, 0, 10, 3


def concept_cowl():
    n = 16
    peak = {"A":20,"C":76}[style]
    profile = [(-170,166,177,5),(-115,135,157,1),(-63,125,153,0),
               (0,123,156,1),(55,121,157,3),(86,114,140,7),
               (132,91,109,14+peak*.08),(155,57,68,22+peak*.35),(163+peak*.33,23,28,24+peak)]
    rows = []
    for j,(z,w,d,y) in enumerate(profile):
        pts = ring(0,y,z,w,d,n)
        for i,(xx,yy,zz) in enumerate(pts):
            if j == 0:
                zz -= 28*abs(cos(TAU*i/n))**4 + (i%2)*9
            if min(i,n-i) == 2 and 1 <= j <= 5:
                xx *= [.83,1,1,.94,.65][j-1]
                yy -= 19
            if j == 5 and i == 0:
                zz -= 17
                yy -= 29
            pts[i] = (xx,yy,zz)
        rows.append(pts)
    return rows, 1, 5, 2


def hood():
    rows, low, high, side = stormcrest_cowl() if style=="B" else concept_cowl()
    n = len(rows[0])
    inner = [[(x*.93,y*.93,z-6) for x,y,z in row] for row in rows]
    outside, inside = [[m.row(r) for r in grid] for grid in (rows,inner)]
    for j in range(len(rows)-1):
        skip = [i%n for i in range(-side,side)] if low<=j<high else ()
        start = len(m.f)
        m.join(outside[j],outside[j+1],HIDE if j else SHADE,skip)
        if style == "B":
            m.smooth_faces.update(range(start,len(m.f)))
        m.join(inside[j+1],inside[j],INK,skip)
    m.face(HIDE,outside[-1])
    m.face(INK,inside[-1][::-1])
    # An open hood has no leather, lining or piping across the throat.
    gap = [i%n for i in range(-side,side)] if low == 0 else ()
    m.join(inside[0],outside[0],EDGE,gap)
    rim = ([(j,side) for j in range(low,high+1)] +
           [(high,i) for i in range(side-1,-side,-1)] +
           [(j,-side) for j in range(high,low-1,-1)])
    if low > 0:
        rim += [(low,i) for i in range(1-side,side+1)]
    for (j,i),(k,h) in zip(rim,rim[1:]):
        m.face(EDGE,[outside[j][i],outside[k][h],inside[k][h],inside[j][i]])
    edge = [rows[j][i] for j,i in rim]
    binding, trim, color = (8,3,EDGE) if style=="B" else (11,4,GOLD)
    pipe(edge,binding,BELT,7)
    pipe([(x,y-binding+1,z) for x,y,z in edge],trim,color,5)
    for s in (-1,1):
        seam = [row[s*(side+1)] for row in rows[1:]]
        pipe(seam,4,EDGE,5)
        for p,q in zip(seam,seam[1:]):
            pipe([Vector(p).lerp(Vector(q),f)+Vector((s*3,-2,0)) for f in (.2,.65)],2.2,ARC,4)
        if style == "A":
            # Stout young stag forks
            pipe([(s*92,-45,84),(s*143,-49,111),(s*175,-42,157),(s*166,-34,218)],
                 [23,18,12,1], [TARNISH,BONE,LIGHT],7)
            pipe([(s*142,-48,112),(s*138,-82,154),(s*125,-85,173)],[13,8,1],BONE)
            pipe([(s*173,-42,150),(s*202,-25,171),(s*211,-13,193)],[11,7,1],BONE)
        elif style == "B":
            pipe([(s*79,-56,91),(s*123,-68,127),(s*183,-40,159),(s*223,1,216),(s*221,36,290)],
                 [26,22,16,11,1],[TARNISH,GOLD,BONE,LIGHT],8)
            pipe([(s*125,-68,127),(s*138,-93,179),(s*124,-100,224)],[16,10,1],[BONE,LIGHT])
            pipe([(s*185,-40,161),(s*178,-31,227),(s*187,-10,257)],[13,8,1],BONE)
            pipe([(s*218,0,211),(s*264,14,243),(s*282,23,271)],[10,7,1],LIGHT)
            for t in (0,.45):
                pipe([(s*(103+t*26),-64,111+t*19),(s*(110+t*26),-66,117+t*19)],24,ARC,8)
        else:
            # Three swept, gilded pinions at each temple
            for k in range(3):
                pipe([(s*105,-68,48-32*k),(s*(141+4*k),-30,96-44*k),
                      (s*(153+11*k),45,165-51*k)],[24,20,1],[TARNISH,GOLD if k!=1 else EDGE],5)
            brooch(s*113,-94,29,22)
    if style=="C":
        stack(0,0,[(-183,158,182,0,38),(-120,149,174,0,26),(-89,132,165,12,15),(-48,124,157,-9,7),(-23,119,153,0,-20)],
              [FOLD,CLOTH,FOLD,CLOTH],16,False)
        for z,w,d,t in [(-79,135,168,14),(-120,151,176,-13),(-164,159,184,9)]:
            band(0,0,z,w,d,9,RIM,t,17,16)
        brooch(0,-181,-144,26)
    elif style=="B":
        brooch(0,-121,123,19)
        return
    else:
        band(0,1,-147,155,175,57,CLOTH,0,13,16)
        band(0,0,-158,165,188,45,FOLD,14,17,16)
        band(0,0,-142,166,189,9,EDGE,14,17,16)
        ruff(0,0,-165,157,175,36,26,23)
        brooch(0,-199,-157,25,8)
    # Diamond inset on the back keeps the silhouette readable from behind.
    for s in (-1,1):
        pipe([(0,166,-101),(s*54,150,-38),(0,159,32)],5,GOLD,5)
        pipe([(0,162,-84),(s*36,157,-38),(0,161,10)],4,ARC,5)
    brooch(0,-157,91,23)


def undersleeve(s,cuff=CLOTH):
    """Soft long sleeves under the existing three plates, with a turned cuff."""
    import stormcrest_skin as skin
    m.region="undersleeve"
    def section(t,w,d,fold):
        row=[]
        for i in range(12):
            a=TAU*i/12
            v=t-200+fold*sin(a+.45)
            r=s*w*sin(a)+max(0,min(6,(t-330)*.09))
            row.append((s*(334+skin.CUFF_X*v+skin.CUFF_Z*r),-d*cos(a),
                        55-skin.CUFF_Z*v+skin.CUFF_X*r))
        return row
    # The shallow diagonal folds ease into a plain forearm. Keep the elbow
    # rounded and the seam tucked under the existing sleeve opening.
    profile=[(582,48,58,0),(604,48,58,0),(604,62,73,0),(596,62,73,0),
             (565,64,75,0),(558,65,76,0),(555,62,72,0),(542,70,80,7),
             (519,68,78,-4),(463,78,89,0),(409,91,98,4),(381,94,99,-8),
             (363,89,97,-7),(349,95,102,5),(331,92,100,7),(312,95,104,-4),
             (289,88,99,0),(255,89,105,0),(214,90,111,0),(192,76,93,0)]
    m.loft([section(*row) for row in profile],
             [INK,SHADE,GOLD,cuff,GOLD,FOLD,SHADE,HIDE,HIDE,HIDE,HIDE,
              cuff,HIDE,HIDE,HIDE,cuff,HIDE,HIDE,SHADE],False)
    m.region="body"


def tunic():
    # A hollow neck and skirt with a turned hem.
    stack(0,0,[(-347,237,149,0,18),(-335,239,150,0,18),(-296,226,144,0,14),
               (-157,191,128),(-81,186,129),(42,220,146),(164,257,157),
               (251,264,141),(299,197,121),(318,113,95),(347,102,93),
               (347,84,77),(292,85,75),(193,155,103)],
          [GOLD,FOLD if style=="C" else EDGE,HIDE,SHADE,HIDE,HIDE,HIDE,SHADE,SHADE,CLOTH,EDGE,INK,INK],16,False)
    stack(0,0,[(190,152,99),(194,156,104)],INK)
    band(0,0,-295,228,146,9,BELT,0,14,16)
    # Double welt, alternating dark and light stitches
    for i in range(32):
        a = TAU*(i+.5)/32
        pos = [(235*sin(t),-148*cos(t),-318-16*max(0,cos(t))**5) for t in (a-.047,a+.047)]
        pipe(pos,4.7,LIGHT if i%3 else ARC,4)
    for s in (-1,1):
        m.region = "sleeve"
        # Short angled sleeves with visible cuff lining
        def sleeve(t,r,d):
            return [(s*(206+t*.64)+r*.78*sin(a),-d*cos(a),211-t*.78+s*r*.64*sin(a))
                    for a in [i*TAU/12 for i in range(12)]]
        m.loft([sleeve(t,r,d) for t,r,d in [(263,70,70),(276,76,79),(276,97,102),
                  (261,100,106),(219,105,110),(209,108,111),(98,126,130),(24,119,125),(-54,68,86)]],
               [INK,SHADE,GOLD,CLOTH,EDGE,HIDE,HIDE,SHADE])
        if style=="B" or (style=="C" and s==1):
            for k in range(3):
                t = 154-57*k
                m.loft([sleeve(t,154,148),sleeve(t-14,156,150),sleeve(t-93,119-6*k,129-6*k)],
                       [GOLD,EDGE if k%2 else SHADE],False)
                gem(s*(206+t*.64),-150,211-t*.78,10,11,RIM,6)
        if style=="B":
            undersleeve(s,SHADE)
        if style=="A":
            band(s*261,0,183,129,137,54,SHADE,-s*55)
            ruff(s*273,0,231,137,132,76,14)
    m.region = "belt"
    # Waist belt, loops and a small side pouch
    band(0,0,-107,203,142,82,BELT,0,0,16)
    for z in (-144,-70):
        band(0,0,z,205,144,8,TARNISH,0,0,16)
    for s in (-1,1):
        for x,y in [(66,-136),(142,-100)]:
            pipe([(s*x,y,-153),(s*x,y,-61)],13,EDGE,5)
            gem(s*x,y-11,-90,6,7,GOLD,6)
    brooch(0,-145,-105,45,8 if style=="A" else 4)
    side = -1 if style=="C" else 1
    stack(side*174,-93,[(-245,43,29),(-221,65,41),(-132,61,41),(-101,49,33)], [SHADE,BELT,EDGE],8)
    band(side*174,-93,-155,65,45,57,EDGE,0,20,8)
    gem(side*174,-139,-176,11,11,GOLD,8)
    m.region = "body"
    if style=="A":
        stack(0,0,[(220,241,169,0,75),(275,225,146,0,51),(318,151,124,0,36),(344,108,99)],
              [FOLD,CLOTH,CLOTH],16,False)
        ruff(0,0,287,220,164,66,24,74)
        for s in (-1,1):
            pipe([(s*23,-139,-59),(s*31,-151,44),(s*40,-161,149)],11,BELT,5)
            for i in range(3):
                pipe([(s*25,-151-i*5,-32+51*i),(-s*30,-155-i*5,12+51*i)],5,BONE,5)
        brooch(0,-184,166,36,8)
        stag(0,-154,-238,63)
    elif style=="B":
        ruff(0,0,306,205,133,93,21,55)
        ruff(0,0,325,164,119,58,18,60)
        for s in (-1,1):
            path = [(s*203,-112,200),(s*164,-132,110),(s*95,-146,22),(s*39,-144,-58)]
            pipe(path,29,BELT,5)
            pipe([(x,y-28,z) for x,y,z in path],6,EDGE,4)
            for x,y,z in path[1:3]:
                gem(x,y-29,z,14,15,GOLD,6)
            for k in range(2):
                pipe([(s*(73+82*k),-141+35*k,-149),(s*(90+85*k),-142+35*k,-303)],13,SHADE,5)
        stag(0,-175,97,99)
        brooch(0,-168,222,29)
    else:
        # Asymmetric wrap and long split tabard
        stack(0,0,[(169,270,172,54,50),(226,269,163,42,38),(280,219,150,-14,25),
                   (319,161,124,16,33),(356,126,108,-15,15)], [FOLD,CLOTH,FOLD,CLOTH],16,False)
        band(0,0,179,275,175,12,GOLD,54,50,16)
        path = [(-197,-110,220),(-139,-167,130),(-58,-164,50),(38,-151,-40),(96,-146,-73)]
        pipe(path,33,BELT,6)
        pipe([(x,y-32,z) for x,y,z in path],6,GOLD,4)
        brooch(-146,-188,148,39)
        for s in (-1,1):
            pipe([(s*52,-144,-141),(s*55,-158,-277),(s*40,-167,-393)],[45,54,2],CLOTH,4)
            pipe([(s*52,-189,-148),(s*55,-212,-275),(s*40,-168,-392)],[5,6,1],GOLD,4)
            gem(s*55,-214,-256,14,27,ARC)
    # Binding down the centre back
    pipe([(0,133,-64),(0,150,51),(0,159,158),(0,140,250)],10,EDGE,5)
    if style=="B":
        import stormcrest_skin
        stormcrest_skin.tailor(m)


def pants():
    m.region = "hips"
    stack(0,0,[(213,161,78),(289,216,130),(373,200,133),(436,184,117),
               (445,165,108),(388,145,90),(315,130,85)],
          [SHADE,HIDE,HIDE,EDGE,INK,INK],16,False)
    stack(0,0,[(301,157,105),(317,160,106)],INK)
    band(0,0,386,206,135,62,BELT if style!="C" else CLOTH,0,12,16)
    band(0,0,412,203,136,9,GOLD,0,12,16)
    brooch(0,-140,371,34,8)
    for s in (-1,1):
        x = s*111
        m.region = "leg"
        # Boots have a separate, faceted toe and an outsole.
        stack(x,0,[(-404,63,81),(-342,73,81),(-226,78,84),(-142,94,99),
                   (-58,77,82),(11,83,89),(84,91,101),(171,103,113),(263,111,123),(304,99,112)],
              [BELT,BELT,SHADE,BELT,HIDE,HIDE,HIDE,HIDE,SHADE])
        m.region = "boot"
        stack(x,-42,[(-461,76,134),(-451,85,144),(-426,85,143),(-400,82,136),(-386,76,127)],
              [INK,BELT,TARNISH,SHADE])
        m.loft([ring(x,y,z,w,d) for z,y,w,d in [(-404,-43,82,137),(-373,-52,81,127),
                     (-350,-38,75,110),(-320,-4,69,84)]],[SHADE,HIDE,BELT])
        m.region = "leg"
        band(x,0,-322,80,91,29,EDGE,-s*13)
        for k in (-1,1):
            pipe([(x+s*77,-53,40+k*21),(x+s*93,-60,165+k*21),
                  (x+s*90,-70,250+k*21)],5,EDGE,5)
        if style=="A":
            band(x,0,142,106,116,50,BELT,s*18)
            band(x,0,158,108,118,8,GOLD,s*18)
            gem(x,-117,142,17,19,GOLD,6)
            ruff(x,0,-105,89,95,46,15)
            for k in range(3):
                band(x,0,-188-43*k,92-4*k,95-4*k,24,EDGE,s*(19 if k%2 else -19))
            for t in (-1,1):
                pipe([(x+t*(46 if k%2 else -46),-94+k*2,-159-39*k) for k in range(5)],5,BONE,5)
            gem(x,-91,-3,72,91,BELT,6,20)
            gem(x,-110,0,62,78,CLOTH,6,15)
            stag(x,-127,-5,41)
        elif style=="B":
            ruff(x,0,-235,77,82,65,14)
            for k in range(3):
                z = -194+k*64
                stack(x,0,[(z,96,106,0,26),(z+12,96,106,0,26),(z+77,89,98,0,18)],
                      [GOLD,EDGE if k%2 else SHADE],10,False)
            m.region = "knee"
            gem(x,-99,-3,88,110,TARNISH,6,24)
            gem(x,-121,-3,74,96,GOLD,6,17)
            gem(x,-136,0,57,80,SHADE,6,13)
            brooch(x,-150,0,37)
            m.region = "leg"
            for t in (-1,1):
                pipe([(x+t*32,-102,-60),(x+t*15,-115,-148),(x+t*24,-104,-214)],5,ARC,4)
            band(x,0,204,114,123,39,BELT,s*31)
            band(x,0,190,115,124,6,RIM,s*31)
        else:
            for k in range(6):
                z = -285+k*49
                band(x,0,z,87+8*sin(k*.61),95+8*sin(k*.61),56,FOLD if k%2 else CLOTH,s*(-18 if k%2 else 18))
                band(x,0,z+18,89+8*sin(k*.61),97+8*sin(k*.61),7,GOLD,s*(-18 if k%2 else 18))
            for k in range(2):
                band(x,0,110+k*73,108+k*6,116+k*7,23,BELT,s*(40-80*k))
            if s==-1:
                stack(x-18,-92,[(125,43,26),(142,61,34),(235,59,36),(252,52,29)],BELT,8)
                band(x-18,-92,211,62,41,54,SHADE,0,22,8)
                gem(x-18,-136,190,12,14,GOLD)
            brooch(x,-106,-26,45)
            pipe([(x,-104,-64),(x,-111,-155),(x,-98,-294)],[6,4,1],ARC,5)
        for i in range(3):
            gem(x+s*53,-85-6*i,88+i*44,6,10,ARC if i==1 else GOLD)


def hide():
    # Front is -Y while working. Lay the hide flat for the ground export.
    if style=="A":
        half = [(0,-171),(34,-142),(75,-142),(116,-174),(142,-145),(113,-84),(96,-40),
                (103,-14),(91,17),(108,70),(150,109),(130,143),(87,122),(68,119),(45,169),(0,178)]
        outline = half + [(-x,z) for x,z in half[-2:0:-1]]
        def skin(scale,depth):
            return [(x*scale,depth+(6*sin(x*.064)+7*sin(z*.059))*scale**2,z*scale) for x,z in outline]
        rows = m.loft([skin(1,15),skin(1,-2),skin(.92,-10),skin(.79,-14),skin(.58,-19)],
                      [BELT,FUR,EDGE,HIDE],False)
        for r,idx,t in [(rows[0][::-1],m.row([(0,12,0)])[0],BELT),(rows[-1],m.row([(0,-22,0)])[0],HIDE)]:
            for j,k in enumerate(r):
                m.face(t,[k,r[(j+1)%len(r)],idx])
        for s in (-1,1):
            for i in range(7):
                x = s*(52+16*sin(i*4))
                z = 104-i*35
                gem(x,-21,z,5+i%3,8+i%4,FUR,5,4)
            pipe([(s*9,-26,-12),(s*27,-24,-71),(s*22,-20,-89),(s*50,-14,-123)], [3,2,2,.5], ARC,4)
        stag(0,-28,5,66)
    elif style=="B":
        for k in range(2):
            y = -30*k
            stack(0,y,[(-111,144,14),(-97,155,18),(80,145,19),(102,141,14)],
                  [FUR if k else BELT,HIDE,EDGE],10)
        # A leather roll with contrasting end grain and a recessed spiral.
        pipe([(-168,-31,84),(-148,-31,84),(150,-31,84),(163,-31,84)],
             [51,58,56,49],[EDGE,HIDE,EDGE],12)
        for s in (-1,1):
            path = [(s*169 if s<0 else s*164,-31+cos(t)*(4+3*t),84+sin(t)*(4+3*t))
                    for t in np.linspace(0,pi*4,28)]
            pipe(path,5,BELT,5)
            pipe([(s*93,-31,84),(s*126,-31,84)],63,BELT,12)
            for u in (95,124):
                pipe([(s*u,-31,84),(s*(u+4),-31,84)],65,RIM,12)
            pipe([(s*110,-80,90),(s*105,-54,8),(s*100,-50,-65),(s*94,-39,-101)], [13,12,11,9],BELT,5)
            brooch(s*110,-94,84,19,8)
            pipe([(s*21,-91,86),(s*28,-91,98),(s*49,-89,94),(s*83,-72,122)],[4,3,2,.5],ARC,4)
        stag(0,-59,-41,62)
        brooch(0,-89,82,23)
    else:
        for k in range(3):
            y = 42-k*40
            m.loft([ring(0,y,z,w,22,10,tilt) for z,w,tilt in
                    [(-101,136,3*k),(-88,165,2*k),(87,156,-2*k),(101,140,-3*k)]],
                   [EDGE if k%2 else FUR, HIDE, SHADE])
        for s in (-1,1):
            pipe([(s*114,-45,104),(s*82,-55,75),(0,-71,0),(-s*92,-53,-82),(-s*109,-43,-100)],14,BELT,6)
            pipe([(s*114,-58,100),(s*82,-69,75),(0,-85,0),(-s*92,-67,-82),(-s*109,-57,-100)],3,GOLD,4)
            pipe([(s*93,-45,-89),(s*97,-12,-113),(s*104,54,-107),(s*112,64,86),(s*107,0,116),(s*111,-35,116),(s*110,-47,93)],14,BELT,6)
            pipe([(s*41,-63,0),(s*68,-61,17),(s*84,-56,9),(s*120,-47,32)],[4,3,3,1],ARC,4)
            pipe([(s*80,-56,11),(s*91,-55,-14),(s*108,-49,-21)],[3,2,.6],ARC,4)
        brooch(0,-87,0,43,8)
        for s in (-1,1):
            pipe([(s*8,-72,-18),(s*27,-70,-58),(s*19,-67,-110)],5,CLOTH,5)
            pipe([(s*19,-67,-99),(s*16,-64,-123)],9,GOLD,6)
            pipe([(s*16,-64,-123),(s*8,-74,-153)],[8,1],BONE,5)


def render(ob, item, path, quick):
    B.hide_all_but([ob])
    scene = bpy.context.scene
    cam = scene.camera
    elev,az,roll = {"hide": (24, -29, -19), "hood": (8,-26,0),
                    "tunic": (13,-21,0), "pants": (10,-24,-4)}[item]
    cam.rotation_euler = (Matrix.Rotation(radians(az),4,'Z') @ Matrix.Rotation(radians(90-elev),4,'X')
                          @ Matrix.Rotation(radians(roll),4,'Z')).to_euler()
    rot = cam.rotation_euler.to_matrix()
    coords = np.array([rot.transposed() @ v.co for v in ob.data.vertices])
    center = (coords.min(0)+coords.max(0))*.5
    center[2] += 4
    cam.location = rot @ Vector(center)
    cam.data.ortho_scale = np.ptp(coords,axis=0).max()*1.11
    scene.cycles.samples = 3 if quick else 24
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 360 if quick else 800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)



def check_head(ob, dumps):
    # Test the actual triangles of each dump, including the jaw.
    grid = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    for suffix in ("", "_1"):
        verts, faces = [], []
        for line in (dumps / f"player_head_in_helmet_space{suffix}.obj").read_text().splitlines():
            if line.startswith("v "):
                x, y, z = map(float,line.split()[1:4])
                verts.append((x,-z,y))
            elif line.startswith("f "):
                faces.append([int(k.split("/")[0])-1 for k in line.split()[1:]])
        assert verts and faces
        hits = grid.overlap(BVHTree.FromPolygons(verts,faces))
        assert not hits, f"{ob.name} intersects the head ({len(hits)} face pairs)"


def paint(pos,mask,item):
    # Draw at the body's native texel centres. Positions in cm, relative to
    # the bind pose. Original colour only, the game supplies its own bumps.
    x,y,z = np.nan_to_num(pos*10000,nan=500).transpose(2,0,1)
    ax = abs(x)
    front = y < 0
    rng = np.random.default_rng(42)
    colors = palette()**2.2
    grain = np.round((rng.normal(size=x.shape)*.14 + W.upsample(rng.normal(size=(128,128,1)),2)[...,0]*.18)*5)/5
    layers = []
    def fill(coverage,slot,alpha=.95):
        c = colors[slot]
        if slot != ARC:
            c = c * (1+grain[...,None])
        layers.append((coverage*alpha,c))
    def pin(u,v,w,h):
        d = abs(u/w)+abs(v/h)
        for limit,slot in [(1.2,BELT),(1,GOLD),(.68,GEM),(.46,ARC)]:
            fill(front & (d<limit),slot)
    def rune(u,v,r,area):
        strokes = [[(0,0),(.55,.33),(.66,.77)],[(.55,.33),(.99,.5),(.98,.87)]]
        dist = W.strokes_distance(abs(u/r),v/r,strokes)
        fill(area & (dist<.105),ARC,1.)
        d = abs(u/r)*1.6+abs(v/r+.32)
        fill(area & (d<.43),GOLD)
        fill(area & (d<.27),ARC)
    fill(z>0,HIDE,.85)
    if item=="tunic":
        torso = ax < 20
        hem = z-110
        fill(hem<5,EDGE if style!="C" else FOLD)
        fill((hem<1) | ((hem>1)&(hem<3)&(x%4<2)),GOLD)
        fill(ax>28,CLOTH)
        fill((ax>31)&(ax<32.5),GOLD)
        fill((ax>19)&(ax<28),SHADE,.65)
        if style=="A":
            fill((ax<4)&front,BELT)
            fill((abs(ax-abs(z%6-3))<.75)&(z<161)&front,BONE)
            rune(x,z-116,5,front)
        elif style=="B":
            fill((abs(ax-(z-125)*.49)<3.1)&front,BELT)
            fill((abs(ax-(z-125)*.49)<.68)&front,EDGE)
            fill((ax>19)&(ax<30)&((ax+z*.35)%5<1.7),GOLD)
            rune(x,z-142,8,front)
        else:
            # The body layout reuses the same UVs on both sides of the chest.
            sash = abs(ax-(z-125)*.58)
            fill((sash<3.2)&front,BELT)
            fill((sash<1.05)&front,GOLD)
            fill(front&(ax<9)&(z<121),CLOTH)
            fill(front&(abs(ax-5)<.9)&(z<121),GOLD)
        fill((abs(z-122)<4.6)&torso,BELT)
        fill((abs(abs(z-122)-4)<.7)&torso,TARNISH)
        fill((abs(ax-8)<1)&(abs(z-122)<5.3),EDGE)
        pin(x,z-122,4.5,4.5)
        collar = z-162+front*np.maximum(0,10-.6*ax)
        if style == "C":
            collar += front*(3-.4*ax)
            fill(collar>0,CLOTH)
            fill(abs(collar)<1.2,GOLD)
            fill(abs(collar-7)<2,FOLD)
            pin(ax-9,z-151,3.7,4)
        else:
            fill((collar>0)&torso,CLOTH)
            tuft = np.abs((x+z*.12)%5-2.5)*1.9
            fill((collar>tuft-2)&(collar<10)&torso,FUR)
            fill((collar>tuft+1)&(collar<8)&torso,TUFT)
            pin(x,z-155,3.1,4.2)
        rune(x,z-143,10,~front)
    else:
        # The lower leg angles behind the hips in the reference pose.
        leg = ax-11.6
        center = np.interp(z,[5,15,25,45,55,75,95],[-3,5,8,8,6,2,2])
        front = y < center
        a = np.arctan2(leg,center-y)
        fill(z<46,BELT)
        fill(z<15,SHADE)
        fill((z>11)&(z<14),EDGE)
        fill((abs(a-1.45)<.12)&(z>57)&(z<110),EDGE)
        if style == "A":
            fill(abs(z-71-2*np.sin(a))<2.5,BELT)
            fill((z>16)&(z<43)&((z+np.sin(a)*2)%6<3),EDGE)
            fill((z>16)&(z<42)&(abs(abs(a)*5-abs(z%10-5))<1.2),BONE)
            fill((z>39+np.sin(leg*2)*1.7)&(z<45),FUR)
            fill((abs(z-52)+abs(leg)*1.3<9)&front,CLOTH)
            rune(leg,z-52,4,front)
        elif style == "B":
            fill(abs(z-77-2*np.sin(a))<2,BELT)
            fill((z>18+np.sin(leg*2))&(z<25),TUFT)
            fill((z>25)&(z<48),SHADE)
            fill((z>25)&(z<48)&((z+np.cos(a)*2)%7<2),GOLD)
            fill(front&(z>25)&(z<48)&(abs(abs(leg)-2.6)<1.1),ARC)
            pin(leg,z-52,6,8)
        else:
            fill((abs(abs(z-74)-4*np.sin(a))<1.6),BELT)
            fill((z>16)&(z<50),CLOTH)
            fill((z>16)&(z<50)&((z+np.sin(a)*2)%7<2),FOLD)
            fill((z>16)&(z<50)&((z+np.sin(a)*2)%7<.95),GOLD)
            fill((abs(leg)<1.15)&(z>18)&(z<50)&front,ARC)
            pin(leg,z-49,4.7,6)
        fill(z>118,CLOTH if style=="C" else BELT)
        pin(x,z-122,4,4.5)
    img = W.composite(layers,len(x))
    img[...,3] *= (mask>.5) & np.isfinite(pos[...,0])
    if item=="tunic":
        img[...,3] *= (z>100)&(z<177)
    img[img[...,3]==0] = 0
    return img


def worn(dumps, runtime=None):
    global style
    body = W.load_obj(dumps/"player_body_0.obj")
    positions = W.fill_gaps(W.rasterize_positions(*body, W.SIZE))
    for item,filename in (("tunic","ArmorLeatherChest_ChestTex.png"),("pants","ArmorLeatherLegs_LegsTex.png")):
        mask = W.load_mask(str(dumps/filename))
        for style in (["B"] if runtime else SETS):
            img = paint(positions,mask,item)
            assert np.sum(img[...,3]>.5)>1000
            folder = runtime if runtime else OUT/style/"textures"
            W.save_rgba(img,str(folder/(item+"_body_overlay.png")))


def build(temp):
    global m,style
    scene = B.reset_scene()
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .02
    # Restrained bloom on storm-sinew highlights, filmic rolloff on bone.
    tree = bpy.data.node_groups.new("Storm light", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
    source = tree.nodes.new("CompositorNodeRLayers")
    glow = tree.nodes.new("CompositorNodeGlare")
    glow.inputs["Type"].default_value = "Fog Glow"
    glow.inputs["Threshold"].default_value = 1.22
    glow.inputs["Strength"].default_value = .48
    glow.inputs["Size"].default_value = .26
    out = tree.nodes.new("NodeGroupOutput")
    source.location.x = -320
    out.location.x = 320
    tree.links.new(source.outputs["Image"],glow.inputs["Image"])
    tree.links.new(glow.outputs["Image"],out.inputs["Image"])
    scene.cycles.max_bounces = 4
    scene.cycles.use_adaptive_sampling = True
    scene.render.image_settings.color_depth = "8"
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    quick = "--quick" in args
    production = "--stormcrest" in args
    mod = HERE.parents[1] / "BossSpoils"
    dumps = Path(os.environ.get("BOSSSPOILS_DUMPS",W.DEFAULT_DUMPS))
    report = {}
    OUT.mkdir(parents=True,exist_ok=True)
    for idx,style in enumerate(SETS):
        if production and style != "B":
            continue
        coll = B.collection(style+"  /  "+SETS[style])
        def output(kind):
            return mod/"Assets"/kind/"eikthyr" if production else OUT/style/kind
        textures, meshes, icons = map(output, ["textures","meshes","icons"])
        renders = temp if production else OUT/style/"renders"
        for folder in [textures,meshes,icons,renders]:
            folder.mkdir(parents=True,exist_ok=True)
        for j,item in enumerate(ITEMS):
            m = Model()
            [hide,hood,tunic,pants][j]()
            name = "mystical_leather" + ("" if j==0 else "_"+item)
            mat = atlas(textures/name, 100*idx+j)
            ob = m.object(style+" • "+item,mat,coll,[208,226,131,142][j])
            if production and item in ("tunic","pants"):
                import stormcrest_skin
                stormcrest_skin.export(ob, m.regions, item, meshes)
            if item == "hood" and (not production or "--worn" in args):
                check_head(ob,dumps)
            if not scene.camera:
                B.icon_scene([ob])
                for obj in scene.objects:
                    if obj.type == "LIGHT":
                        obj.data.energy *= {"Key":1.58,"Fill":2.4,"Rim":4.15}[obj.name]
                scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 1.15
            render(ob,item,renders/(item+".png"),quick)
            img = bpy.data.images.load(str(renders/(item+".png")))
            if production and item == "hood":
                cover = img.copy()
                cover.scale(256,256)
                B.save_png(cover,str(mod/"Package"/"icon.png"))
                bpy.data.images.remove(cover)
            img.scale(128,128)
            B.save_png(img,str(icons/(name+".png")))
            bpy.data.images.remove(img)
            # Lay clothing face up for the world drop, retaining an upright
            # editable copy in the scene. The helmet stays in attach space.
            if item!="hood":
                ob.rotation_euler.x = radians(-90)
            B.refresh()
            file = str(meshes/(name+".vmesh"))
            report[ob.name] = B.export_vmesh(ob,file)
            assert verify_vmesh.check(file)
            ob.rotation_euler.x = 0
            ob.location = ((idx-1)*1.15,0,[1.68,1.09,.35,-.50][j])
    if production:
        if "--worn" in args:
            worn(dumps,textures)
        return
    worn(dumps)
    for ob in scene.objects:
        ob.hide_render = False
        if ob.type in {'LIGHT','CAMERA'}:
            ob.hide_set(True)
    scene.camera.rotation_euler = (pi/2,0,0)
    scene.camera.location = (0,-5,.45)
    scene.camera.data.ortho_scale = 3.5
    scene.render.filepath = "//overview.png"
    bpy.context.preferences.filepaths.save_version = 0
    for a in bpy.context.screen.areas:
        if a.type=="VIEW_3D":
            space = a.spaces.active
            space.shading.color_type = "TEXTURE"
            space.overlay.show_overlays = False
            space.region_3d.view_rotation = Matrix.Rotation(pi/2,3,"X").to_quaternion()
            space.region_3d.view_location = (0,0,.45)
            space.region_3d.view_distance = 3.1
            space.region_3d.view_perspective = "ORTHO"
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"First Hunt.blend"),compress=True)
    (OUT/"meshes.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temp:
        build(Path(temp))
