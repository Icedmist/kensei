"""Japanese 3D realm maps in Kurosawa Noir Black & White for KENSEI."""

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
    petals: bool  # Drifting pale ash / rain / snow motes
    petal_rgb: RGB


# Tile legend:
# '#' = Castle Stone Wall
# 'S' = Shoji Paper Screen Wall
# 'T' = Lacquered Shrine Pillar Wall
# 'B' = Bamboo Grove Wall
# 'O' = Obsidian Fortress Wall
# '.' = Open courtyard / stone floor
# 'P' = Player Spawn
# 'F' = Forge Shrine Anvil (interactive 20% discount + heal when nearby)
# 'R' = Rogue Ronin Swordsman (real duelist)
# 'N' = Shadow Ninja Assassin
# 'I' = Oni Demon Brute (drops Spirit Orb)
# 'X' = Kurogane, Demon Shogun (Final Boss)
# 'C' = Koban Treasure Chest
# 'Q' = Spirit Orb
# 'H' = Healing Tea Bowl
# 'J' = Sacred Seal (unlocks Torii Gate 'G')
# 'G' = Torii Realm Gate (exit to next realm)

REALMS: List[RealmDef] = [
    RealmDef(
        name="REALM I: MOONLIT COURTYARD",
        subtitle="Duel real Ronin in the monochrome mist, claim the Seal (J) & reach the Torii Gate (G)",
        player_start=(2.5, 2.5, 0.0),
        sky_top=(12, 12, 12),
        sky_horizon=(64, 64, 64),
        floor_near=(136, 136, 136),
        floor_far=(28, 28, 28),
        fog_rgb=(18, 18, 18),
        ambient=0.82,
        petals=True,
        petal_rgb=(215, 215, 215),
        grid=[
            "BBBBBBBBBBBBBBBBBB",
            "B..C..B....S.....B",
            "B.P...B..T...T.R.B",
            "B...F.R..S...S...B",
            "B.....B..T...T...B",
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
        name="REALM II: ASH PAGODA",
        subtitle="Shadow Ninjas and Oni duelists stalk the lantern corridors",
        player_start=(1.5, 1.5, 0.0),
        sky_top=(10, 10, 10),
        sky_horizon=(56, 56, 56),
        floor_near=(124, 124, 124),
        floor_far=(24, 24, 24),
        fog_rgb=(14, 14, 14),
        ambient=0.76,
        petals=True,
        petal_rgb=(196, 196, 196),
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
        subtitle="Stain the monochrome fortress crimson — slay Kurogane, the Demon Shogun",
        player_start=(1.5, 8.5, 0.0),
        sky_top=(8, 8, 8),
        sky_horizon=(48, 48, 48),
        floor_near=(112, 112, 112),
        floor_far=(20, 20, 20),
        fog_rgb=(12, 12, 12),
        ambient=0.72,
        petals=True,
        petal_rgb=(184, 184, 184),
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
