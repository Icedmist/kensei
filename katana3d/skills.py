"""Samurai Skill Sets: Active Combat Arts, Passive Bushido Tree, XP/Leveling & Persistence."""

from dataclasses import dataclass, field
import json
import os
from typing import Dict, List, Tuple

MAX_SKILL_LEVEL = 5


@dataclass(frozen=True)
class ActiveSkillDef:
    id: str
    slot: str           # '1'..'5'
    short_tag: str      # HUD hotbar short label
    name: str
    japanese: str
    base_ki_cost: int
    base_cooldown: float
    description: str


@dataclass(frozen=True)
class PassiveSkillDef:
    id: str
    name: str
    japanese: str
    description: str


ACTIVE_SKILLS: List[ActiveSkillDef] = [
    ActiveSkillDef(
        id="iaijutsu",
        slot="1",
        short_tag="DASH",
        name="Iaijutsu Flash",
        japanese="Iai-Giri",
        base_ki_cost=18,
        base_cooldown=3.4,
        description="Lightning forward dash-slash with invulnerability frames.",
    ),
    ActiveSkillDef(
        id="whirlwind",
        slot="2",
        short_tag="SPIN",
        name="Whirlwind Cleave",
        japanese="Tatsumaki-Giri",
        base_ki_cost=28,
        base_cooldown=4.6,
        description="360-degree cyclone slash hitting & knocking back all nearby foes.",
    ),
    ActiveSkillDef(
        id="spirit_wave",
        slot="3",
        short_tag="WAVE",
        name="Spirit Wave",
        japanese="Kenshin-Ha",
        base_ki_cost=24,
        base_cooldown=3.0,
        description="Fires a piercing 3D crescent blade wave down the corridor.",
    ),
    ActiveSkillDef(
        id="shadow_step",
        slot="4",
        short_tag="SHAD",
        name="Shadow Step",
        japanese="Kage-Bunshin",
        base_ki_cost=24,
        base_cooldown=6.0,
        description="Vanish in smoke: +45% speed, stealth, next strike deals 2.0x Ambush Crit!",
    ),
    ActiveSkillDef(
        id="dragon_tempest",
        slot="5",
        short_tag="ULT",
        name="Dragon Tempest",
        japanese="Ryu-no-Arashi",
        base_ki_cost=60,
        base_cooldown=11.0,
        description="ULTIMATE: Massive elemental shockwave blasting & stunning all visible foes!",
    ),
]

PASSIVE_SKILLS: List[PassiveSkillDef] = [
    PassiveSkillDef(
        id="iron_body",
        name="Iron Body",
        japanese="Tetsushin",
        description="+20 Max HP and +1.5 HP/sec meditation regen per level.",
    ),
    PassiveSkillDef(
        id="flowing_water",
        name="Flowing Water",
        japanese="Mizu-no-Kokoro",
        description="+15% Ki gain and -8% Skill Ki costs per level.",
    ),
    PassiveSkillDef(
        id="way_of_gale",
        name="Way of the Gale",
        japanese="Hayate",
        description="+10% Move & Strafe speed and -8% Skill cooldowns per level.",
    ),
    PassiveSkillDef(
        id="lethal_precision",
        name="Lethal Precision",
        japanese="Zanshin",
        description="+10% Critical Hit chance (2.0x DMG) & +20% Parry counter per level.",
    ),
]

ACTIVE_BY_ID: Dict[str, ActiveSkillDef] = {s.id: s for s in ACTIVE_SKILLS}
ACTIVE_BY_SLOT: Dict[str, ActiveSkillDef] = {s.slot: s for s in ACTIVE_SKILLS}
PASSIVE_BY_ID: Dict[str, PassiveSkillDef] = {p.id: p for p in PASSIVE_SKILLS}


@dataclass
class SamuraiSkillSet:
    """Persistent Samurai progression: Level, XP, Skill Points, Active & Passive ranks."""

    level: int = 1
    xp: int = 0
    skill_points: int = 2  # Start with 2 SP so player can immediately customize skills!

    # All 5 active skills start unlocked at Lv.1 so the full [1]-[5] hotbar works immediately!
    active_levels: Dict[str, int] = field(
        default_factory=lambda: {
            "iaijutsu": 1,
            "whirlwind": 1,
            "spirit_wave": 1,
            "shadow_step": 1,
            "dragon_tempest": 1,
        }
    )

    # 4 passive Bushido disciplines start at Lv.0 (upgrade up to Lv.5)
    passive_levels: Dict[str, int] = field(
        default_factory=lambda: {
            "iron_body": 0,
            "flowing_water": 0,
            "way_of_gale": 0,
            "lethal_precision": 0,
        }
    )

    @property
    def xp_for_next_level(self) -> int:
        return 120 + (self.level - 1) * 75

    @property
    def bushido_rank(self) -> str:
        if self.level >= 12:
            return "KENSEI (SWORD SAINT)"
        if self.level >= 9:
            return "SHOGUN'S BLADE"
        if self.level >= 6:
            return "KENGO (MASTER)"
        if self.level >= 3:
            return "ASHIGARU VETERAN"
        return "WANDERING RONIN"

    # Passive stat modifiers
    @property
    def bonus_max_hp(self) -> int:
        return self.passive_levels.get("iron_body", 0) * 20 + (self.level - 1) * 10

    @property
    def hp_regen_per_sec(self) -> float:
        return self.passive_levels.get("iron_body", 0) * 1.5

    @property
    def ki_gain_multiplier(self) -> float:
        return 1.0 + self.passive_levels.get("flowing_water", 0) * 0.15

    @property
    def ki_cost_multiplier(self) -> float:
        return max(0.55, 1.0 - self.passive_levels.get("flowing_water", 0) * 0.08)

    @property
    def move_speed_multiplier(self) -> float:
        return 1.0 + self.passive_levels.get("way_of_gale", 0) * 0.10

    @property
    def cooldown_multiplier(self) -> float:
        return max(0.55, 1.0 - self.passive_levels.get("way_of_gale", 0) * 0.08)

    @property
    def crit_chance(self) -> float:
        return 0.05 + self.passive_levels.get("lethal_precision", 0) * 0.10

    @property
    def parry_bonus_multiplier(self) -> float:
        return 1.0 + self.passive_levels.get("lethal_precision", 0) * 0.20

    def skill_level(self, skill_id: str) -> int:
        if skill_id in self.active_levels:
            return self.active_levels[skill_id]
        return self.passive_levels.get(skill_id, 0)

    def ki_cost(self, skill_id: str) -> int:
        sdef = ACTIVE_BY_ID[skill_id]
        lvl = self.active_levels.get(skill_id, 1)
        # Upgrading skills trims Ki cost slightly while boosting damage!
        raw = sdef.base_ki_cost * (1.0 - (lvl - 1) * 0.04) * self.ki_cost_multiplier
        return max(8, int(round(raw)))

    def cooldown(self, skill_id: str, katana_spirit: int = 1) -> float:
        sdef = ACTIVE_BY_ID[skill_id]
        lvl = self.active_levels.get(skill_id, 1)
        cd = sdef.base_cooldown * (0.91 ** (lvl - 1)) * self.cooldown_multiplier
        if skill_id == "iaijutsu":
            cd *= max(0.65, 1.0 - (katana_spirit - 1) * 0.08)
        return max(1.0, cd)

    def damage_multiplier(self, skill_id: str) -> float:
        lvl = self.active_levels.get(skill_id, 1)
        bases = {
            "iaijutsu": 1.65,
            "whirlwind": 1.45,
            "spirit_wave": 1.25,
            "shadow_step": 2.00,
            "dragon_tempest": 2.85,
        }
        return bases.get(skill_id, 1.2) + (lvl - 1) * 0.25

    def add_xp(self, amount: int) -> int:
        """Grant XP and return number of levels gained."""
        if amount <= 0:
            return 0
        self.xp += amount
        gained = 0
        while self.xp >= self.xp_for_next_level:
            self.xp -= self.xp_for_next_level
            self.level += 1
            self.skill_points += 1
            gained += 1
        return gained

    def upgrade_skill(self, skill_id: str) -> Tuple[bool, str]:
        """Spend 1 Skill Point to upgrade an active or passive skill."""
        if self.skill_points <= 0:
            return (False, "No Skill Points (SP) available! Defeat foes to level up.")

        if skill_id in self.active_levels:
            cur = self.active_levels[skill_id]
            if cur >= MAX_SKILL_LEVEL:
                return (False, f"{ACTIVE_BY_ID[skill_id].name} is already MAX Lv.{MAX_SKILL_LEVEL}!")
            self.active_levels[skill_id] = cur + 1
            self.skill_points -= 1
            return (True, f"Mastered {ACTIVE_BY_ID[skill_id].name} to Lv.{cur + 1}!")

        if skill_id in self.passive_levels:
            cur = self.passive_levels[skill_id]
            if cur >= MAX_SKILL_LEVEL:
                return (False, f"{PASSIVE_BY_ID[skill_id].name} is already MAX Lv.{MAX_SKILL_LEVEL}!")
            self.passive_levels[skill_id] = cur + 1
            self.skill_points -= 1
            return (True, f"Trained {PASSIVE_BY_ID[skill_id].name} to Lv.{cur + 1}!")

        return (False, f"Unknown skill: {skill_id}")

    def to_dict(self) -> Dict:
        return {
            "level": self.level,
            "xp": self.xp,
            "skill_points": self.skill_points,
            "active_levels": dict(self.active_levels),
            "passive_levels": dict(self.passive_levels),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "SamuraiSkillSet":
        ss = cls()
        ss.level = max(1, int(data.get("level", 1)))
        ss.xp = max(0, int(data.get("xp", 0)))
        ss.skill_points = max(0, int(data.get("skill_points", 2)))
        saved_active = data.get("active_levels", {})
        for s in ACTIVE_SKILLS:
            val = int(saved_active.get(s.id, 1))
            ss.active_levels[s.id] = max(1, min(MAX_SKILL_LEVEL, val))
        saved_passive = data.get("passive_levels", {})
        for p in PASSIVE_SKILLS:
            val = int(saved_passive.get(p.id, 0))
            ss.passive_levels[p.id] = max(0, min(MAX_SKILL_LEVEL, val))
        return ss

    def save_to_file(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load_from_file(cls, path: str) -> "SamuraiSkillSet":
        if not os.path.exists(path):
            return cls()
        try:
            with open(path, "r", encoding="utf-8") as f:
                return cls.from_dict(json.load(f))
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return cls()
