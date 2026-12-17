# KENSEI (Sword Saint)

```text
  _  _______ _   _ ____  _____ ___                  _.---._                 /
 | |/ / ____| \ | / ___|| ____|_ _|              .-'=======`-.             /
 | ' /|  _| |  \| \___ \|  _|  | |             .'_____________\           /
 | . \| |___| |\  |___) | |___ | |                |  o   o  |            /
 |_|\_\_____|_| \_|____/|_____|___|            __/|  \===/  |\__        /
                                              /===|/||[*]||\|===\      /
   FULL-SCREEN 3D PURE-ASCII SAMURAI          |===|=========|===|     /
      & CUSTOMIZABLE KATANA FORGE           ~~~\_ |RRRRRRRRR| _/====[*]
```

**KENSEI** is a **full-screen, pure-ASCII 3D Samurai adventure and Katana Forge** that runs directly from terminal commands with **zero external dependencies**.

No colored pixel-block grids — every wall, moonlit sky, snow-capped Mt. Fuji silhouette, cherry blossom petal, enemy, shrine, and the **animated Samurai wielding your customized Katana** is rendered cleanly in **full-screen pure ASCII characters**, automatically adapting to your exact terminal window size and display resolution.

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
| `Space` | **3-Hit Katana Combo Slash** with sweeping ASCII slash arcs |
| `C` or `Enter` | **Iaijutsu Dash-Slash** (high-speed lunge with invulnerability & speed lines) |
| `G` | **Guard & Perfect Parry** (blocks 80% DMG; timed parry reflects damage, stuns foe, +25 Koban) |
| `T` | **Flourish & Inspect Blade** (Samurai extends your customized Katana across screen) |
| `U` or `Tab` | Open **Katana Forge & Customization Menu** (20% discount & full heal near Forge Shrines `F`) |
| `V` | Toggle **Camera View** (`3rd`-Person Visible Samurai ↔ `1st`-Person Blade Close-Up) |
| `P` | Cycle **Quality Preset** live (`AUTO` → `LOW` → `MEDIUM` → `HIGH` → `ULTRA`) |
| `H` | Toggle **In-Game Samurai Manual & Help Overlay** |
| `L` | Toggle Samurai Paper Lantern |
| `M` | Toggle Live ASCII Minimap |
| `R` | Restart Run (keeps your forged Katana) |
| `Esc` or `X` | Quit cleanly (restores your terminal screen) |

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
