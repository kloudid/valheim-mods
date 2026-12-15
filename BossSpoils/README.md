# Boss Spoils

Every Valheim boss drops something extra, and that something becomes gear. The mod
is built one boss at a time; Eikthyr is first.

## Eikthyr: Mystical Leather

Eikthyr now also drops **6 Mystical Leather**, a dark hide threaded with storm-blue
sinew. At a workbench it becomes one of two pieces, so each kill gives you one
piece: kill him twice for the set.

| | Mystical Leather Tunic | Mystical Leather Pants |
|---|---|---|
| Recipe | 6 Mystical Leather | 6 Mystical Leather |
| Crafted at | Workbench level 2 | Workbench level 2 |
| Upgrade (per level) | 4 Deer Hide, 1 Hard Antler | 4 Deer Hide, 1 Hard Antler |
| Max quality | 4 (needs workbench level 5) | 4 (needs workbench level 5) |
| Armor | 4, +2 per level | 4, +2 per level |
| Durability | 800, +200 per level | 800, +200 per level |
| Weight | 4 | 4 |
| Special | Resistant to lightning | +5% movement speed, 10% less run stamina |

**Set bonus, Thunderstag's Stride** (both pieces worn): running costs 15% less
stamina and jumping 20% less.

Both pieces, and the leather itself, have their own models when they lie on the
ground, glow faintly blue so you can find them at night, and have their own
inventory icons. Worn, the tunic and pants are charcoal leather with glowing
storm-blue trim, the Thunderstag rune on the chest and lightning wraps on the shins.

### Balance notes

These numbers are first guesses, chosen to sit between vanilla Leather (armor 2) and
Troll Leather (armor 6) since the gear arrives right after the first boss. Every
one of them can be changed in the config file, and in multiplayer the server's
values are used.

## Install

1. Install [BepInExPack Valheim](https://thunderstore.io/c/valheim/p/denikson/BepInExPack_Valheim/)
   and [Jotunn](https://thunderstore.io/c/valheim/p/ValheimModding/Jotunn/).
2. Copy the `BossSpoils` folder (the DLL with its `Assets` and `Localization`
   folders) into `BepInEx/plugins`.

Every player and the server need the mod.

## Configuration

`BepInEx/config/kloudid.BossSpoils.cfg`, created on first start. Sections:

- **Eikthyr - Drop**: on/off, amount (6), chance (1.0), one stack per nearby player.
- **Eikthyr - Mystical Leather Tunic / Pants**: leather cost, upgrade materials,
  workbench level, max quality, armor, durability, weight, movement speed, plus the
  tunic's lightning resistance and the pants' run stamina change.
- **Eikthyr - Set bonus**: on/off and the two stamina reductions.
- **Eikthyr - Visuals**: the ground glow (client side).
- **Developer**: test and dump switches, all off by default. Leave them off.

Changes made in game with a config manager apply immediately.

## For developers

- `bossspoils_selftest` (console): checks items, recipes, icons, models, the set
  effect and Eikthyr's drop table, and logs PASS/FAIL lines.
- **Developer / Run in-game test**: on the next start, the game loads a throwaway
  character and world named `BossSpoilsTest`, kills Eikthyr twice, picks up the
  leather, builds a workbench, crafts and upgrades both pieces, equips them, checks
  armor and the set bonus, and saves screenshots and `results.txt` to
  `BossSpoils/dumps/e2e`. The character and world are recreated on every run.
- `bossspoils_dump` (console, or **Developer / Dump reference data**): writes the
  player body mesh, bones and vanilla armor data to `BossSpoils/dumps`. The worn
  overlay script reads these. Dumps are game data and are never committed.

See the repository README for building from source and regenerating the art.
