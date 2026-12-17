"""Core 3D raycaster, Samurai combat, full Skill Sets, 3D projectiles, AI & Forge integration."""

from dataclasses import dataclass, field
import math
import random
from typing import Dict, List, Optional, Set, Tuple

from katana3d.katana import KatanaConfig
from katana3d.realms import REALMS, RealmDef
from katana3d.skills import ACTIVE_BY_ID, ACTIVE_BY_SLOT, ACTIVE_SKILLS, SamuraiSkillSet

WALL_TILES = {"#", "S", "T", "B", "O"}


@dataclass
class RayHit:
    distance: float
    tile: str
    side: int       # 0 = vertical (X face), 1 = horizontal (Y face)
    wall_u: float   # 0..1 texture U coordinate
    map_x: int
    map_y: int


@dataclass
class Enemy:
    kind: str       # 'dummy', 'ronin', 'ninja', 'oni', 'shogun'
    name: str
    x: float
    y: float
    hp: int
    max_hp: int
    speed: float
    damage: int
    koban_drop: int
    orb_drop: int = 0
    xp_drop: int = 45
    attack_range: float = 1.05
    attack_cooldown: float = 0.0
    hurt_timer: float = 0.0
    burn_timer: float = 0.0
    burn_tick: float = 0.0
    slow_timer: float = 0.0
    stun_timer: float = 0.0
    alerted: bool = False
    alive: bool = True
    passive: bool = False
    bob_phase: float = 0.0


@dataclass
class WorldProp:
    kind: str       # 'forge', 'chest', 'orb', 'tea', 'seal'
    x: float
    y: float
    collected: bool = False


@dataclass
class SpiritProjectile:
    """Piercing 3D crescent Spirit Wave fired by Skill [3]."""
    x: float
    y: float
    dx: float
    dy: float
    damage: int
    speed: float = 12.5
    ttl: float = 1.35
    alive: bool = True
    hit_enemies: Set[int] = field(default_factory=set)


@dataclass
class CombatParticle:
    """Visceral blood spray, spit/sweat droplets, and blade clash sparks."""
    kind: str       # 'blood', 'spit', 'spark'
    sx: float       # normalized screen X (0..1)
    sy: float       # normalized screen Y (0..1)
    vx: float
    vy: float
    ttl: float
    max_ttl: float
    glyph: str


@dataclass
class BloodStain:
    """Persistent crimson blood pool staining the monochrome 3D floor."""
    x: float
    y: float
    radius: float = 0.42
    intensity: float = 1.0


@dataclass
class SamuraiPlayer:
    x: float
    y: float
    angle: float
    hp: int = 120
    max_hp: int = 120
    ki: float = 100.0
    max_ki: float = 100.0
    koban: int = 150
    spirit_orbs: int = 1
    has_seal: bool = False
    lantern_on: bool = True
    walk_bob: float = 0.0


class SamuraiEngine:
    """Complete simulation engine for KENSEI."""

    FOV: float = math.pi / 3.0
    PLAYER_RADIUS: float = 0.24
    MOVE_SPEED: float = 3.9
    STRAFE_SPEED: float = 3.1
    TURN_SPEED: float = 2.6

    def __init__(
        self,
        realm_index: int = 0,
        katana: Optional[KatanaConfig] = None,
        skills: Optional[SamuraiSkillSet] = None,
        rng_seed: Optional[int] = None,
    ) -> None:
        self.rng = random.Random(rng_seed)
        self.katana: KatanaConfig = katana if katana is not None else KatanaConfig()
        self.skills: SamuraiSkillSet = skills if skills is not None else SamuraiSkillSet()

        self.realm_index: int = realm_index
        self.realm_def: RealmDef = REALMS[realm_index]
        self.grid: List[List[str]] = []
        self.width: int = 0
        self.height: int = 0

        self.player: SamuraiPlayer = SamuraiPlayer(2.5, 2.5, 0.0)
        self.enemies: List[Enemy] = []
        self.props: List[WorldProp] = []
        self.projectiles: List[SpiritProjectile] = []
        self.particles: List[CombatParticle] = []
        self.blood_stains: List[BloodStain] = []
        self.gate_pos: Tuple[float, float] = (0.0, 0.0)

        # Stats
        self.score: int = 0
        self.kills: int = 0
        self.elapsed_time: float = 0.0
        self.combo_count: int = 0
        self.combo_timer: float = 0.0
        self._hp_regen_accum: float = 0.0

        # Sword, Movement Lean & Blood State
        self.blade_blood: float = 0.0       # 0..1 blood coating on katana edge (flicked via Chiburi [T])
        self.strafe_lean: float = 0.0       # -1..+1 samurai body lean on strafe/turn
        self.swing_timer: float = 0.0
        self.swing_duration: float = 0.24
        self.swing_style: int = 0
        self.swing_cooldown: float = 0.0

        self.skill_cooldowns: Dict[str, float] = {s.id: 0.0 for s in ACTIVE_SKILLS}
        self.dash_timer: float = 0.0
        self.dash_dir: Tuple[float, float] = (1.0, 0.0)
        self.whirlwind_timer: float = 0.0
        self.shadow_cloak_timer: float = 0.0
        self.ambush_ready: bool = False
        self.tempest_timer: float = 0.0

        self.guard_timer: float = 0.0
        self.parry_window: float = 0.0
        self.flourish_timer: float = 0.0

        # Feedback timers
        self.damage_flash: float = 0.0
        self.hit_flash: float = 0.0
        self.parry_flash: float = 0.0
        self.pickup_flash: float = 0.0
        self.level_up_flash: float = 0.0
        self.status_message: str = ""
        self.status_timer: float = 0.0

        # UI / Mode flags
        self.show_minimap: bool = True
        self.forge_open: bool = False
        self.skills_open: bool = False
        self.help_open: bool = False
        self.camera_mode: str = "3rd"
        self.is_moving: bool = False
        self.game_over: bool = False
        self.victory: bool = False

        self.load_realm(realm_index, keep_inventory=False)

    @property
    def dash_cooldown(self) -> float:
        return self.skill_cooldowns["iaijutsu"]

    @dash_cooldown.setter
    def dash_cooldown(self, value: float) -> None:
        self.skill_cooldowns["iaijutsu"] = max(0.0, value)

    def sync_player_stats(self, heal_delta: bool = False) -> None:
        new_max_hp = 120 + self.skills.bonus_max_hp
        diff = new_max_hp - self.player.max_hp
        self.player.max_hp = new_max_hp
        if heal_delta and diff > 0:
            self.player.hp = min(self.player.max_hp, self.player.hp + diff)
        else:
            self.player.hp = min(self.player.max_hp, self.player.hp)

    def load_realm(self, realm_index: int, keep_inventory: bool = True) -> None:
        self.realm_index = realm_index
        self.realm_def = REALMS[realm_index]
        raw = self.realm_def.grid
        self.height = len(raw)
        self.width = len(raw[0])
        self.grid = []
        self.enemies = []
        self.props = []
        self.projectiles = []
        self.particles = []
        self.blood_stains = []

        start_x, start_y, start_angle = self.realm_def.player_start
        max_hp = 120 + self.skills.bonus_max_hp
        prev_hp = min(max_hp, self.player.hp + 30) if keep_inventory else max_hp
        prev_koban = self.player.koban if keep_inventory else 150
        prev_orbs = self.player.spirit_orbs if keep_inventory else 1
        prev_lantern = self.player.lantern_on if keep_inventory else True

        for y, row in enumerate(raw):
            cells = list(row)
            for x, ch in enumerate(cells):
                cx, cy = x + 0.5, y + 0.5
                if ch == "P":
                    start_x, start_y = cx, cy
                    cells[x] = "."
                elif ch == "F":
                    self.props.append(WorldProp("forge", cx, cy))
                    cells[x] = "."
                elif ch == "C":
                    self.props.append(WorldProp("chest", cx, cy))
                    cells[x] = "."
                elif ch == "Q":
                    self.props.append(WorldProp("orb", cx, cy))
                    cells[x] = "."
                elif ch == "H":
                    self.props.append(WorldProp("tea", cx, cy))
                    cells[x] = "."
                elif ch == "J":
                    self.props.append(WorldProp("seal", cx, cy))
                    cells[x] = "."
                elif ch == "D":
                    self.enemies.append(
                        Enemy(
                            kind="dummy",
                            name="Bamboo Dummy",
                            x=cx,
                            y=cy,
                            hp=70,
                            max_hp=70,
                            speed=0.0,
                            damage=0,
                            koban_drop=40,
                            xp_drop=28,
                            passive=True,
                        )
                    )
                    cells[x] = "."
                elif ch == "R":
                    self.enemies.append(
                        Enemy(
                            kind="ronin",
                            name="Rogue Ronin",
                            x=cx,
                            y=cy,
                            hp=85,
                            max_hp=85,
                            speed=1.85,
                            damage=14,
                            koban_drop=65,
                            xp_drop=55,
                            bob_phase=x * 0.7 + y * 0.9,
                        )
                    )
                    cells[x] = "."
                elif ch == "N":
                    self.enemies.append(
                        Enemy(
                            kind="ninja",
                            name="Shadow Ninja",
                            x=cx,
                            y=cy,
                            hp=65,
                            max_hp=65,
                            speed=2.45,
                            damage=12,
                            koban_drop=80,
                            xp_drop=65,
                            bob_phase=x * 1.1 + y * 0.5,
                        )
                    )
                    cells[x] = "."
                elif ch == "I":
                    self.enemies.append(
                        Enemy(
                            kind="oni",
                            name="Crimson Oni",
                            x=cx,
                            y=cy,
                            hp=150,
                            max_hp=150,
                            speed=1.35,
                            damage=24,
                            koban_drop=135,
                            orb_drop=1,
                            xp_drop=110,
                            attack_range=1.18,
                            bob_phase=x * 0.5 + y * 0.8,
                        )
                    )
                    cells[x] = "."
                elif ch == "X":
                    self.enemies.append(
                        Enemy(
                            kind="shogun",
                            name="Kurogane, Demon Shogun",
                            x=cx,
                            y=cy,
                            hp=360,
                            max_hp=360,
                            speed=1.65,
                            damage=30,
                            koban_drop=500,
                            orb_drop=3,
                            xp_drop=320,
                            attack_range=1.35,
                            bob_phase=0.0,
                        )
                    )
                    cells[x] = "."
                elif ch == "G":
                    self.gate_pos = (cx, cy)
            self.grid.append(cells)

        self.player = SamuraiPlayer(
            x=start_x,
            y=start_y,
            angle=start_angle,
            hp=prev_hp,
            max_hp=max_hp,
            ki=100.0,
            max_ki=100.0,
            koban=prev_koban,
            spirit_orbs=prev_orbs,
            has_seal=False,
            lantern_on=prev_lantern,
        )
        self.swing_timer = 0.0
        self.dash_timer = 0.0
        self.whirlwind_timer = 0.0
        self.shadow_cloak_timer = 0.0
        self.ambush_ready = False
        self.tempest_timer = 0.0
        self.guard_timer = 0.0
        self.flourish_timer = 0.0
        self.damage_flash = 0.0
        self.hit_flash = 0.0
        self.parry_flash = 0.0
        self.pickup_flash = 0.0
        self.level_up_flash = 0.0
        self.game_over = False
        self.victory = False
        self.set_status(f"{self.realm_def.name} - {self.realm_def.subtitle}", 5.0)

    def restart(self, reset_katana: bool = False, reset_skills: bool = False) -> None:
        if reset_katana:
            self.katana = KatanaConfig()
        if reset_skills:
            self.skills = SamuraiSkillSet()
        for sid in self.skill_cooldowns:
            self.skill_cooldowns[sid] = 0.0
        self.score = 0
        self.kills = 0
        self.elapsed_time = 0.0
        self.combo_count = 0
        self.combo_timer = 0.0
        self.forge_open = False
        self.skills_open = False
        self.help_open = False
        self.load_realm(0, keep_inventory=False)

    def set_status(self, msg: str, duration: float = 2.6) -> None:
        self.status_message = msg
        self.status_timer = duration

    def grant_xp(self, amount: int) -> None:
        gained = self.skills.add_xp(amount)
        if gained > 0:
            self.sync_player_stats(heal_delta=True)
            self.player.ki = self.player.max_ki
            self.level_up_flash = 0.35
            self.set_status(
                f"LEVEL UP! Lv.{self.skills.level} [{self.skills.bushido_rank}] (+{gained} SP — Press [K] for Skill Tree!)",
                4.2,
            )

    def gain_ki(self, base_amount: float) -> None:
        self.player.ki = min(self.player.max_ki, self.player.ki + base_amount * self.skills.ki_gain_multiplier)

    def tile_at(self, mx: int, my: int) -> str:
        if 0 <= my < self.height and 0 <= mx < self.width:
            return self.grid[my][mx]
        return "#"

    def is_solid(self, mx: int, my: int) -> bool:
        return self.tile_at(mx, my) in WALL_TILES

    def can_stand(self, x: float, y: float, radius: float = PLAYER_RADIUS) -> bool:
        for ox in (-radius, radius):
            for oy in (-radius, radius):
                if self.is_solid(int(x + ox), int(y + oy)):
                    return False
        return True

    def near_forge_shrine(self) -> bool:
        for prop in self.props:
            if prop.kind == "forge":
                if math.hypot(prop.x - self.player.x, prop.y - self.player.y) <= 2.4:
                    return True
        return False

    def cast_ray(
        self,
        origin_x: float,
        origin_y: float,
        ray_angle: float,
        max_dist: float = 24.0,
    ) -> RayHit:
        ray_dx = math.cos(ray_angle)
        ray_dy = math.sin(ray_angle)

        map_x = int(origin_x)
        map_y = int(origin_y)

        delta_x = abs(1.0 / ray_dx) if abs(ray_dx) > 1e-9 else 1e9
        delta_y = abs(1.0 / ray_dy) if abs(ray_dy) > 1e-9 else 1e9

        if ray_dx < 0:
            step_x = -1
            side_x = (origin_x - map_x) * delta_x
        else:
            step_x = 1
            side_x = (map_x + 1.0 - origin_x) * delta_x

        if ray_dy < 0:
            step_y = -1
            side_y = (origin_y - map_y) * delta_y
        else:
            step_y = 1
            side_y = (map_y + 1.0 - origin_y) * delta_y

        side = 0
        dist = 0.0
        for _ in range(72):
            if side_x < side_y:
                side_x += delta_x
                map_x += step_x
                side = 0
                dist = side_x - delta_x
            else:
                side_y += delta_y
                map_y += step_y
                side = 1
                dist = side_y - delta_y

            if dist >= max_dist:
                return RayHit(max_dist, ".", side, 0.0, map_x, map_y)

            tile = self.tile_at(map_x, map_y)
            if tile in WALL_TILES:
                hit_pos = origin_y + dist * ray_dy if side == 0 else origin_x + dist * ray_dx
                wall_u = hit_pos - math.floor(hit_pos)
                return RayHit(max(dist, 0.001), tile, side, wall_u, map_x, map_y)

        return RayHit(max_dist, "#", side, 0.0, map_x, map_y)

    def has_line_of_sight(self, x0: float, y0: float, x1: float, y1: float) -> bool:
        dx = x1 - x0
        dy = y1 - y0
        d = math.hypot(dx, dy)
        if d < 0.05:
            return True
        hit = self.cast_ray(x0, y0, math.atan2(dy, dx), max_dist=d + 0.1)
        return hit.distance >= d - 0.12

    def move_player(self, forward: float, strafe: float, turn: float, dt: float) -> None:
        if self.game_over or self.victory or self.forge_open or self.skills_open or self.help_open:
            self.is_moving = False
            return

        if turn != 0.0:
            self.player.angle = (self.player.angle + turn * self.TURN_SPEED * dt) % (2.0 * math.pi)

        speed_mult = self.skills.move_speed_multiplier
        if self.guard_timer > 0.0:
            speed_mult *= 0.55
        if self.shadow_cloak_timer > 0.0:
            speed_mult *= 1.45

        cos_a = math.cos(self.player.angle)
        sin_a = math.sin(self.player.angle)

        vx = (cos_a * forward * self.MOVE_SPEED - sin_a * strafe * self.STRAFE_SPEED) * speed_mult * dt
        vy = (sin_a * forward * self.MOVE_SPEED + cos_a * strafe * self.STRAFE_SPEED) * speed_mult * dt

        moved = False
        if self.can_stand(self.player.x + vx, self.player.y):
            self.player.x += vx
            moved = moved or abs(vx) > 1e-5
        if self.can_stand(self.player.x, self.player.y + vy):
            self.player.y += vy
            moved = moved or abs(vy) > 1e-5

        self.is_moving = moved
        target_lean = max(-1.0, min(1.0, strafe + turn * 0.65))
        self.strafe_lean += (target_lean - self.strafe_lean) * min(1.0, dt * 14.0)
        if moved:
            self.player.walk_bob += dt * 10.0
        else:
            self.player.walk_bob *= max(0.0, 1.0 - dt * 7.0)

    def toggle_camera(self) -> None:
        self.camera_mode = "1st" if self.camera_mode == "3rd" else "3rd"
        label = "3rd-Person Samurai View" if self.camera_mode == "3rd" else "1st-Person Blade Close-Up"
        self.set_status(f"Camera switched: {label}", 2.0)

    def toggle_forge(self) -> None:
        if self.game_over or self.victory:
            return
        self.forge_open = not self.forge_open
        if self.forge_open:
            self.skills_open = False
            self.help_open = False
            if self.near_forge_shrine():
                healed = self.player.max_hp - self.player.hp
                self.player.hp = self.player.max_hp
                if healed > 0:
                    self.set_status("Shrine blessing restored full HP! (20% Forge Discount active)", 3.0)

    def toggle_skills(self) -> None:
        if self.game_over or self.victory:
            return
        self.skills_open = not self.skills_open
        if self.skills_open:
            self.forge_open = False
            self.help_open = False

    def toggle_help(self) -> None:
        if self.game_over or self.victory:
            return
        self.help_open = not self.help_open
        if self.help_open:
            self.forge_open = False
            self.skills_open = False

    def trigger_flourish(self) -> None:
        """Chiburi — Ritual Blood-Flick! Flicks crimson blood off the katana & restores Ki."""
        if self.game_over or self.victory or self.forge_open or self.skills_open or self.help_open:
            return
        self.flourish_timer = 1.4
        if self.blade_blood > 0.12:
            self.spawn_combat_burst("blood", count=14, origin_x=0.55, origin_y=0.66)
            self.add_blood_stain(
                self.player.x + math.cos(self.player.angle) * 0.85,
                self.player.y + math.sin(self.player.angle) * 0.85,
                radius=0.36,
            )
            self.blade_blood = 0.0
            self.gain_ki(12.0)
            self.set_status("CHIBURI! Flicked blood from the blade (+12 Ki)", 2.2)
        else:
            self.set_status(
                f"Inspecting {self.katana.name} [{self.katana.rank_title}] - {self.katana.steel.name}",
                2.2,
            )

    def spawn_combat_burst(
        self,
        kind: str,
        count: int = 12,
        origin_x: float = 0.50,
        origin_y: float = 0.48,
    ) -> None:
        """Spawn animated crimson blood spray, spit/sweat droplets, or clash sparks."""
        glyphs_map = {
            "blood": (".", ",", "'", "*", ";", "`"),
            "spit": (".", ",", "'", "o", "`"),
            "spark": ("*", "+", "/", "\\", "'"),
        }
        glyphs = glyphs_map.get(kind, (".", "*"))
        for _ in range(count):
            ang = self.rng.uniform(0.0, 2.0 * math.pi)
            spd = self.rng.uniform(0.18, 0.72) if kind == "blood" else self.rng.uniform(0.22, 0.65)
            ttl = self.rng.uniform(0.28, 0.68) if kind != "spark" else self.rng.uniform(0.14, 0.30)
            self.particles.append(
                CombatParticle(
                    kind=kind,
                    sx=origin_x + self.rng.uniform(-0.04, 0.04),
                    sy=origin_y + self.rng.uniform(-0.04, 0.04),
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd - (0.18 if kind in ("blood", "spit") else 0.05),
                    ttl=ttl,
                    max_ttl=ttl,
                    glyph=self.rng.choice(glyphs),
                )
            )
        if len(self.particles) > 140:
            self.particles = self.particles[-140:]

    def add_blood_stain(self, x: float, y: float, radius: float = 0.44) -> None:
        self.blood_stains.append(BloodStain(x=x, y=y, radius=radius, intensity=1.0))
        if len(self.blood_stains) > 48:
            self.blood_stains = self.blood_stains[-48:]

    def trigger_guard(self) -> None:
        if self.game_over or self.victory or self.forge_open or self.skills_open or self.help_open:
            return
        if self.guard_timer <= 0.05:
            self.parry_window = 0.38
        self.guard_timer = 0.45

    def slash(self) -> bool:
        """Perform a 3-hit Katana melee combo slash (builds Ki & procs Ambush/Precision crits)."""
        if self.game_over or self.victory or self.forge_open or self.skills_open or self.help_open:
            return False
        if self.swing_cooldown > 0.0:
            return False

        self.flourish_timer = 0.0
        self.guard_timer = 0.0
        self.swing_duration = min(0.24, self.katana.swing_cooldown * 0.88)
        self.swing_timer = self.swing_duration
        self.swing_cooldown = self.katana.swing_cooldown

        if self.combo_timer > 0.0:
            self.swing_style = (self.swing_style + 1) % 3
        else:
            self.swing_style = 0

        is_finisher = self.swing_style == 2
        base_dmg = int(self.katana.slash_damage * (1.28 if is_finisher else 1.0))

        # Shadow Step Ambush Crit!
        forced_crit = False
        if self.ambush_ready:
            forced_crit = True
            base_dmg = int(base_dmg * (self.skills.damage_multiplier("shadow_step") / 2.0))
            self.ambush_ready = False
            self.shadow_cloak_timer = 0.0

        hits = self._apply_melee_strike(
            base_dmg,
            self.katana.attack_reach,
            arc_half=0.64,
            knockback=0.45,
            forced_crit=forced_crit,
            label="AMBUSH CRIT!" if forced_crit else "Slashed",
        )
        if hits > 0:
            self.combo_count += hits
            self.combo_timer = 2.6
            self.gain_ki(14.0 * hits)
        return True

    def use_skill_slot(self, slot: str) -> bool:
        sdef = ACTIVE_BY_SLOT.get(slot)
        if sdef is None:
            return False
        return self.use_skill(sdef.id)

    def iaijutsu_dash(self) -> bool:
        """Backward-compatible shortcut for Skill [1] Iaijutsu Flash."""
        return self.use_skill("iaijutsu")

    def use_skill(self, skill_id: str) -> bool:
        """Activate one of the 5 Samurai Active Combat Arts."""
        if self.game_over or self.victory or self.forge_open or self.skills_open or self.help_open:
            return False
        if skill_id not in ACTIVE_BY_ID:
            return False

        sdef = ACTIVE_BY_ID[skill_id]
        cd = self.skill_cooldowns.get(skill_id, 0.0)
        if cd > 0.0:
            self.set_status(f"{sdef.name} recharging ({cd:.1f}s)!", 1.3)
            return False

        cost = self.skills.ki_cost(skill_id)
        if self.player.ki < cost:
            self.set_status(f"Not enough Ki for {sdef.name}! ({int(self.player.ki)}/{cost} Ki)", 1.5)
            return False

        self.player.ki -= cost
        self.skill_cooldowns[skill_id] = self.skills.cooldown(skill_id, katana_spirit=self.katana.spirit)
        self.flourish_timer = 0.0
        self.guard_timer = 0.0

        dmg_mult = self.skills.damage_multiplier(skill_id)

        if skill_id == "iaijutsu":
            self.dash_timer = 0.22
            self.dash_dir = (math.cos(self.player.angle), math.sin(self.player.angle))
            self.swing_style = 2
            self.swing_duration = 0.24
            self.swing_timer = 0.24
            dmg = int(self.katana.slash_damage * dmg_mult)
            hits = self._apply_melee_strike(dmg, self.katana.attack_reach + 1.2, 0.72, knockback=0.85, label="IAIJUTSU")
            if hits > 0:
                self.combo_count += hits
                self.combo_timer = 3.0
                self.set_status(f"[1] IAIJUTSU FLASH! Cleaved {hits} foe(s)!", 1.9)
            else:
                self.set_status("[1] IAIJUTSU FLASH!", 1.2)
            return True

        if skill_id == "whirlwind":
            self.whirlwind_timer = 0.36
            self.swing_style = 0
            self.swing_duration = 0.30
            self.swing_timer = 0.30
            dmg = int(self.katana.slash_damage * dmg_mult)
            # Full 360-degree cyclone arc (pi radians half-arc)!
            hits = self._apply_melee_strike(
                dmg,
                self.katana.attack_reach + 0.85,
                arc_half=math.pi + 0.01,
                knockback=1.05,
                label="WHIRLWIND",
            )
            if hits > 0:
                self.combo_count += hits
                self.combo_timer = 3.0
                self.set_status(f"[2] WHIRLWIND CLEAVE! Struck {hits} surrounding foe(s)!", 2.0)
            else:
                self.set_status("[2] WHIRLWIND CLEAVE!", 1.3)
            return True

        if skill_id == "spirit_wave":
            self.swing_style = 1
            self.swing_duration = 0.22
            self.swing_timer = 0.22
            dmg = int(self.katana.slash_damage * dmg_mult)
            dx = math.cos(self.player.angle)
            dy = math.sin(self.player.angle)
            self.projectiles.append(
                SpiritProjectile(
                    x=self.player.x + dx * 0.45,
                    y=self.player.y + dy * 0.45,
                    dx=dx,
                    dy=dy,
                    damage=dmg,
                )
            )
            self.set_status(f"[3] SPIRIT WAVE unleashed! ({dmg} DMG piercing arc)", 1.6)
            return True

        if skill_id == "shadow_step":
            duration = 3.2 + (self.skills.skill_level("shadow_step") - 1) * 0.5
            self.shadow_cloak_timer = duration
            self.ambush_ready = True
            # Smoke-vanish: enemies lose aggro + brief quick blink forward!
            for e in self.enemies:
                if e.alive and not e.passive:
                    e.alerted = False
            bx = self.player.x + math.cos(self.player.angle) * 0.9
            by = self.player.y + math.sin(self.player.angle) * 0.9
            if self.can_stand(bx, self.player.y):
                self.player.x = bx
            if self.can_stand(self.player.x, by):
                self.player.y = by
            self.set_status(f"[4] SHADOW STEP! Cloaked {duration:.1f}s - Next slash = 2x AMBUSH CRIT!", 2.5)
            return True

        if skill_id == "dragon_tempest":
            self.tempest_timer = 0.55
            self.swing_style = 2
            self.swing_duration = 0.36
            self.swing_timer = 0.36
            dmg = int(self.katana.slash_damage * dmg_mult)
            hits = self._apply_melee_strike(
                dmg,
                reach=6.5,
                arc_half=math.pi + 0.01,
                knockback=1.25,
                stun_duration=1.8,
                label="DRAGON TEMPEST",
            )
            if hits > 0:
                self.combo_count += hits
                self.combo_timer = 3.5
                self.set_status(f"[5] DRAGON TEMPEST ULTIMATE! Obliterated {hits} foe(s)!", 2.8)
            else:
                self.set_status("[5] DRAGON TEMPEST UNLEASHED!", 1.8)
            return True

        return False

    def _damage_enemy(
        self,
        enemy: Enemy,
        base_damage: int,
        knockback: float = 0.4,
        forced_crit: bool = False,
        stun_duration: float = 0.0,
        label: str = "Slashed",
    ) -> None:
        aura_id = self.katana.aura_id
        spirit_scale = 1.0 + (self.katana.spirit - 1) * 0.25

        final_dmg = base_damage
        tags: List[str] = []

        # Critical Hit (Lethal Precision passive or Shadow Step Ambush!)
        if forced_crit or self.rng.random() < self.skills.crit_chance:
            final_dmg = int(final_dmg * 2.0)
            tags.append("CRIT!")

        # Elemental katana procs
        if aura_id == "flame":
            enemy.burn_timer = 3.0 * spirit_scale
            enemy.burn_tick = 0.55
            tags.append("BURN")
        elif aura_id == "frost":
            enemy.slow_timer = 3.5 * spirit_scale
            tags.append("CHILL")
        elif aura_id == "lightning":
            if self.rng.random() < (0.30 + 0.06 * (self.katana.spirit - 1)):
                final_dmg = int(final_dmg * 1.45)
                enemy.stun_timer = max(enemy.stun_timer, 0.9)
                tags.append("THUNDER")

        if stun_duration > 0.0:
            enemy.stun_timer = max(enemy.stun_timer, stun_duration)
            tags.append("STUN")

        enemy.hp -= final_dmg
        enemy.hurt_timer = 0.18
        if not enemy.passive:
            enemy.alerted = True

        # Visceral combat feedback: crimson blood spray, spit droplets, bloody blade & floor splatter!
        self.blade_blood = min(1.0, self.blade_blood + 0.35)
        self.spawn_combat_burst("blood", count=14 if forced_crit else 9, origin_x=0.50, origin_y=0.46)
        self.spawn_combat_burst("spit", count=5, origin_x=0.50, origin_y=0.42)
        if forced_crit or "CRIT!" in tags:
            self.spawn_combat_burst("spark", count=8, origin_x=0.50, origin_y=0.48)
        self.add_blood_stain(enemy.x, enemy.y, radius=0.38 if enemy.hp > 0 else 0.62)

        # Knockback away from Samurai
        if not enemy.passive and knockback > 0.0:
            dx = enemy.x - self.player.x
            dy = enemy.y - self.player.y
            dist = max(0.05, math.hypot(dx, dy))
            kx = enemy.x + (dx / dist) * knockback
            ky = enemy.y + (dy / dist) * knockback
            if self.can_stand(kx, enemy.y, radius=0.22):
                enemy.x = kx
            if self.can_stand(enemy.x, ky, radius=0.22):
                enemy.y = ky

        self.hit_flash = 0.14
        if enemy.hp <= 0:
            self._on_enemy_defeated(enemy)
        else:
            tag_str = f" [{' '.join(tags)}]" if tags else ""
            self.set_status(
                f"{label} {enemy.name} for {final_dmg} DMG{tag_str} ({enemy.hp}/{enemy.max_hp} HP)",
                1.6,
            )

    def _apply_melee_strike(
        self,
        damage: int,
        reach: float,
        arc_half: float,
        knockback: float,
        forced_crit: bool = False,
        stun_duration: float = 0.0,
        label: str = "Slashed",
    ) -> int:
        hits = 0
        for enemy in self.enemies:
            if not enemy.alive:
                continue
            dx = enemy.x - self.player.x
            dy = enemy.y - self.player.y
            dist = math.hypot(dx, dy)
            if dist > reach or dist < 0.05:
                continue

            if arc_half < math.pi:
                ang_diff = normalize_angle(math.atan2(dy, dx) - self.player.angle)
                if abs(ang_diff) > arc_half:
                    continue
            if not self.has_line_of_sight(self.player.x, self.player.y, enemy.x, enemy.y):
                continue

            self._damage_enemy(
                enemy,
                damage,
                knockback=knockback,
                forced_crit=forced_crit,
                stun_duration=stun_duration,
                label=label,
            )
            hits += 1
        return hits

    def _on_enemy_defeated(self, enemy: Enemy) -> None:
        enemy.alive = False
        self.player.koban += enemy.koban_drop
        self.player.spirit_orbs += enemy.orb_drop
        self.score += enemy.koban_drop * 3
        self.gain_ki(20.0)
        self.blade_blood = 1.0
        self.spawn_combat_burst("blood", count=24, origin_x=0.50, origin_y=0.48)
        self.spawn_combat_burst("spit", count=8, origin_x=0.50, origin_y=0.44)
        self.add_blood_stain(enemy.x, enemy.y, radius=0.72)
        if not enemy.passive:
            self.kills += 1

        orb_txt = f" +{enemy.orb_drop} Orb" if enemy.orb_drop else ""
        self.set_status(
            f"{enemy.name} vanquished! +{enemy.koban_drop} Koban +{enemy.xp_drop} XP{orb_txt}",
            2.4,
        )
        self.grant_xp(enemy.xp_drop)

    def update(self, dt: float) -> None:
        if self.game_over or self.victory:
            return
        dt = min(dt, 0.1)
        if self.forge_open or self.skills_open or self.help_open:
            return

        self.elapsed_time += dt
        self.swing_timer = max(0.0, self.swing_timer - dt)
        self.swing_cooldown = max(0.0, self.swing_cooldown - dt)
        for sid in self.skill_cooldowns:
            if self.skill_cooldowns[sid] > 0.0:
                self.skill_cooldowns[sid] = max(0.0, self.skill_cooldowns[sid] - dt)

        self.whirlwind_timer = max(0.0, self.whirlwind_timer - dt)
        self.tempest_timer = max(0.0, self.tempest_timer - dt)
        if self.shadow_cloak_timer > 0.0:
            self.shadow_cloak_timer = max(0.0, self.shadow_cloak_timer - dt)
            if self.shadow_cloak_timer <= 0.0:
                self.ambush_ready = False

        self.guard_timer = max(0.0, self.guard_timer - dt)
        self.parry_window = max(0.0, self.parry_window - dt)
        self.flourish_timer = max(0.0, self.flourish_timer - dt)
        self.damage_flash = max(0.0, self.damage_flash - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.parry_flash = max(0.0, self.parry_flash - dt)
        self.pickup_flash = max(0.0, self.pickup_flash - dt)
        self.level_up_flash = max(0.0, self.level_up_flash - dt)
        if self.status_timer > 0.0:
            self.status_timer = max(0.0, self.status_timer - dt)
        if self.combo_timer > 0.0:
            self.combo_timer = max(0.0, self.combo_timer - dt)
            if self.combo_timer <= 0.0:
                self.combo_count = 0

        # Passive Ki regeneration + Iron Body HP regeneration
        self.gain_ki(6.5 * dt)
        regen = self.skills.hp_regen_per_sec
        if regen > 0.0 and self.player.hp < self.player.max_hp:
            self._hp_regen_accum += regen * dt
            if self._hp_regen_accum >= 1.0:
                heal = int(self._hp_regen_accum)
                self._hp_regen_accum -= heal
                self.player.hp = min(self.player.max_hp, self.player.hp + heal)

        # Active dash burst
        if self.dash_timer > 0.0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            dash_speed = 11.8 * self.skills.move_speed_multiplier
            vx = self.dash_dir[0] * dash_speed * dt
            vy = self.dash_dir[1] * dash_speed * dt
            if self.can_stand(self.player.x + vx, self.player.y):
                self.player.x += vx
            if self.can_stand(self.player.x, self.player.y + vy):
                self.player.y += vy

        self._update_particles(dt)
        self._update_projectiles(dt)
        self._update_props()
        self._update_enemies(dt)
        self._check_realm_gate()

    def _update_particles(self, dt: float) -> None:
        alive: List[CombatParticle] = []
        for pt in self.particles:
            pt.ttl -= dt
            if pt.ttl <= 0.0:
                continue
            pt.sx += pt.vx * dt
            pt.sy += pt.vy * dt
            if pt.kind in ("blood", "spit"):
                pt.vy += 1.45 * dt  # gravity pulls blood & spit droplets downward!
            alive.append(pt)
        self.particles = alive

    def _update_projectiles(self, dt: float) -> None:
        alive_proj: List[SpiritProjectile] = []
        for proj in self.projectiles:
            if not proj.alive:
                continue
            proj.ttl -= dt
            if proj.ttl <= 0.0:
                proj.alive = False
                continue

            # Sub-step movement so fast waves never tunnel through enemies/walls
            steps = 3
            step_dt = dt / steps
            for _ in range(steps):
                nx = proj.x + proj.dx * proj.speed * step_dt
                ny = proj.y + proj.dy * proj.speed * step_dt
                if self.is_solid(int(nx), int(ny)):
                    proj.alive = False
                    break
                proj.x, proj.y = nx, ny

                for idx, enemy in enumerate(self.enemies):
                    if not enemy.alive or idx in proj.hit_enemies:
                        continue
                    if math.hypot(enemy.x - proj.x, enemy.y - proj.y) <= 0.62:
                        proj.hit_enemies.add(idx)
                        self._damage_enemy(enemy, proj.damage, knockback=0.55, label="SPIRIT WAVE")
                        self.combo_count += 1
                        self.combo_timer = 2.6

            if proj.alive:
                alive_proj.append(proj)
        self.projectiles = alive_proj

    def _update_props(self) -> None:
        for prop in self.props:
            if prop.collected or prop.kind == "forge":
                continue
            dist = math.hypot(prop.x - self.player.x, prop.y - self.player.y)
            if dist < 0.68:
                if prop.kind == "chest":
                    gold = 95 + self.realm_index * 35
                    self.player.koban += gold
                    self.score += gold * 2
                    self.set_status(f"Opened Koban Chest! +{gold} Koban +25 XP (Press [U] to Forge)", 2.8)
                    self.grant_xp(25)
                elif prop.kind == "orb":
                    self.player.spirit_orbs += 1
                    self.score += 200
                    self.set_status("Claimed SPIRIT ORB! Imbue elemental auras in Forge [U]", 2.8)
                    self.grant_xp(30)
                elif prop.kind == "tea":
                    if self.player.hp >= self.player.max_hp:
                        continue
                    self.player.hp = min(self.player.max_hp, self.player.hp + 45)
                    self.set_status("Drank Matcha Elixir! +45 HP", 2.0)
                elif prop.kind == "seal":
                    self.player.has_seal = True
                    self.score += 350
                    self.set_status("SACRED JADE SEAL claimed! The Torii Gate (G) is unlocked!", 3.5)
                    self.grant_xp(50)

                prop.collected = True
                self.pickup_flash = 0.16

    def _update_enemies(self, dt: float) -> None:
        burn_dps = int(9 + (self.katana.spirit - 1) * 4)

        for enemy in self.enemies:
            if not enemy.alive:
                continue

            enemy.bob_phase += dt * 4.5
            enemy.hurt_timer = max(0.0, enemy.hurt_timer - dt)
            enemy.attack_cooldown = max(0.0, enemy.attack_cooldown - dt)
            enemy.slow_timer = max(0.0, enemy.slow_timer - dt)
            enemy.stun_timer = max(0.0, enemy.stun_timer - dt)

            if enemy.burn_timer > 0.0:
                enemy.burn_timer = max(0.0, enemy.burn_timer - dt)
                enemy.burn_tick -= dt
                if enemy.burn_tick <= 0.0:
                    enemy.burn_tick = 0.65
                    enemy.hp -= burn_dps
                    enemy.hurt_timer = 0.10
                    if enemy.hp <= 0:
                        self._on_enemy_defeated(enemy)
                        continue

            if enemy.passive or enemy.stun_timer > 0.0:
                continue

            # Shadow Cloak hides Samurai from enemy vision!
            if self.shadow_cloak_timer > 0.0:
                continue

            dx = self.player.x - enemy.x
            dy = self.player.y - enemy.y
            dist = math.hypot(dx, dy)

            detect_range = 8.8 if self.player.lantern_on else 5.2
            if not enemy.alerted:
                if dist <= detect_range and self.has_line_of_sight(enemy.x, enemy.y, self.player.x, self.player.y):
                    enemy.alerted = True
                else:
                    continue

            if dist <= enemy.attack_range:
                if enemy.attack_cooldown <= 0.0:
                    enemy.attack_cooldown = 1.10
                    if self.dash_timer > 0.0:
                        continue
                    if self.parry_window > 0.0:
                        reflect = int((18 + self.katana.spirit * 8) * self.skills.parry_bonus_multiplier)
                        enemy.hp -= reflect
                        enemy.stun_timer = 1.25
                        enemy.hurt_timer = 0.22
                        self.player.koban += 25
                        self.gain_ki(30.0)
                        self.parry_flash = 0.22
                        self.spawn_combat_burst("spark", count=14, origin_x=0.50, origin_y=0.48)
                        self.spawn_combat_burst("spit", count=5, origin_x=0.50, origin_y=0.44)
                        self.spawn_combat_burst("blood", count=8, origin_x=0.50, origin_y=0.46)
                        self.set_status(
                            f"PERFECT PARRY! Countered {enemy.name} for {reflect} DMG (+25 Koban +30 Ki)",
                            2.2,
                        )
                        self.grant_xp(20)
                        if enemy.hp <= 0:
                            self._on_enemy_defeated(enemy)
                    elif self.guard_timer > 0.0:
                        reduced = max(2, int(enemy.damage * 0.22))
                        self.player.hp = max(0, self.player.hp - reduced)
                        self.gain_ki(10.0)
                        self.parry_flash = 0.12
                        self.spawn_combat_burst("spark", count=7, origin_x=0.50, origin_y=0.52)
                        self.set_status(f"Guarded {enemy.name}'s strike (-{reduced} HP)", 1.5)
                    else:
                        self.player.hp = max(0, self.player.hp - enemy.damage)
                        self.damage_flash = 0.24
                        self.spawn_combat_burst("blood", count=16, origin_x=0.48, origin_y=0.55)
                        self.spawn_combat_burst("spit", count=6, origin_x=0.48, origin_y=0.50)
                        self.add_blood_stain(self.player.x, self.player.y, radius=0.42)
                        self.set_status(f"Cut by {enemy.name}! (-{enemy.damage} HP)", 1.6)
                        if self.player.hp <= 0:
                            self.game_over = True
                            return
            else:
                move_speed = enemy.speed * (0.55 if enemy.slow_timer > 0.0 else 1.0)
                step = move_speed * dt
                nx = (dx / dist) * step
                ny = (dy / dist) * step

                if enemy.kind == "ninja":
                    weave = math.sin(enemy.bob_phase * 1.6) * 0.55 * step
                    nx += (-dy / dist) * weave
                    ny += (dx / dist) * weave

                for other in self.enemies:
                    if other is enemy or not other.alive:
                        continue
                    odx = enemy.x - other.x
                    ody = enemy.y - other.y
                    od = math.hypot(odx, ody)
                    if 0.01 < od < 0.70:
                        nx += (odx / od) * 0.9 * dt
                        ny += (ody / od) * 0.9 * dt

                if self.can_stand(enemy.x + nx, enemy.y, radius=0.22):
                    enemy.x += nx
                if self.can_stand(enemy.x, enemy.y + ny, radius=0.22):
                    enemy.y += ny

    def _check_realm_gate(self) -> None:
        gx, gy = self.gate_pos
        if math.hypot(self.player.x - gx, self.player.y - gy) >= 0.72:
            return

        boss_alive = any(e.alive and e.kind == "shogun" for e in self.enemies)
        if boss_alive:
            if self.status_timer <= 0.1:
                self.set_status("TORII SEALED! Defeat Kurogane, the Demon Shogun first!", 2.2)
            return
        if not self.player.has_seal:
            if self.status_timer <= 0.1:
                self.set_status("TORII SEALED! Claim the Sacred Jade Seal (J) first!", 2.2)
            return

        self.score += 600
        self.grant_xp(120)
        if self.realm_index + 1 < len(REALMS):
            self.load_realm(self.realm_index + 1, keep_inventory=True)
        else:
            self.victory = True

    def remaining_hostiles(self) -> int:
        return sum(1 for e in self.enemies if e.alive and not e.passive)


def normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle
