"""Fit the Stormcrest and Rimefang meshes to the Valheim player's bind pose.

Coordinates here are millimetres, Z up, front -Y. The dimensions include
clearance for both player models. Preserve the art mesh UVs and all details.
"""
from math import pi
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bslib as B
import verify_vmesh

# Laid-out shirt sleeves hang closer to vertical below the shoulder plates.
# The fitted mesh follows the measured upper arm and forearm instead.
CUFF_X = .36
CUFF_Z = (1-CUFF_X**2)**.5


def tailor(model):
    """Take in the tunic before UV projection, preserving the sleeves and collar.

    Keep room for the wider hips on model 1 and the upper back on model 0.
    Compress raised detail beyond the leather separately from the body shell.
    """
    levels = [-365, -295, -190, -145, -80, 42, 164, 251, 324, 390]
    width = [.94, .94, .934, .907, .895, .904, .935, .95, .98, 1.]
    depth = [.925, .925, .923, .927, .925, .876, .885, .895, .935, 1.]
    base = [149, 144, 134, 128, 129, 146, 157, 141, 115, 111]
    for i, ((x,y,z), region) in enumerate(zip(model.v, model.regions, strict=True)):
        if region in ("sleeve","undersleeve"):
            continue
        w, d, r = (float(np.interp(z, levels, curve)) for curve in (width, depth, base))
        excess = max(0, abs(y)-r)
        relief = .43 if y < 0 else .32
        model.v[i] = (x*w, (y-np.sign(y)*excess*relief)*d, z)


def blend(a, b, t):
    t = min(1., max(0., t))
    return (a, b, t) if t <= .5 else (b, a, 1.-t)


def tunic(x, y, z, region, side, sign):
    if region == "undersleeve":
        t = 200+(abs(x)-334)*CUFF_X-(z-55)*CUFF_Z
        r = (abs(x)-334)*CUFF_Z+(z-55)*CUFF_X
        # Elbow and wrist are 335 and 608 mm down the arm. A gradual
        # transition around the joint keeps the inner elbow from pinching.
        p = (sign*(229+.525*t+.851*r),63+y,1619-.851*t+.525*r)
        return p, blend(side+"Arm", side+"ForeArm", (t-268)/134)
    if region == "sleeve":
        # Pivot the layered sleeve from the presentation pose to the
        # shoulder-elbow line. The high edge partly follows the clavicle.
        t = (abs(x)-206)*.64 - (z-211)*.78
        r = (abs(x)-206)*.78 + (z-211)*.64
        # Nest the overlapping plates closer to the upper arm. Taper
        # toward the elbow, leaving extra depth for the biceps and cuff.
        t *= .84
        r *= np.interp(t, [0, 130, 232], [.82, .73, .80])
        depth = np.interp(t, [0, 130, 178, 232], [.87, .84, 1.04, 1.04])
        center = np.interp(t, [0, 130, 232], [58, 70, 58])
        p = (sign*(229+.525*t+.851*r), center+y*depth, 1619-.851*t+.525*r)
        return p, blend(side+"Shoulder", side+"Arm", (t+85)/165)

    # Contour the hide to the ribcage and widen the hem around the hips.
    waist = [-365, -296, -157, -81, 42, 164, 251, 305, 347]
    width = np.interp(z, waist, [1.19,1.2,1.25,1.17,1.12,1.06,1.02,1.05,1.07])
    depth = np.interp(z, waist, [1.4,1.44,1.31,1.25,1.33,1.49,1.48,1.37,1.2])
    center = np.interp(z, waist, [12,15,6,7,15,23,35,41,47])
    p = (x*width, center+y*depth, z+1360)
    if region == "belt":
        # Keep the buckle and pouch on the waist, even when the torso twists.
        return p, blend("Spine", "Spine1", .24)
    if z < -195:
        return p, blend("Hips", "Spine", (z+301)/106)
    if z < 20:
        return p, blend("Spine", "Spine1", (z+166)/186)
    return p, blend("Spine1", "Spine2", (z-20)/150)


def pants(x, y, z, region, side, sign):
    thigh, shin, foot = side+"UpLeg", side+"Leg", side+"Foot"
    if region == "hips":
        # Tuck the waistband inside the tunic. Keep a raised buckle when
        # the pants are worn alone, with room under the stitched hem.
        y = max(y, -135) + .4*min(0, y+135)
        p = (x*1.16, 10+y*(1.3 if y>0 else 1.21), 600+z*1.2)
        return p, blend("Hips", "Spine", (z-353)/170)
    if region == "boot":
        # A separate foot keeps the sole rigid and the tip over the toes.
        h = (z+461)*1.14-5
        p = (sign*(114+(abs(x)-111)*1.14), 39+y*1.30, h)
        return p, blend(foot, shin, (h-122)/145)

    levels = [-404,-342,-226,-142,-58,0,84,171,263,304]
    height = np.interp(z,levels,[68,150,296,405,525,600,710,805,910,1008])
    center = np.interp(z,levels,[47,72,89,89,72,52,29,13,8,10])
    width = np.interp(z,levels,[1.23,1.06,1.15,1.13,1.22,1.15,1.2,1.24,1.19,1.21])
    depth = np.interp(z,levels,[1.29,1.12,1.21,1.23,1.36,1.46,1.41,1.38,1.36,1.58])
    # Continue the last segment into the waistband for the top of the leg.
    if z > levels[-1]:
        height += z-levels[-1]
    if region == "knee":
        # One blend across the whole plate so it pivots without crumpling.
        p = (sign*113+(x-sign*111), y-2, z+600)
        return p, blend(shin, thigh, .45)
    # Keep the inseam from crossing under the opposite leg.
    radial = sign*x - 111
    if radial < 0:
        width = min(width, 105 / max(-radial, 1))
    p = (sign*(114+radial*width), center+y*depth, height)
    if height < 265:
        weights = blend(foot, shin, (height-95)/145)
    elif height < 755:
        weights = blend(shin, thigh, (height-534)/141)
    else:
        weights = blend(thigh, "Hips", (height-889)/158)
    return p, weights


def fit(ob, regions, item):
    fitted = ob.copy()
    fitted.data = ob.data.copy()
    B.link(fitted)
    fitted.name = "Stormcrest worn " + item
    fitted.location = (0,0,0)
    fitted.rotation_euler = (0,0,0)
    weights = []
    transform = tunic if item == "tunic" else pants
    for vertex, region in zip(fitted.data.vertices, regions, strict=True):
        x,y,z = vertex.co*1000
        side, sign = ("Left",1) if x>0 else ("Right",-1)
        point, weight = transform(x,y,z,region,side,sign)
        vertex.co = np.array(point)*.001
        weights.append(weight)
    fitted.data.update()
    return fitted, weights


def export(ob, regions, item, meshes):
    fitted, weights = fit(ob, regions, item)
    # The body mesh uses 100:1 object scale and -90 degrees X. Invert
    # those transforms before bslib converts from Blender to Unity axes.
    fitted.rotation_euler.x = pi/2
    fitted.scale = (.01,)*3
    B.refresh()
    path = str(meshes / f"mystical_leather_{item}_worn.vmesh")
    B.export_vmesh(fitted, path, weights)
    assert verify_vmesh.check(path)
    data = fitted.data
    bpy.data.objects.remove(fitted, do_unlink=True)
    bpy.data.meshes.remove(data)


if __name__ == "__main__":
    # Rebuild only the two skins without rendering or changing the icons.
    import first_hunt as F
    B.reset_scene()
    F.style = "B"
    for item, model, density in [("tunic",F.tunic,131),("pants",F.pants,142)]:
        F.m = F.Model()
        model()
        ob = F.m.object(item, bpy.data.materials.new(item), B.collection(item), density)
        export(ob, F.m.regions, item, F.HERE.parents[1]/"BossSpoils/Assets/meshes/eikthyr")
