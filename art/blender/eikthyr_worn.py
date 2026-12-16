"""
Paints the "worn" look of the Mystical Leather Tunic and Pants.

Valheim draws chest and leg armor by repainting the player's body with 256x256
textures that share the body's UV layout. The mod dyes the vanilla leather
textures charcoal at runtime and lays these overlays on top, matching the ground
models: a fur collar, glowing lacing, a belt with a bone buckle, Thunderstag runes,
glowing stitching, and crossed shin wraps laced with glowing cord.

To place the patterns on the body this script needs the player's body mesh and the
vanilla leather armor masks, which the mod writes when "Developer / Dump reference
data on main menu" is on (or with the console command bossspoils_dump). Those
dumps are game assets and stay out of the repository; only the overlays, which are
our own paint, are written to BossSpoils/Assets.

Run:  blender -b --factory-startup --python art/blender/eikthyr_worn.py -- [dump folder]
"""

import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT_DIR = os.path.join(ROOT, "BossSpoils", "Assets", "textures", "eikthyr")
DEFAULT_DUMPS = r"E:\SteamLibrary\steamapps\common\Valheim\BepInEx\plugins\BossSpoils\dumps"

SIZE = 256
SUPERSAMPLE = 4
GLOW = np.array([0.42, 0.8, 0.98])       # bright storm blue, matches the ground models' emission
GLOW_DIM = np.array([0.28, 0.55, 0.72])   # stitching


def dump_dir():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return args[0] if args else os.environ.get("BOSSSPOILS_DUMPS", DEFAULT_DUMPS)


# --------------------------------------------------------------------------- inputs

def load_obj(path):
    """Body OBJ written by DumpCommand: Unity mesh space with x mirrored, z up, front is -y."""
    v, vt, tris = [], [], []
    with open(path) as f:
        for line in f:
            if line.startswith("v "):
                v.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("vt "):
                vt.append([float(x) for x in line.split()[1:3]])
            elif line.startswith("f "):
                corners = [c.split("/") for c in line.split()[1:]]
                ids = [(int(c[0]) - 1, int(c[1]) - 1) for c in corners]
                for k in range(1, len(ids) - 1):
                    tris.append((ids[0], ids[k], ids[k + 1]))
    return np.array(v), np.array(vt), tris


def load_mask(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return px[..., 3]  # bottom-up rows, like UVs


def rasterize_positions(v, vt, tris, size):
    """For every texel centre, the body position that maps to it (NaN where none does)."""
    pos = np.full((size, size, 3), np.nan, dtype=np.float64)
    for tri in tris:
        p = np.array([v[a] for a, _ in tri])
        t = np.array([vt[b] for _, b in tri]) * size - 0.5
        x0, y0 = np.floor(t.min(0)).astype(int)
        x1, y1 = np.ceil(t.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
        if abs(d) < 1e-12:
            continue
        l0 = ((t[1, 1] - t[2, 1]) * (xs - t[2, 0]) + (t[2, 0] - t[1, 0]) * (ys - t[2, 1])) / d
        l1 = ((t[2, 1] - t[0, 1]) * (xs - t[2, 0]) + (t[0, 0] - t[2, 0]) * (ys - t[2, 1])) / d
        l2 = 1 - l0 - l1
        inside = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
        if not inside.any():
            continue
        P = l0[..., None] * p[0] + l1[..., None] * p[1] + l2[..., None] * p[2]
        sel_y, sel_x = ys[inside], xs[inside]
        pos[sel_y, sel_x] = P[inside]
    return pos


def fill_gaps(pos, iterations=3):
    """Grow positions a few texels outwards so filtering at UV seams never samples nothing."""
    for _ in range(iterations):
        missing = np.isnan(pos[..., 0])
        if not missing.any():
            break
        grown = pos.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            shifted = np.roll(np.roll(pos, dy, 0), dx, 1)
            take = missing & np.isnan(grown[..., 0]) & ~np.isnan(shifted[..., 0])
            grown[take] = shifted[take]
        pos = grown
    return pos


def upsample(pos, factor):
    """Nearest-neighbour upsample for supersampling the patterns."""
    return np.repeat(np.repeat(pos, factor, 0), factor, 1)


# --------------------------------------------------------------------------- pattern helpers

def segment_distance(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / max(L, 1e-12), 0, 1)
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))


def strokes_distance(px, py, strokes):
    d = np.full(px.shape, np.inf)
    for stroke in strokes:
        for a, b in zip(stroke[:-1], stroke[1:]):
            d = np.minimum(d, segment_distance(px, py, a, b))
    return d


def line_alpha(distance, half_width, soft):
    return np.clip((half_width + soft - distance) / max(soft, 1e-9), 0, 1)


def rune_alpha(pos, center_x, center_z, scale, front_only=True, half_width=0.075):
    """The Thunderstag rune projected onto the body from the front."""
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    u = (x - center_x) / scale
    w = (z - center_z) / scale
    d = strokes_distance(u, w, B.THUNDERSTAG_RUNE)
    a = line_alpha(d, half_width, 0.05)
    if front_only:
        a = a * np.clip((-y + 0.0001) / 0.0004, 0, 1)
    return np.nan_to_num(a)


def band_alpha(z, z_center, half_height, soft=0.00008):
    return np.nan_to_num(np.clip((half_height + soft - np.abs(z - z_center)) / soft, 0, 1))


def dashes(t, period, duty=0.55):
    return (np.mod(t, period) < period * duty).astype(np.float64)


def composite(layers, size):
    """Layers of (alpha, rgb), painted in order. Returns straight-alpha RGBA."""
    rgb = np.zeros((size, size, 3))
    alpha = np.zeros((size, size))
    for a, color in layers:
        a = np.clip(np.nan_to_num(a), 0, 1)
        rgb = rgb * (1 - a[..., None]) + np.asarray(color) * a[..., None]
        alpha = alpha + a * (1 - alpha)
    # rgb is premultiplied; turn it back into straight colour.
    rgb = np.where(alpha[..., None] > 1e-6, rgb / np.maximum(alpha[..., None], 1e-6), 0)
    return np.concatenate([np.clip(rgb, 0, 1), alpha[..., None]], axis=-1)


def downsample(img, factor):
    h, w, c = img.shape
    premult = img.copy()
    premult[..., :3] *= premult[..., 3:4]
    small = premult.reshape(h // factor, factor, w // factor, factor, c).mean(axis=(1, 3))
    a = small[..., 3:4]
    small[..., :3] = np.where(a > 1e-6, small[..., :3] / np.maximum(a, 1e-6), 0)
    return small


def save_rgba(pixels, path):
    h, w, _ = pixels.shape
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.colorspace_settings.name = "sRGB"
    img.pixels[:] = pixels.astype(np.float32).ravel()
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


# --------------------------------------------------------------------------- designs

def garment_extent(pos, mask):
    """Height range and lateral half-width of the body area a vanilla garment covers."""
    m = (mask > 0.5) & ~np.isnan(pos[..., 0])
    z = pos[..., 2][m]
    x = pos[..., 0][m]
    return float(z.min()), float(z.max()), float(np.abs(x).max())


# Colours of the ground models (eikthyr_items.py), as they read on the dyed leather.
STRAP = np.array([0.075, 0.062, 0.058])
STRAP_EDGE = np.array([0.03, 0.026, 0.026])
BONE = np.array([0.72, 0.66, 0.54])
BONE_SHADE = np.array([0.42, 0.37, 0.29])
FUR = np.array([0.6, 0.6, 0.6])
FUR_DARK = np.array([0.3, 0.3, 0.32])

# Body landmarks in the dump's units (0.0001 is about 1 cm on a 2 m tall body),
# measured from the vanilla leather armor masks: the tunic runs from the hips
# (z 0.0106) up the neck, its sleeves end near |x| 0.0034; the legs run from
# the feet to the waist (z 0.013), knees at about z 0.005.
TUNIC_HEM = 0.0107
BELT_Z = 0.0122
COLLAR_Z = 0.0172
LACING_TOP = 0.0169
LACING_BOTTOM = 0.0136
CUFF_X = 0.0032
LEG_X = 0.00105
LEG_R = 0.0007
KNEE_Z = 0.0052
WAIST_Z = 0.0125


def front(y):
    return np.nan_to_num(np.clip((-y + 0.0001) / 0.0003, 0, 1))


def back(y):
    return np.nan_to_num(np.clip((y - 0.0001) / 0.0003, 0, 1))


def disc(px, pz, cx, cz, rx, rz, soft=0.25):
    d = np.hypot((px - cx) / rx, (pz - cz) / rz)
    return np.nan_to_num(np.clip((1 - d) / soft, 0, 1))


def zigzag_alpha(u, z, u_amp, z_top, z_bottom, period, half_width):
    """A glowing cord zig-zagging between -u_amp and +u_amp as it runs down from z_top."""
    t = (z_top - z) / period
    phase = np.mod(t, 1.0)
    target = u_amp * (1 - 4 * np.abs(phase - 0.5))  # triangle wave
    # Distance measured across, scaled by the slope so the line keeps its width.
    slope = 4 * u_amp / period
    d = np.abs(u - target) / np.sqrt(1 + slope * slope)
    inside = (z <= z_top) & (z >= z_bottom)
    return W_line(d, half_width) * inside


def W_line(d, half_width):
    return np.nan_to_num(line_alpha(d, half_width, half_width * 0.6))


def tunic_overlay(pos, mask_big, extent):
    """The ground tunic, worn: fur collar, glowing lacing, belt with a bone buckle,
    the Thunderstag rune on the skirt and the back, and glowing stitching at the hem and cuffs."""
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    ax = np.abs(x)
    torso = ax < 0.0019
    layers = []

    # Glowing running stitch along the hem and both cuffs.
    layers.append((band_alpha(z, TUNIC_HEM + 0.00035, 0.00007) * dashes(x, 0.0005) * torso, GLOW))
    layers.append((band_alpha(ax, CUFF_X, 0.00008) * dashes(z, 0.00045) * (ax > 0.0025), GLOW))

    # Belt with a bone buckle; a little glowing rune glint on the buckle.
    layers.append((band_alpha(z, BELT_Z, 0.00034) * torso, STRAP))
    layers.append((band_alpha(z, BELT_Z + 0.00034, 0.00005) * torso, STRAP_EDGE))
    layers.append((band_alpha(z, BELT_Z - 0.00034, 0.00005) * torso, STRAP_EDGE))
    buckle = np.clip((0.00044 - np.maximum(np.abs(x) * 0.95, np.abs(z - BELT_Z) * 1.1)) / 0.00008, 0, 1) * front(y)
    layers.append((buckle, BONE_SHADE))
    layers.append((np.clip((0.00034 - np.maximum(np.abs(x), np.abs(z - BELT_Z))) / 0.00008, 0, 1) * front(y), BONE))
    layers.append((disc(x, z, 0.0, BELT_Z, 0.00012, 0.00016) * front(y), GLOW))

    # The Thunderstag rune on the skirt below the belt, and a big one across the back.
    layers.append((rune_alpha(pos, 0.0, (TUNIC_HEM + BELT_Z) / 2 - 0.00005, 0.00048, half_width=0.13), GLOW))
    back_rune = rune_alpha(pos, 0.0, 0.0150, 0.0016, front_only=False, half_width=0.08) * back(y)
    layers.append((back_rune, GLOW))

    # Lacing down the chest opening: strap edges with a glowing cord zig-zagging between.
    opening = front(y) * ((z <= LACING_TOP) & (z >= LACING_BOTTOM))
    for side in (-1, 1):
        layers.append((band_alpha(x, side * 0.00042, 0.0001) * opening, STRAP))
    layers.append((zigzag_alpha(x, z, 0.00034, LACING_TOP, LACING_BOTTOM, 0.0006, 0.00006) * front(y), GLOW))

    # Bone toggles at the collar.
    for side in (-1, 1):
        layers.append((disc(x, z, side * 0.00105, 0.0170, 0.00022, 0.00018) * front(y), BONE))

    # Fur collar around the neck, dipping into a V at the front.
    dip = 0.0007 * np.exp(-(x / 0.00045) ** 2) * front(y)
    collar_c = COLLAR_Z - dip
    collar = band_alpha(z, collar_c, 0.0006, soft=0.00012) * (ax < 0.0019)
    tuft = 0.5 + 0.5 * np.sin(x * 26000 + np.sin(z * 9000) * 2.0)
    layers.append((collar, FUR_DARK))
    layers.append((collar * np.clip(tuft * 1.3 - 0.1, 0, 1), FUR))

    img = composite(layers, mask_big.shape[0])
    img[..., 3] *= (mask_big > 0.5)
    return img


def pants_overlay(pos, mask_big, extent):
    """The ground pants, worn: waistband and glowing drawstrings with bone toggles,
    crossed shin wraps laced with glowing cord, knee runes and glowing outer seams."""
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    side = np.sign(np.nan_to_num(x) + 1e-12)
    leg_x = x - side * LEG_X
    angle = np.arctan2(leg_x, -(y - 0.0001))  # 0 at the front of each leg
    u = angle * LEG_R                           # distance around the leg from its front
    layers = []

    # Waistband and drawstrings.
    layers.append((band_alpha(z, WAIST_Z, 0.0003), STRAP))
    layers.append((band_alpha(z, WAIST_Z - 0.0003, 0.00005), STRAP_EDGE))
    for s in (-1, 1):
        a = (s * 0.00012, WAIST_Z - 0.0002)
        b = (s * 0.0004, WAIST_Z - 0.0013)
        d = segment_distance(x, z, a, b)
        layers.append((W_line(d, 0.00006) * front(y), GLOW))
        layers.append((disc(x, z, b[0], b[1] - 0.0001, 0.00016, 0.0002) * front(y), BONE))

    # Glowing outer seams from the hip to the top of the wraps.
    seam_d = np.abs(np.abs(angle) - math.pi / 2) * LEG_R
    outer = (np.sign(angle) == side)
    layers.append((W_line(seam_d, 0.00006) * outer * dashes(z, 0.0005) * ((z < 0.0118) & (z > 0.0047)), GLOW))

    # Shin wraps: leather bands crossing the shin, tilted alternately, laced with glowing cord.
    wrap_top, wrap_bottom = 0.0045, 0.0011
    bands = 4
    for k in range(bands):
        zc = wrap_top - (k + 0.5) * (wrap_top - wrap_bottom) / bands
        tilt = (0.0003 if k % 2 == 0 else -0.0003) * np.sin(angle)
        a = band_alpha(z, zc + tilt, 0.00017, soft=0.00005)
        layers.append((a, STRAP))
        layers.append((band_alpha(z, zc + tilt - 0.0002, 0.00004), STRAP_EDGE))
    cord = zigzag_alpha(u, z, 0.0006, wrap_top + 0.0001, wrap_bottom, 0.00085, 0.00009)
    layers.append((cord * front(y), GLOW))
    layers.append((band_alpha(z, wrap_top + 0.00012, 0.00008), GLOW))

    # The Thunderstag rune on each knee.
    for s in (-1, 1):
        layers.append((rune_alpha(pos, s * LEG_X, KNEE_Z, 0.00042, half_width=0.15) * (side == s), GLOW))

    img = composite(layers, mask_big.shape[0])
    img[..., 3] *= (mask_big > 0.5)
    return img

def main():
    dumps = dump_dir()
    print("[worn] reading dumps from", dumps)
    v, vt, tris = load_obj(os.path.join(dumps, "player_body_0.obj"))
    pos = fill_gaps(rasterize_positions(v, vt, tris, SIZE))

    big = SIZE * SUPERSAMPLE
    pos_big = upsample(pos, SUPERSAMPLE)

    os.makedirs(OUT_DIR, exist_ok=True)
    for kind, mask_file, design in (
        ("tunic", "ArmorLeatherChest_ChestTex.png", tunic_overlay),
        ("pants", "ArmorLeatherLegs_LegsTex.png", pants_overlay),
    ):
        mask = load_mask(os.path.join(dumps, mask_file))
        if mask.shape[0] != SIZE:
            raise RuntimeError(f"{mask_file} is {mask.shape}, expected {SIZE}")
        extent = garment_extent(pos, mask)
        print(f"[worn] {kind}: covers z {extent[0]:.5f}..{extent[1]:.5f}, |x| <= {extent[2]:.5f}")
        mask_big = upsample(mask[..., None], SUPERSAMPLE)[..., 0]
        img = downsample(design(pos_big, mask_big, extent), SUPERSAMPLE)
        path = os.path.join(OUT_DIR, f"{kind}_body_overlay.png")
        save_rgba(img, path)
        print(f"[worn] wrote {path}, painted texels {(img[..., 3] > 0.05).sum()}")


if __name__ == "__main__":
    main()
