"""
Paints the "worn" look of the Mystical Leather Tunic and Pants.

Valheim draws chest and leg armor by repainting the player's body with 256x256
textures that share the body's UV layout. The mod dyes the vanilla leather
textures charcoal at runtime and lays these overlays on top: glowing storm-blue
trim, the Thunderstag rune on the chest, and lightning wraps on the shins.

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


def tunic_overlay(pos, mask_big, extent):
    z_low, z_high, _ = extent
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    torso = np.abs(x) < 0.0019  # leave the sleeves alone

    layers = []
    # Hem: a glowing band just above the bottom edge, with a dimmer stitched line above it.
    layers.append((band_alpha(z, z_low + 0.0005, 0.00017) * torso, GLOW))
    layers.append((band_alpha(z, z_low + 0.00115, 0.00008) * dashes(x, 0.0005) * torso, GLOW_DIM))
    # Collar trim.
    layers.append((band_alpha(z, z_high - 0.0005, 0.00012) * torso, GLOW))
    # Thunderstag rune on the chest.
    chest_z = z_low + (z_high - z_low) * 0.62
    layers.append((rune_alpha(pos, 0.0, chest_z, 0.0019, half_width=0.1), GLOW))
    img = composite(layers, mask_big.shape[0])
    img[..., 3] *= (mask_big > 0.5)
    return img


def pants_overlay(pos, mask_big, extent):
    z_low, z_high, _ = extent
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    side = np.sign(x)
    leg_x = x - side * 0.00105
    leg_y = y - 0.0001
    angle = np.arctan2(leg_y, leg_x) / (2 * math.pi)  # -0.5..0.5 around each leg

    layers = []
    # Lightning wraps on the shins: one spiral of glowing cord, like the ground model.
    shin = (z > 0.0016) & (z < 0.0044)
    pitch = 0.0009
    phase = np.mod(z / pitch + angle, 1.0)
    d = np.minimum(phase, 1 - phase) * pitch
    layers.append((line_alpha(d, 0.0001, 0.00004) * shin, GLOW))
    # Glowing bands where the wraps start and end.
    layers.append((band_alpha(z, 0.0016, 0.00012), GLOW))
    layers.append((band_alpha(z, 0.0044, 0.00012), GLOW))
    # Waistband trim.
    layers.append((band_alpha(z, z_high - 0.0004, 0.00014), GLOW))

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
