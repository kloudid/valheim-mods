# Changelog

## 0.8.0

- New Mystical Leather Hood, crafted at the workbench from 6 Mystical Leather like the
  tunic and pants (6 armor, +2 per level). It has its own model (the Thunderstag Hood
  design, with antler tines and a fur ruff) and icon, and glows faintly blue on the ground.
- Thunderstag's Stride now needs all three pieces: hood, tunic and pants.

## 0.7.0

- Fader drops the Emerald Flame Staff, ready to use: green fireballs with 180 fire and 60
  poison damage (no blunt) for 45 eitr. It cannot be crafted, only upgraded at the galdr
  table (5 Flametal and 1 of Fader's drop per level, +10 fire and +4 poison per level,
  quality 4).
- The staff, the Dragon's Talon design, has its own model and icon. Its head flames,
  fireball, light and explosion are green, and it glows green on the ground.
- All Fader numbers are configurable and server-synced; upgrades can be switched off.
- Developer: the dump also lists where every magic weapon is made, item names, layers and
  projectile hit effects.
## 0.6.0

- The Queen drops the Poison Fang, a spear with 130 pierce and 35 poison damage, ready to
  use. It stabs and throws like the Carapace Spear. It cannot be crafted, only upgraded
  at the black forge (5 Carapace and 2 Majestic Carapace per level, +6 pierce and +3
  poison per level, quality 4).
- The Fang, the Queen's Mandible design, has its own model and icon, and a faint sickly green glow on the ground.
- All Queen numbers are configurable and server-synced; upgrades can be switched off.
- Developer: the in-game test kills the Queen, stabs and throws the Fang and upgrades it.
  The dump also writes the Carapace Spear and its thrown projectile, reading meshes back
  from the GPU when they are not readable.

## 0.5.0

- Yagluth drops the Crown of Yagluth, a helmet with 35 armor, ready to wear. It cannot
  be crafted, only upgraded at the forge (5 Black Metal and 1 Torn Spirit per level,
  +2 armor per level, quality 4).
- The crown, the Ember Crown design, has its own model and icon, and a faint ember glow on the ground. It does
  not hide the hair.
- All Yagluth numbers are configurable and server-synced; upgrades can be switched off.
- Developer: the in-game test kills Yagluth, wears and upgrades the crown. The dump
  also writes the Padded Helmet, each vanilla armor's recipe and Yagluth's drops.

## 0.4.0

- Moder drops 15 Dragon Leather.
- New armor: the Dragon Tunic, Dragon Trousers and Dragon Helmet, crafted at a level 3
  forge from Dragon Leather, Silver and Wolf Pelts, 30 armor each, upgradable to
  quality 4.
- New set bonus, Dragon's Tide (all three pieces): 15% faster movement, 15% more
  slash and pierce damage, 10% less attack stamina.
- Models, icons, worn looks and an icy blue ground glow for the leather and armor,
  made in Blender.
- All Moder numbers are configurable and server-synced.
- Developer: the dump also writes the Drake Helmet, the helmet mount point and the
  player's head in helmet space; the in-game test now covers Moder, all three pieces,
  the set bonus's speed, damage and stamina effects.

## 0.3.0

- Bonemass drops 5 Legendary Bone Fragments.
- New weapon: the Bone Sword, crafted at a level 3 forge from Legendary Bone Fragments,
  Iron and Bone Fragments, upgradable to quality 4. Slash and spirit damage.
- Custom models, icons and a sickly green ground glow for the fragments and the sword,
  made in Blender.
- All Bonemass numbers are configurable and server-synced.
- Developer: the dump also writes the iron sword in hand space, and the in-game test
  now covers Bonemass, a level 3 forge, the sword and its spirit damage.

## 0.2.0

- The Elder drops 5 Roots.
- New weapon: the Rootbound Mace, crafted at a level 2 forge from Roots, Bronze and Fine
  Wood, upgradable to quality 4. 75 blunt and 18 poison damage.
- New status effect Rooted: hits have a 25% chance to slow the enemy by 40% for 4 s.
- Custom models, icons and ground glow for Roots and the mace (the Heartwood Burl
  design), made in Blender.
- Mystical Leather Tunic and Pants: armor raised to 6 (+2 per level).
- Thunderstag's Stride also gives 10% movement speed.
- All Elder numbers are configurable and server-synced.
- Developer: the dump also writes the iron mace in hand space, and the in-game test
  now covers The Elder, the forge, the mace and Rooted.

## 0.1.0

- Eikthyr drops 6 Mystical Leather.
- New craftable armor: Mystical Leather Tunic and Mystical Leather Pants (workbench
  level 2, upgradable to quality 4 with Deer Hide and Hard Antler).
- Set bonus Thunderstag's Stride: less stamina for running and jumping.
- Custom ground models, icons and worn look, all made in Blender.
- Everything balance-related is configurable and server-synced.
