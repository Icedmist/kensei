"""Interactive Pure-ASCII Samurai Skill Dojo / Bushido Skill Tree UI ([K])."""

from typing import List, Optional

from katana3d.engine import SamuraiEngine
from katana3d.skills import (
    ACTIVE_SKILLS,
    MAX_SKILL_LEVEL,
    PASSIVE_SKILLS,
    SamuraiSkillSet,
)


class SkillsUI:
    """Interactive Skill Tree menu for upgrading Active Arts & Passive Bushido Disciplines."""

    def __init__(self, save_path: Optional[str] = None) -> None:
        self.tab_index: int = 0  # 0 = Active Arts, 1 = Passive Disciplines
        self.cursor: int = 0
        self.message: str = "Press [Enter] to spend 1 Skill Point (SP), [Left/Right] to switch tab, [K/Esc] to return."
        self.message_ok: bool = True
        self.save_path: Optional[str] = save_path

    def current_count(self) -> int:
        return len(ACTIVE_SKILLS) if self.tab_index == 0 else len(PASSIVE_SKILLS)

    def handle_key(self, key: str, engine: SamuraiEngine) -> bool:
        """Process a keypress in the Skill Dojo. Returns False when closing."""
        if key in ("k", "ESC", "TAB"):
            engine.skills_open = False
            return False
        if key in ("1", "2"):
            self.tab_index = int(key) - 1
            self.cursor = 0
            return True
        if key in ("LEFT", "RIGHT", "a", "d", "q", "e"):
            self.tab_index = 1 - self.tab_index
            self.cursor = 0
            return True
        if key in ("UP", "w"):
            self.cursor = (self.cursor - 1) % self.current_count()
            return True
        if key in ("DOWN", "s"):
            self.cursor = (self.cursor + 1) % self.current_count()
            return True
        if key in ("ENTER", "SPACE"):
            skill_id = (
                ACTIVE_SKILLS[self.cursor].id
                if self.tab_index == 0
                else PASSIVE_SKILLS[self.cursor].id
            )
            ok, msg = engine.skills.upgrade_skill(skill_id)
            self.message = msg
            self.message_ok = ok
            if ok:
                engine.sync_player_stats(heal_delta=True)
                self._save(engine.skills)
            return True
        return True

    def _save(self, skills: SamuraiSkillSet) -> None:
        if self.save_path:
            try:
                skills.save_to_file(self.save_path)
            except OSError:
                pass

    def render(self, engine: SamuraiEngine, term_cols: int, term_rows: int) -> str:
        width = max(66, term_cols)
        s = engine.skills
        xp_bar = _bar(s.xp, s.xp_for_next_level, 14)

        lines: List[str] = ["\x1b[H\x1b[2J"]
        lines.append(f"\x1b[38;2;248;248;248m{'=== KENSEI : BUSHIDO SKILL DOJO & ARTS ==='.center(width)}\x1b[0m")
        header = (
            f"Rank: {s.bushido_rank}  |  Lv.{s.level}  "
            f"XP {xp_bar} {s.xp}/{s.xp_for_next_level}  |  "
            f"Skill Points (SP): {s.skill_points}"
        )
        lines.append(f"\x1b[38;2;216;216;216m{header[:width].center(width)}\x1b[0m")
        bonuses = (
            f"Max HP: {engine.player.max_hp} (+{s.hp_regen_per_sec:.1f}/s)  |  "
            f"Ki Gain: {int(s.ki_gain_multiplier * 100)}%  |  "
            f"Speed: {int(s.move_speed_multiplier * 100)}%  |  "
            f"Crit: {int(s.crit_chance * 100)}%"
        )
        lines.append(f"\x1b[38;2;176;176;176m{bonuses[:width].center(width)}\x1b[0m")
        lines.append(f"\x1b[38;2;88;88;88m{'-' * width}\x1b[0m")

        # Pure-ASCII Monochrome Tabs
        t0 = "\x1b[38;2;252;252;252m>>[1] ACTIVE COMBAT ARTS ([1]-[5])<<\x1b[0m" if self.tab_index == 0 else "\x1b[38;2;126;126;126m  [1] ACTIVE COMBAT ARTS ([1]-[5])  \x1b[0m"
        t1 = "\x1b[38;2;252;252;252m>>[2] PASSIVE BUSHIDO DISCIPLINES<<\x1b[0m" if self.tab_index == 1 else "\x1b[38;2;126;126;126m  [2] PASSIVE BUSHIDO DISCIPLINES  \x1b[0m"
        lines.append(f"  {t0}    {t1}")
        lines.append("")

        if self.tab_index == 0:
            for idx, act in enumerate(ACTIVE_SKILLS):
                lvl = s.skill_level(act.id)
                bar = _bar(lvl, MAX_SKILL_LEVEL, MAX_SKILL_LEVEL)
                cost = s.ki_cost(act.id)
                cd = s.cooldown(act.id, katana_spirit=engine.katana.spirit)
                mult = s.damage_multiplier(act.id)
                badge = f"{cost:2d}Ki {cd:3.1f}s {mult:.1f}x"
                title = f"[{act.slot}] {act.name:<16} {bar} L{lvl}"
                lines.append(self._row(idx == self.cursor, title, badge, act.description, width))
        else:
            for idx, pas in enumerate(PASSIVE_SKILLS):
                lvl = s.skill_level(pas.id)
                bar = _bar(lvl, MAX_SKILL_LEVEL, MAX_SKILL_LEVEL)
                badge = "MAXED" if lvl >= MAX_SKILL_LEVEL else "1 SP"
                title = f"{pas.name:<18} {bar} L{lvl}/{MAX_SKILL_LEVEL}"
                lines.append(self._row(idx == self.cursor, title, badge, pas.description, width))

        lines.append("")
        mcol = "244;244;244" if self.message_ok else "228;22;32"
        lines.append(f"  \x1b[38;2;{mcol}m>> {self.message[:width - 5]}\x1b[0m")
        lines.append("")
        footer = "[Up/Down] Select   [Left/Right or 1-2] Tab   [Enter/Space] Upgrade (1 SP)   [K / Esc] Return to 3D"
        lines.append(f"\x1b[38;2;140;140;140m{footer[:width].center(width)}\x1b[0m")
        return "\n".join(lines[:term_rows])

    def _row(self, selected: bool, title: str, badge: str, desc: str, width: int) -> str:
        prefix = " > " if selected else "   "
        ct = "\x1b[38;2;252;252;252m" if selected else "\x1b[38;2;172;172;172m"
        cb = "\x1b[38;2;232;232;232m" if selected else "\x1b[38;2;148;148;148m"
        cd = "\x1b[38;2;210;210;210m" if selected else "\x1b[38;2;118;118;118m"
        max_desc = max(10, width - 54)
        return f"{ct}{prefix}{title[:30]:<30}\x1b[0m {cb}[{badge[:15]:<15}]\x1b[0m {cd}{desc[:max_desc]}\x1b[0m"


def format_skills_dossier(skills: SamuraiSkillSet, width: int = 88) -> str:
    """Format a stark monochrome pure-ASCII terminal dossier card for `kensei skills`."""
    w = max(68, min(width, 98))
    xp_bar = _bar(skills.xp, skills.xp_for_next_level, 14)
    lines: List[str] = [
        f"\x1b[38;2;240;240;240m{'=' * w}\x1b[0m",
        f"\x1b[38;2;252;252;252m{f'KENSEI BUSHIDO SKILLS : LV.{skills.level} {skills.bushido_rank}'.center(w)}\x1b[0m",
        f"\x1b[38;2;240;240;240m{'=' * w}\x1b[0m",
        f"  \x1b[38;2;218;218;218mXP {xp_bar} {skills.xp}/{skills.xp_for_next_level}   |   Available Skill Points (SP): {skills.skill_points}\x1b[0m",
        f"  \x1b[38;2;178;178;178mBonus HP: +{skills.bonus_max_hp} ({skills.hp_regen_per_sec:.1f}/s)  |  Ki Gain: {int(skills.ki_gain_multiplier * 100)}%  |  Speed: {int(skills.move_speed_multiplier * 100)}%  |  Crit: {int(skills.crit_chance * 100)}%\x1b[0m",
        f"\x1b[38;2;92;92;92m{'-' * w}\x1b[0m",
        f"  \x1b[38;2;244;244;244mACTIVE COMBAT ARTS (Hotkeys [1] - [5]):\x1b[0m",
    ]
    for act in ACTIVE_SKILLS:
        lvl = skills.skill_level(act.id)
        bar = _bar(lvl, MAX_SKILL_LEVEL, MAX_SKILL_LEVEL)
        cost = skills.ki_cost(act.id)
        cd = skills.cooldown(act.id)
        lines.append(
            f"    \x1b[38;2;246;246;246m[{act.slot}] {act.name:<16}\x1b[0m \x1b[38;2;204;204;204m{bar} Lv.{lvl}\x1b[0m  "
            f"\x1b[38;2;176;176;176m({cost:2d} Ki, {cd:3.1f}s)\x1b[0m  \x1b[38;2;142;142;142m{act.japanese}\x1b[0m"
        )
    lines.append(f"\x1b[38;2;92;92;92m{'-' * w}\x1b[0m")
    lines.append(f"  \x1b[38;2;244;244;244mPASSIVE BUSHIDO DISCIPLINES:\x1b[0m")
    for pas in PASSIVE_SKILLS:
        lvl = skills.skill_level(pas.id)
        bar = _bar(lvl, MAX_SKILL_LEVEL, MAX_SKILL_LEVEL)
        lines.append(
            f"    \x1b[38;2;232;232;232m{pas.name:<20}\x1b[0m \x1b[38;2;196;196;196m{bar} Lv.{lvl}/5\x1b[0m  "
            f"\x1b[38;2;152;152;152m{pas.description[:w - 42]}\x1b[0m"
        )
    lines.extend([
        f"\x1b[38;2;92;92;92m{'-' * w}\x1b[0m",
        f"  \x1b[38;2;146;146;146mPress [K] in-game to spend Skill Points, or [1]-[5] to unleash your Samurai Arts!\x1b[0m",
        f"\x1b[38;2;240;240;240m{'=' * w}\x1b[0m",
    ])
    return "\n".join(lines)


def _bar(val: int, maximum: int, length: int) -> str:
    filled = int(round(max(0.0, min(1.0, val / max(1, maximum))) * length))
    return "[" + ("#" * filled) + ("-" * (length - filled)) + "]"
