# KENSEI (Sword Saint)

An **Ultra-Detailed HD 24-bit TrueColor 3D Samurai Adventure & Katana Forge** that runs directly from terminal commands with **zero external dependencies**.

Walk through moonlit cherry-blossom courtyards beneath snow-capped **Mt. Fuji**, explore backlit shoji-screen dojos, crimson pagodas, and the Shogun's Obsidian Keep—wielding a **two-handed, procedurally rendered HD katana** with a wavy *hamon* temper line, *bo-hi* groove, custom steel, guard, handle wrap, and live elemental particles.

## Install Global `kensei` Terminal Command
```bash
git clone https://github.com/Icedmist/kensei.git
cd kensei
./install.sh
```
*(Or via Python packaging: `pip install -e .`)*

## Terminal Commands
```bash
kensei                    # Launch KENSEI in full HD TrueColor 3D
kensei play --realm 2     # Jump straight into Realm I, II, or III
kensei forge              # Open directly into the Katana Forge & Customization screen
kensei katana             # Print your saved Katana's HD TrueColor dossier card
kensei realms             # List all 3 Japanese Realms & boss intel
kensei demo               # Watch a short automated HD 3D flythrough
kensei preview            # Render a single HD TrueColor frame snapshot
kensei reset              # Reset saved katana (~/.config/kensei/katana.json)
kensei --help             # Show full CLI command reference
```
*(Pass `--ascii` to any visual command for classic ASCII fallback mode.)*

## Ultra-Detailed HD Features
- **24-bit TrueColor Half-Block 3D Engine (`▀`)**: Doubles vertical terminal pixel resolution with:
  - **64×64 Procedural Japanese Wall Textures**: Chiseled Castle Stone with moss, Backlit Shoji Rice Paper with bamboo silhouette shadows, Vermilion Torii Lacquer with gold *mon* crests, Multi-Layer Bamboo Grove with leaves, and Obsidian Rune Keep.
  - **Perspective-Correct 3D Textured Floors**: Courtyard garden flagstones with fallen cherry petals, polished Pagoda floorboards, and inlaid Obsidian castle tiles.
  - **360° Moonlit Sky Vista**: Twinkling starfield, full lunar disc with halo, snow-capped **Mt. Fuji silhouette**, and drifting cherry blossoms / pagoda embers / spirit motes.
  - **24×24 Z-Buffered HD Sprites**: Training Dummies, Rogue Ronin, Shadow Ninjas, Crimson Oni Demons, Boss **Kurogane (Demon Shogun)**, Sacred Forge Shrines, Koban Chests, Spirit Orbs, Matcha Tea Bowls, Jade Seals, and Grand Torii Gates.
- **Two-Handed Armored Samurai & Live Procedural Katana**:
  - **5 Blade Steels**: *Tamahagane*, *Damascus Wave*, *Crimson Oni-Steel*, *Obsidian Nightblade*, *Celestial Sunblade*
  - **5 Elemental Auras** *(live particles on your blade + combat effects)*: *Pure Steel*, *Kagutsuchi Flame* (Burn DoT), *Yuki-Onna Frost* (45% Slow), *Raijin Lightning* (Thunder Crits + Stun), *Sakura Gale* (+Reach & Swing Speed)
  - **4 Tsuba Guards** & **5 Tsuka Silk Wraps** *(with golden Menuki ornaments, Fuchi/Kashira fittings, and armored Kote gauntlets)*
  - **4 Upgrades (Lv 1–5)**: *Sharpness*, *Blade Reach* (physically lengthens your blade on screen!), *Swiftness*, and *Spirit Mastery*
- **Samurai Combat**: 3-Hit Combo Slashes with elemental trails & impact sparks, **Iaijutsu Dash-Slash**, **Perfect Parry** counter-stuns, **Sword Flourish / Inspect (`T`)**, and Forge Shrines (`-20%` discount).

## In-Game Controls
| Key | Action |
|---|---|
| `W` / `S` or `Up` / `Down` | Walk forward / backward |
| `A` / `D` | Strafe left / right |
| `Left` / `Right` or `Q` / `E` | Turn camera |
| `Space` | 3-Hit Katana Combo Slash |
| `C` / `Enter` | Iaijutsu Dash-Slash |
| `G` / `V` | Guard / Perfect Parry Stance |
| `T` | Flourish & Inspect your custom Katana |
| `U` / `Tab` | Open **Katana Forge & Customization Menu** |
| `L` | Toggle Samurai Paper Lantern |
| `M` | Toggle Minimap |
| `R` | Restart Run (keeps forged Katana) |
| `Esc` / `X` | Quit cleanly |

## Tests
```bash
python3 -m unittest discover -s tests -v
```
