"""
Paints the "worn" look of the Dragon Tunic and Dragon Trousers (Moder's Crown).

Chest and leg armor are drawn by repainting the player's body with textures that
share the body's UV layout (see eikthyr_worn.py for how that works). The mod dyes
the vanilla leather pale frost blue at runtime (ModerModule.DragonDye) and lays
these overlays on top: dragon-scale seams over the whole garment, a leather belt,
Dragon Tear crystals at the shoulders, chest, hem and knees, and leather wraps on
the shins.

Needs the dumps written by the mod (player_body_0.obj and the vanilla leather
armor masks); those are game assets and stay out of the repository.

Run:  blender -b --factory-startup --python art/blender/moder_worn.py -- [dump folder]
"""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eikthyr_worn as W  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT_DIR = os.path.join(ROOT, "BossSpoils", "Assets", "textures", "moder")

SEAM = np.array([0.03, 0.06, 0.1])
BASE = np.array([0.13, 0.26, 0.42])
CELL_LIGHT = np.array([0.5, 0.75, 0.95])
CELL_DARK = np.array([0.06, 0.14, 0.26])
LEATHER = np.array([0.3, 0.19, 0.11])
LEATHER_EDGE = np.array([0.16, 0.1, 0.06])
CRYSTAL = np.array([0.78, 0.95, 1.0])
CRYSTAL_EDGE = np.array([0.35, 0.7, 0.95])
STITCH = np.array([0.6, 0.85, 1.0])

# The body texture is 256 x 256 for the whole player, about 1.5 cm a texel, so every
# shape here is drawn big: scales about 9 cm across, crystals 6 to 12 cm tall.
SCALE_R = 0.0008      # scale radius (body units: 0.0001 is about 1 cm)
ROW_H = 0.6 * SCALE_R  # rows overlap so each scale shows a rounded bottom edge


def fish_scales(pos, cx, cy, radius):
    """Overlapping dragon scales in rows around an axis through (cx, cy).

    Returns the distance to the visible scale's bottom edge and the depth into
    the scale (0 at its edge, 1 at its centre)."""
    x, y, z = np.nan_to_num(pos[..., 0]), np.nan_to_num(pos[..., 1]), np.nan_to_num(pos[..., 2])
    circumference = 2 * np.pi * radius
    count = max(4, int(round(circumference / (2 * SCALE_R))))
    width = circumference / count
    angle = np.arctan2(x - cx, -(y - cy))  # 0 at the front
    u = (angle / (2 * np.pi)) * count       # in scale widths
    row = np.floor(z / ROW_H)
    edge = np.full(z.shape, np.inf)
    depth = np.zeros(z.shape)
    for k in (0, 1, 2):  # rows whose scales hang over this point, lowest first
        j = row + k
        off = 0.5 * np.mod(j, 2)
        cu = np.floor(u - off) + 0.5 + off
        du = (u - cu) * width
        dv = z - (j + 1) * ROW_H
        d = np.hypot(du, dv)
        inside = (d < SCALE_R) & (dv <= 0)
        edge = np.where(inside, SCALE_R - d, edge)
        depth = np.where(inside, 1 - d / SCALE_R, depth)
    return edge, depth


def scale_layers(pos, cx, cy, radius):
    edge, depth = fish_scales(pos, cx, cy, radius)
    return [
        # An opaque blue base: the runtime dye only recolours saturated leather, so
        # without this the greyer parts of the vanilla texture (the back) show through.
        (np.ones(edge.shape) * 0.92, BASE),
        (np.clip(depth * 1.6 - 0.6, 0, 1) * 0.45, CELL_LIGHT),
        (np.clip(0.4 - depth, 0, 1) * 1.5, CELL_DARK),
        (W.line_alpha(edge, 0.00008, 0.00005) * 0.9, SEAM),
    ]


def diamond(px, pz, cx, cz, w, h):
    """Alpha of a crystal-shaped diamond (taller than wide), with a soft edge."""
    d = np.abs(px - cx) / w + np.abs(pz - cz) / h
    return np.clip((1.0 - d) / 0.2, 0, 1)


def crystal(layers, px, pz, cx, cz, w, h, gate=1.0):
    layers.append((diamond(px, pz, cx, cz, w * 1.25, h * 1.15) * gate, CRYSTAL_EDGE))
    layers.append((diamond(px, pz, cx, cz + h * 0.05, w, h) * gate, CRYSTAL))


def front(y):
    return np.nan_to_num(np.clip((-y + 0.0001) / 0.0003, 0, 1))


def tunic_overlay(pos, mask_big, extent):
    z_low, z_high, _ = extent
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    torso = np.abs(x) < 0.0019
    layers = scale_layers(pos, 0.0, 0.0002, 0.0016)

    # Leather belt at the waist.
    belt_z = z_low + (z_high - z_low) * 0.3
    layers.append((W.band_alpha(z, belt_z, 0.00032) * torso, LEATHER))
    layers.append((W.band_alpha(z, belt_z + 0.00034, 0.00006) * torso, LEATHER_EDGE))
    layers.append((W.band_alpha(z, belt_z - 0.00034, 0.00006) * torso, LEATHER_EDGE))

    # Crystals: a row along the front hem, a big one on the chest, clusters on the shoulders.
    chest_z = z_low + (z_high - z_low) * 0.64
    crystal(layers, x, z, 0.0, chest_z, 0.0005, 0.0011, front(y))
    for side in (-1, 1):
        for dx, dz, s in ((0.0, 0.0, 1.0), (-0.0004, -0.00025, 0.7), (0.0004, -0.0002, 0.75)):
            crystal(layers, x, z, side * (0.0017 + dx), 0.0151 + dz, 0.0004 * s, 0.0008 * s)
        # A stitched line from each shoulder down to the chest crystal (the V in the ground model).
        top = 0.0158
        t = np.clip((z - chest_z) / (top - chest_z), 0, 1)
        d = np.abs(x - side * 0.0012 * t)
        on = (z > chest_z + 0.0009) & (z < top)
        layers.append((W.line_alpha(d, 0.00006, 0.00003) * W.dashes(z, 0.0004) * on * front(y), STITCH))

    img = W.composite(layers, mask_big.shape[0])
    img[..., 3] *= (mask_big > 0.5)
    return img


def pants_overlay(pos, mask_big, extent):
    z_low, z_high, _ = extent
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    side = np.sign(x)
    leg_x = x - side * 0.00105
    crotch = 0.0092
    legs = scale_layers(pos, 0.00105 * np.sign(np.nan_to_num(x) + 1e-9), 0.0001, 0.0007)
    hips = scale_layers(pos, 0.0, 0.0002, 0.0016)
    below = (np.nan_to_num(z) < crotch).astype(float)
    layers = [(a * below + b * (1 - below), c) for (a, c), (b, _) in zip(legs, hips)]

    # Waistband.
    layers.append((W.band_alpha(z, z_high - 0.0005, 0.0003), LEATHER))
    # Leather wraps on the shins.
    for wz in np.linspace(0.0019, 0.0039, 4):
        layers.append((W.band_alpha(z, wz, 0.00016), LEATHER))
        layers.append((W.band_alpha(z, wz - 0.00017, 0.00005), LEATHER_EDGE))
    # A cluster of crystals on each knee.
    for dx, dz, s in ((0.0, 0.0, 1.0), (-0.0003, -0.0002, 0.65), (0.0003, -0.00022, 0.6)):
        crystal(layers, leg_x, z, dx * 1.3, 0.0051 + dz, 0.0005 * s, 0.001 * s, front(y))

    img = W.composite(layers, mask_big.shape[0])
    img[..., 3] *= (mask_big > 0.5)
    return img

def main():
    dumps = W.dump_dir()
    print("[worn] reading dumps from", dumps)
    v, vt, tris = W.load_obj(os.path.join(dumps, "player_body_0.obj"))
    pos = W.fill_gaps(W.rasterize_positions(v, vt, tris, W.SIZE))
    pos_big = W.upsample(pos, W.SUPERSAMPLE)
    os.makedirs(OUT_DIR, exist_ok=True)
    for kind, mask_file, design in (
        ("tunic", "ArmorLeatherChest_ChestTex.png", tunic_overlay),
        ("pants", "ArmorLeatherLegs_LegsTex.png", pants_overlay),
    ):
        mask = W.load_mask(os.path.join(dumps, mask_file))
        extent = W.garment_extent(pos, mask)
        print(f"[worn] {kind}: covers z {extent[0]:.5f}..{extent[1]:.5f}, |x| <= {extent[2]:.5f}")
        mask_big = W.upsample(mask[..., None], W.SUPERSAMPLE)[..., 0]
        img = W.downsample(design(pos_big, mask_big, extent), W.SUPERSAMPLE)
        path = os.path.join(OUT_DIR, f"{kind}_body_overlay.png")
        W.save_rgba(img, path)
        print(f"[worn] wrote {path}, painted texels {(img[..., 3] > 0.05).sum()}")


if __name__ == "__main__":
    main()
