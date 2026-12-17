# KENSEI (Sword Saint)

```text
  _  _______ _   _ ____  _____ ___                   _                     /
 | |/ / ____| \ | / ___|| ____|_ _|                _( )_                  /
 | ' /|  _| |  \| \___ \|  _|  | |             ~~~~|===|                 /
 | . \| |___| |\  |___) | |___ | |            ~~~  \___/                /
 |_|\_\_____|_| \_|____/|_____|___|               _/ | \_              /
                                                /` \___/ `\           /
   KUROSAWA NOIR BLACK & WHITE 3D ASCII        /  |  \  |  \         /
   REAL HUMAN SAMURAI • BLOOD & STEEL         /|  |==+==|  |\======(+)
```

**KENSEI** is a **full-screen, Kurosawa Noir Black & White pure-ASCII 3D Samurai adventure, Skill Tree RPG, and Katana Forge** launched directly from terminal commands with **zero external dependencies**.

- **Stark Black & White Monochrome World:** Every wall, stone flagstone, moonlit Mt. Fuji sky, shoji screen, warrior, and menu is pure black, white, and silver-gray ASCII.
- **Only Blood, Spit & Clash Sparks Break the Monochrome:** Slice a Ronin and **vivid crimson blood sprays across the screen**, **spit/sweat droplets** fly, **molten sparks** erupt on Perfect Parries, **persistent red blood pools** stain the black-and-white 3D floor, and **crimson blood drips from your white katana edge** until you perform **`[T]` Chiburi** (ritual blood-flick) to fling the blood onto the floor and recover `+12 Ki`!
- **Real Playable Human Samurai (No Decoys):** Control a living, breathing human Samurai warrior (topknot, streaming headband, leaning into strafes/turns, striding into combat, recoiling when cut) facing real hostile Ronin, Shadow Ninjas, Oni, and the Demon Shogun—zero static training dummies!

---

## Install the Global `kensei` Command

```bash
git clone https://github.com/Icedmist/kensei.git
cd kensei
./install.sh
```
*(Alternatively, install via Python packaging: `pip install -e .`)*

---

## Terminal Launch Commands

| Command | What It Does |
|---|---|
| `kensei` | Launch the full-screen 3D pure-ASCII Samurai game |
| `kensei play` | Launch gameplay with optional flags below |
| `kensei play --realm 2` | Jump directly into Realm `1`, `2`, or `3` |
| `kensei play --quality ultra` | Start with a specific quality tier (`auto`, `low`, `medium`, `high`, `ultra`) |
| `kensei play --view 3rd` | Start in `3rd`-person (visible Samurai) or `1st`-person (blade close-up) |
| `kensei play --fresh` | Start with a fresh starter Tamahagane katana |
| `kensei forge` | Open straight into the interactive **Katana Forge & Customization** screen |
| `kensei skills` | Print your **Samurai Skill Tree & Bushido Arts** dossier (`--open` launches interactive Skill Dojo) |
| `kensei katana` *(or `status`)* | Print your saved Katana's pure-ASCII dossier card & stats |
| `kensei realms` | List all 3 Japanese Realms & launch shortcuts |
| `kensei demo` | Watch an automated full-screen 3D ASCII Samurai flythrough |
| `kensei preview` | Print a single full-screen ASCII 3D snapshot (`--width`, `--height`, `-q`) |
| `kensei reset` | Reset your saved katana (`~/.config/kensei/katana.json`) |
| `kensei --help` | Show complete CLI help & command examples |

---

## Full-Screen Auto-Adaptation & Quality Switching

KENSEI dynamically detects your terminal's live resolution (including live window resizing via `SIGWINCH`) and fills **100% of your display** with pure ASCII characters:

- **Compact / Small Panes** (`< 72 cols` or `< 20 rows`): Automatically switches to a crisp 2-line HUD and clean framing.
- **Standard Terminals** (`80×24` to `130×40`): Full 4-line HUD, live ASCII minimap, and full animated Samurai.
- **Large / Full-Screen Displays** (`132×36` and wider): Expands panoramic FOV, scales up the visible Samurai hero & Katana proportionally, and widens the minimap & status bars.

### Quality Presets (`[P]` In-Game or `-q` / `--quality` CLI)

| Preset | Visual Detail | Best For |
|---|---|---|
| `auto` *(default)* | Auto-selects `ultra`, `high`, `medium`, or `low` from your live terminal resolution | Effortless smooth FPS on any display |
| `low` | Fast 2-column raycast sampling, clean depth floor, minimal sky stars | Massive 4K zoomed-out terminals or low-power/SSH sessions |
| `medium` | Full per-column architectural ASCII walls, Mt. Fuji + moon sky, depth floor | Balanced crisp ASCII across big screens |
| `high` | 64×64 procedural architectural wall glyphs (Shoji lattice, Bamboo stalks, Torii pillars, Stone bricks, Obsidian runes), perspective ASCII floor tiles & fallen petals, animated Samurai + elemental blade particles | Recommended crisp detailed ASCII |
| `ultra` | Dense 44-character smooth shading ramp, enhanced blade specular glints, denser drifting petals/embers, rich slash trails & elemental particle bursts | Maximum pure-ASCII visual detail |

---

## In-Game Controls

| Key | Action |
|---|---|
| `W` / `S` or `Up` / `Down` | Walk forward / backward (animated Samurai stride) |
| `A` / `D` | Strafe left / right |
| `Left` / `Right` or `Q` / `E` | Turn camera |
| `Space` | **3-Hit Katana Combo Slash** (builds **Ki** + procs Ambush/Precision Crits) |
| `1` *(or `C` / `Enter`)* | **Skill `[1]` Iaijutsu Flash** — Forward dash-slash with i-frames (18 Ki) |
| `2` | **Skill `[2]` Whirlwind Cleave** — 360° cyclone slash hitting all surrounding foes (28 Ki) |
| `3` | **Skill `[3]` Spirit Wave** — Fires a piercing 3D crescent wave down the corridor (24 Ki) |
| `4` | **Skill `[4]` Shadow Step** — Smoke-vanish cloak (+45% speed, stealth, next slash = 2× Ambush Crit!) (24 Ki) |
| `5` | **Skill `[5]` Dragon Tempest (ULT)** — Screen-shaking elemental storm blasting & stunning all visible foes (60 Ki) |
| `G` | **Guard & Perfect Parry** (blocks 80% DMG; timed parry reflects damage, stuns foe, +25 Koban +30 Ki) |
| `T` | **Chiburi (Blood-Flick) / Inspect** — Flicks crimson blood off your katana onto the floor (`+12 Ki`) |
| `U` or `Tab` | Open **Katana Forge & Customization Menu** (20% discount & full heal near Forge Shrines `F`) |
| `K` | Open **Bushido Skill Dojo / Skill Tree** (spend Skill Points on Active Arts & Passive Disciplines) |
| `V` | Toggle **Camera View** (`3rd`-Person Visible Samurai ↔ `1st`-Person Blade Close-Up) |
| `P` | Cycle **Quality Preset** live (`AUTO` → `LOW` → `MEDIUM` → `HIGH` → `ULTRA`) |
| `H` | Toggle **In-Game Samurai Manual & Help Overlay** |
| `L` | Toggle Samurai Paper Lantern |
| `M` | Toggle Live ASCII Minimap |
| `R` | Restart Run (keeps your forged Katana) |
| `Esc` or `X` | Quit cleanly (restores your terminal screen) |

---

## Full Samurai Skill Sets (`[1]`–`[5]` & `[K]` Skill Dojo)

Defeating enemies, breaking training dummies, opening chests, landing Perfect Parries, and clearing realms awards **XP** and **Skill Points (SP)** (starting with **2 free SP** and all 5 Active Arts ready at Lv.1!). Your progression auto-saves to `~/.config/kensei/skills.json`.

### Active Combat Arts (Hotkeys `[1]`–`[5]`, Upgradable Lv. 1–5)
| Slot | Art | Japanese | Base Ki | Effect |
|---|---|---|---|---|
| `[1]` | **Iaijutsu Flash** | *Iai-Giri* | 18 Ki | Lightning forward lunge with invulnerability frames & wide cleave |
| `[2]` | **Whirlwind Cleave** | *Tatsumaki-Giri* | 28 Ki | 360° spinning cyclone slash knocking back every surrounding foe |
| `[3]` | **Spirit Wave** | *Kenshin-Ha* | 24 Ki | Piercing 3D crescent energy wave flying down corridors & proccing elemental effects |
| `[4]` | **Shadow Step** | *Kage-Bunshin* | 24 Ki | Smoke blink + stealth cloak (+45% speed, drops aggro, next slash = **2.0× Ambush Crit**) |
| `[5]` | **Dragon Tempest** | *Ryu-no-Arashi* | 60 Ki | **ULTIMATE:** Massive elemental lightning/flame/sakura storm blasting & stunning all visible foes |

### Passive Bushido Disciplines (Upgradable Lv. 0–5 via `[K]`)
| Discipline | Japanese | Per-Level Bonus |
|---|---|---|
| **Iron Body** | *Tetsushin* | +20 Max HP & +1.5 HP/sec meditation regen |
| **Flowing Water** | *Mizu-no-Kokoro* | +15% Ki gain & -8% Skill Ki costs |
| **Way of the Gale** | *Hayate* | +10% Move/Strafe speed & -8% Skill cooldowns |
| **Lethal Precision** | *Zanshin* | +10% Critical Hit chance (2.0× DMG) & +20% Parry counter damage |

---

## Katana Customization & Upgrades (`[U]` or `kensei forge`)

Your customized katana updates **live** in your Samurai's hands and auto-saves to `~/.config/kensei/katana.json`. You start with **150 Koban & 1 Spirit Orb** beside a **Forge Shrine** and Bamboo Dummies so you can forge right away!

### Blade Steels
| Steel | Cost | Bonus | Visual Style |
|---|---|---|---|
| Tamahagane Steel | Starter | — | Polished traditional samurai silver |
| Damascus Wave | 120 Koban | +8 DMG | Rippled blue-silver `~` folded steel |
| Crimson Oni-Steel | 240 Koban | +16 DMG | Demon-forge crimson edge |
| Obsidian Nightblade | 380 Koban | +25 DMG | Volcanic black blade with violet hamon |
| Celestial Sunblade | 560 Koban | +36 DMG | Imperial gleaming gold alloy |

### Elemental Auras
| Aura | Cost | Combat Perk & Live ASCII Blade Particles |
|---|---|---|
| Pure Steel | Starter | Balanced crisp silver slash arcs |
| Kagutsuchi Flame | 140 Koban + 1 Orb | Ignites foes for **Burn DoT** + rising `^ * ~` flame embers |
| Yuki-Onna Frost | 140 Koban + 1 Orb | **Chills & slows enemies by 45%** + drifting `* +` frost crystals |
| Raijin Lightning | 220 Koban + 2 Orbs | **30%+ Thunder Crits & micro-stun** + crackling `/ \ *` bolts |
| Sakura Gale | 190 Koban + 2 Orbs | **+0.45m Reach & +15% Swing Speed** + swirling `* ,` cherry petals |

### Fittings & Stat Upgrades
- **4 Tsuba Handguards:** Classic Iron Disc `(+)`, Golden Dragon Crest `<*>`, Jade Lotus `{@}`, Imperial Shogun Sun `[#]`
- **5 Tsuka Silk Wraps:** Midnight Silk, Imperial Crimson, Emerald Jade, Storm Indigo, White Dragon Ivory
- **4 Stat Upgrades (Lv 1–5 each):**
  - **Sharpness:** +11 base damage per level
  - **Blade Reach:** Extends strike range **and physically lengthens your Katana on screen**
  - **Swiftness:** Faster 3-hit combo swing speed
  - **Spirit Mastery:** Stronger elemental effects, parry counter damage & shorter Iaijutsu Dash cooldown

---

## The Three Japanese Realms

1. **Realm I: Sakura Courtyard** — Moonlit bamboo garden & shoji dojo with training dummies, a Forge Shrine, Rogue Ronin, and Crimson Oni.
2. **Realm II: Crimson Pagoda** — Lantern-lit vermilion halls patrolled by weaving Shadow Ninjas and Crimson Oni.
3. **Realm III: Shogun's Obsidian Keep** — Arcane basalt fortress guarded by final boss **Kurogane, the Demon Shogun**.

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
