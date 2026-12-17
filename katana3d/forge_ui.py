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

    def render(self, engine: SamuraiEngine, term_cols: int, term_rows: int, ascii_mode: bool = True) -> str:
        width = max(62, term_cols)
        discount = engine.near_forge_shrine()
        k = engine.katana
        p = engine.player

        lines: List[str] = ["\x1b[H\x1b[2J"]
        header_title = "=== KENSEI : SAMURAI KATANA FORGE & CUSTOMIZATION ==="
        lines.append(f"\x1b[38;2;248;248;248m{header_title[:width].center(width)}\x1b[0m")

        # Currency & Katana summary bar
        shrine_str = "  [SHRINE -20% ACTIVE!]" if discount else ""
        info_line = (
            f"Blade: {k.name} [{k.rank_title}]   |   "
            f"Koban: {p.koban}   |   Spirit Orbs: {p.spirit_orbs}{shrine_str}"
        )
        lines.append(f"\x1b[38;2;220;220;220m{info_line[:width].center(width)}\x1b[0m")
        stats_line = (
            f"DMG: {k.slash_damage} (Dash: {k.dash_damage})  |  "
            f"Reach: {k.attack_reach:.2f}m  |  "
            f"Swing: {k.swing_cooldown:.2f}s  |  "
            f"Steel: {k.steel.name}  |  Aura: {k.aura.name}"
        )
        lines.append(f"\x1b[38;2;176;176;176m{stats_line[:width].center(width)}\x1b[0m")
        lines.append(f"\x1b[38;2;88;88;88m{'-' * width}\x1b[0m")

        # Live Pure-ASCII Monochrome Katana Preview
        lines.extend(self._render_live_katana_preview(engine, width))
        lines.append(f"\x1b[38;2;88;88;88m{'-' * width}\x1b[0m")

        # Tabs bar (pure noir monochrome)
        tab_parts = []
        for idx, label in enumerate(TABS):
            if idx == self.tab_index:
                tab_parts.append(f"\x1b[38;2;252;252;252m>>[{idx + 1}] {label}<<\x1b[0m")
            else:
                tab_parts.append(f"\x1b[38;2;126;126;126m  [{idx + 1}] {label}  \x1b[0m")
        lines.append("  " + " ".join(tab_parts))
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
        msg_col = "244;244;244" if self.message_ok else "228;22;32"
        lines.append(f"  \x1b[38;2;{msg_col}m>> {self.message[:width - 5]}\x1b[0m")
        lines.append("")
        footer = "[Up/Down] Select   [Left/Right or 1-5] Category   [Enter/Space] Forge/Equip   [N] Rename Blade   [U/Esc] Return to 3D"
        lines.append(f"\x1b[38;2;142;142;142m{footer[:width].center(width)}\x1b[0m")
        return "\n".join(lines)

    def _format_row(self, selected: bool, title: str, badge: str, desc: str, width: int) -> str:
        prefix = " > " if selected else "   "
        if selected:
            c_title = "\x1b[38;2;252;252;252m"
            c_badge = "\x1b[38;2;235;235;235m"
            c_desc = "\x1b[38;2;210;210;210m"
        else:
            c_title = "\x1b[38;2;170;170;170m"
            c_badge = "\x1b[38;2;145;145;145m"
            c_desc = "\x1b[38;2;118;118;118m"
        max_desc = max(10, width - 48)
        return f"{c_title}{prefix}{title[:25]:<25}\x1b[0m {c_badge}[{badge[:14]:<14}]\x1b[0m {c_desc}{desc[:max_desc]}\x1b[0m"

    def _render_live_katana_preview(
        self, engine: SamuraiEngine, width: int, ascii_mode: bool = True
    ) -> List[str]:
        """Render a stark Kurosawa monochrome pure-ASCII horizontal preview of the Katana (crimson tip if bloody)."""
        k = engine.katana
        steel = k.steel
        aura = k.aura
        tsuba = k.tsuba

        rows = 7
        chars: List[List[str]] = [[" "] * width for _ in range(rows)]
        colors: List[List[RGB]] = [[(180, 180, 180)] * width for _ in range(rows)]

        def gray(v: int) -> RGB:
            return (v, v, v)

        def put(x: int, y: int, ch: str, col: RGB) -> None:
            if 0 <= x < width and 0 <= y < rows:
                chars[y][x] = ch
                colors[y][x] = col

        hilt_len = 12
        blade_len = min(width - hilt_len - 18, 24 + (k.reach - 1) * 5)
        blade_len = max(16, blade_len)
        total_len = hilt_len + 5 + blade_len
        x0 = max(2, (width - total_len) // 2)
        mid_y = 3

        # 1. Monochrome Tsuka
        put(x0, mid_y, "o", gray(224))
        put(x0 + 1, mid_y, "[", gray(200))
        for i in range(2, hilt_len):
            ch = "X" if i % 2 == 0 else "="
            col = gray(126 if i % 2 == 0 else 206)
            if i == hilt_len // 2:
                ch, col = "*", gray(250)
            put(x0 + i, mid_y, ch, col)
            put(x0 + i, mid_y - 1, "_", gray(132))
            put(x0 + i, mid_y + 1, "-", gray(132))

        # 2. Monochrome Tsuba
        gx = x0 + hilt_len
        if tsuba.shape == "dragon":
            put(gx, mid_y - 2, "/", gray(240))
            put(gx, mid_y - 1, "<", gray(172))
            put(gx, mid_y, "*", gray(252))
            put(gx, mid_y + 1, "<", gray(172))
            put(gx, mid_y + 2, "\\", gray(240))
        elif tsuba.shape == "lotus":
            put(gx, mid_y - 2, "{", gray(240))
            put(gx, mid_y - 1, "(", gray(172))
            put(gx, mid_y, "@", gray(252))
            put(gx, mid_y + 1, "(", gray(172))
            put(gx, mid_y + 2, "}", gray(240))
        elif tsuba.shape == "shogun":
            put(gx, mid_y - 2, "*", gray(248))
            put(gx, mid_y - 1, "[", gray(184))
            put(gx, mid_y, "#", gray(255))
            put(gx, mid_y + 1, "[", gray(184))
            put(gx, mid_y + 2, "*", gray(248))
        else:
            put(gx, mid_y - 1, "(", gray(228))
            put(gx, mid_y, "|", gray(168))
            put(gx, mid_y + 1, "(", gray(228))

        # 3. Habaki collar
        put(gx + 1, mid_y - 1, "_", gray(212))
        put(gx + 1, mid_y, "=", gray(244))
        put(gx + 2, mid_y, "]", gray(212))
        put(gx + 1, mid_y + 1, "-", gray(212))

        # 4. Monochrome Steel Katana Blade (crimson blood along edge if blade_blood > 0)
        bx0 = gx + 3
        blood_start = 1.0 - engine.blade_blood * 0.72
        for i in range(blade_len):
            frac = i / max(1, blade_len - 1)
            y = mid_y
            x = bx0 + i
            bloody = engine.blade_blood > 0.08 and frac >= blood_start
            edge_col = (228, 22, 32) if bloody else gray(250)
            if i == blade_len - 1:
                put(x, y, ">", edge_col)
                put(x - 1, y - 1, "\\", gray(132))
                put(x - 1, y + 1, "/", edge_col)
            elif i == blade_len - 2:
                put(x, y, "=", edge_col)
                put(x, y - 1, "_", gray(132))
                put(x, y + 1, "/", edge_col)
            else:
                put(x, y - 1, "_" if (i % 5 != 0) else "-", gray(120))
                body_ch = "~" if steel.id == "damascus" else ("-" if (0.08 < frac < 0.85) else "=")
                put(x, y, body_ch, gray(182))
                put(x, y + 1, "~" if (i % 3 == 0) else "=", edge_col)

            if aura.id != "none" and i % 4 == 1:
                if aura.id == "flame":
                    put(x, y - 2, "^" if i % 8 == 1 else "*", gray(220))
                elif aura.id == "frost":
                    put(x, y - 2, "*", gray(240))
                    put(x, y + 2, "+", gray(185))
                elif aura.id == "lightning":
                    put(x, y - 2, "/" if i % 8 == 1 else "\\", gray(248))
                    put(x, y + 2, "*", gray(200))
                else:
                    put(x, y - 2, "*", gray(224))
                    put(x, y + 2, ",", gray(172))

        out: List[str] = []
        for y in range(rows):
            parts: List[str] = []
            prev: Optional[RGB] = None
            for x in range(width):
                ch = chars[y][x]
                if ch == " ":
                    parts.append(" ")
                    continue
                rgb = colors[y][x]
                if rgb != prev:
                    parts.append(f"\x1b[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m")
                    prev = rgb
                parts.append(ch)
            parts.append("\x1b[0m")
            out.append("".join(parts))
        return out
