"""Kurosawa Noir Black & White Pure-ASCII Human Samurai Poses & World Sprites."""

from dataclasses import dataclass
from typing import Dict, List, Tuple

RGB = Tuple[int, int, int]


@dataclass(frozen=True)
class AsciiSprite:
    rows: Tuple[str, ...]
    color_rows: Tuple[str, ...]
    palette: Dict[str, RGB]
    glow_keys: str = ""
    scale: float = 1.0
    v_offset: float = 0.0


@dataclass(frozen=True)
class SamuraiPose:
    rows: Tuple[str, ...]
    color_rows: Tuple[str, ...]
    hand_col: int
    hand_row: int


# Strict Kurosawa Noir Monochrome Palette (Pure Black & White / Silver / Ash)
SAMURAI_PALETTE: Dict[str, RGB] = {
    "W": (246, 246, 246),  # Stark white highlight (headband, collar, steel trim)
    "S": (208, 208, 208),  # Bright silver (skin/neck/wraps/sash highlights)
    "L": (168, 168, 168),  # Light ash gray (kimono fold / armor edge)
    "M": (122, 122, 122),  # Mid charcoal (haori coat / hakama)
    "D": (76, 76, 76),     # Deep shadow gray (hair, scabbard, trousers)
    "K": (48, 48, 48),     # Near-black ink outline
}

# Real Human Samurai Warrior (Chonmage topknot, streaming headband, muscular shoulders,
# belted kimono, saya scabbard at hip, striding hakama legs — NO decoy scarecrow!)
SAMURAI_IDLE = SamuraiPose(
    rows=(
        r"         _           ",
        r"       _( )_         ",
        r"     ~~|===|         ",
        r"    ~~ \___/         ",
        r"      _/ | \_        ",
        r"    /` \___/ `\      ",
        r"   /  |  \  |  \     ",
        r"  /|  |==+==|  |\    ",
        r" / | /=======\ | \   ",
        r"   \/  /   \  \/     ",
        r"      /  |  \        ",
        r"     /   |   \       ",
        r"    /_|     |_\      ",
    ),
    color_rows=(
        r"         D           ",
        r"       DDKDD         ",
        r"     WWWWWWW         ",
        r"    WW SSSSS         ",
        r"      LLKSKLL        ",
        r"    MMKWLLLWKMM      ",
        r"   MKKLKKWKKLKKM     ",
        r"  LMKKLLLLLLLKKML    ",
        r" D L WWWWWWWWW L W   ",
        r"   DDKKMKKKMKKDD     ",
        r"      MKKDKKM        ",
        r"     MKKKDKKKM       ",
        r"    WWW     WWW      ",
    ),
    hand_col=17,
    hand_row=8,
)

SAMURAI_WALK_A = SamuraiPose(
    rows=(
        r"         _           ",
        r"       _( )_         ",
        r"    ~~~|===|         ",
        r"   ~~~ \___/         ",
        r"      _/ | \_        ",
        r"    /` \___/ `\      ",
        r"   /  |  \  |  \     ",
        r"  /|  |==+==|  |\    ",
        r" / | /=======\ | \   ",
        r"   \/  /   \  \/     ",
        r"     / /    \ \      ",
        r"    / /      \ \     ",
        r"   /_/        \_\    ",
    ),
    color_rows=(
        r"         D           ",
        r"       DDKDD         ",
        r"    WWWWWWWW         ",
        r"   WWW SSSSS         ",
        r"      LLKSKLL        ",
        r"    MMKWLLLWKMM      ",
        r"   MKKLKKWKKLKKM     ",
        r"  LMKKLLLLLLLKKML    ",
        r" D L WWWWWWWWW L W   ",
        r"   DDKKMKKKMKKDD     ",
        r"     MKM    MKM      ",
        r"    MKM      MKM     ",
        r"   WWW        WWW    ",
    ),
    hand_col=17,
    hand_row=8,
)

SAMURAI_WALK_B = SamuraiPose(
    rows=(
        r"         _           ",
        r"       _( )_         ",
        r"     ~~|===|         ",
        r"    ~~ \___/         ",
        r"      _/ | \_        ",
        r"    /` \___/ `\      ",
        r"   /  |  \  |  \     ",
        r"  /|  |==+==|  |\    ",
        r" / | /=======\ | \   ",
        r"   \/  /   \  \/     ",
        r"      / / \ \        ",
        r"     / /   \ \       ",
        r"    /_/     \_\      ",
    ),
    color_rows=(
        r"         D           ",
        r"       DDKDD         ",
        r"     WWWWWWW         ",
        r"    WW SSSSS         ",
        r"      LLKSKLL        ",
        r"    MMKWLLLWKMM      ",
        r"   MKKLKKWKKLKKM     ",
        r"  LMKKLLLLLLLKKML    ",
        r" D L WWWWWWWWW L W   ",
        r"   DDKKMKKKMKKDD     ",
        r"      MKM MKM        ",
        r"     MKM   MKM       ",
        r"    WWW     WWW      ",
    ),
    hand_col=17,
    hand_row=8,
)

SAMURAI_SLASH = SamuraiPose(
    rows=(
        r"          _          ",
        r"        _( )_        ",
        r"    ~~~~|===|        ",
        r"   ~~~  \___/        ",
        r"       _/ | \__      ",
        r"     /` \___/  `\    ",
        r"    /  |  \  |   \   ",
        r"   /|  |==+==|===-\  ",
        r"  / | /=======\    \ ",
        r"    \/  /   \  \     ",
        r"      / /    \ \     ",
        r"     / /      \ \    ",
        r"    /_/        \_\   ",
    ),
    color_rows=(
        r"          D          ",
        r"        DDKDD        ",
        r"    WWWWWWWWW        ",
        r"   WWW  SSSSS        ",
        r"       LLKSKLLL      ",
        r"     MMKWLLLWKKMM    ",
        r"    MKKLKKWKKLKKKM   ",
        r"   LMKKLLLLLLLWWWW   ",
        r"  D L WWWWWWWWW    W ",
        r"    DDKKMKKKMKKD     ",
        r"      MKM    MKM     ",
        r"     MKM      MKM    ",
        r"    WWW        WWW   ",
    ),
    hand_col=18,
    hand_row=7,
)

SAMURAI_GUARD = SamuraiPose(
    rows=(
        r"         _           ",
        r"       _( )_         ",
        r"     ~~|===|         ",
        r"    ~~ \___/         ",
        r"     __/ | \__       ",
        r"    /  \___/  \      ",
        r"   /|===\ /===|\     ",
        r"  / |  ==+==  | \    ",
        r"    | /=====\ |      ",
        r"     / /   \ \       ",
        r"    / /     \ \      ",
        r"   /__|     |__\     ",
    ),
    color_rows=(
        r"         D           ",
        r"       DDKDD         ",
        r"     WWWWWWW         ",
        r"    WW SSSSS         ",
        r"     LLLKSKLLL       ",
        r"    MKKWLLLWKKM      ",
        r"   MLWWWWKWWWWLM     ",
        r"  L MKKLLLLLKKM L    ",
        r"    MKWWWWWWWKM      ",
        r"     MKM   MKM       ",
        r"    MKM     MKM      ",
        r"   WWWW     WWWW     ",
    ),
    hand_col=10,
    hand_row=6,
)

SAMURAI_TITLE_ART: Tuple[str, ...] = (
    r"                 _                     /",
    r"               _( )_                  / ",
    r"           ~~~~|===|                 /  ",
    r"          ~~~  \___/                /   ",
    r"              _/ | \_              /    ",
    r"            /` \___/ `\           /     ",
    r"           /  |  \  |  \         /      ",
    r"          /|  |==+==|  |\======(+)      ",
    r"         / | /=======\ | \====          ",
    r"           \/  /   \  \/                ",
    r"             / /   \ \                  ",
    r"            /_/     \_\                 ",
)


# ---------------------------------------------------------------------------
# Strict Kurosawa Monochrome 3D World Sprites (Black, White & Silver Grayscale)
# ---------------------------------------------------------------------------

MONO_PALETTE: Dict[str, RGB] = {
    "W": (248, 248, 248),  # Stark white
    "S": (212, 212, 212),  # Bright silver
    "L": (166, 166, 166),  # Light gray
    "M": (118, 118, 118),  # Mid gray
    "D": (72, 72, 72),     # Charcoal
    "K": (46, 46, 46),     # Dark ink
}


def _make_sprite(
    rows: List[str],
    color_rows: List[str],
    glow_keys: str = "W",
    scale: float = 1.0,
    v_offset: float = 0.0,
) -> AsciiSprite:
    return AsciiSprite(
        rows=tuple(rows),
        color_rows=tuple(color_rows),
        palette=MONO_PALETTE,
        glow_keys=glow_keys,
        scale=scale,
        v_offset=v_offset,
    )


def _build_ascii_sprites() -> Dict[str, AsciiSprite]:
    sp: Dict[str, AsciiSprite] = {}

    # Real Human Rogue Ronin Duelist
    sp["ronin"] = _make_sprite(
        [
            r"    _.---._    ",
            r"  .'=======`.  ",
            r" /___________\ ",
            r"   | *   * |  /",
            r"  /| /===\ | / ",
            r" / ||  +  ||/  ",
            r"   |=======|   ",
            r"   |#######|   ",
            r"   | /   \ |   ",
            r"   |/     \|   ",
            r"  /_|     |_\  ",
        ],
        [
            r"    SSSSSSS    ",
            r"  LLLLLLLLLLL  ",
            r" MMMMMMMMMMMMM ",
            r"   D W   W D  W",
            r"  MM LLLLL M W ",
            r" M LL  W  LLW  ",
            r"   SSSSSSSSS   ",
            r"   MMMMMMMMM   ",
            r"   M M   M M   ",
            r"   M       M   ",
            r"  WWW     WWW  ",
        ],
        glow_keys="W",
        scale=0.96,
        v_offset=0.02,
    )

    # Real Human Shadow Shinobi Assassin
    sp["ninja"] = _make_sprite(
        [
            r"    .-----.    ",
            r"   /#######\   ",
            r"   |#*###*#|   ",
            r"  ~=========~~ ",
            r" /|#########|\ ",
            "/ |###===###| \\",
            "/ |#########| \\",
            r"  |###   ###|  ",
            r"  /##     ##\  ",
            r" /__       __\ ",
        ],
        [
            r"    DDDDDDD    ",
            r"   DDDDDDDDD   ",
            r"   DDWDDDWDD   ",
            r"  LLLLLLLLLLLL ",
            r" DDDDDDDDDDDDD ",
            r"D DDDDLLLDDDD D",
            r"W DDDDDDDDDDD W",
            r"  DDD     DDD  ",
            r"  DDD     DDD  ",
            r" MMM       MMM ",
        ],
        glow_keys="W",
        scale=0.88,
        v_offset=0.06,
    )

    # Oni Demon Warlord
    sp["oni"] = _make_sprite(
        [
            r" \           / ",
            r"  \  .===.  /  ",
            r"   \/#####\/   ",
            r"   |#O###O#|   ",
            r"   |#VVVVV#|   ",
            r" /\|=======|/\ ",
            r"|##|##===##|##|",
            r"|##|#######|##|",
            r"   |##   ##|  |",
            r"  /###   ###\ |",
            r" /===     ===\ ",
        ],
        [
            r" W           W ",
            r"  W  LLLLL  W  ",
            r"   WMMMMMMMW   ",
            r"   MMWWMMWMM   ",
            r"   MMWWWWWMM   ",
            r" SSSSSSSSMSSSS ",
            r"MMMMSSSSSSSMMMM",
            r"MMMMMMMMMMMMMMS",
            r"   MMM   MMM  S",
            r"  MMMM   MMMM S",
            r" DDDD     DDDD ",
        ],
        glow_keys="W",
        scale=1.10,
        v_offset=-0.03,
    )

    # Final Boss: Kurogane, Demon Shogun
    sp["shogun"] = _make_sprite(
        [
            r" \   .===.   / ",
            r"  \ /#####\ /  ",
            r"   |#######|   ",
            r"   |#O###O#|  /",
            r" /\|=======| / ",
            r"|##|##***##|/  ",
            r"|##|=======|   ",
            r"|##|#######|   ",
            r"   |##   ##|   ",
            r"  /###   ###\  ",
            r" /===     ===\ ",
        ],
        [
            r" W   WWWWW   W ",
            r"  W SSSSSSS W  ",
            r"   DDDDDDDDD   ",
            r"   DDWDDDWDD  W",
            r" SSSSSSSSSSS W ",
            r"SSSDDDWWWDDDW  ",
            r"DDDSSSSSSSSS   ",
            r"DDDDMMMMMMMD   ",
            r"   DDD   DDD   ",
            r"  SSSS   SSSS  ",
            r" DDDD     DDDD ",
        ],
        glow_keys="W",
        scale=1.24,
        v_offset=-0.07,
    )

    # Sacred Forge Shrine Anvil (Monochrome stone & white-hot steel)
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
            r"     L W L     ",
            r"    L WWW L    ",
            r"   WWWWWWWWW   ",
            r"  SSSSSSSSSSS  ",
            r"    MMMMMMM    ",
            r"     MMMMM     ",
            r"   LLMMMMMLL   ",
            r"  LLLLLLLLLLL  ",
        ],
        glow_keys="W",
        scale=0.72,
        v_offset=0.14,
    )

    # Koban Chest
    sp["chest"] = _make_sprite(
        [
            r" .=========. ",
            r"|====[*]====|",
            r"|###=====###|",
            r"|###########|",
            r" '=========' ",
        ],
        [
            r" SSSSSSSSSSS ",
            r"SDDDDWWWDDDDS",
            r"SDDDSSSSSDDDS",
            r"SDDDDDDDDDDDS",
            r" SSSSSSSSSSS ",
        ],
        glow_keys="W",
        scale=0.46,
        v_offset=0.27,
    )

    # Spirit Orb
    sp["orb"] = _make_sprite(
        [
            r"   .-*-.   ",
            r"  /*@@@*\  ",
            r" |@@OOO@@| ",
            r"  \*@@@*/  ",
            r"   '-*-'   ",
        ],
        [
            r"   LLLLL   ",
            r"  LSSSSSL  ",
            r" LSSWWWSSL ",
            r"  LSSSSSL  ",
            r"   LLLLL   ",
        ],
        glow_keys="WS",
        scale=0.44,
        v_offset=0.02,
    )

    # Matcha Tea Bowl
    sp["tea"] = _make_sprite(
        [
            r"   ~   ~   ",
            r" .-------. ",
            r"(=========)",
            r" \_______/ ",
        ],
        [
            r"   W   W   ",
            r" SSSSSSSSS ",
            r"LSSSSSSSSSL",
            r" LLLLLLLLL ",
        ],
        glow_keys="W",
        scale=0.38,
        v_offset=0.31,
    )

    # Sacred Seal
    sp["seal"] = _make_sprite(
        [
            r"   .---.   ",
            r"  / *** \  ",
            r" | *(@)* | ",
            r"  \ *** /  ",
            r"   '---'   ",
        ],
        [
            r"   SSSSS   ",
            r"  S WWWWW  ",
            r" S WWWWW S ",
            r"  S WWWWW  ",
            r"   SSSSS   ",
        ],
        glow_keys="W",
        scale=0.52,
        v_offset=0.04,
    )

    # Torii Realm Gates (Monochrome arch — glowing stark white vortex when unlocked)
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
            r"DDDDDDDDDDDDDDDDD",
            r" SSSSSSSSSSSSSSS ",
            r"   SS  WWW  SS   ",
            r"  SSSSSSSSSSSSS  ",
            r"   SS MMMMM SS   ",
            r"   SS MMMMM SS   ",
            r"   SS MMMMM SS   ",
            r"   SS MMMMM SS   ",
            r"  DDDD     DDDD  ",
        ],
        glow_keys="W",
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
            r"DDDDDDDDDDDDDDDDD",
            r" SSSSSSSSSSSSSSS ",
            r"   SS  WWW  SS   ",
            r"  SSSSSSSSSSSSS  ",
            r"   SS WWWWW SS   ",
            r"   SS WWWWW SS   ",
            r"   SS WWWWW SS   ",
            r"   SS WWWWW SS   ",
            r"  DDDD     DDDD  ",
        ],
        glow_keys="W",
        scale=1.18,
        v_offset=-0.04,
    )

    # Spirit Wave 3D Projectile
    sp["spirit_wave"] = _make_sprite(
        [
            r"   ..---..   ",
            r"  / *===* \  ",
            r" ((@*****@)) ",
            r"  \ *===* /  ",
            r"   ''---''   ",
        ],
        [
            r"   LLLLLLL   ",
            r"  L SSSSS L  ",
            r" SSWWWWWWWS  "[:13],
            r"  L SSSSS L  ",
            r"   LLLLLLL   ",
        ],
        glow_keys="WS",
        scale=0.58,
        v_offset=0.0,
    )

    return sp


ASCII_SPRITES: Dict[str, AsciiSprite] = _build_ascii_sprites()
