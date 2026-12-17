"""Pre-baked procedural 24-bit RGB wall textures and HD pixel-art sprites."""

from dataclasses import dataclass
import math
from typing import Dict, List, Optional, Tuple

RGB = Tuple[int, int, int]
TEX_SIZE = 32


@dataclass(frozen=True)
class PixelSprite:
    width: int
    height: int
    pixels: List[List[Optional[RGB]]]
    glow: List[List[bool]]
    scale: float = 1.0
    v_offset: float = 0.0


def _clamp(v: float) -> int:
    return max(0, min(255, int(v)))


def _build_stone_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        brick_row = y // 8
        mortar_y = (y % 8 == 0)
        for x in range(TEX_SIZE):
            offset = 8 if (brick_row % 2 == 1) else 0
            bx = (x + offset) % 16
            mortar_x = (bx == 0)
            noise = ((x * 37 + y * 17) % 19) - 9
            if mortar_y or mortar_x:
                row.append((44, 46, 54))
            else:
                base = 104 + noise + (6 if (y % 8 == 1) else 0)
                # Subtle moss tint near bottom
                moss = max(0, (y - 22) * 3)
                row.append((_clamp(base - moss * 0.4), _clamp(base + moss * 0.6), _clamp(base + 4 - moss * 0.3)))
        tex.append(row)
    return tex


def _build_shoji_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        for x in range(TEX_SIZE):
            # Bottom dark cedar kickboard
            if y >= 26:
                grain = ((x * 13 + y * 5) % 9) - 4
                row.append((_clamp(78 + grain), _clamp(48 + grain), _clamp(28 + grain)))
            # Outer & lattice wooden frame
            elif x <= 1 or x >= 30 or y <= 1 or (x % 8 == 0) or (y % 8 == 0):
                row.append((72, 44, 24))
            else:
                # Warm backlit rice-paper panel
                glow = 1.0 - abs((y - 13) / 16.0) * 0.16
                grain = ((x * 7 + y * 11) % 7) - 3
                row.append((_clamp(238 * glow + grain), _clamp(220 * glow + grain), _clamp(182 * glow + grain)))
        tex.append(row)
    return tex


def _build_torii_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        for x in range(TEX_SIZE):
            if y <= 3 or y >= 29:
                # Dark lacquer cap & plinth
                row.append((34, 28, 34))
            elif y in (5, 6) or y == 27:
                # Gold ornamental trim
                row.append((224, 178, 56))
            elif x <= 3 or x >= 28:
                # Pillar shading
                row.append((132, 24, 24))
            else:
                # Rich Japanese vermilion lacquer with subtle vertical sheen
                sheen = int(math.sin((x / TEX_SIZE) * math.pi) * 26)
                row.append((_clamp(176 + sheen), _clamp(34 + sheen * 0.3), _clamp(30 + sheen * 0.2)))
        tex.append(row)
    return tex


def _build_bamboo_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        for x in range(TEX_SIZE):
            stalk = x // 8
            sx = x % 8
            node_y = (y + stalk * 5) % 11
            if sx == 0 or sx == 7:
                # Dark shadow gap between bamboo stalks
                row.append((16, 40, 22))
            elif node_y == 0:
                # Pale bamboo joint ring
                row.append((136, 186, 94))
            elif node_y == 1:
                row.append((34, 86, 42))
            else:
                # Cylindrical shading across each stalk
                curve = math.sin((sx / 7.0) * math.pi)
                g = 72 + curve * 96 + (stalk % 2) * 10
                r = 30 + curve * 52
                b = 30 + curve * 36
                row.append((_clamp(r), _clamp(g), _clamp(b)))
        tex.append(row)
    return tex


def _build_obsidian_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        for x in range(TEX_SIZE):
            block_edge = (y % 8 == 0) or ((x + (y // 8) * 6) % 16 == 0)
            rune = ((x - 16) ** 2 + (y - 16) ** 2) in range(18, 28) and (x % 2 == 0)
            if rune:
                row.append((182, 82, 240))
            elif block_edge:
                row.append((22, 16, 34))
            else:
                noise = ((x * 29 + y * 43) % 15) - 7
                row.append((_clamp(46 + noise), _clamp(38 + noise), _clamp(66 + noise)))
        tex.append(row)
    return tex


WALL_TEXTURES: Dict[str, List[List[RGB]]] = {
    "#": _build_stone_texture(),
    "S": _build_shoji_texture(),
    "T": _build_torii_texture(),
    "B": _build_bamboo_texture(),
    "O": _build_obsidian_texture(),
}


def _parse_sprite(
    rows: List[str],
    palette: Dict[str, RGB],
    glow_chars: str = "",
    scale: float = 1.0,
    v_offset: float = 0.0,
) -> PixelSprite:
    h = len(rows)
    w = len(rows[0])
    pixels: List[List[Optional[RGB]]] = []
    glow: List[List[bool]] = []
    glow_set = set(glow_chars)
    for line in rows:
        prow: List[Optional[RGB]] = []
        grow: List[bool] = []
        for ch in line:
            if ch == "." or ch == " ":
                prow.append(None)
                grow.append(False)
            else:
                prow.append(palette[ch])
                grow.append(ch in glow_set)
        pixels.append(prow)
        glow.append(grow)
    return PixelSprite(w, h, pixels, glow, scale=scale, v_offset=v_offset)


def _build_sprites() -> Dict[str, PixelSprite]:
    sprites: Dict[str, PixelSprite] = {}

    # Bamboo Training Dummy
    sprites["dummy"] = _parse_sprite(
        [
            "......WWWW......",
            ".....WSSSSW.....",
            ".....WSSSSW.....",
            "....WRRRRRRW....",
            "....WSSSSSSW....",
            "..WWWWSSSSWWWW..",
            ".WWWWSSSSSSWWWW.",
            "....WSSSSSSW....",
            "....WRRRRRRW....",
            "....WSSSSSSW....",
            ".....WSSSSW.....",
            "......WWWW......",
            "......WKKW......",
            "......WKKW......",
            ".....WWKKWW.....",
            "....WWWWWWWW....",
        ],
        {
            "W": (122, 82, 44),
            "S": (208, 182, 114),
            "R": (196, 42, 42),
            "K": (86, 56, 30),
        },
        scale=0.88,
        v_offset=0.06,
    )

    # Rogue Ronin (Straw Kasa hat + Indigo robe + Steel Katana)
    sprites["ronin"] = _parse_sprite(
        [
            "......KKKK......",
            "....KKKKKKKK....",
            "..KKKKKKKKKKKK..",
            ".KKKKKKKKKKKKKK.",
            "....DDEDDEDD....",
            ".....DDDDDD.....",
            "...BBBBRRBBBB...",
            "..BBBBBRRBBBBB.S",
            "..BBBBBGGGBBBBSS",
            "..BBBBBRRBBBBSS.",
            "...BBBBBBBBBBG..",
            "...BBBBBBBBBB...",
            "....BBBRRBBB....",
            "....BBB..BBB....",
            "...BBB....BBB...",
            "...DDD....DDD...",
        ],
        {
            "K": (204, 174, 96),
            "D": (34, 34, 46),
            "E": (255, 196, 86),
            "B": (46, 68, 128),
            "R": (176, 42, 48),
            "G": (222, 182, 72),
            "S": (225, 238, 250),
        },
        glow_chars="ES",
        scale=0.94,
        v_offset=0.03,
    )

    # Shadow Ninja (Dark hood, crimson scarf, gleaming eyes & blade)
    sprites["ninja"] = _parse_sprite(
        [
            ".....NNNNNN.....",
            "....NNNNNNNN....",
            "....NNEENENN....",
            "....NNNNNNNN....",
            "...RRRRRRRRRR...",
            "..NNRRRRRRRRRR..",
            ".NNNNNNNNNNNN.SS",
            ".NNNNNRRNNNNNSS.",
            "..NNNNRRNNNNSS..",
            "...NNNNNNNN.....",
            "...NNNRRNNN.....",
            "...NNN..NNN.....",
            "..NNN....NNN....",
            "..NNN....NNN....",
        ],
        {
            "N": (28, 28, 42),
            "E": (255, 64, 72),
            "R": (198, 32, 48),
            "S": (215, 240, 255),
        },
        glow_chars="ES",
        scale=0.84,
        v_offset=0.08,
    )

    # Crimson Oni Demon (Horns, muscular crimson armor, glowing amber eyes)
    sprites["oni"] = _parse_sprite(
        [
            "..HH........HH..",
            "...HH.RRRR.HH...",
            "....HRRRRRRH....",
            "...RRREERERRR...",
            "...RRRRRRRRRR...",
            "..RRRRWWWWWRRR..",
            ".RRRRGGGGGGGRRR.",
            "RRRRRGGDDGGRRRRR",
            "RRRRRGGGGGGGRRRR",
            ".RRRRRRRRRRRRRR.",
            "..RRRDDDDDDRRR..",
            "..RRRR....RRRR..",
            "..RRRR....RRRR..",
            "..DDDD....DDDD..",
            ".DDDDD....DDDDD.",
        ],
        {
            "H": (240, 232, 204),
            "R": (198, 36, 40),
            "E": (255, 224, 62),
            "W": (245, 240, 225),
            "G": (218, 166, 48),
            "D": (54, 24, 30),
        },
        glow_chars="E",
        scale=1.08,
        v_offset=-0.02,
    )

    # Kurogane, Demon Shogun (Final Boss)
    sprites["shogun"] = _parse_sprite(
        [
            ".GG..........GG.",
            "..GG..GGGG..GG..",
            "...GGGGGGGGGG...",
            "....OOOOOOOO....",
            "...OOOVVOVVOO...",
            "...OOOOOOOOOO...",
            "..OOGGGGGGGGOO..",
            ".OOOGGVVVVGGOOO.",
            "OOOOGGVVVVGGOOOO",
            "OOOOGGGGGGGGOOOO",
            ".OOOOORRRROOOOO.",
            "..OOOORRRROOOO..",
            "..OOOO....OOOO..",
            ".OOOOO....OOOOO.",
            ".GGGGG....GGGGG.",
        ],
        {
            "G": (245, 198, 62),
            "O": (34, 26, 52),
            "V": (215, 96, 255),
            "R": (205, 32, 46),
        },
        glow_chars="VG",
        scale=1.22,
        v_offset=-0.06,
    )

    # Forge Shrine Anvil (Glowing fiery blacksmith furnace)
    sprites["forge"] = _parse_sprite(
        [
            "......FFFF......",
            ".....FFYYFF.....",
            "....FFYYYYFF....",
            "...FFYYYYYYFF...",
            "..AAAAAAAAAAAA..",
            "..AAAAAAAAAAAA..",
            "....AAAAAAAA....",
            ".....AAAAAA.....",
            "....AAAAAAAA....",
            "...SSSSSSSSSS...",
            "..SSSSSSSSSSSS..",
            ".SSSSSSSSSSSSSS.",
        ],
        {
            "F": (255, 102, 24),
            "Y": (255, 226, 86),
            "A": (98, 106, 122),
            "S": (122, 118, 126),
        },
        glow_chars="FY",
        scale=0.68,
        v_offset=0.16,
    )

    # Koban Gold Treasure Chest
    sprites["chest"] = _parse_sprite(
        [
            "..GGGGGGGGGG..",
            ".GWWWWWWWWWWG.",
            ".GWWWWGGWWWWG.",
            ".GGGGGGGGGGGG.",
            ".GWWWWGGWWWWG.",
            ".GWWWWWWWWWWG.",
            ".GGGGGGGGGGGG.",
        ],
        {
            "W": (132, 72, 34),
            "G": (248, 206, 62),
        },
        glow_chars="G",
        scale=0.45,
        v_offset=0.28,
    )

    # Spirit Orb (Floating cyan-violet mystic orb)
    sprites["orb"] = _parse_sprite(
        [
            "...VVVV...",
            "..VCCCCV..",
            ".VCWWWWCV.",
            ".VCWWWWCV.",
            "..VCCCCV..",
            "...VVVV...",
        ],
        {
            "V": (162, 86, 255),
            "C": (86, 232, 255),
            "W": (240, 255, 255),
        },
        glow_chars="VCW",
        scale=0.42,
        v_offset=0.02,
    )

    # Matcha Tea Healing Bowl
    sprites["tea"] = _parse_sprite(
        [
            "....SSSS....",
            "..GGGGGGGG..",
            ".GGGGGGGGGG.",
            ".CCCCCCCCCC.",
            "..CCCCCCCC..",
            "...CCCCCC...",
        ],
        {
            "S": (220, 255, 225),
            "G": (82, 236, 112),
            "C": (182, 146, 108),
        },
        glow_chars="GS",
        scale=0.38,
        v_offset=0.31,
    )

    # Sacred Jade Seal
    sprites["seal"] = _parse_sprite(
        [
            "...GGGGGG...",
            "..GEEEEEE G.".replace(" ", "E"),
            ".GEEWWWWEEG.",
            ".GEEWGGWEEG.",
            "..GEEEEEEGG.",
            "...GEEEEGG..",
            "....GGGG....",
        ],
        {
            "G": (36, 182, 108),
            "E": (96, 255, 168),
            "W": (235, 255, 245),
        },
        glow_chars="GEW",
        scale=0.52,
        v_offset=0.05,
    )

    # Torii Realm Gate (Locked = crimson barrier, Unlocked = radiant cyan/emerald portal)
    sprites["gate_locked"] = _parse_sprite(
        [
            "TTTTTTTTTTTTTTTT",
            ".TTTTTTTTTTTTTT.",
            "...TT......TT...",
            "..TTTTTTTTTTTT..",
            "...TT.RRRR.TT...",
            "...TT.RKKR.TT...",
            "...TT.RRRR.TT...",
            "...TT.RKKR.TT...",
            "...TT.RRRR.TT...",
            "...TT......TT...",
            "..BBBB....BBBB..",
        ],
        {
            "T": (205, 40, 36),
            "B": (42, 36, 44),
            "R": (255, 72, 62),
            "K": (122, 22, 26),
        },
        glow_chars="R",
        scale=1.12,
        v_offset=-0.02,
    )

    sprites["gate_unlocked"] = _parse_sprite(
        [
            "TTTTTTTTTTTTTTTT",
            ".TTTTTTTTTTTTTT.",
            "...TT.CCCC.TT...",
            "..TTTTTTTTTTTT..",
            "...TT.CWWC.TT...",
            "...TT.WEEW.TT...",
            "...TT.CWWC.TT...",
            "...TT.WEEW.TT...",
            "...TT.CWWC.TT...",
            "...TT.CCCC.TT...",
            "..BBBB....BBBB..",
        ],
        {
            "T": (222, 52, 42),
            "B": (48, 42, 54),
            "C": (72, 242, 255),
            "E": (96, 255, 182),
            "W": (240, 255, 255),
        },
        glow_chars="CEW",
        scale=1.15,
        v_offset=-0.03,
    )

    return sprites


SPRITES: Dict[str, PixelSprite] = _build_sprites()
