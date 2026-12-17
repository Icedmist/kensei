"""Interactive HD Katana Forge & Customization Menu with Live Blade Preview."""

import math
from typing import List, Optional, Tuple

from katana3d.engine import SamuraiEngine
from katana3d.katana import (
    BLADE_STEELS,
    ELEMENTAL_AURAS,
    MAX_UPGRADE_LEVEL,
    TSUBA_STYLES,
    TSUKA_WRAPS,
)

RGB = Tuple[int, int, int]

PRESET_NAMES = [
    "Kaze-Maru",
    "Muramasa",
    "Raikiri",
    "Tsukuyomi",
    "Sakura-Hime",
    "Hinomaru",
    "Kuro-Kiba",
    "Shogun-Bane",
]

TABS = ["UPGRADES", "STEEL", "AURA", "TSUBA", "TSUKA"]
UPGRADE_STATS = [
    ("sharpness", "Sharpness", "Increases base slash & dash damage (+11 DMG/lv)"),
    ("reach", "Blade Reach", "Extends katana visual length & melee strike range"),
    ("swiftness", "Swiftness", "Faster combo swings and lower recovery delay"),
    ("spirit", "Spirit Mastery", "Stronger elemental effects, parry counter & dash"),
]


class ForgeUI:
    """State and TrueColor renderer for the Katana Forge & Customization screen."""

    def __init__(self, save_path: Optional[str] = None) -> None:
        self.tab_index: int = 0
        self.cursor: int = 0
        self.message: str = "Select a tab [1-5 / Left-Right] and press [Enter] to Forge or Equip!"
        self.message_ok: bool = True
        self.save_path: Optional[str] = save_path

    def current_items_count(self) -> int:
        if self.tab_index == 0:
            return len(UPGRADE_STATS)
        if self.tab_index == 1:
            return len(BLADE_STEELS)
        if self.tab_index == 2:
            return len(ELEMENTAL_AURAS)
        if self.tab_index == 3:
            return len(TSUBA_STYLES)
        return len(TSUKA_WRAPS)

    def handle_key(self, key: str, engine: SamuraiEngine) -> bool:
        """Process a keypress inside the Forge. Returns False when closing Forge."""
        if key in ("u", "ESC", "TAB"):
            engine.forge_open = False
            return False
        if key in ("1", "2", "3", "4", "5"):
            self.tab_index = int(key) - 1
            self.cursor = 0
            return True
        if key in ("LEFT", "a", "q"):
            self.tab_index = (self.tab_index - 1) % len(TABS)
            self.cursor = 0
            return True
        if key in ("RIGHT", "d", "e"):
            self.tab_index = (self.tab_index + 1) % len(TABS)
            self.cursor = 0
            return True
        if key in ("UP", "w"):
            self.cursor = (self.cursor - 1) % self.current_items_count()
            return True
        if key in ("DOWN", "s"):
            self.cursor = (self.cursor + 1) % self.current_items_count()
            return True
        if key == "n":
            cur = PRESET_NAMES.index(engine.katana.name) if engine.katana.name in PRESET_NAMES else -1
            engine.katana.name = PRESET_NAMES[(cur + 1) % len(PRESET_NAMES)]
            self.message = f"Renamed katana to '{engine.katana.name}'!"
            self.message_ok = True
            self._save(engine)
            return True
        if key in ("ENTER", "SPACE"):
            self._activate_selected(engine)
            return True
        return True

    def _activate_selected(self, engine: SamuraiEngine) -> None:
        discount = engine.near_forge_shrine()
        k = engine.katana
        p = engine.player

        if self.tab_index == 0:
            stat_key = UPGRADE_STATS[self.cursor][0]
            ok, new_k, new_o, msg = k.upgrade_stat(stat_key, p.koban, p.spirit_orbs, shrine_discount=discount)
            p.koban, p.spirit_orbs = new_k, new_o
        elif self.tab_index == 1:
            steel = BLADE_STEELS[self.cursor]
            ok, new_k, msg = k.select_or_buy_steel(steel.id, p.koban, shrine_discount=discount)
            p.koban = new_k
        elif self.tab_index == 2:
            aura = ELEMENTAL_AURAS[self.cursor]
            ok, new_k, new_o, msg = k.select_or_buy_aura(aura.id, p.koban, p.spirit_orbs, shrine_discount=discount)
            p.koban, p.spirit_orbs = new_k, new_o
        elif self.tab_index == 3:
            tsuba = TSUBA_STYLES[self.cursor]
            ok, new_k, msg = k.select_or_buy_tsuba(tsuba.id, p.koban, shrine_discount=discount)
            p.koban = new_k
        else:
            tsuka = TSUKA_WRAPS[self.cursor]
            ok, new_k, msg = k.select_or_buy_tsuka(tsuka.id, p.koban, shrine_discount=discount)
            p.koban = new_k

        self.message = msg
        self.message_ok = ok
        if ok:
            self._save(engine)

    def _save(self, engine: SamuraiEngine) -> None:
        if self.save_path:
            try:
                engine.katana.save_to_file(self.save_path)
            except OSError:
                pass

    def render(self, engine: SamuraiEngine, term_cols: int, term_rows: int, ascii_mode: bool = False) -> str:
        width = max(68, min(term_cols, 114))
        discount = engine.near_forge_shrine()
        k = engine.katana
        p = engine.player

        lines: List[str] = ["\x1b[H\x1b[2J"]
        header_title = "=== SAMURAI KATANA FORGE & CUSTOMIZATION ==="
        lines.append(f"\x1b[38;2;248;206;62m{header_title.center(width)}\x1b[0m")

        # Currency & Katana summary bar
        shrine_str = "  [SHRINE -20% ACTIVE!]" if discount else ""
        info_line = (
            f"Blade: {k.name} [{k.rank_title}]   |   "
            f"Koban: {p.koban}   |   Spirit Orbs: {p.spirit_orbs}{shrine_str}"
        )
        lines.append(f"\x1b[38;2;230;236;248m{info_line[:width].center(width)}\x1b[0m")
        stats_line = (
            f"DMG: {k.slash_damage} (Dash: {k.dash_damage})  |  "
            f"Reach: {k.attack_reach:.2f}m  |  "
            f"Swing: {k.swing_cooldown:.2f}s  |  "
            f"Steel: {k.steel.name}  |  Aura: {k.aura.name}"
        )
        lines.append(f"\x1b[38;2;152;220;255m{stats_line[:width].center(width)}\x1b[0m")
        lines.append(f"\x1b[38;2;86;92;114m{'-' * width}\x1b[0m")

        # Live HD Horizontal Katana Preview!
        lines.extend(self._render_live_katana_preview(engine, width, ascii_mode=ascii_mode))
        lines.append(f"\x1b[38;2;86;92;114m{'-' * width}\x1b[0m")

        # Tabs bar
        tab_parts = []
        for idx, label in enumerate(TABS):
            if idx == self.tab_index:
                tab_parts.append(f"\x1b[48;2;196;42;48m\x1b[38;2;255;245;220m [{idx + 1}] {label} \x1b[0m")
            else:
                tab_parts.append(f"\x1b[38;2;150;156;174m [{idx + 1}] {label} \x1b[0m")
        lines.append("  " + "  ".join(tab_parts))
        lines.append("")

        # Active tab list
        if self.tab_index == 0:
            for idx, (stat_key, label, desc) in enumerate(UPGRADE_STATS):
                lvl = getattr(k, stat_key)
                bar = "[" + ("#" * lvl) + ("-" * (MAX_UPGRADE_LEVEL - lvl)) + "]"
                if lvl >= MAX_UPGRADE_LEVEL:
                    cost_txt = "MAXED"
                else:
                    ck, co = k.upgrade_cost(stat_key, shrine_discount=discount)
                    cost_txt = f"{ck}K" + (f"+{co}O" if co else "")
                lines.append(self._format_row(idx == self.cursor, f"{label:<14} {bar} L{lvl}", cost_txt, desc, width))
        elif self.tab_index == 1:
            for idx, st in enumerate(BLADE_STEELS):
                if k.steel_id == st.id:
                    tag = "EQUIPPED"
                elif st.id in k.unlocked_steels:
                    tag = "OWNED"
                else:
                    c = int(st.cost_koban * (0.8 if discount else 1.0))
                    tag = f"{c} Koban"
                lines.append(self._format_row(idx == self.cursor, st.name, tag, st.description, width))
        elif self.tab_index == 2:
            for idx, au in enumerate(ELEMENTAL_AURAS):
                if k.aura_id == au.id:
                    tag = "EQUIPPED"
                elif au.id in k.unlocked_auras:
                    tag = "OWNED"
                else:
                    ck = int(au.cost_koban * (0.8 if discount else 1.0))
                    tag = f"{ck} Koban" + (f" + {au.cost_orbs} Orb" if au.cost_orbs else "")
                lines.append(self._format_row(idx == self.cursor, au.name, tag, au.description, width))
        elif self.tab_index == 3:
            for idx, ts in enumerate(TSUBA_STYLES):
                if k.tsuba_id == ts.id:
                    tag = "EQUIPPED"
                elif ts.id in k.unlocked_tsubas:
                    tag = "OWNED"
                else:
                    c = int(ts.cost_koban * (0.8 if discount else 1.0))
                    tag = f"{c} Koban"
                lines.append(self._format_row(idx == self.cursor, ts.name, tag, ts.description, width))
        else:
            for idx, tw in enumerate(TSUKA_WRAPS):
                if k.tsuka_id == tw.id:
                    tag = "EQUIPPED"
                elif tw.id in k.unlocked_tsukas:
                    tag = "OWNED"
                else:
                    c = int(tw.cost_koban * (0.8 if discount else 1.0))
                    tag = f"{c} Koban"
                lines.append(self._format_row(idx == self.cursor, tw.name, tag, "Custom silk diamond ito-wrap", width))

        lines.append("")
        msg_col = "96;255;168" if self.message_ok else "255;96;96"
        lines.append(f"  \x1b[38;2;{msg_col}m>> {self.message[:width - 5]}\x1b[0m")
        lines.append("")
        footer = "[Up/Down] Select   [Left/Right or 1-5] Category   [Enter/Space] Forge/Equip   [N] Rename Blade   [U/Esc] Return to 3D"
        lines.append(f"\x1b[38;2;152;158;178m{footer[:width].center(width)}\x1b[0m")
        return "\n".join(lines)

    def _format_row(self, selected: bool, title: str, badge: str, desc: str, width: int) -> str:
        prefix = " > " if selected else "   "
        if selected:
            c_title = "\x1b[38;2;255;235;120m"
            c_badge = "\x1b[38;2;96;255;168m" if badge in ("EQUIPPED", "OWNED", "MAXED") else "\x1b[38;2;255;186;66m"
            c_desc = "\x1b[38;2;225;230;242m"
        else:
            c_title = "\x1b[38;2;200;206;220m"
            c_badge = "\x1b[38;2;92;200;132m" if badge in ("EQUIPPED", "OWNED", "MAXED") else "\x1b[38;2;186;152;74m"
            c_desc = "\x1b[38;2;132;138;156m"
        max_desc = max(10, width - 48)
        return f"{c_title}{prefix}{title[:25]:<25}\x1b[0m {c_badge}[{badge[:14]:<14}]\x1b[0m {c_desc}{desc[:max_desc]}\x1b[0m"

    def _render_live_katana_preview(
        self, engine: SamuraiEngine, width: int, ascii_mode: bool = False
    ) -> List[str]:
        """Render a crisp horizontal HD TrueColor preview of the currently forged katana."""
        pw = width
        ph = 14 if not ascii_mode else 7
        bg_top: RGB = (16, 18, 28)
        bg_bot: RGB = (28, 22, 34)
        fb: List[List[RGB]] = [
            [
                (
                    int(bg_top[0] + (bg_bot[0] - bg_top[0]) * (y / max(1, ph - 1))),
                    int(bg_top[1] + (bg_bot[1] - bg_top[1]) * (y / max(1, ph - 1))),
                    int(bg_top[2] + (bg_bot[2] - bg_top[2]) * (y / max(1, ph - 1))),
                )
                for _ in range(pw)
            ]
            for y in range(ph)
        ]

        k = engine.katana
        steel = k.steel
        aura = k.aura
        tsuba = k.tsuba
        tsuka = k.tsuka

        mid_y = ph // 2
        hilt_start = max(4, pw // 10)
        hilt_end = hilt_start + max(10, pw // 7)
        blade_max = int((pw - hilt_end - 6) * (0.72 + (k.reach - 1) * 0.07))
        blade_end = min(pw - 3, hilt_end + blade_max)

        # Draw Tsuka (handle)
        for x in range(hilt_start, hilt_end):
            for dy in (-1, 0, 1):
                y = mid_y + dy
                if 0 <= y < ph:
                    if x <= hilt_start + 1:
                        fb[y][x] = tsuka.pommel_rgb
                    else:
                        diamond = ((x // 2) + abs(dy)) % 2 == 0
                        fb[y][x] = tsuka.wrap_rgb if diamond else tsuka.under_rgb

        # Draw Tsuba (handguard)
        guard_h = 4 if tsuba.shape in ("shogun", "dragon") else 3
        if ascii_mode:
            guard_h = 2
        for dx in (0, 1, 2):
            gx = hilt_end + dx
            for dy in range(-guard_h, guard_h + 1):
                gy = mid_y + dy
                if 0 <= gx < pw and 0 <= gy < ph:
                    if tsuba.shape == "dragon" and abs(dy) == guard_h and dx == 0:
                        continue
                    col = tsuba.accent_rgb if (abs(dy) >= guard_h - 1 or dx == 1) else tsuba.primary_rgb
                    fb[gy][gx] = col

        # Draw Habaki collar
        for x in range(hilt_end + 3, min(pw, hilt_end + 6)):
            for dy in (-1, 0, 1):
                if 0 <= mid_y + dy < ph:
                    fb[mid_y + dy][x] = (228, 186, 68)

        # Draw Curved Katana Blade
        span = max(1, blade_end - (hilt_end + 6))
        for x in range(hilt_end + 6, blade_end):
            t = (x - (hilt_end + 6)) / span
            # Gentle upward sori curve
            curve_y = mid_y - int(round((t * t) * (2.4 if not ascii_mode else 1.0)))
            taper_tip = t > 0.88
            rows_dy = [0] if taper_tip else [-1, 0, 1]
            for dy in rows_dy:
                y = curve_y + dy
                if not (0 <= y < ph):
                    continue
                if dy == 1:
                    col = steel.edge_rgb
                elif dy == -1:
                    col = steel.spine_rgb
                else:
                    col = steel.body_rgb
                    if steel.id == "damascus":
                        wave = math.sin(t * 24.0) * 0.5 + 0.5
                        col = (
                            int(steel.spine_rgb[0] * (1 - wave) + steel.edge_rgb[0] * wave),
                            int(steel.spine_rgb[1] * (1 - wave) + steel.edge_rgb[1] * wave),
                            int(steel.spine_rgb[2] * (1 - wave) + steel.edge_rgb[2] * wave),
                        )
                fb[y][x] = col

            # Elemental Aura sparkles around preview blade
            if aura.id != "none" and (x % 4 == 0):
                ay = curve_y - 2 if (x % 8 == 0) else curve_y + 2
                if 0 <= ay < ph:
                    fb[ay][x] = aura.particle_rgb

        # Encode preview buffer
        out: List[str] = []
        if ascii_mode:
            for y in range(ph):
                parts = []
                for x in range(pw):
                    r, g, b = fb[y][x]
                    ch = "=" if y == mid_y and hilt_start <= x < blade_end else " "
                    parts.append(f"\x1b[38;2;{r};{g};{b}m{ch}")
                out.append("".join(parts) + "\x1b[0m")
            return out

        for y in range(0, ph, 2):
            top = fb[y]
            bot = fb[y + 1] if y + 1 < ph else top
            parts: List[str] = []
            prev_fg: Optional[RGB] = None
            prev_bg: Optional[RGB] = None
            for x in range(pw):
                fg, bg = top[x], bot[x]
                if fg != prev_fg:
                    parts.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                    prev_fg = fg
                if bg != prev_bg:
                    parts.append(f"\x1b[48;2;{bg[0]};{bg[1]};{bg[2]}m")
                    prev_bg = bg
                parts.append("\u2580")
            parts.append("\x1b[0m")
            out.append("".join(parts))
        return out
