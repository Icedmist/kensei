"""Japanese 3D realm maps and sky/lighting themes for KATANA TERMINAL 3D."""

from dataclasses import dataclass
from typing import List, Tuple

RGB = Tuple[int, int, int]


@dataclass(frozen=True)
class RealmDef:
    name: str
    subtitle: str
    grid: List[str]
    player_start: Tuple[float, float, float]  # x, y, angle
    sky_top: RGB
    sky_horizon: RGB
    floor_near: RGB
    floor_far: RGB
    fog_rgb: RGB
    ambient: float
    petals: bool  # Drifting cherry blossoms / embers in the sky
    petal_rgb: RGB


# Tile legend:
# '#' = Castle Stone Wall
# 'S' = Shoji Paper Screen Wall
# 'T' = Vermilion Torii / Lacquered Pillar Wall
# 'B' = Bamboo Grove Wall
# 'O' = Obsidian Fortress Wall
# '.' = Open courtyard / tatami floor
# 'P' = Player Spawn
# 'F' = Forge Shrine Anvil (interactive 20% discount + heal when nearby)
# 'D' = Bamboo Training Dummy (slash to test combos & earn Koban)
# 'R' = Ronin Swordsman
# 'N' = Shadow Ninja
# 'I' = Crimson Oni Demon (drops Spirit Orb)
# 'X' = Kurogane, Demon Shogun (Final Boss)
# 'C' = Koban Treasure Chest
# 'Q' = Spirit Orb
# 'H' = Healing Tea Bowl
# 'J' = Sacred Jade Seal (unlocks Torii Gate 'G')
# 'G' = Torii Realm Gate (exit to next realm)

REALMS: List[RealmDef] = [
    RealmDef(
        name="REALM I: SAKURA COURTYARD",
        subtitle="Test your blade, visit the Forge Shrine (F), claim the Jade Seal (J) & enter the Torii Gate (G)",
        player_start=(2.5, 2.5, 0.0),
        sky_top=(14, 18, 42),
        sky_horizon=(68, 42, 74),
        floor_near=(96, 86, 74),
        floor_far=(30, 28, 36),
        fog_rgb=(26, 22, 38),
        ambient=0.72,
        petals=True,
        petal_rgb=(255, 172, 206),
        grid=[
            "BBBBBBBBBBBBBBBBBB",
            "B..C..B....S.....B",
            "B.P.D.B..T...T.R.B",
            "B...F....S...S...B",
            "B..D..B..T...T...B",
            "BBB.BBB....S..C..B",
            "B.....S.SSSS.S...B",
            "B.T.T.S....R.S.H.B",
            "B.....S.Q..#.....B",
            "B.SSS.S....#..T..B",
            "B...S...##.##....B",
            "B.R.S...#...#..I.B",
            "B...S...#.J.#....B",
            "B.C.S...#...#..Q.B",
            "B.......##.##..G.B",
            "BBBBBBBBBBBBBBBBBB",
        ],
    ),
    RealmDef(
        name="REALM II: CRIMSON PAGODA",
        subtitle="Shadow Ninjas and Crimson Oni guard the lantern halls",
        player_start=(1.5, 1.5, 0.0),
        sky_top=(28, 10, 18),
        sky_horizon=(112, 36, 32),
        floor_near=(108, 74, 54),
        floor_far=(34, 18, 22),
        fog_rgb=(36, 16, 20),
        ambient=0.64,
        petals=True,
        petal_rgb=(255, 128, 52),
        grid=[
            "TTTTTTTTTTTTTTTTTT",
            "TP..C..T....N..C.T",
            "T.F.TT.T.SSSS.TT.T",
            "T...T....S..S....T",
            "TTT.T.SS.S.HS.TT.T",
            "T...T.S..S..S..R.T",
            "T.N...S.......TT.T",
            "T.TTT.SSSS.SS..Q.T",
            "T..H..T....T.....T",
            "T.T.T.T.I..T.TTT.T",
            "T.....T....T.T.J.T",
            "T.SSS.TTTT.T.T...T",
            "T.C.R....Q.T.T.I.T",
            "T...TTTTTT.T...T.T",
            "T.N........T.H.G.T",
            "TTTTTTTTTTTTTTTTTT",
        ],
    ),
    RealmDef(
        name="REALM III: SHOGUN'S OBSIDIAN KEEP",
        subtitle="Forge your ultimate blade and defeat Kurogane, the Demon Shogun",
        player_start=(1.5, 8.5, 0.0),
        sky_top=(10, 12, 26),
        sky_horizon=(52, 28, 72),
        floor_near=(74, 72, 84),
        floor_far=(18, 16, 28),
        fog_rgb=(20, 16, 34),
        ambient=0.60,
        petals=True,
        petal_rgb=(196, 138, 255),
        grid=[
            "OOOOOOOOOOOOOOOOOOOO",
            "O..C..O...N...O.Q.GO",
            "O.OOO.O.TT.TT.O.O.OO",
            "O.O.H...T...T...O..O",
            "O.O..OOOO.I.OOOOO..O",
            "O....N....O....C...O",
            "OOOO.OO.O.O.O.OO.OOO",
            "O.F...O...Q...O.H..O",
            "OP.C..O...X...O...JO",
            "O.H...O.......O.R..O",
            "OOOO.OO.O.O.O.OO.OOO",
            "O....R....O....I...O",
            "O.O..OOOO.N.OOOOO..O",
            "O.O.Q...T...T...O..O",
            "O.OOO.O.TT.TT.O.O..O",
            "O..C..O...H...O...CO",
            "OOOOOOOOOOOOOOOOOOOO",
        ],
    ),
]
