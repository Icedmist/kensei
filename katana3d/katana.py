"""Customizable and upgradable Katana data model, forge catalog, and save/load."""

from dataclasses import dataclass, field
import json
import os
from typing import Dict, List, Set, Tuple

RGB = Tuple[int, int, int]


@dataclass(frozen=True)
class BladeSteel:
    id: str
    name: str
    cost_koban: int
    bonus_damage: int
    edge_rgb: RGB
    body_rgb: RGB
    spine_rgb: RGB
    sheen_rgb: RGB
    description: str


@dataclass(frozen=True)
class ElementalAura:
    id: str
    name: str
    cost_koban: int
    cost_orbs: int
    particle_rgb: RGB
    glow_rgb: RGB
    slash_trail_rgb: RGB
    description: str


@dataclass(frozen=True)
class TsubaStyle:
    id: str
    name: str
    cost_koban: int
    primary_rgb: RGB
    accent_rgb: RGB
    shape: str  # 'round', 'dragon', 'lotus', 'shogun'
    description: str


@dataclass(frozen=True)
class TsukaWrap:
    id: str
    name: str
    cost_koban: int
    wrap_rgb: RGB
    under_rgb: RGB
    pommel_rgb: RGB


BLADE_STEELS: List[BladeSteel] = [
    BladeSteel(
        id="tamahagane",
        name="Tamahagane Steel",
        cost_koban=0,
        bonus_damage=0,
        edge_rgb=(242, 248, 255),
        body_rgb=(176, 188, 204),
        spine_rgb=(92, 102, 118),
        sheen_rgb=(255, 255, 255),
        description="Traditional folded samurai steel. Balanced and pure.",
    ),
    BladeSteel(
        id="damascus",
        name="Damascus Wave",
        cost_koban=120,
        bonus_damage=8,
        edge_rgb=(205, 245, 255),
        body_rgb=(112, 152, 186),
        spine_rgb=(48, 72, 98),
        sheen_rgb=(235, 255, 255),
        description="Rippled water-pattern steel (+8 DMG).",
    ),
    BladeSteel(
        id="crimson_oni",
        name="Crimson Oni-Steel",
        cost_koban=240,
        bonus_damage=16,
        edge_rgb=(255, 115, 115),
        body_rgb=(176, 36, 48),
        spine_rgb=(78, 16, 26),
        sheen_rgb=(255, 195, 185),
        description="Quenched in demon-forge embers (+16 DMG).",
    ),
    BladeSteel(
        id="obsidian",
        name="Obsidian Nightblade",
        cost_koban=380,
        bonus_damage=25,
        edge_rgb=(208, 128, 255),
        body_rgb=(42, 34, 62),
        spine_rgb=(18, 14, 28),
        sheen_rgb=(235, 185, 255),
        description="Volcanic glass-black blade with violet hamon (+25 DMG).",
    ),
    BladeSteel(
        id="celestial",
        name="Celestial Sunblade",
        cost_koban=560,
        bonus_damage=36,
        edge_rgb=(255, 252, 210),
        body_rgb=(236, 184, 58),
        spine_rgb=(138, 92, 20),
        sheen_rgb=(255, 255, 240),
        description="Radiant imperial gold alloy (+36 DMG).",
    ),
]

ELEMENTAL_AURAS: List[ElementalAura] = [
    ElementalAura(
        id="none",
        name="Pure Steel",
        cost_koban=0,
        cost_orbs=0,
        particle_rgb=(210, 225, 240),
        glow_rgb=(190, 205, 220),
        slash_trail_rgb=(235, 245, 255),
        description="Unenchanted discipline. Crisp silver slash arcs.",
    ),
    ElementalAura(
        id="flame",
        name="Kagutsuchi Flame",
        cost_koban=140,
        cost_orbs=1,
        particle_rgb=(255, 130, 30),
        glow_rgb=(255, 72, 20),
        slash_trail_rgb=(255, 155, 45),
        description="Ignites foes with burning embers (Burn DoT).",
    ),
    ElementalAura(
        id="frost",
        name="Yuki-Onna Frost",
        cost_koban=140,
        cost_orbs=1,
        particle_rgb=(120, 235, 255),
        glow_rgb=(60, 185, 255),
        slash_trail_rgb=(155, 245, 255),
        description="Freezing mist chills and slows enemies by 45%.",
    ),
    ElementalAura(
        id="lightning",
        name="Raijin Lightning",
        cost_koban=220,
        cost_orbs=2,
        particle_rgb=(255, 240, 95),
        glow_rgb=(180, 125, 255),
        slash_trail_rgb=(255, 245, 130),
        description="Crackling thunder arcs: 30% shock crit + micro-stun.",
    ),
    ElementalAura(
        id="sakura",
        name="Sakura Gale",
        cost_koban=190,
        cost_orbs=2,
        particle_rgb=(255, 160, 205),
        glow_rgb=(255, 115, 175),
        slash_trail_rgb=(255, 185, 220),
        description="Cherry blossom tempest: +0.45 reach & +15% swing speed.",
    ),
]

TSUBA_STYLES: List[TsubaStyle] = [
    TsubaStyle(
        id="iron_round",
        name="Classic Iron Disc",
        cost_koban=0,
        primary_rgb=(88, 92, 102),
        accent_rgb=(146, 150, 162),
        shape="round",
        description="Time-tested round dark-iron guard.",
    ),
    TsubaStyle(
        id="dragon",
        name="Golden Dragon Crest",
        cost_koban=90,
        primary_rgb=(196, 148, 42),
        accent_rgb=(255, 218, 96),
        shape="dragon",
        description="Swept dragon-wing bronze and gold guard.",
    ),
    TsubaStyle(
        id="lotus",
        name="Jade Lotus",
        cost_koban=110,
        primary_rgb=(46, 168, 112),
        accent_rgb=(135, 245, 190),
        shape="lotus",
        description="Carved emerald-jade blossom guard.",
    ),
    TsubaStyle(
        id="shogun",
        name="Imperial Shogun Sun",
        cost_koban=180,
        primary_rgb=(186, 36, 46),
        accent_rgb=(255, 212, 72),
        shape="shogun",
        description="Royal vermilion and gilded sunburst guard.",
    ),
]

TSUKA_WRAPS: List[TsukaWrap] = [
    TsukaWrap(
        id="midnight",
        name="Midnight Silk",
        cost_koban=0,
        wrap_rgb=(36, 40, 52),
        under_rgb=(210, 208, 198),
        pommel_rgb=(162, 134, 62),
    ),
    TsukaWrap(
        id="crimson",
        name="Imperial Crimson",
        cost_koban=60,
        wrap_rgb=(168, 28, 38),
        under_rgb=(28, 24, 28),
        pommel_rgb=(230, 182, 60),
    ),
    TsukaWrap(
        id="jade",
        name="Emerald Jade",
        cost_koban=60,
        wrap_rgb=(28, 130, 88),
        under_rgb=(220, 228, 215),
        pommel_rgb=(210, 178, 76),
    ),
    TsukaWrap(
        id="indigo",
        name="Storm Indigo",
        cost_koban=75,
        wrap_rgb=(48, 66, 166),
        under_rgb=(198, 215, 240),
        pommel_rgb=(185, 205, 230),
    ),
    TsukaWrap(
        id="ivory",
        name="White Dragon Ivory",
        cost_koban=100,
        wrap_rgb=(230, 224, 210),
        under_rgb=(150, 34, 44),
        pommel_rgb=(245, 204, 82),
    ),
]

STEEL_BY_ID: Dict[str, BladeSteel] = {s.id: s for s in BLADE_STEELS}
AURA_BY_ID: Dict[str, ElementalAura] = {a.id: a for a in ELEMENTAL_AURAS}
TSUBA_BY_ID: Dict[str, TsubaStyle] = {t.id: t for t in TSUBA_STYLES}
TSUKA_BY_ID: Dict[str, TsukaWrap] = {w.id: w for w in TSUKA_WRAPS}

MAX_UPGRADE_LEVEL = 5


@dataclass
class KatanaConfig:
    """Active katana build, upgrade levels, and unlocked forge parts."""

    name: str = "Kaze-Maru"
    steel_id: str = "tamahagane"
    aura_id: str = "none"
    tsuba_id: str = "iron_round"
    tsuka_id: str = "midnight"

    sharpness: int = 1   # 1..5
    reach: int = 1       # 1..5
    swiftness: int = 1   # 1..5
    spirit: int = 1      # 1..5

    unlocked_steels: Set[str] = field(default_factory=lambda: {"tamahagane"})
    unlocked_auras: Set[str] = field(default_factory=lambda: {"none"})
    unlocked_tsubas: Set[str] = field(default_factory=lambda: {"iron_round"})
    unlocked_tsukas: Set[str] = field(default_factory=lambda: {"midnight"})

    @property
    def steel(self) -> BladeSteel:
        return STEEL_BY_ID[self.steel_id]

    @property
    def aura(self) -> ElementalAura:
        return AURA_BY_ID[self.aura_id]

    @property
    def tsuba(self) -> TsubaStyle:
        return TSUBA_BY_ID[self.tsuba_id]

    @property
    def tsuka(self) -> TsukaWrap:
        return TSUKA_BY_ID[self.tsuka_id]

    @property
    def slash_damage(self) -> int:
        return 26 + (self.sharpness - 1) * 11 + self.steel.bonus_damage

    @property
    def dash_damage(self) -> int:
        return int(self.slash_damage * (1.65 + (self.spirit - 1) * 0.15))

    @property
    def attack_reach(self) -> float:
        base = 2.05 + (self.reach - 1) * 0.30
        if self.aura_id == "sakura":
            base += 0.45
        return base

    @property
    def swing_cooldown(self) -> float:
        cd = 0.40 * (0.89 ** (self.swiftness - 1))
        if self.aura_id == "sakura":
            cd *= 0.85
        return max(0.16, cd)

    @property
    def dash_cooldown(self) -> float:
        return max(1.6, 3.8 - (self.spirit - 1) * 0.48)

    @property
    def visual_length_factor(self) -> float:
        """Controls how long the katana blade renders in HD viewmodel (1.0 .. 1.32)."""
        return 1.0 + (self.reach - 1) * 0.08

    @property
    def total_power_level(self) -> int:
        steel_rank = next(i for i, s in enumerate(BLADE_STEELS) if s.id == self.steel_id)
        aura_rank = 0 if self.aura_id == "none" else 2
        return self.sharpness + self.reach + self.swiftness + self.spirit + steel_rank * 2 + aura_rank

    @property
    def rank_title(self) -> str:
        p = self.total_power_level
        if p >= 24:
            return "MYTHIC MURAMASA"
        if p >= 18:
            return "DEMON-SLAYER"
        if p >= 12:
            return "MASTERWORK BLADE"
        if p >= 7:
            return "TEMPERED KATANA"
        return "RONIN'S STEEL"

    def upgrade_cost(self, stat: str, shrine_discount: bool = False) -> Tuple[int, int]:
        """Return (koban_cost, orb_cost) for the next level of a stat."""
        lvl = getattr(self, stat)
        if lvl >= MAX_UPGRADE_LEVEL:
            return (0, 0)
        koban = 70 + (lvl - 1) * 85
        orbs = 1 if lvl >= 3 else 0
        if stat == "spirit" and lvl >= 2:
            orbs = 1
        if shrine_discount:
            koban = int(koban * 0.8)
        return (koban, orbs)

    def upgrade_stat(
        self,
        stat: str,
        koban: int,
        orbs: int,
        shrine_discount: bool = False,
    ) -> Tuple[bool, int, int, str]:
        lvl = getattr(self, stat)
        if lvl >= MAX_UPGRADE_LEVEL:
            return (False, koban, orbs, f"{stat.title()} is already MAX level!")
        cost_k, cost_o = self.upgrade_cost(stat, shrine_discount=shrine_discount)
        if koban < cost_k or orbs < cost_o:
            return (
                False,
                koban,
                orbs,
                f"Need {cost_k} Koban" + (f" & {cost_o} Orb" if cost_o else "") + "!",
            )
        setattr(self, stat, lvl + 1)
        return (
            True,
            koban - cost_k,
            orbs - cost_o,
            f"Forged {stat.title()} to Lv.{lvl + 1}!",
        )

    def select_or_buy_steel(
        self, steel_id: str, koban: int, shrine_discount: bool = False
    ) -> Tuple[bool, int, str]:
        steel = STEEL_BY_ID[steel_id]
        if steel_id in self.unlocked_steels:
            self.steel_id = steel_id
            return (True, koban, f"Equipped {steel.name}.")
        cost = int(steel.cost_koban * (0.8 if shrine_discount else 1.0))
        if koban < cost:
            return (False, koban, f"Need {cost} Koban to forge {steel.name}!")
        self.unlocked_steels.add(steel_id)
        self.steel_id = steel_id
        return (True, koban - cost, f"Forged & equipped {steel.name}!")

    def select_or_buy_aura(
        self, aura_id: str, koban: int, orbs: int, shrine_discount: bool = False
    ) -> Tuple[bool, int, int, str]:
        aura = AURA_BY_ID[aura_id]
        if aura_id in self.unlocked_auras:
            self.aura_id = aura_id
            return (True, koban, orbs, f"Imbued {aura.name}.")
        cost_k = int(aura.cost_koban * (0.8 if shrine_discount else 1.0))
        cost_o = aura.cost_orbs
        if koban < cost_k or orbs < cost_o:
            return (
                False,
                koban,
                orbs,
                f"Need {cost_k} Koban & {cost_o} Spirit Orb(s)!",
            )
        self.unlocked_auras.add(aura_id)
        self.aura_id = aura_id
        return (True, koban - cost_k, orbs - cost_o, f"Imbued {aura.name}!")

    def select_or_buy_tsuba(
        self, tsuba_id: str, koban: int, shrine_discount: bool = False
    ) -> Tuple[bool, int, str]:
        tsuba = TSUBA_BY_ID[tsuba_id]
        if tsuba_id in self.unlocked_tsubas:
            self.tsuba_id = tsuba_id
            return (True, koban, f"Fitted {tsuba.name}.")
        cost = int(tsuba.cost_koban * (0.8 if shrine_discount else 1.0))
        if koban < cost:
            return (False, koban, f"Need {cost} Koban for {tsuba.name}!")
        self.unlocked_tsubas.add(tsuba_id)
        self.tsuba_id = tsuba_id
        return (True, koban - cost, f"Fitted {tsuba.name}!")

    def select_or_buy_tsuka(
        self, tsuka_id: str, koban: int, shrine_discount: bool = False
    ) -> Tuple[bool, int, str]:
        tsuka = TSUKA_BY_ID[tsuka_id]
        if tsuka_id in self.unlocked_tsukas:
            self.tsuka_id = tsuka_id
            return (True, koban, f"Wrapped hilt in {tsuka.name}.")
        cost = int(tsuka.cost_koban * (0.8 if shrine_discount else 1.0))
        if koban < cost:
            return (False, koban, f"Need {cost} Koban for {tsuka.name}!")
        self.unlocked_tsukas.add(tsuka_id)
        self.tsuka_id = tsuka_id
        return (True, koban - cost, f"Wrapped hilt in {tsuka.name}!")

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "steel_id": self.steel_id,
            "aura_id": self.aura_id,
            "tsuba_id": self.tsuba_id,
            "tsuka_id": self.tsuka_id,
            "sharpness": self.sharpness,
            "reach": self.reach,
            "swiftness": self.swiftness,
            "spirit": self.spirit,
            "unlocked_steels": sorted(self.unlocked_steels),
            "unlocked_auras": sorted(self.unlocked_auras),
            "unlocked_tsubas": sorted(self.unlocked_tsubas),
            "unlocked_tsukas": sorted(self.unlocked_tsukas),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "KatanaConfig":
        cfg = cls()
        cfg.name = str(data.get("name", "Kaze-Maru"))[:20]
        if data.get("steel_id") in STEEL_BY_ID:
            cfg.steel_id = data["steel_id"]
        if data.get("aura_id") in AURA_BY_ID:
            cfg.aura_id = data["aura_id"]
        if data.get("tsuba_id") in TSUBA_BY_ID:
            cfg.tsuba_id = data["tsuba_id"]
        if data.get("tsuka_id") in TSUKA_BY_ID:
            cfg.tsuka_id = data["tsuka_id"]
        for stat in ("sharpness", "reach", "swiftness", "spirit"):
            val = int(data.get(stat, 1))
            setattr(cfg, stat, max(1, min(MAX_UPGRADE_LEVEL, val)))
        cfg.unlocked_steels = {s for s in data.get("unlocked_steels", ["tamahagane"]) if s in STEEL_BY_ID} | {"tamahagane"}
        cfg.unlocked_auras = {a for a in data.get("unlocked_auras", ["none"]) if a in AURA_BY_ID} | {"none"}
        cfg.unlocked_tsubas = {t for t in data.get("unlocked_tsubas", ["iron_round"]) if t in TSUBA_BY_ID} | {"iron_round"}
        cfg.unlocked_tsukas = {w for w in data.get("unlocked_tsukas", ["midnight"]) if w in TSUKA_BY_ID} | {"midnight"}
        return cfg

    def save_to_file(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load_from_file(cls, path: str) -> "KatanaConfig":
        if not os.path.exists(path):
            return cls()
        try:
            with open(path, "r", encoding="utf-8") as f:
                return cls.from_dict(json.load(f))
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return cls()
