"""Pure-ASCII Samurai character poses, title emblem, and 3D world sprites."""

from dataclasses import dataclass
from typing import Dict, List, Tuple

RGB = Tuple[int, int, int]


@dataclass(frozen=True)
class AsciiSprite:
    rows: Tuple[str, ...]
    color_rows: Tuple[str, ...]  # Parallel color-key grid matching `rows`
    palette: Dict[str, RGB]
    glow_keys: str = ""
    scale: float = 1.0
    v_offset: float = 0.0


@dataclass(frozen=True)
class SamuraiPose:
    rows: Tuple[str, ...]
    color_rows: Tuple[str, ...]
    hand_col: int   # Column inside pose where samurai's hand grips the katana hilt
    hand_row: int   # Row inside pose where samurai's hand grips the katana hilt


SAMURAI_PALETTE: Dict[str, RGB] = {
    "K": (222, 192, 110),  # Woven straw kasa hat
    "k": (168, 134, 62),   # Hat rim shadow
    "H": (44, 68, 136),    # Indigo samurai haori coat
    "h": (78, 108, 182),   # Coat highlight / trim
    "A": (132, 140, 158),  # Shoulder armor plates (sode)
    "G": (244, 198, 64),   # Gold brocade & clan crest
    "R": (214, 42, 54),    # Crimson scarf & obi sash
    "D": (58, 56, 72),     # Hakama trousers / shadow
    "S": (228, 224, 212),  # Tabi wraps / white silk collar
    "W": (146, 98, 54),    # Scabbard / gauntlets
}

# 3rd-Person Samurai Poses (viewed from hero over-the-shoulder perspective facing into the 3D world!)
SAMURAI_IDLE = SamuraiPose(
    rows=(
        r"       _.---._       ",
        r"    .-'=======`-.    ",
        r"  .'_____________\   ",
        r"      |:::::::|      ",
        r"   __/| /===\ |\__   ",
        r"  /===|/||G||\|===\  ",
        r"  |===|=======|===|  ",
        r"   \~~|RRRRRRR|  /|  ",
        r"    ~~| / | \ | /    ",
        r"     /| | | | |\     ",
        r"    / | | | | | \    ",
        r"   /  |_|   |_|  \   ",
    ),
    color_rows=(
        r"       KKKKKKK       ",
        r"    KKKKKKKKKKKKK    ",
        r"  kkkkkkkkkkkkkkkk   ",
        r"      DDDDDDDDD      ",
        r"   AAAH HhhHH HAAA   ",
        r"  AAAAHHHGGHHHAAAAA  ",
        r"  AAAAHhhhhhhhHAAAA  ",
        r"   RRRHRRRRRRRH  WW  ",
        r"    RRH H H H H W    ",
        r"     DH D D D HD     ",
        r"    D D D D D D D    ",
        r"   D  SSS   SSS  D   ",
    ),
    hand_col=17,
    hand_row=7,
)

SAMURAI_WALK_A = SamuraiPose(
    rows=(
        r"       _.---._       ",
        r"    .-'=======`-.    ",
        r"  .'_____________\   ",
        r"      |:::::::|      ",
        r"   __/| /===\ |\__   ",
        r"  /===|/||G||\|===\  ",
        r"  |===|=======|===|  ",
        r"  ~~~\|RRRRRRR|  /|  ",
        r"   ~~~| / | \ | /    ",
        r"    / | |   | | \    ",
        r"   /  | |    \ \     ",
        r"  /   |_|     \_\    ",
    ),
    color_rows=(
        r"       KKKKKKK       ",
        r"    KKKKKKKKKKKKK    ",
        r"  kkkkkkkkkkkkkkkk   ",
        r"      DDDDDDDDD      ",
        r"   AAAH HhhHH HAAA   ",
        r"  AAAAHHHGGHHHAAAAA  ",
        r"  AAAAHhhhhhhhHAAAA  ",
        r"  RRRRHRRRRRRRH  WW  ",
        r"   RRRH H H H H W    ",
        r"    D D D   D D D    ",
        r"   D  D D    D D     ",
        r"  D   SSS     SSS    ",
    ),
    hand_col=17,
    hand_row=7,
)

SAMURAI_WALK_B = SamuraiPose(
    rows=(
        r"       _.---._       ",
        r"    .-'=======`-.    ",
        r"  .'_____________\   ",
        r"      |:::::::|      ",
        r"   __/| /===\ |\__   ",
        r"  /===|/||G||\|===\  ",
        r"  |===|=======|===|  ",
        r"   \~~|RRRRRRR|  /|  ",
        r"    ~~| / | \ | /    ",
        r"     / /   | | \     ",
        r"    / /    | |  \    ",
        r"   /_/     |_|   \   ",
    ),
    color_rows=(
        r"       KKKKKKK       ",
        r"    KKKKKKKKKKKKK    ",
        r"  kkkkkkkkkkkkkkkk   ",
        r"      DDDDDDDDD      ",
        r"   AAAH HhhHH HAAA   ",
        r"  AAAAHHHGGHHHAAAAA  ",
        r"  AAAAHhhhhhhhHAAAA  ",
        r"   RRRHRRRRRRRH  WW  ",
        r"    RRH H H H H W    ",
        r"     D D   D D D     ",
        r"    D D    D D  D    ",
        r"   SSS     SSS   D   ",
    ),
    hand_col=17,
    hand_row=7,
)

SAMURAI_SLASH = SamuraiPose(
    rows=(
        r"        _.---._      ",
        r"     .-'=======`-.   ",
        r"   .'_____________\  ",
        r"       |:::::::|     ",
        r"   ___/| /===\ |\__  ",
        r"  /====|/||G||\|===\ ",
        r"  \====|=======|===/ ",
        r"  ~~~~\|RRRRRRR|__/  ",
        r"   ~~~~| / | \ |     ",
        r"     / | |   | | \   ",
        r"    /  |_|   |_|  \  ",
    ),
    color_rows=(
        r"        KKKKKKK      ",
        r"     KKKKKKKKKKKKK   ",
        r"   kkkkkkkkkkkkkkkk  ",
        r"       DDDDDDDDD     ",
        r"   AAAAH HhhHH HAAA  ",
        r"  AAAAAHHHGGHHHAAAAA ",
        r"  AAAAAHhhhhhhhHAAAA ",
        r"  RRRRRHRRRRRRRHWWW  ",
        r"   RRRRH H H H H     ",
        r"     D D D   D D D   ",
        r"    D  SSS   SSS  D  ",
    ),
    hand_col=16,
    hand_row=6,
)

SAMURAI_GUARD = SamuraiPose(
    rows=(
        r"       _.---._       ",
        r"    .-'=======`-.    ",
        r"  .'_____________\   ",
        r"      |:::::::|      ",
        r"   __/| /===\ |\__   ",
        r"  /===|/||G||\|===\  ",
        r"  |===\=======/===|  ",
        r"   \~~|RRRRRRR|~~/   ",
        r"     /| / | \ |\     ",
        r"    / | |   | | \    ",
        r"   /__|_|   |_|__\   ",
    ),
    color_rows=(
        r"       KKKKKKK       ",
        r"    KKKKKKKKKKKKK    ",
        r"  kkkkkkkkkkkkkkkk   ",
        r"      DDDDDDDDD      ",
        r"   AAAH HhhHH HAAA   ",
        r"  AAAAHHHGGHHHAAAAA  ",
        r"  AAAAWWhhhhhWWAAAA  ",
        r"   RRRHRRRRRRRHRRR   ",
        r"     DH H H H HD     ",
        r"    D D D   D D D    ",
        r"   DDDSSS   SSSDDD   ",
    ),
    hand_col=8,
    hand_row=6,
)

SAMURAI_TITLE_ART: Tuple[str, ...] = (
    r"              _.---._                 /",
    r"           .-'=======`-.             / ",
    r"         .'_____________\           /  ",
    r"            |  o   o  |            /   ",
    r"         __/|  \===/  |\__        /    ",
    r"        /===|/||[*]||\|===\      /     ",
    r"        |===|=========|===|     /      ",
    r"      ~~~\_ |RRRRRRRRR| _/====[*]      ",
    r"       ~~~  | /  |  \ |   ====         ",
    r"           /| |  |  | |\               ",
    r"          / |_|  |  |_| \              ",
)


# ---------------------------------------------------------------------------
# Crisp Pure-ASCII 3D World Sprites (enemies, shrines, pickups, Torii gate)
# ---------------------------------------------------------------------------

def _make_sprite(
    rows: List[str],
    color_rows: List[str],
    palette: Dict[str, RGB],
    glow_keys: str = "",
    scale: float = 1.0,
    v_offset: float = 0.0,
) -> AsciiSprite:
    return AsciiSprite(
        rows=tuple(rows),
        color_rows=tuple(color_rows),
        palette=palette,
        glow_keys=glow_keys,
        scale=scale,
        v_offset=v_offset,
    )


def _build_ascii_sprites() -> Dict[str, AsciiSprite]:
    sp: Dict[str, AsciiSprite] = {}

    sp["dummy"] = _make_sprite(
        [
            r"    .===.    ",
            r"   |:::::|   ",
            r"   |#####|   ",
            r" ==|:::::|== ",
            r"   |:::::|   ",
            r"   |#####|   ",
            r"    '==='    ",
            r"     |||     ",
            r"    /|||\    ",
            r"   =======   ",
        ],
        [
            r"    WWWWW    ",
            r"   WSSSSSW   ",
            r"   WRRRRRW   ",
            r" WWWSSSSSWWW ",
            r"   WSSSSSW   ",
            r"   WRRRRRW   ",
            r"    WWWWW    ",
            r"     KKK     ",
            r"    WWKWW    ",
            r"   WWWWWWW   ",
        ],
        {"W": (146, 98, 54), "S": (222, 194, 122), "R": (214, 48, 50), "K": (104, 68, 36)},
        scale=0.88,
        v_offset=0.06,
    )

    sp["ronin"] = _make_sprite(
        [
            r"    _.---._    ",
            r"  .'=======`.  ",
            r" /___________\ ",
            r"   | o   o |  /",
            r"  /| /===\ | / ",
            r" / ||  G  ||/  ",
            r"   |=======|   ",
            r"   |RRRRRRR|   ",
            r"   | /   \ |   ",
            r"   |/     \|   ",
            r"  /_|     |_\  ",
        ],
        [
            r"    KKKKKKK    ",
            r"  KKKKKKKKKKK  ",
            r" kkkkkkkkkkkkk ",
            r"   D E   E D  S",
            r"  BB BBBBB B S ",
            r" B BB  G  BBS  ",
            r"   BBBBBBBBB   ",
            r"   RRRRRRRRR   ",
            r"   B B   B B   ",
            r"   B       B   ",
            r"  DDD     DDD  ",
        ],
        {
            "K": (222, 192, 110),
            "k": (166, 134, 64),
            "D": (66, 68, 86),
            "E": (255, 212, 86),
            "B": (68, 98, 176),
            "G": (244, 198, 64),
            "R": (204, 42, 52),
            "S": (235, 248, 255),
        },
        glow_keys="ES",
        scale=0.95,
        v_offset=0.03,
    )

    sp["ninja"] = _make_sprite(
        [
            r"    .-----.    ",
            r"   /#######\   ",
            r"   |#o###o#|   ",
            r"  ~RRRRRRRRR~~ ",
            r" /|#########|\ ",
            "/ |###RRR###| \\",
            r"S |#########| S",
            r"  |###   ###|  ",
            r"  /##     ##\  ",
            r" /__       __\ ",
        ],
        [
            r"    NNNNNNN    ",
            r"   NNNNNNNNN   ",
            r"   NNENNNENN   ",
            r"  RRRRRRRRRRRR ",
            r" NNNNNNNNNNNNN ",
            r"N NNNNRRRNNNN N",
            r"S NNNNNNNNNNN S",
            r"  NNN     NNN  ",
            r"  NNN     NNN  ",
            r" DDD       DDD ",
        ],
        {"N": (76, 78, 108), "D": (54, 56, 78), "E": (255, 68, 76), "R": (222, 38, 56), "S": (224, 246, 255)},
        glow_keys="ES",
        scale=0.86,
        v_offset=0.07,
    )

    sp["oni"] = _make_sprite(
        [
            r" \           / ",
            r"  \  .===.  /  ",
            r"   \/#####\/   ",
            r"   |#O###O#|   ",
            r"   |#VVVVV#|   ",
            r" /\|GGGGGGG|/\ ",
            r"|##|##===##|##|",
            r"|##|#######|##K",
            r"   |##   ##|  K",
            r"  /###   ###\ K",
            r" /===     ===\ ",
        ],
        [
            r" H           H ",
            r"  H  RRRRR  H  ",
            r"   HRRRRRRRH   ",
            r"   RREERRERR   ",
            r"   RRWWWWWRR   ",
            r" GGGGGGGRGGGGG ",
            r"RRRRGGGGGGGRRRR",
            r"RRRRRRRRRRRRRRK",
            r"   RRR   RRR  K",
            r"  RRRR   RRRR K",
            r" DDDD     DDDD ",
        ],
        {
            "H": (246, 238, 210),
            "R": (224, 48, 52),
            "E": (255, 228, 68),
            "W": (248, 244, 234),
            "G": (236, 184, 56),
            "D": (96, 46, 52),
            "K": (166, 174, 190),
        },
        glow_keys="E",
        scale=1.10,
        v_offset=-0.03,
    )

    sp["shogun"] = _make_sprite(
        [
            r" \   .===.   / ",
            r"  \ /GGGGGM\/  ",
            r"   |#######|   ",
            r"   |#V###V#|  *",
            r" /\|GGGGGGG| / ",
            r"|GG|##VVV##|/  ",
            r"|OO|GGGGGGG|   ",
            r"|OO|#RRRRR#|   ",
            r"   |OO   OO|   ",
            r"  /GGG   GGG\  ",
            r" /===     ===\ ",
        ],
        [
            r" G   GGGGG   G ",
            r"  G GGGGGGGG   ",
            r"   OOOOOOOOO   ",
            r"   OOVOOOVOO  V",
            r" GGGGGGGGGGG V ",
            r"GGGOOOVVVOOOV  ",
            r"OOOGGGGGGGGO   ",
            r"OOOORRRRRRRO   ",
            r"   OOO   OOO   ",
            r"  GGGG   GGGG  ",
            r" OOOO     OOOO ",
        ],
        {"G": (248, 206, 68), "O": (96, 76, 138), "V": (226, 108, 255), "R": (224, 42, 54)},
        glow_keys="VG",
        scale=1.24,
        v_offset=-0.07,
    )

    sp["forge"] = _make_sprite(
        [
            r"     ( * )     ",
            r"    ( *** )    ",
            r"   --=====--   ",
            r"  [#########]  ",
            r"    \#####/    ",
            r"     |###|     ",
            r"   __|###|__   ",
            r"  [=========]  ",
        ],
        [
            r"     F Y F     ",
            r"    F YYY F    ",
            r"   WWWWWWWWW   ",
            r"  AAAAAAAAAAA  ",
            r"    AAAAAAA    ",
            r"     AAAAA     ",
            r"   SSAAAAASS   ",
            r"  SSSSSSSSSSS  ",
        ],
        {"F": (255, 112, 32), "Y": (255, 224, 72), "W": (255, 252, 220), "A": (152, 162, 182), "S": (146, 142, 156)},
        glow_keys="FYW",
        scale=0.72,
        v_offset=0.14,
    )

    sp["chest"] = _make_sprite(
        [
            r" .=========. ",
            r"|====[G]====|",
            r"|###=====###|",
            r"|###########|",
            r" '=========' ",
        ],
        [
            r" GGGGGGGGGGG ",
            r"GWWWWGGGWWWWG",
            r"GWWWGGGGGWWWG",
            r"GWWWWWWWWWWWG",
            r" GGGGGGGGGGG ",
        ],
        {"G": (248, 206, 64), "W": (162, 92, 46)},
        glow_keys="G",
        scale=0.46,
        v_offset=0.27,
    )

    sp["orb"] = _make_sprite(
        [
            r"   .-*-.   ",
            r"  /*@@@*\  ",
            r" |@@OOO@@| ",
            r"  \*@@@*/  ",
            r"   '-*-'   ",
        ],
        [
            r"   VVVVV   ",
            r"  VCCCCCV  ",
            r" VCCWWWCCV ",
            r"  VCCCCCV  ",
            r"   VVVVV   ",
        ],
        {"V": (176, 98, 255), "C": (92, 236, 255), "W": (244, 255, 255)},
        glow_keys="VCW",
        scale=0.44,
        v_offset=0.02,
    )

    sp["tea"] = _make_sprite(
        [
            r"   ~   ~   ",
            r" .-------. ",
            r"(=========)",
            r" \_______/ ",
        ],
        [
            r"   S   S   ",
            r" GGGGGGGGG ",
            r"CGGGGGGGGGC",
            r" CCCCCCCCC ",
        ],
        {"S": (224, 255, 232), "G": (86, 242, 118), "C": (196, 158, 116)},
        glow_keys="GS",
        scale=0.38,
        v_offset=0.31,
    )

    sp["seal"] = _make_sprite(
        [
            r"   .---.   ",
            r"  / *** \  ",
            r" | *(@)* | ",
            r"  \ *** /  ",
            r"   '---'   ",
        ],
        [
            r"   GGGGG   ",
            r"  G EEEEE  ",
            r" G EWWWE G ",
            r"  G EEEEE  ",
            r"   GGGGG   ",
        ],
        {"G": (46, 198, 118), "E": (96, 255, 174), "W": (242, 255, 248)},
        glow_keys="GEW",
        scale=0.52,
        v_offset=0.04,
    )

    sp["gate_locked"] = _make_sprite(
        [
            r"\===============/",
            r" =============== ",
            r"   ||  [X]  ||   ",
            r"  =============  ",
            r"   || XXXXX ||   ",
            r"   || X###X ||   ",
            r"   || XXXXX ||   ",
            r"   || X###X ||   ",
            r"  [==]     [==]  ",
        ],
        [
            r"BBBBBBBBBBBBBBBBB",
            r" TTTTTTTTTTTTTTT ",
            r"   TT  GGG  TT   ",
            r"  TTTTTTTTTTTTT  ",
            r"   TT RRRRR TT   ",
            r"   TT RRRRR TT   ",
            r"   TT RRRRR TT   ",
            r"   TT RRRRR TT   ",
            r"  BBBB     BBBB  ",
        ],
        {"B": (96, 92, 112), "T": (228, 52, 46), "G": (248, 206, 68), "R": (255, 76, 68)},
        glow_keys="RG",
        scale=1.15,
        v_offset=-0.03,
    )

    sp["gate_unlocked"] = _make_sprite(
        [
            r"\===============/",
            r" =============== ",
            r"   ||  [*]  ||   ",
            r"  =============  ",
            r"   || ~*@*~ ||   ",
            r"   || *@O@* ||   ",
            r"   || *O+O* ||   ",
            r"   || ~*@*~ ||   ",
            r"  [==]     [==]  ",
        ],
        [
            r"BBBBBBBBBBBBBBBBB",
            r" TTTTTTTTTTTTTTT ",
            r"   TT  GGG  TT   ",
            r"  TTTTTTTTTTTTT  ",
            r"   TT CCCCC TT   ",
            r"   TT CWWWC TT   ",
            r"   TT EWWEW TT   ",
            r"   TT CCCCC TT   ",
            r"  BBBB     BBBB  ",
        ],
        {
            "B": (96, 92, 112),
            "T": (236, 58, 48),
            "G": (248, 212, 72),
            "C": (76, 244, 255),
            "E": (96, 255, 184),
            "W": (244, 255, 255),
        },
        glow_keys="CEWG",
        scale=1.18,
        v_offset=-0.04,
    )

    sp["spirit_wave"] = _make_sprite(
        [
            r"   ..---..   ",
            r"  / *===* \  ",
            r" ((@*****@)) ",
            r"  \ *===* /  ",
            r"   ''---''   ",
        ],
        [
            r"   GGGGGGG   ",
            r"  G CCCCC G  ",
            r" CCW*****WCC ",
            r"  G CCCCC G  ",
            r"   GGGGGGG   ",
        ],
        {"G": (92, 232, 255), "C": (182, 248, 255), "W": (255, 255, 255), "*": (255, 236, 126)},
        glow_keys="GCW*",
        scale=0.58,
        v_offset=0.0,
    )

    return sp


ASCII_SPRITES: Dict[str, AsciiSprite] = _build_ascii_sprites()
