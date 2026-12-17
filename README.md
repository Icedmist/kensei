# KATANA TERMINAL 3D

An **HD 24-bit TrueColor 3D Samurai Raycaster & Katana Forge RPG** built in pure Python with **zero external dependencies**.

Walk freely through moonlit cherry-blossom courtyards, backlit shoji-screen dojos, crimson pagodas, and the Shogun's Obsidian Keep—wielding a **procedurally rendered HD katana** in your hand that updates **live** as you customize and upgrade it.

## Highlights
- **HD TrueColor Half-Block 3D Engine**: Doubles vertical terminal resolution (`▀` half-blocks + 24-bit RGB foreground/background) with textured walls (Castle Stone, Shoji Rice Paper, Vermilion Torii, Bamboo Grove, Obsidian Runes), a 360° rotating moonlit sky, drifting sakura petals/embers, and Z-buffered pixel-art sprites.
- **Live Procedural HD Katana Viewmodel**: Your held katana visibly reflects every upgrade and cosmetic part in real time:
  - **5 Blade Steels**: *Tamahagane*, *Damascus Wave* (rippled steel pattern), *Crimson Oni-Steel*, *Obsidian Nightblade*, *Celestial Sunblade*
  - **5 Elemental Auras** *(with live blade particles + real combat perks)*: *Pure Steel*, *Kagutsuchi Flame* (Burn DoT), *Yuki-Onna Frost* (45% Slow), *Raijin Lightning* (Thunder Crits + Stun), *Sakura Gale* (+Reach & Swing Speed)
  - **4 Tsuba (Handguard) Geometries**: *Classic Iron Disc*, *Golden Dragon Crest*, *Jade Lotus*, *Imperial Shogun Sun*
  - **5 Tsuka (Handle Wrap) Styles**: *Midnight Silk*, *Imperial Crimson*, *Emerald Jade*, *Storm Indigo*, *White Dragon Ivory*
  - **4 Stat Upgrades (Lv 1–5 each)**: *Sharpness*, *Blade Reach* (physically lengthens your blade on screen!), *Swiftness*, and *Spirit Mastery*
- **Samurai Combat & Exploration**: 3-hit combo slashes with glowing elemental slash trails, **Iaijutsu Dash-Slash**, **Perfect Parry** counter-stuns, **Sword Flourish / Inspect (`T`)**, Forge Shrines (`-20%` discount + heal), and JSON auto-save for your custom blade.
- **3 Handcrafted Japanese Realms**: *Sakura Courtyard*, *Crimson Pagoda*, and *Shogun's Obsidian Keep* (featuring final boss **Kurogane, Demon Shogun**).

## Quick Start
```bash
git clone https://github.com/Icedmist/katana-terminal-3d.git
cd katana-terminal-3d
python3 play.py
```

### CLI Options
```bash
python3 play.py               # Launch full HD TrueColor 3D game
python3 play.py --realm 2     # Start in Realm 1, 2, or 3
python3 play.py --fresh       # Start with a fresh starter katana
python3 play.py --ascii       # Pure ASCII shading fallback mode
python3 play.py --demo        # Watch a short automated HD flythrough
python3 play.py --preview     # Print a single rendered HD frame
```

## Controls
| Key | Action |
|---|---|
| `W` / `S` or `Up` / `Down` | Walk forward / backward |
| `A` / `D` | Strafe left / right |
| `Left` / `Right` or `Q` / `E` | Turn camera |
| `Space` | 3-Hit Katana Combo Slash |
| `C` / `Enter` | Iaijutsu Dash-Slash (forward lunge + i-frames) |
| `G` / `V` | Guard / Perfect Parry Stance |
| `T` | Flourish & Inspect your custom Katana |
| `U` / `Tab` | Open **Katana Forge & Customization Menu** |
| `L` | Toggle Samurai Paper Lantern |
| `M` | Toggle Minimap |
| `R` | Restart Run (keeps your forged Katana) |
| `Esc` / `X` | Quit cleanly |

## Running Tests
```bash
python3 -m unittest discover -s tests -v
```
