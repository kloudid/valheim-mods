"""Moder • three Dragon Leather collections. Run in Blender, or add -- --quick for proofs."""
import json
import shutil
import sys
from math import pi, sin, cos, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, Matrix

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import first_hunt as F
import first_hunt_fit as fit
import stormcrest_skin as skin
import old_growth as E
from old_growth_check import check_contact
import moder_worn as scales
from first_hunt import (B, W, TAU, ring, stack, pipe, band, gem, brooch, ruff,
                        HIDE, SHADE, EDGE, GOLD, CLOTH, FUR, TUFT, BONE,
                        ARC, BELT, FOLD, INK, RIM, GEM, LIGHT, TARNISH)
import verify_vmesh

QUICK="--quick" in sys.argv
RIMEFANG="--rimefang" in sys.argv
OUT=HERE.parent/"concepts"/"moder"/"high_pass"
DEST=HERE.parents[1]/"dist"/"HighPass"
NAMES={"A":"Rimefang","B":"Dreadwing","C":"Aurora"}
COLORS={
    "A":"427490 22344c 82b2c5 c9e0ee 304868 c4d5dc f6f6ef ead8ad "
        "75f5ff 542e23 1a2941 101627 c69a55 12718d fff9df 69818c",
    "B":"414052 21212e 74647b ce8950 942833 525469 928a93 e5c092 "
        "ff963d 391e21 4a1928 100f1c f1c376 9b3b1f ffe0a5 774535",
    "C":"1c686f 112d46 48aca2 d8bb76 665490 928bb1 e2dcea b1eeeb "
        "5fffd7 271e35 34254e 121529 c5dbeb 157d86 e4fff6 786043",
}


def scale(x,y,z,w,h,d,tile,angle=0,lean=0,rim=None):
    """A ridged scale, narrowed at the root and tipped down over the next course."""
    c,s=cos(angle),sin(angle)
    def row(t,r,depth):
        cx=x+lean*t
        return [(cx+u*r*w*c+v*depth*s,y+u*r*w*s-v*depth*c,z+t*h)
                for u,v in [(0,1),(1,.14),(.79,-.7),(0,-1),(-.79,-.7),(-1,.14)]]
    F.m.loft([row(-1,.03,d*.26),row(-.78,.44,d*.65),row(-.27,1,d),
              row(.27,.87,d*.87),row(.57,.5,d*.4)],
             [tile if rim is None else rim,tile,tile,tile])


def course(x,z,rx,ry,count,w,h,tile,phase=0,dip=0,depth=15,rim=None):
    for j in range(count):
        a=TAU*(j+phase)/count
        tint=tile[j%len(tile)] if isinstance(tile,tuple) else tile
        scale(x+rx*sin(a),-ry*cos(a),z-dip*abs(cos(a))**4,w,h,depth,tint,a,rim=rim)


def crest(x,y,z,r):
    """Three versions of the tear. A silver setting, a slit pupil or velvet petal."""
    if key=="A":
        gem(x,y,z,r,r*1.27,TARNISH,6,r*.31)
        gem(x,y-r*.26,z,r*.91,r*1.15,GOLD,6,r*.26)
        gem(x,y-r*.48,z,r*.65,r*.97,GEM,4,r*.27)
        gem(x,y-r*.71,z,r*.34,r*.74,ARC,4,r*.18)
    elif key=="B":
        gem(x,y,z,r*1.35,r,TARNISH,6,r*.21)
        gem(x,y-r*.17,z,r*1.16,r*.82,RIM,4,r*.17)
        gem(x,y-r*.29,z,r,r*.64,INK,4,r*.21)
        gem(x,y-r*.47,z,r*.83,r*.45,ARC,4,r*.18)
        gem(x,y-r*.62,z,r*.13,r*.44,INK,4,r*.13)
    else:
        gem(x,y,z,r,r*1.55,GOLD,4,r*.22)
        gem(x,y-r*.19,z,r*.83,r*1.32,GEM,4,r*.28)
        gem(x,y-r*.43,z,r*.47,r*1.07,ARC,4,r*.23)


def leather():
    if key=="A":
        # Irregular three-layer fold with scales peeking from beneath two ties.
        for j in range(3):
            stack(0,38-j*37,[(-104,127,12,6-j*4),(-85,155,21),(85,157,21),(102,134,14)],
                  [BELT,HIDE if j!=1 else EDGE,BONE],12)
        for k in range(4):
            for i in range(6-k%2):
                x=(i-2.5+.5*(k%2))*47
                scale(x,-58+abs(x)*.056,-57+44*k,26,47,13,[HIDE,EDGE,HIDE][(i+2*k)%3],rim=GOLD)
        for s in (-1,1):
            path=[(s*88,44,100),(s*88,0,111),(s*88,-55,95),(s*88,-73,35),
                  (s*88,-73,-74),(s*88,-28,-110),(s*88,45,-101),(s*88,57,-70),(s*88,57,75),(s*88,44,100)]
            pipe(path,14,BELT,7)
            pipe([(s*88,-81,52),(s*88,-85,-64)],4,RIM,5)
            pipe([(0,-84,0),(s*68,-80,0),(s*97,-75,0)],10,BELT)
            gem(s*88,-87,0,16,21,RIM,6)
        crest(0,-90,0,36)
    elif key=="B":
        for k in range(2):
            stack(0,13-k*23,[(-118,139,11,8),(-98,155,16),(60,155,17),(80,123,15)],
                  [CLOTH,SHADE,HIDE],12)
        for k in range(3):
            for i in range(-3,4):
                scale(i*42,-27+abs(i)*2,-73+k*47,25,48,16,HIDE if (i+k)%3 else EDGE,rim=TARNISH)
        pipe([(-179,-21,79),(-158,-21,79),(161,-21,79),(180,-21,79)],[51,61,61,51],
             [TARNISH,HIDE,TARNISH],12)
        for s in (-1,1):
            pipe([(s*181,-21+cos(t)*(5+3*t),79+sin(t)*(5+3*t)) for t in np.linspace(0,4*pi,31)],5,INK)
            pipe([(s*96,-21,79),(s*131,-21,79)],66,CLOTH,12)
            pipe([(s*112,-81,79),(s*104,-38,12),(s*104,-41,-85),(s*111,-16,-111)],12,BELT)
            crest(s*113,-87,79,19)
        for j in range(-2,3):
            x=j*36
            pipe([(x,-43,105),(x,-62,136),(x+13,-52,182-abs(j)*15)],[19,13,1],[EDGE,BONE],6)
        crest(0,-80,75,28)
        for s in (-1,1):
            pipe([(s*9,-41,16),(s*45,-43,-22),(s*43,-44,-61),(s*71,-39,-86)],[5,4,3,1],ARC,5)
    else:
        # Flat skin, still showing the scalloped wing membrane.
        half=[(0,-187),(48,-119),(74,-136),(85,-74),(127,-93),(126,-24),
              (174,-31),(154,34),(182,105),(127,81),(75,113),(58,147),(0,130)]
        outline=half+[(-x,z) for x,z in half[-2:0:-1]]
        def layer(k,d):
            return [(x*k,d+8*sin(z*.04)*k**2,z*k) for x,z in outline]
        rows=F.m.loft([layer(1,14),layer(1,-2),layer(.94,-6),layer(.55,-15)],
                      [FOLD,GOLD,HIDE],False)
        for row,depth,tile in [(rows[0][::-1],16,FOLD),(rows[-1],-16,HIDE)]:
            center=F.m.row([(0,depth,0)])[0]
            for i,v in enumerate(row):
                F.m.face(tile,[v,row[(i+1)%len(row)],center])
        for s in (-1,1):
            for j,(x,z) in enumerate(half[1:9:2]):
                pipe([(s*18,-17,95),(s*x*.67,-15,z*.54+36),(s*x,-3,z)],[9,6,1],EDGE,5)
            for j in range(4):
                scale(s*46,-21,-55+j*42,23,41,11,GEM,lean=s*6,rim=ARC)
        for j in range(5):
            scale(0,-26,-108+49*j,30,48,16,CLOTH if j%2 else SHADE,rim=GOLD)
        crest(0,-42,22,30)


def helmet():
    # Closed crown with cheek guards and a short neck skirt. Leave a beard opening.
    n=20
    profile=[(-109,119,142,11),(-61,117,140,10),(3,117,140,9),(54,116,139,9),
             (76,113,135,9),(112,106,124,10),(145,83,92,12),(168,53,57,10),(176,19,20,8)]
    grids=[]
    for inset in (0,7):
        grid=[]
        for j,(z,w,d,y) in enumerate(profile):
            row=ring(0,y,z-4*(inset>0),w-inset,d-inset,n)
            for i,(x,u,v) in enumerate(row):
                k=min(i,n-i)
                if k==3 and j<=4:
                    row[i]=(x,u-16,v-(11 if j>2 else 0))
                elif k<3 and j==4:
                    row[i]=(x,u-6,v-(14 if k==0 else 3))
            grid.append(row)
        grids.append(grid)
    outer,inner=[[F.m.row(row) for row in grid] for grid in grids]
    for j in range(len(profile)-1):
        skip=[i%n for i in range(-3,3)] if j<4 else ()
        F.m.join(outer[j],outer[j+1],([SHADE,HIDE,HIDE,SHADE,TARNISH,HIDE,HIDE,EDGE])[j],skip)
        F.m.join(inner[j+1],inner[j],INK,skip)
    F.m.join(inner[0],outer[0],TARNISH,[i%n for i in range(-3,3)])
    F.m.face(GOLD,outer[-1])
    F.m.face(INK,inner[-1][::-1])
    rim=[(i,3) for i in range(5)]+[(4,j) for j in range(2,-3,-1)]+[(i,-3) for i in range(4,-1,-1)]
    for (i,j),(k,q) in zip(rim,rim[1:]):
        F.m.face(TARNISH,[outer[i][j],outer[k][q],inner[k][q],inner[i][j]])
    pipe([grids[0][i][j] for i,j in rim],8,GOLD if key!="B" else INK,6)
    for s in (-1,1):
        # A pair of overlapping side panels hug the temples.
        for j in range(3):
            scale(s*105,-59,-56+j*51,50,64,18,HIDE if j%2 else SHADE,s*1.03,s*6,GOLD)
        if key=="A":
            pipe([(s*89,-44,90),(s*132,-32,104),(s*186,6,127),(s*212,74,151),
                  (s*214,152,193),(s*192,209,237)],
                 [46,46,36,26,15,1],[TARNISH,BONE,BONE,LIGHT,LIGHT],8)
            for i in range(3):
                pipe([(s*(123+i*18),-39+i*13,100+i*7),(s*(133+i*18),-32+i*13,104+i*7)],
                     48-i*3,GOLD if i!=1 else RIM,8)
            pipe([(0,-138,72),(s*53,-118,88),(s*96,-84,108),(s*137,-53,127)],
                 [15,19,18,5],[GOLD,GOLD,EDGE],6)
            pipe([(s*91,-84,89),(s*104,-99,26),(s*91,-112,-62),(s*67,-120,-95)],
                 [22,20,11,1],[TARNISH,GOLD,BONE],6)
            gem(s*103,-118,38,11,19,ARC)
            pipe([(s*81,-86,117),(s*48,-61,153),(0,-9,178)],7,GOLD,6)
        elif key=="B":
            # Raised dragon snout with amber eyes and exposed ivory canines.
            pipe([(s*108,-41,111),(s*130,-11,147),(s*150,34,192),(s*157,103,219),(s*148,182,232)],
                 [48,43,32,17,1],[TARNISH,EDGE,HIDE,BONE],7)
            for i in range(3):
                pipe([(s*118,1,77-53*i),(s*(152-i*7),59,99-64*i),(s*(196-i*17),125,129-71*i)],
                     [28,22,1],[HIDE,EDGE],6)
            pipe([(s*23,-142,61),(s*64,-128,79),(s*97,-87,107),(s*119,-45,112)],
                 [23,29,32,23],SHADE,6)
            pipe([(s*25,-155,70),(s*64,-153,82),(s*98,-120,103)],[2,10,1],ARC,5)
            pipe([(s*16,-145,83),(s*62,-137,106),(s*96,-104,129),(s*137,-64,152)],
                 [14,20,23,2],[TARNISH,HIDE,EDGE],6)
            pipe([(s*79,-117,65),(s*77,-137,22),(s*65,-136,-22)],[18,11,1],[BONE,LIGHT],6)
            pipe([(s*98,-86,58),(s*101,-104,3),(s*85,-107,-77)],[17,11,1],[TARNISH,BONE],6)
        else:
            # Fluted silver fins frame an open aurora diadem.
            for j in range(3):
                x=115-10*j
                pipe([(s*96,-45,9+j*31),(s*(x+22),-28,47+j*43),(s*(x+61),17,93+j*57)],
                     [20,24,1],[TARNISH,GOLD if j!=1 else EDGE],5)
            pipe([(s*93,-75,61),(s*111,-93,6),(s*119,-74,-76)],
                 [18,19,8],[GOLD,TARNISH],6)
            gem(s*117,-91,-65,13,45,ARC)
            pipe([(0,-135,88),(s*47,-125,106),(s*93,-84,128),(s*127,-39,177)],
                 [11,14,13,2],GOLD,6)
    if key=="A":
        pipe([(0,-122,81),(0,-112,123),(0,-71,155),(0,-4,177),(0,79,157),
              (0,130,113),(0,148,54),(0,149,-80)],13,TARNISH,7)
        pipe([(0,-140,77),(0,-143,24),(0,-142,-18)],[12,9,4],GOLD,6)
        crest(0,-149,99,26)
    elif key=="B":
        for j in range(4):
            pipe([(0,-87+61*j,[137,169,169,133][j]),(0,-59+60*j,[189,207,198,163][j]),
                  (0,-12+69*j,247-j*16)],[23,21,1],[CLOTH,EDGE],6)
        F.m.loft([ring(0,y,z,w,d,8) for z,y,w,d in [(44,-141,44,24),(63,-148,53,33),
                  (80,-146,45,33),(105,-132,34,24),(146,-105,16,15)]],
                 [TARNISH,HIDE,SHADE,EDGE])
        for s in (-1,1):
            gem(s*22,-173,69,9,6,INK,6)
            pipe([(s*34,-150,57),(s*32,-159,32)],[8,1],BONE,5)
    else:
        for j in range(-2,3):
            h=141-abs(j)*29
            x,y=j*42,-118+abs(j)**2*12
            pipe([(x,y,95),(x*1.23,y+6,139),(x*1.42,y+25,148+h*.54),
                  (x*1.58,y+61,153+h)],[25,29,20,1],[GOLD,GEM,ARC if j%2==0 else BONE],5)
        crest(0,-141,102,32)


def sleeve(s):
    F.m.region="sleeve"
    def pt(t,r,y):
        return (s*(206+t*.64+r*.78),y,211-t*.78+r*.64)
    def cuff(t,w,d):
        return [pt(t,s*w*sin(a),-d*cos(a)) for a in (i*TAU/12 for i in range(12))]
    F.m.loft([cuff(*row) for row in [(248,74,70),(264,75,77),(264,102,103),
              (250,105,108),(201,107,111),(91,123,127),(8,112,121),(-56,64,86)]],
             [INK,SHADE,GOLD,CLOTH,SHADE,HIDE,SHADE])
    if key=="A":
        for i in range(3):
            t=189-i*56
            F.m.loft([cuff(t,133,138),cuff(t-13,135,139),cuff(t-83,114,121)],
                     [GOLD,HIDE if i%2 else EDGE],False)
            pipe([pt(t-11,18,-135),pt(t-10,30,-139)],9,RIM,6)
    elif key=="B":
        for i in range(3):
            t=187-i*59
            F.m.loft([cuff(t,142,139),cuff(t-11,143,140),cuff(t-87,113,121)],
                     [TARNISH,SHADE if i%2 else HIDE],False)
            pipe([pt(t-45,103,0),pt(t-76,146,24),pt(t-108,167,62)],[31,20,1],[EDGE,BONE],6)
            pipe([pt(t,44,-129),pt(t-35,82,-99),pt(t-71,108,-57)],[6,5,1],RIM)
    else:
        for i in range(2):
            t=200-i*77
            F.m.loft([cuff(t,123,129),cuff(t-12,125,130),cuff(t-93,111,117)],
                     [GOLD,CLOTH if i==0 else FOLD],False)
        for i in range(3):
            pipe([pt(58,74,55-i*59),pt(9,118,57-i*61),pt(-70+i*29,138,67-i*64)],
                 [34,28,1],[GEM,EDGE if i!=1 else BONE],5)
    F.m.region="body"


def tunic():
    stack(0,0,[(-350,235,148,0,16),(-335,239,151,0,16),(-265,218,141),
               (-148,191,128),(-84,186,130),(42,220,146),(164,257,157),(251,264,141),
               (299,197,121),(318,113,95),(342,105,97),(342,83,74),(208,148,99)],
          [GOLD,FOLD,SHADE,HIDE,SHADE,HIDE,SHADE,HIDE,FOLD,CLOTH,GOLD,INK],16,False)
    stack(0,0,[(202,147,99),(209,153,103)],INK)
    for s in (-1,1):
        sleeve(s)
        if RIMEFANG and key=="A":
            F.undersleeve(s)
    # Cover the slope from the clavicles to the neck on both body meshes.
    # The front of the collar drops below the jaw and the back sits higher.
    stack(0,0,[(286,275,155,0,33),(319,261,147,0,26),(359,222,131,0,20),
               (387,165,116,0,19),(393,127,111,0,17),(391,102,96,0,15),(326,98,88)],
          [FOLD,CLOTH,FUR if key=="A" else CLOTH,TUFT if key=="A" else FOLD,GOLD,INK],16,False)
    if key=="A":
        ruff(0,0,357,222,143,76,28,28)
        ruff(0,0,383,164,121,54,21,20)
    else:
        band(0,0,351,239,139,10,TARNISH if key=="B" else GOLD,0,19,16)
    # A full cuirass continues around the back, visible from the chase camera.
    for i,(z,w,d) in enumerate([(-263,226,146),(-189,213,144),(-36,206,146),(34,221,156),
                                  (104,241,163),(174,258,161),(229,257,153)]):
        count=12 if key!="A" else 16
        if key=="C" and i<2:
            continue
        shades={"A":(HIDE,HIDE,EDGE,HIDE),"B":(SHADE,HIDE,SHADE,HIDE),"C":(SHADE,HIDE,GEM,HIDE)}
        course(0,z,w,d,count,64 if key=="A" else 83,88,shades[key],.5*(i%2),
               12,17,rim=GOLD if key=="A" else TARNISH if key=="B" else EDGE)
    F.m.region="belt"
    band(0,0,-107,212,158,86,BELT if key!="C" else CLOTH,0,0,16)
    for z in (-145,-69):
        band(0,0,z,214,160,9,TARNISH if key=="B" else GOLD,0,0,16)
    for s in (-1,1):
        for x,y in [(76,-149),(151,-113)]:
            pipe([(s*x,y,-151),(s*x,y,-63)],14,SHADE if key!="B" else CLOTH,5)
            gem(s*x,y-13,-104,9,10,RIM,6)
    crest(0,-165,-105,39)
    F.m.region="body"
    if key=="A":
        # White wolf mantle, paired tooth pendants, and an ice axe motif.
        stack(0,0,[(241,249,176,0,66),(284,216,154,0,39),(336,131,113)], [FUR,TUFT],16,False)
        ruff(0,0,288,238,163,84,29,68)
        ruff(0,0,316,192,146,71,23,44)
        for s in (-1,1):
            pipe([(s*167,-139,204),(s*99,-175,159),(s*35,-189,140)],14,BELT,6)
            for i in range(3):
                x,z=73+i*33,165+i*14
                y=-182+i*12
                pipe([(s*x,y,z),(s*(x+4),y-13,z-30),(s*(x-14),y-12,z-79+i*6)],
                     [14,12,1],[RIM,BONE],6)
            pipe([(s*84,-170,88),(s*62,-182,47),(s*5,-181,4)],[8,8,4],GOLD)
            pipe([(s*75,-154,-156),(s*81,-163,-250),(s*95,-152,-331)],11,BELT)
            gem(s*80,-176,-242,12,19,RIM)
        crest(0,-191,128,54)
    elif key=="B":
        # Layered gorget and a winged dragon's eye over the chest.
        stack(0,0,[(227,245,174,0,65),(253,231,161,0,61),(290,207,145,0,31),
                   (320,150,121),(345,117,109)],[TARNISH,FOLD,CLOTH,CLOTH],16,False)
        ruff(0,0,309,195,143,59,23,40)
        for s in (-1,1):
            for i in range(3):
                pipe([(s*20,-188,137-i*35),(s*108,-173,171-i*36),(s*(203-16*i),-117,225-i*42)],
                     [19,21,2],[TARNISH if i!=1 else GOLD,EDGE],5)
            pipe([(s*156,-119,-159),(s*154,-139,-251),(s*164,-122,-354)],
                 [35,34,2],CLOTH,4)
            pipe([(s*153,-157,-161),(s*155,-173,-251),(s*164,-124,-353)],
                 [5,5,1],RIM,5)
        scale(0,-181,72,69,110,23,SHADE,rim=GOLD)
        crest(0,-205,122,62)
        for j in range(3):
            gem(0,-179,-184-49*j,21,33,TARNISH)
    else:
        # Purple mantle, asymmetric baldric, and a split skirt with gilt hems.
        stack(0,0,[(205,248,181,49,43),(247,234,171,31,42),(302,185,142,12,31),
                   (324,145,120),(346,109,103)],[FOLD,CLOTH,FOLD,CLOTH],16,False)
        band(0,0,206,252,184,12,GOLD,49,43,16)
        ruff(0,0,310,175,135,49,19,41)
        pipe([(-206,-134,223),(-140,-180,155),(-37,-188,62),(60,-176,-21),(108,-131,-82)],
             [24,36,33,31,21],FOLD,6)
        for s in (-1,1):
            pipe([(-192+s*17,-152,223+s*15),(-140+s*20,-209,155+s*15),(-37+s*21,-217,62+s*16),
                  (60+s*19,-201,-21+s*16),(103+s*18,-153,-71+s*16)],5,GOLD)
            pipe([(s*63,-126,-142),(s*71,-128,-267),(s*49,-150,-420)],
                 [53,67,2],CLOTH,4)
            pipe([(s*63,-178,-142),(s*71,-195,-267),(s*49,-152,-419)],[7,6,1],GOLD,4)
            crest(s*71,-196,-279,22)
        crest(-132,-209,151,46)
        for j in range(3):
            gem(40+j*39,-200+j*10,111+j*16,11,34-j*6,ARC,4,13)
    # Silver ridge and a glowing dorsal scale.
    for s in (-1,1):
        pipe([(0,193,45),(s*95,163,128),(s*163,119,216)],9,GOLD,5)
    E.crystal((0,185,121),41,64,16,pi)
    if RIMEFANG and key=="A":
        skin.tailor(F.m)


def pants():
    F.m.region="hips"
    stack(0,0,[(209,157,81),(290,216,130),(382,199,132),(439,185,119),(445,165,106),(311,145,89)],
          [SHADE,HIDE,SHADE,GOLD,INK],16,False)
    stack(0,0,[(299,156,103),(314,158,105)],INK)
    band(0,0,387,206,136,65,BELT if key!="C" else CLOTH,0,10,16)
    band(0,0,408,205,138,9,GOLD,0,10,16)
    crest(0,-140,376,32)
    for s in (-1,1):
        x=s*111
        F.m.region="leg"
        stack(x,0,[(-405,68,81),(-338,73,82),(-220,81,88),(-139,92,98),(-60,79,85),
                   (14,85,91),(89,94,101),(171,104,114),(261,112,124),(305,99,112)],
              [BELT,SHADE,BELT,SHADE,HIDE,FOLD if key=="C" else HIDE,HIDE,SHADE,HIDE])
        F.m.region="boot"
        stack(x,-42,[(-461,76,134),(-448,86,145),(-422,86,145),(-389,80,127)],
              [INK,BELT,TARNISH])
        F.m.loft([ring(x,y,z,w,d) for z,y,w,d in [(-404,-44,83,139),(-374,-51,81,130),
                  (-350,-38,76,111),(-316,-4,71,86)]],[HIDE,EDGE,SHADE])
        band(x,-89,-390,79,99,19,GOLD if key!="B" else TARNISH)
        F.m.region="leg"
        band(x,0,-319,82,94,34,BELT,s*14)
        for i in range(3):
            course(x,120+57*i,94+i*7,110+i*7,9,39,62,HIDE if i!=1 else SHADE,.5*(i%2),rim=EDGE)
        band(x,0,245,118,133,35,BELT if key!="C" else CLOTH,18*s)
        band(x,0,234,119,135,6,GOLD,18*s)
        if key=="A":
            ruff(x,0,-222,86,94,66,15)
            for j in range(3):
                course(x,-161+56*j,88,101,9,38,69,HIDE if j%2 else EDGE,j*.5,rim=GOLD)
            ruff(x,0,72,91,106,48,16)
        elif key=="B":
            for j in range(4):
                z=-240+59*j
                stack(x,0,[(z,94,106,0,31),(z+9,95,107,0,31),(z+79,89,96,0,13)],
                      [TARNISH,HIDE if j%2 else SHADE],10,False)
                scale(x,-107,z+25,53,65,15,HIDE,0,0,GOLD)
            band(x,0,-287,90,101,27,CLOTH)
            for j in range(2):
                pipe([(x+s*76,0,-56-j*92),(x+s*96,22,-17-j*92),(x+s*113,76,26-j*92)],
                     [23,15,1],[EDGE,BONE],6)
        else:
            for i in range(5):
                w=86+9*sin(.67*i)
                band(x,0,-272+48*i,w,w+8,57,FOLD if i%2 else CLOTH,s*(-18 if i%2 else 18))
                band(x,0,-258+48*i,w+2,w+10,7,GOLD,s*(-18 if i%2 else 18))
            scale(x,-103,-89,48,183,21,GEM,rim=GOLD)
            gem(x,-122,-150,10,92,ARC)
            ruff(x,0,-261,87,94,43,13)
        F.m.region="knee"
        scale(x,-108,16,84,123,24,TARNISH if key!="C" else GOLD,rim=GOLD)
        scale(x,-127,24,72,107,20,SHADE if key!="A" else HIDE,rim=EDGE)
        crest(x,-144,0,34 if key!="B" else 40)
        if key=="B":
            pipe([(x,-135,-33),(x,-160,-72),(x,-149,-107)],[17,11,1],BONE)


def overlays(folder):
    pos=W.fill_gaps(W.rasterize_positions(*W.load_obj(fit.DUMPS/"player_body_0.obj"),W.SIZE))
    colors=F.palette()**2.2
    x,y,z=np.nan_to_num(pos*10000,nan=500).transpose(2,0,1)
    for item,source in [("tunic","ArmorLeatherChest_ChestTex"),("pants","ArmorLeatherLegs_LegsTex")]:
        mask=W.load_mask(str(fit.DUMPS/(source+".png")))
        torso=item=="tunic"
        edge,depth=scales.fish_scales(pos,0 if torso else np.sign(x)*.0011,0,.002 if torso else .001)
        base=HIDE if torso or key=="A" else FOLD
        tiles=[(np.ones_like(z),colors[base]),((edge<.00014)*.83,colors[SHADE]),
               ((depth>.55)*.55,colors[EDGE]),((edge<.00005)*.66,colors[INK])]
        if torso:
            tiles+=[(abs(z-125)<5,colors[BELT]),(abs(abs(z-125)-4)<.8,colors[GOLD]),
                    ((abs(x)>32)&(z<148),colors[CLOTH]),((abs(x)>38)&(z<137),colors[BELT])]
        else:
            tiles+=[(z<44,colors[SHADE]),(z<17,colors[BELT]),((z<53)&((z+x*.3)%8<1.5),colors[EDGE])]
        img=W.composite(tiles,256)
        img[...,3]*=(mask>.5)&np.isfinite(pos[...,0])
        if torso:
            img[...,3]*=(z>100)&(z<177)
        img[img[...,3]==0]=0
        assert (img[...,3]>.5).sum()>1000
        W.save_rgba(img,str(folder/(item+"_body_overlay.png")))


def export(ob,path,weights=None):
    B.refresh()
    stats=B.export_vmesh(ob,str(path),weights)
    assert verify_vmesh.check(path)
    p,n,uv,t,faces=B.read_vmesh(path)
    assert all(np.isfinite(arr).all() for arr in (p,n,uv,t))
    return stats


def make_set(k,idx,root,report):
    global key
    key=F.style=k
    F.COLORS[k]=COLORS[k]
    coll=B.collection(k+"  /  "+NAMES[k])
    folder=root/k
    for sub in ("meshes","icons","textures","renders"):
        (folder/sub).mkdir(exist_ok=True,parents=True)
    for j,make in enumerate((leather,helmet,tunic,pants)):
        item=make.__name__
        name="dragon_"+item
        F.m=F.Model()
        make()
        mat=F.atlas(folder/"textures"/name,230+idx*10+j)
        mat.node_tree.nodes["EmissionStrength"].outputs[0].default_value=2.35
        ob=F.m.object(k+" • "+item,mat,coll,[238,220,153,162][j])
        B.refresh()
        check_contact(ob.data)
        if item=="helmet" and (not RIMEFANG or "--worn" in sys.argv):
            F.check_head(ob,fit.DUMPS)
        if item in ("tunic","pants"):
            worn,weights=skin.fit(ob,F.m.regions,item)
            worn.rotation_euler.x=pi/2
            worn.scale=(.01,)*3
            report[ob.name+" worn"]=export(worn,folder/"meshes"/(name+"_worn.vmesh"),weights)
            mesh=worn.data
            bpy.data.objects.remove(worn,do_unlink=True)
            bpy.data.meshes.remove(mesh)
        shot=folder/"renders"/(name+".png")
        E.shot(ob,shot,[-25,-28,-18,-21][j],[21,8,12,10][j],[-17,0,0,-4][j],
               355 if QUICK else 850,3 if QUICK else 18)
        img=bpy.data.images.load(str(shot))
        img.scale(128,128)
        B.save_png(img,str(folder/"icons"/shot.name))
        bpy.data.images.remove(img)
        img=bpy.data.images.load(str(folder/"icons"/shot.name))
        alpha=np.array(img.pixels[:]).reshape(128,128,4)[:,:,3]
        assert alpha.max()==1 and alpha[[0,-1]].max()==alpha[:,[0,-1]].max()==0
        bpy.data.images.remove(img)
        if item!="helmet":
            ob.rotation_euler.x=-pi/2
        report[ob.name]=export(ob,folder/"meshes"/(name+".vmesh"))
        ob.rotation_euler.x=0
        ob.location=((idx-1)*1.1,0,[1.60,1.04,.37,-.53][j])
    if not RIMEFANG or "--worn" in sys.argv:
        overlays(folder/"textures")


def previews(root,scene):
    # Use the actual weighted exports. No reference player geometry is saved.
    fit.OUT=root
    for light in scene.objects:
        if light.type=="LIGHT":
            light.location*=2
            light.data.energy*=4.7
            light.data.size*=1.9
    scene.camera.data.ortho_scale=2.56
    scene.render.resolution_x=305 if QUICK else 752
    scene.render.resolution_y=545 if QUICK else 1344
    scene.cycles.samples=3 if QUICK else 17
    for k in (["A"] if RIMEFANG else NAMES):
        worn=[]
        for item in ["tunic","pants"]:
            path=root/k/"meshes"/("dragon_"+item+"_worn.vmesh")
            pos,n,uv,t,subs=B.read_vmesh(path)
            mesh=bpy.data.meshes.new(item)
            mesh.from_pydata(pos*[-100,100,100],[],subs[0][:,::-1].tolist())
            mesh.update()
            layer=mesh.uv_layers.new()
            for loop in mesh.loops:
                layer.data[loop.index].uv=uv[loop.vertex_index]
            mesh.materials.append(bpy.data.objects[k+" • "+item].active_material)
            worn.append(B.link(bpy.data.objects.new("Fitted "+item,mesh)))
        helm=bpy.data.objects[k+" • helmet"]
        helm.location=(.00031,-.056485,1.86912)
        helm.rotation_euler=(-.00444,0,0)
        center=Vector((0,0,1.08))
        for i,az in enumerate([-15,27,155][:2 if QUICK else 3]):
            body=B.link(bpy.data.objects.new("Mannequin",fit.reference_mesh(i%2)))
            body.data.materials.append(fit.overlay_material(k))
            B.hide_all_but([body,helm]+worn)
            rot=Matrix.Rotation(radians(az),3,"Z")@Matrix.Rotation(radians(85),3,"X")
            scene.camera.rotation_euler=rot.to_euler()
            scene.camera.location=center+rot@Vector((0,0,5))
            scene.render.filepath=str(root/k/"renders"/f"worn_{i}.png")
            bpy.ops.render.render(write_still=True)


def main():
    scene=E.studio()
    root=DEST if QUICK else OUT
    if RIMEFANG:
        root=HERE.parents[1]/"dist"/"RimefangProof" if QUICK else HERE/"moder"/"rimefang"
    report={}
    for idx,k in enumerate(NAMES):
        if RIMEFANG and k!="A":
            continue
        make_set(k,idx,root,report)
    if RIMEFANG:
        for ob in scene.objects:
            if ob.type=="MESH":
                ob.location.x=0
        if not QUICK:
            assets=HERE.parents[1]/"BossSpoils"/"Assets"
            for sub in ("icons","meshes","textures"):
                for src in (root/"A"/sub).glob("*"):
                    if src.name.startswith("dragon_") or ("--worn" in sys.argv and src.name.endswith("_body_overlay.png")):
                        shutil.copyfile(src,assets/sub/"moder"/src.name)
    (root/"meshes.json").write_text(json.dumps(report,indent=2)+"\n")
    for ob in scene.objects:
        ob.hide_render=False
        if ob.type in ("LIGHT","CAMERA"):
            ob.hide_set(True)
    scene.camera.location=(0,-5,.40)
    scene.camera.rotation_euler=(pi/2,0,0)
    scene.camera.data.ortho_scale=3.42
    scene.render.filepath="//overview.png"
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            view=area.spaces.active
            view.shading.color_type="TEXTURE"
            view.overlay.show_overlays=False
            view.region_3d.view_rotation=Matrix.Rotation(pi/2,3,"X").to_quaternion()
            view.region_3d.view_location=(0,0,.4)
            view.region_3d.view_distance=2.94
            view.region_3d.view_perspective="ORTHO"
    if not QUICK:
        bpy.context.preferences.filepaths.save_version=0
        bpy.context.preferences.filepaths.file_preview_type="NONE"
        bpy.ops.wm.save_as_mainfile(filepath=str(root/("Rimefang.blend" if RIMEFANG else "High Pass.blend")),compress=True)
    if not RIMEFANG or "--worn" in sys.argv:
        previews(root,scene)


if __name__=="__main__":
    main()
