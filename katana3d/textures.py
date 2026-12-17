"""Ultra-detailed 64x64 procedural 24-bit RGB wall/floor textures & 24x24 HD sprites."""

from dataclasses import dataclass
import math
from typing import Dict, List, Optional, Tuple

RGB = Tuple[int, int, int]
TEX_SIZE = 64
FLOOR_TEX_SIZE = 32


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


def _hash(x: int, y: int) -> int:
    n = (x * 374761393 + y * 668265263) ^ (x * 1274126177)
    n = (n ^ (n >> 13)) * 1274126177
    return (n ^ (n >> 16)) & 0xFF


# ---------------------------------------------------------------------------
# 64x64 Procedural Japanese Architectural Wall Textures
# ---------------------------------------------------------------------------

def _build_stone_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        brick_row = y // 12
        by = y % 12
        for x in range(TEX_SIZE):
            offset = (brick_row % 2) * 12
            bx = (x + offset) % 24
            block_id = ((x + offset) // 24) * 13 + brick_row * 7
            noise = (_hash(x, y) % 19) - 9
            block_tint = (_hash(block_id, brick_row) % 21) - 10

            # Stone chisel bevels & mortar
            if by == 0 or bx == 0:
                row.append((34, 36, 44))
            elif by == 1 or bx == 1:
                # Sunlit top/left bevel
                v = 128 + block_tint + noise // 2
                row.append((_clamp(v), _clamp(v + 2), _clamp(v + 8)))
            elif by == 11 or bx == 23:
                # Shadowed bottom/right bevel
                v = 68 + block_tint + noise // 2
                row.append((_clamp(v), _clamp(v + 2), _clamp(v + 6)))
            else:
                v = 100 + block_tint + noise
                # Subtle hairline crack on select stones
                if (block_id % 5 == 0) and abs((x % 16) - (y % 16)) == 0 and y > 16:
                    v -= 26
                # Lush green castle moss creeping from floor
                moss = max(0.0, (y - 44) / 20.0) * (0.5 + (_hash(x // 2, y // 2) / 255.0))
                r = v - moss * 34
                g = v + moss * 32
                b = v + 6 - moss * 26
                row.append((_clamp(r), _clamp(g), _clamp(b)))
        tex.append(row)
    return tex


def _build_shoji_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        for x in range(TEX_SIZE):
            # Bottom cedar wainscoting (koshi-ita) with vertical wood grain
            if y >= 50:
                plank_seam = (x % 16 == 0)
                grain = int(math.sin(x * 0.7 + y * 0.15) * 8) + ((_hash(x, y // 3) % 9) - 4)
                if y == 50:
                    row.append((44, 26, 14))
                elif plank_seam:
                    row.append((48, 28, 16))
                else:
                    row.append((_clamp(86 + grain), _clamp(54 + grain * 0.7), _clamp(30 + grain * 0.5)))
            # Outer cedar frame & fine kumiko lattice grid
            elif x <= 2 or x >= 61 or y <= 2 or (x % 12 == 0) or (y % 12 == 0):
                # Brass nail accents at intersections
                if (x % 12 == 0) and (y % 12 == 0):
                    row.append((196, 158, 58))
                else:
                    grain = ((_hash(x, y) % 9) - 4)
                    row.append((_clamp(74 + grain), _clamp(44 + grain * 0.7), _clamp(24 + grain * 0.4)))
            else:
                # Warm backlit translucent washi rice paper
                dist_center = math.hypot((x - 32) / 36.0, (y - 26) / 30.0)
                warmth = max(0.72, 1.04 - dist_center * 0.28)
                fiber = ((_hash(x, y) % 7) - 3)

                # Cast soft bamboo silhouette shadow behind the paper!
                stalk_shadow = abs((x - 42) - math.sin(y * 0.08) * 3.0) < 2.2
                leaf1 = abs((y - 18) + (x - 40) * 0.45) < 1.8 and 26 <= x <= 44
                leaf2 = abs((y - 30) - (x - 42) * 0.38) < 1.8 and 42 <= x <= 56
                if stalk_shadow or leaf1 or leaf2:
                    warmth *= 0.80

                row.append((
                    _clamp(244 * warmth + fiber),
                    _clamp(224 * warmth + fiber),
                    _clamp(182 * warmth + fiber),
                ))
        tex.append(row)
    return tex


def _build_torii_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        for x in range(TEX_SIZE):
            # Top & bottom obsidian-black lacquer caps
            if y <= 5 or y >= 59:
                sheen = int(math.sin((x / TEX_SIZE) * math.pi) * 14)
                row.append((_clamp(30 + sheen), _clamp(26 + sheen), _clamp(34 + sheen)))
            # Ornate twin gold filigree bands
            elif y in (8, 9, 10) or y in (54, 55):
                shimmer = int(math.sin(x * 0.5) * 18)
                row.append((_clamp(232 + shimmer), _clamp(186 + shimmer), _clamp(54 + shimmer * 0.4)))
            else:
                # Centered golden circular samurai mon crest emblem
                dx = x - 32
                dy = y - 32
                dist = math.hypot(dx, dy)
                angle = math.atan2(dy, dx)
                crest_ring = 9.0 <= dist <= 11.5
                crest_petals = dist < 8.0 and (math.sin(angle * 3.0) > 0.35 or dist < 3.0)
                if crest_ring or crest_petals:
                    row.append((240, 196, 62))
                elif x <= 5 or x >= 58:
                    # Deep rounded column edge shadow
                    row.append((124, 20, 22))
                else:
                    curve = math.sin((x / TEX_SIZE) * math.pi)
                    grain = ((_hash(x // 2, y) % 7) - 3)
                    r = 166 + curve * 46 + grain
                    g = 28 + curve * 16 + grain * 0.3
                    b = 26 + curve * 12 + grain * 0.2
                    row.append((_clamp(r), _clamp(g), _clamp(b)))
        tex.append(row)
    return tex


def _build_bamboo_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        for x in range(TEX_SIZE):
            # 4 lush foreground stalks across 64px (each 16px wide)
            stalk_idx = x // 16
            sx = x % 16
            # Slight natural sway per stalk
            sway_sx = sx + int(math.sin(y * 0.08 + stalk_idx * 1.5) * 0.9)
            node_y = (y + stalk_idx * 9) % 18

            # Diagonal bamboo leaves near top canopy
            leaf_hit = y < 20 and ((x + y * 2) % 19 in (0, 1, 2)) and ((x * 3 - y) % 11 < 5)
            if leaf_hit:
                row.append((76, 178, 72))
            elif sway_sx <= 2 or sway_sx >= 14:
                # Shadowed distant bamboo grove behind
                bg_stalk = ((x + 7) % 12) in range(3, 9)
                if bg_stalk:
                    row.append((18, 52, 28))
                else:
                    row.append((10, 24, 18))
            elif node_y == 0:
                # Bright cream-green bamboo joint ring
                row.append((156, 208, 110))
            elif node_y == 1:
                row.append((28, 76, 36))
            else:
                # Cylindrical sunlit shading across bamboo stalk
                curve = math.sin(((sway_sx - 2) / 12.0) * math.pi)
                tint = (stalk_idx % 2) * 12
                spec = 26 if 5 <= sway_sx <= 7 else 0
                r = 28 + curve * 52 + spec * 0.6
                g = 68 + curve * 108 + tint + spec
                b = 26 + curve * 36 + spec * 0.4
                row.append((_clamp(r), _clamp(g), _clamp(b)))
        tex.append(row)
    return tex


def _build_obsidian_texture() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(TEX_SIZE):
        row: List[RGB] = []
        for x in range(TEX_SIZE):
            block_edge = (y % 16 == 0) or ((x + (y // 16) * 10) % 24 == 0)
            # Glowing Shogun violet seal & vertical magma fissures
            dx, dy = x - 32, y - 32
            dist = math.hypot(dx, dy)
            rune_ring = (11.5 <= dist <= 13.5) and ((x + y) % 3 != 0)
            rune_cross = (abs(dx) <= 1 or abs(dy) <= 1) and (3.0 <= dist <= 10.0)
            crack = abs((x - 12) - int(math.sin(y * 0.25) * 3)) == 0 and y > 24

            if rune_ring or rune_cross:
                row.append((204, 102, 255))
            elif crack:
                row.append((220, 62, 118))
            elif block_edge:
                row.append((18, 14, 28))
            else:
                noise = (_hash(x, y) % 17) - 8
                bevel = 12 if (y % 16 == 1) else (-8 if y % 16 == 15 else 0)
                row.append((
                    _clamp(44 + noise + bevel),
                    _clamp(36 + noise + bevel),
                    _clamp(64 + noise + bevel),
                ))
        tex.append(row)
    return tex


WALL_TEXTURES: Dict[str, List[List[RGB]]] = {
    "#": _build_stone_texture(),
    "S": _build_shoji_texture(),
    "T": _build_torii_texture(),
    "B": _build_bamboo_texture(),
    "O": _build_obsidian_texture(),
}


# ---------------------------------------------------------------------------
# 32x32 Procedural Perspective Floor Textures
# ---------------------------------------------------------------------------

def _build_courtyard_floor() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(FLOOR_TEX_SIZE):
        row: List[RGB] = []
        for x in range(FLOOR_TEX_SIZE):
            seam = (x % 16 == 0) or (y % 16 == 0)
            # Scattered fallen cherry blossom petals on garden flagstones!
            petal = (x, y) in ((5, 6), (6, 6), (21, 11), (13, 24), (26, 22), (27, 22))
            if petal:
                row.append((238, 152, 188))
            elif seam:
                row.append((44, 58, 46))  # mossy stone crevice
            else:
                noise = (_hash(x, y) % 15) - 7
                tile_var = ((x // 16 + y // 16) % 2) * 8
                row.append((_clamp(92 + tile_var + noise), _clamp(88 + tile_var + noise), _clamp(82 + tile_var + noise)))
        tex.append(row)
    return tex


def _build_pagoda_floor() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(FLOOR_TEX_SIZE):
        row: List[RGB] = []
        for x in range(FLOOR_TEX_SIZE):
            # Polished wooden tatami/cypress planks
            plank_edge = (y % 8 == 0) or ((x + (y // 8) * 12) % 32 == 0)
            if plank_edge:
                row.append((46, 28, 18))
            else:
                grain = int(math.sin(x * 0.6 + (y // 8) * 2.1) * 7) + ((_hash(x, y) % 7) - 3)
                row.append((_clamp(116 + grain), _clamp(78 + grain * 0.7), _clamp(48 + grain * 0.5)))
        tex.append(row)
    return tex


def _build_obsidian_floor() -> List[List[RGB]]:
    tex: List[List[RGB]] = []
    for y in range(FLOOR_TEX_SIZE):
        row: List[RGB] = []
        for x in range(FLOOR_TEX_SIZE):
            border = x in (0, 31) or y in (0, 31)
            inlay = (x in (2, 29) and 2 <= y <= 29) or (y in (2, 29) and 2 <= x <= 29)
            if border:
                row.append((20, 16, 30))
            elif inlay:
                row.append((116, 62, 164))
            else:
                noise = (_hash(x, y) % 11) - 5
                row.append((_clamp(52 + noise), _clamp(48 + noise), _clamp(68 + noise)))
        tex.append(row)
    return tex


FLOOR_TEXTURES: List[List[List[RGB]]] = [
    _build_courtyard_floor(),
    _build_pagoda_floor(),
    _build_obsidian_floor(),
]


# ---------------------------------------------------------------------------
# 24x24 Ultra-Detailed HD Pixel-Art Sprites
# ---------------------------------------------------------------------------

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
            if ch in (".", " "):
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

    # 24x24 Woven Straw Bamboo Training Dummy
    sprites["dummy"] = _parse_sprite(
        [
            ".........WWWWWW.........",
            "........WSSSSSSW........",
            ".......WSSLLLLSSW.......",
            ".......WSSSSSSSSW.......",
            "......WRRRRRRRRRRW......",
            "......WSSLLLLLLSSW......",
            "......WSSSSSSSSSSW......",
            "..WWWWWSSLLLLLLSSWWWWW..",
            ".WWWWWWSSSSSSSSSSWWWWWW.",
            "..WWWWWSSLLLLLLSSWWWWW..",
            "......WSSSSSSSSSSW......",
            "......WRRRRRRRRRRW......",
            "......WSSLLLLLLSSW......",
            "......WSSSSSSSSSSW......",
            ".......WSSLLLLSSW.......",
            ".......WSSSSSSSSW.......",
            "........WWWWWWWW........",
            ".........WWKKWW.........",
            ".........WWKKWW.........",
            ".........WWKKWW.........",
            "........WWWKKWWW........",
            ".......WWWWKKWWWW.......",
            "......WWWWWWWWWWWW......",
            ".....WWWWWWWWWWWWWW.....",
        ],
        {
            "W": (122, 80, 42),
            "S": (214, 186, 114),
            "L": (184, 152, 86),
            "R": (204, 38, 42),
            "K": (78, 48, 24),
        },
        scale=0.90,
        v_offset=0.05,
    )

    # 24x24 Detailed Rogue Ronin (Straw Kasa, Indigo Haori, Gold Mon, Drawn Katana)
    sprites["ronin"] = _parse_sprite(
        [
            ".........KKKKKK.........",
            ".......KKLLLLLLKK.......",
            ".....KKLLLLLLLLLLKK.....",
            "...KKLLLLLLLLLLLLLLKK...",
            ".KKKKKKKKKKKKKKKKKKKKKK.",
            "......DDDDDDDDDDDD......",
            "......DDDEEDDDDEED......",
            ".......DDDDDDDDDD.......",
            ".....BBBBBRRRRBBBBB.....",
            "....BBBBBBBRRBBBBBBB...S",
            "...BBBBBBBGGGGGBBBBB..SS",
            "...BBBBBBBBRRBBBBBBB.SS.",
            "..BBBBBBBBBRRBBBBBBBSS..",
            "..BBB.BBBBBBBBBBBBBGG...",
            "..BBB.BBBBBBBBBBBBBHH...",
            "......RRRRRRRRRRRR......",
            ".....BBBBBRRRRBBBBB.....",
            ".....BBBBB....BBBBB.....",
            ".....BBBB......BBBB.....",
            "....BBBB........BBBB....",
            "....BBBB........BBBB....",
            "....WWWW........WWWW....",
            "...DDDDD........DDDDD...",
            "...DDDDD........DDDDD...",
        ],
        {
            "K": (176, 142, 72),
            "L": (222, 192, 112),
            "D": (30, 30, 42),
            "E": (255, 206, 86),
            "B": (42, 64, 128),
            "R": (186, 36, 46),
            "G": (236, 192, 68),
            "H": (62, 46, 36),
            "S": (235, 246, 255),
            "W": (222, 220, 212),
        },
        glow_chars="ES",
        scale=0.96,
        v_offset=0.02,
    )

    # 24x24 Detailed Shadow Ninja (Hood, Crimson Scarf, Dual Kunai)
    sprites["ninja"] = _parse_sprite(
        [
            "........NNNNNNNN........",
            ".......NNNNNNNNNN.......",
            "......NNNDDDDDDNNN......",
            "......NNNEENNEENNN......",
            "......NNNDDDDDDNNN......",
            ".......NNNNNNNNNN.......",
            ".....RRRRRRRRRRRRRR.....",
            "....RRRRRRRRRRRRRRRRR...",
            "...NNNNNNNRRRRNNNNNNRRR.",
            "..NNNNNNNNRRRRNNNNNN.RR.",
            ".SSNNNNNNNRRRRNNNNNNSS..",
            "SS.NNNNNNNNNNNNNNNN.SS..",
            "S...NNNNNNRRRRNNNN...S..",
            ".....NNNNNRRRRNNN.......",
            ".....NNNNNNNNNNNN.......",
            ".....RRRRRRRRRRRR.......",
            ".....NNNNN..NNNNN.......",
            "....NNNNN....NNNNN......",
            "....NNNN......NNNN......",
            "....NNNN......NNNN......",
            "....RRRR......RRRR......",
            "...NNNNN......NNNNN.....",
            "...DDDDD......DDDDD.....",
        ],
        {
            "N": (26, 26, 40),
            "D": (46, 46, 66),
            "E": (255, 58, 68),
            "R": (204, 30, 48),
            "S": (222, 245, 255),
        },
        glow_chars="ES",
        scale=0.86,
        v_offset=0.07,
    )

    # 24x24 Detailed Crimson Oni Demon (Curved Horns, Fangs, Kanabo Club)
    sprites["oni"] = _parse_sprite(
        [
            "...HH..............HH...",
            "....HH....RRRR....HH....",
            "....HHH..RRRRRR..HHH....",
            ".....HHRRRRRRRRRRHH.....",
            ".....RRRRRRRRRRRRRR.....",
            "....RRRREERRRREERRRR....",
            "....RRRRRRRRRRRRRRRR....",
            "....RRRWWWRRRRWWWRRR....",
            ".....RRRRWWWWWWWRRR.....",
            "...GGGGGRRRRRRRRGGGGG...",
            "..GGGGGRRRRRRRRRRGGGGG..",
            ".RRRRRGGGGGGGGGGGGRRRRR.",
            ".RRRRRGGDDDDDDDDGGRRRRR.",
            "RRRRRRGGGGGGGGGGGGRRRRKK",
            "RRRR..RRRRRRRRRRRR..RRKS",
            "RRR...RRRRRRRRRRRR...RKK",
            "......RRRRDDDDDDRR....KS",
            ".....RRRRR....RRRRR...KK",
            ".....RRRRR....RRRRR.....",
            ".....RRRR......RRRR.....",
            "....RRRRR......RRRRR....",
            "....DDDDD......DDDDD....",
            "...DDDDDD......DDDDDD...",
        ],
        {
            "H": (244, 236, 206),
            "R": (202, 34, 40),
            "E": (255, 228, 62),
            "W": (248, 244, 234),
            "G": (226, 174, 48),
            "D": (54, 22, 28),
            "K": (72, 76, 88),
            "S": (200, 208, 220),
        },
        glow_chars="E",
        scale=1.10,
        v_offset=-0.03,
    )

    # 24x24 Boss: Kurogane, Demon Shogun (Crescent Kabuto, Demon Mask, Flaming Odachi)
    sprites["shogun"] = _parse_sprite(
        [
            ".GG..................GG.",
            "..GGG.....GGGG.....GGG..",
            "...GGGG..GGGGGG..GGGG...",
            ".....GGGGGGGGGGGGGG.....",
            "......OOOOOOOOOOOO......",
            ".....OOOVVVOOOVVVOO.....",
            ".....OOOOOOOOOOOOOO.....",
            ".....OOORRRRRRRROOO.....",
            "...GGGGOOOOOOOOOOGGGG...",
            "..GGGGGOOGGGGGGOOGGGGG.V",
            ".OOOOOGGGVVVVVVGGGOOOOVV",
            ".OOOOOGGGVVWWVVGGGOOOVV.",
            "OOOOOOGGGVVVVVVGGGOOVV..",
            "OOOOOOGGGGGGGGGGGGOOGG..",
            "OOOO..OORRRRRRRROO..OO..",
            "OOO...OORRRRRRRROO......",
            ".....OOOOO....OOOOO.....",
            ".....OOOOO....OOOOO.....",
            "....OOOOO......OOOOO....",
            "....GGGGG......GGGGG....",
            "....OOOOO......OOOOO....",
            "...GGGGGG......GGGGGG...",
            "...OOOOOO......OOOOOO...",
        ],
        {
            "G": (246, 200, 62),
            "O": (30, 22, 48),
            "V": (216, 92, 255),
            "W": (250, 235, 255),
            "R": (206, 30, 44),
        },
        glow_chars="VWG",
        scale=1.24,
        v_offset=-0.07,
    )

    # 24x24 Sacred Blacksmith Forge Shrine (Roaring Hearth + Glowing Blade on Anvil)
    sprites["forge"] = _parse_sprite(
        [
            "..........FFFF..........",
            ".........FFYYFF.........",
            "........FFYYYYFF........",
            ".......FFYYWWYYFF.......",
            ".......FFYYYYYYFF.......",
            "........FFYYYYFF........",
            ".....RRRRRRRRRRRRRR.....",
            "....WWWWWWWWWWWWWWWW....",
            "...AAAAAAAAAAAAAAAAAA...",
            "..AAAAAAAAAAAAAAAAAAAA..",
            "...AAAAAAAAAAAAAAAAAA...",
            "......AAAAAAAAAAAA......",
            ".......AAAAAAAAAA.......",
            "........AAAAAAAA........",
            "......AAAAAAAAAAAA......",
            ".....SSSSSSSSSSSSSS.....",
            "....SSSSSSSSSSSSSSSS....",
            "...SSSSSSSSSSSSSSSSSS...",
            "..SSDDDDDDDDDDDDDDDDSS..",
            "..SSSSSSSSSSSSSSSSSSSS..",
        ],
        {
            "F": (255, 96, 22),
            "Y": (255, 212, 62),
            "W": (255, 252, 215),
            "R": (205, 42, 38),
            "A": (92, 98, 114),
            "S": (124, 120, 130),
            "D": (76, 74, 84),
        },
        glow_chars="FYW",
        scale=0.72,
        v_offset=0.14,
    )

    # Ornate Koban Chest
    sprites["chest"] = _parse_sprite(
        [
            "..GGGGGGGGGGGGGG..",
            ".GWWWWWWWWWWWWWWG.",
            ".GWWWWWWGGWWWWWWG.",
            ".GGGGGGGGGGGGGGGG.",
            ".GWWWWWWYYWWWWWWG.",
            ".GWWWWWWGGWWWWWWG.",
            ".GWWWWWWWWWWWWWWG.",
            ".GGGGGGGGGGGGGGGG.",
            "..DDDDDDDDDDDDDD..",
        ],
        {
            "W": (132, 68, 30),
            "G": (244, 196, 56),
            "Y": (255, 242, 132),
            "D": (62, 32, 18),
        },
        glow_chars="GY",
        scale=0.46,
        v_offset=0.27,
    )

    # Radiant Spirit Orb
    sprites["orb"] = _parse_sprite(
        [
            "....VVVV....",
            "..VVCCCCVV..",
            ".VVCCWWCCVV.",
            ".VCCWWWWCCV.",
            ".VCCWWWWCCV.",
            ".VVCCWWCCVV.",
            "..VVCCCCVV..",
            "....VVVV....",
        ],
        {
            "V": (162, 82, 255),
            "C": (82, 232, 255),
            "W": (244, 255, 255),
        },
        glow_chars="VCW",
        scale=0.44,
        v_offset=0.02,
    )

    # Matcha Tea Healing Bowl
    sprites["tea"] = _parse_sprite(
        [
            "....S..S....",
            "...S....S...",
            "..GGGGGGGG..",
            ".GGGGGGGGGG.",
            ".CCCCCCCCCC.",
            "..CCCCCCCC..",
            "...CCCCCC...",
            "....DDDD....",
        ],
        {
            "S": (224, 255, 232),
            "G": (78, 238, 114),
            "C": (182, 144, 104),
            "D": (118, 86, 58),
        },
        glow_chars="GS",
        scale=0.38,
        v_offset=0.31,
    )

    # Sacred Jade Magatama Seal
    sprites["seal"] = _parse_sprite(
        [
            "....GGGGGG....",
            "..GGEEEEEEGG..",
            ".GEEWWWWWWEEG.",
            ".GEEWWGGWWEEG.",
            ".GEEWWWWWWEEG.",
            "..GGEEEEEEGG..",
            "....GGGGGG....",
            "......GG......",
        ],
        {
            "G": (34, 186, 108),
            "E": (96, 255, 170),
            "W": (238, 255, 246),
        },
        glow_chars="GEW",
        scale=0.52,
        v_offset=0.04,
    )

    # Grand Japanese Torii Realm Gates (Locked vs Unlocked)
    sprites["gate_locked"] = _parse_sprite(
        [
            "BB....................BB",
            "BBBBBBBBBBBBBBBBBBBBBBBB",
            ".TTTTTTTTTTTTTTTTTTTTTT.",
            "...TTTT....GG....TTTT...",
            "..TTTTTTTTTTTTTTTTTTTT..",
            "....TTT..RRRRRR..TTT....",
            "....TTT..RRKKRR..TTT....",
            "....TTT..RRRRRR..TTT....",
            "....TTT..RRKKRR..TTT....",
            "....TTT..RRRRRR..TTT....",
            "....TTT..RRKKRR..TTT....",
            "....TTT..RRRRRR..TTT....",
            "....TTT..........TTT....",
            "...BBBBB........BBBBB...",
            "...BBBBB........BBBBB...",
        ],
        {
            "B": (34, 28, 38),
            "T": (208, 38, 34),
            "G": (244, 198, 62),
            "R": (255, 68, 60),
            "K": (122, 20, 24),
        },
        glow_chars="RG",
        scale=1.15,
        v_offset=-0.03,
    )

    sprites["gate_unlocked"] = _parse_sprite(
        [
            "BB....................BB",
            "BBBBBBBBBBBBBBBBBBBBBBBB",
            ".TTTTTTTTTTTTTTTTTTTTTT.",
            "...TTTT....GG....TTTT...",
            "..TTTTTTTTTTTTTTTTTTTT..",
            "....TTT..CCCCCC..TTT....",
            "....TTT..CCWWCC..TTT....",
            "....TTT..CWWWWC..TTT....",
            "....TTT..CWEEWC..TTT....",
            "....TTT..CWWWWC..TTT....",
            "....TTT..CCWWCC..TTT....",
            "....TTT..CCCCCC..TTT....",
            "....TTT..........TTT....",
            "...BBBBB........BBBBB...",
            "...BBBBB........BBBBB...",
        ],
        {
            "B": (34, 28, 38),
            "T": (224, 48, 40),
            "G": (248, 212, 72),
            "C": (68, 242, 255),
            "E": (92, 255, 180),
            "W": (242, 255, 255),
        },
        glow_chars="CEWG",
        scale=1.18,
        v_offset=-0.04,
    )

    return sprites


SPRITES: Dict[str, PixelSprite] = _build_sprites()
