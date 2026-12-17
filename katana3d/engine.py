"""Core 3D raycaster, Samurai combat, elemental effects, AI, and Forge integration."""

from dataclasses import dataclass
import math
import random
from typing import List, Optional, Tuple

from katana3d.katana import KatanaConfig
from katana3d.realms import REALMS, RealmDef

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
    attack_range: float = 1.05
    attack_cooldown: float = 0.0
    hurt_timer: float = 0.0
    burn_timer: float = 0.0
    burn_tick: float = 0.0
    slow_timer: float = 0.0
    stun_timer: float = 0.0
    alerted: bool = False
    alive: bool = True
    passive: bool = False   # True for training dummies
    bob_phase: float = 0.0


@dataclass
class WorldProp:
    kind: str       # 'forge', 'chest', 'orb', 'tea', 'seal'
    x: float
    y: float
    collected: bool = False


@dataclass
class SamuraiPlayer:
    x: float
    y: float
    angle: float
    hp: int = 120
    max_hp: int = 120
    koban: int = 150
    spirit_orbs: int = 1
    has_seal: bool = False
    lantern_on: bool = True
    walk_bob: float = 0.0


class SamuraiEngine:
    """Complete simulation engine for KATANA TERMINAL 3D."""

    FOV: float = math.pi / 3.0
    PLAYER_RADIUS: float = 0.24
    MOVE_SPEED: float = 3.9
    STRAFE_SPEED: float = 3.1
    TURN_SPEED: float = 2.6

    def __init__(
        self,
        realm_index: int = 0,
        katana: Optional[KatanaConfig] = None,
        rng_seed: Optional[int] = None,
    ) -> None:
        self.rng = random.Random(rng_seed)
        self.katana: KatanaConfig = katana if katana is not None else KatanaConfig()

        self.realm_index: int = realm_index
        self.realm_def: RealmDef = REALMS[realm_index]
        self.grid: List[List[str]] = []
        self.width: int = 0
        self.height: int = 0

        self.player: SamuraiPlayer = SamuraiPlayer(2.5, 2.5, 0.0)
        self.enemies: List[Enemy] = []
        self.props: List[WorldProp] = []
        self.gate_pos: Tuple[float, float] = (0.0, 0.0)

        # Stats
        self.score: int = 0
        self.kills: int = 0
        self.elapsed_time: float = 0.0
        self.combo_count: int = 0
        self.combo_timer: float = 0.0

        # Sword animation & combat state
        self.swing_timer: float = 0.0
        self.swing_duration: float = 0.24
        self.swing_style: int = 0        # 0=right-to-left, 1=left-to-right, 2=overhead cleave
        self.swing_cooldown: float = 0.0

        self.dash_timer: float = 0.0
        self.dash_cooldown: float = 0.0
        self.dash_dir: Tuple[float, float] = (1.0, 0.0)

        self.guard_timer: float = 0.0    # > 0 while holding guard/parry stance
        self.parry_window: float = 0.0   # > 0 for perfect parry reflect

        self.flourish_timer: float = 0.0  # > 0 when inspecting / twirling katana

        # Feedback timers
        self.damage_flash: float = 0.0
        self.hit_flash: float = 0.0
        self.parry_flash: float = 0.0
        self.pickup_flash: float = 0.0
        self.status_message: str = ""
        self.status_timer: float = 0.0

        # UI/Mode flags
        self.show_minimap: bool = True
        self.forge_open: bool = False
        self.help_open: bool = False
        self.camera_mode: str = "3rd"  # '3rd' (full Samurai visible) or '1st' (close-up blade)
        self.is_moving: bool = False
        self.game_over: bool = False
        self.victory: bool = False

        self.load_realm(realm_index, keep_inventory=False)

    def load_realm(self, realm_index: int, keep_inventory: bool = True) -> None:
        self.realm_index = realm_index
        self.realm_def = REALMS[realm_index]
        raw = self.realm_def.grid
        self.height = len(raw)
        self.width = len(raw[0])
        self.grid = []
        self.enemies = []
        self.props = []

        start_x, start_y, start_angle = self.realm_def.player_start
        prev_hp = min(120, self.player.hp + 25) if keep_inventory else 120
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
            koban=prev_koban,
            spirit_orbs=prev_orbs,
            has_seal=False,
            lantern_on=prev_lantern,
        )
        self.swing_timer = 0.0
        self.dash_timer = 0.0
        self.guard_timer = 0.0
        self.flourish_timer = 0.0
        self.damage_flash = 0.0
        self.hit_flash = 0.0
        self.parry_flash = 0.0
        self.pickup_flash = 0.0
        self.game_over = False
        self.victory = False
        self.set_status(f"{self.realm_def.name} - {self.realm_def.subtitle}", 5.0)

    def restart(self, reset_katana: bool = False) -> None:
        if reset_katana:
            self.katana = KatanaConfig()
        self.score = 0
        self.kills = 0
        self.elapsed_time = 0.0
        self.combo_count = 0
        self.combo_timer = 0.0
        self.forge_open = False
        self.load_realm(0, keep_inventory=False)

    def set_status(self, msg: str, duration: float = 2.6) -> None:
        self.status_message = msg
        self.status_timer = duration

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
        if self.game_over or self.victory or self.forge_open or self.help_open:
            self.is_moving = False
            return

        if turn != 0.0:
            self.player.angle = (self.player.angle + turn * self.TURN_SPEED * dt) % (2.0 * math.pi)

        speed_mult = 0.55 if self.guard_timer > 0.0 else 1.0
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
        if moved:
            self.player.walk_bob += dt * 10.0
        else:
            self.player.walk_bob *= max(0.0, 1.0 - dt * 7.0)

    def toggle_camera(self) -> None:
        self.camera_mode = "1st" if self.camera_mode == "3rd" else "3rd"
        label = "3rd-Person Samurai View" if self.camera_mode == "3rd" else "1st-Person Blade Close-Up"
        self.set_status(f"Camera switched: {label}", 2.0)

    def toggle_help(self) -> None:
        if self.game_over or self.victory:
            return
        self.help_open = not self.help_open
        if self.help_open:
            self.forge_open = False

    def toggle_forge(self) -> None:
        if self.game_over or self.victory:
            return
        self.forge_open = not self.forge_open
        if self.forge_open and self.near_forge_shrine():
            healed = self.player.max_hp - self.player.hp
            self.player.hp = self.player.max_hp
            if healed > 0:
                self.set_status("Shrine blessing restored full HP! (20% Forge Discount active)", 3.0)

    def trigger_flourish(self) -> None:
        if self.game_over or self.victory or self.forge_open:
            return
        self.flourish_timer = 1.6
        self.set_status(
            f"Inspecting {self.katana.name} [{self.katana.rank_title}] - {self.katana.steel.name} / {self.katana.aura.name}",
            2.4,
        )

    def trigger_guard(self) -> None:
        if self.game_over or self.victory or self.forge_open:
            return
        if self.guard_timer <= 0.05:
            self.parry_window = 0.38
        self.guard_timer = 0.45

    def slash(self) -> bool:
        """Perform a katana melee combo slash."""
        if self.game_over or self.victory or self.forge_open or self.swing_cooldown > 0.0:
            return False

        self.flourish_timer = 0.0
        self.guard_timer = 0.0
        self.swing_duration = min(0.24, self.katana.swing_cooldown * 0.88)
        self.swing_timer = self.swing_duration
        self.swing_cooldown = self.katana.swing_cooldown

        # Advance 3-hit combo style
        if self.combo_timer > 0.0:
            self.swing_style = (self.swing_style + 1) % 3
        else:
            self.swing_style = 0

        is_finisher = self.swing_style == 2
        base_dmg = int(self.katana.slash_damage * (1.28 if is_finisher else 1.0))
        reach = self.katana.attack_reach
        arc_half = 0.62  # Generous samurai horizontal slash arc (~70 deg)

        hits = self._apply_melee_strike(base_dmg, reach, arc_half, knockback=0.45)
        if hits > 0:
            self.combo_count += hits
            self.combo_timer = 2.6
        return True

    def iaijutsu_dash(self) -> bool:
        """High-speed Iaijutsu dash-slash lunging forward through enemies."""
        if self.game_over or self.victory or self.forge_open or self.dash_cooldown > 0.0:
            return False

        self.flourish_timer = 0.0
        self.guard_timer = 0.0
        self.dash_timer = 0.20
        self.dash_cooldown = self.katana.dash_cooldown
        self.dash_dir = (math.cos(self.player.angle), math.sin(self.player.angle))
        self.swing_style = 2
        self.swing_duration = 0.24
        self.swing_timer = 0.24

        # Immediate wide forward strike + dash burst
        hits = self._apply_melee_strike(
            self.katana.dash_damage,
            self.katana.attack_reach + 1.15,
            arc_half=0.72,
            knockback=0.85,
        )
        if hits > 0:
            self.combo_count += hits
            self.combo_timer = 3.0
            self.set_status(f"IAIJUTSU FLASH! Struck {hits} foe(s)!", 1.8)
        else:
            self.set_status("IAIJUTSU DASH!", 1.1)
        return True

    def _apply_melee_strike(
        self,
        damage: int,
        reach: float,
        arc_half: float,
        knockback: float,
    ) -> int:
        hits = 0
        aura_id = self.katana.aura_id
        spirit_scale = 1.0 + (self.katana.spirit - 1) * 0.25

        for enemy in self.enemies:
            if not enemy.alive:
                continue
            dx = enemy.x - self.player.x
            dy = enemy.y - self.player.y
            dist = math.hypot(dx, dy)
            if dist > reach or dist < 0.05:
                continue

            ang_diff = normalize_angle(math.atan2(dy, dx) - self.player.angle)
            if abs(ang_diff) > arc_half:
                continue
            if not self.has_line_of_sight(self.player.x, self.player.y, enemy.x, enemy.y):
                continue

            final_dmg = damage
            extra_note = ""

            # Elemental katana effects
            if aura_id == "flame":
                enemy.burn_timer = 3.0 * spirit_scale
                enemy.burn_tick = 0.55
                extra_note = " [BURN]"
            elif aura_id == "frost":
                enemy.slow_timer = 3.5 * spirit_scale
                extra_note = " [CHILL]"
            elif aura_id == "lightning":
                if self.rng.random() < (0.30 + 0.06 * (self.katana.spirit - 1)):
                    final_dmg = int(final_dmg * 1.55)
                    enemy.stun_timer = 0.85
                    extra_note = " [THUNDER CRIT!]"

            enemy.hp -= final_dmg
            enemy.hurt_timer = 0.18
            if not enemy.passive:
                enemy.alerted = True

            # Knockback away from samurai
            if not enemy.passive:
                kx = enemy.x + (dx / dist) * knockback
                ky = enemy.y + (dy / dist) * knockback
                if self.can_stand(kx, enemy.y, radius=0.22):
                    enemy.x = kx
                if self.can_stand(enemy.x, ky, radius=0.22):
                    enemy.y = ky

            hits += 1
            self.hit_flash = 0.14

            if enemy.hp <= 0:
                self._on_enemy_defeated(enemy)
            else:
                self.set_status(
                    f"Slashed {enemy.name} for {final_dmg} DMG{extra_note} ({enemy.hp}/{enemy.max_hp} HP)",
                    1.6,
                )
        return hits

    def _on_enemy_defeated(self, enemy: Enemy) -> None:
        enemy.alive = False
        self.player.koban += enemy.koban_drop
        self.player.spirit_orbs += enemy.orb_drop
        self.score += enemy.koban_drop * 3
        if not enemy.passive:
            self.kills += 1

        orb_txt = f" +{enemy.orb_drop} Spirit Orb!" if enemy.orb_drop else ""
        self.set_status(
            f"{enemy.name} vanquished! +{enemy.koban_drop} Koban{orb_txt}",
            2.4,
        )

    def update(self, dt: float) -> None:
        if self.game_over or self.victory:
            return
        dt = min(dt, 0.1)
        if self.forge_open or self.help_open:
            return

        self.elapsed_time += dt
        self.swing_timer = max(0.0, self.swing_timer - dt)
        self.swing_cooldown = max(0.0, self.swing_cooldown - dt)
        self.dash_cooldown = max(0.0, self.dash_cooldown - dt)
        self.guard_timer = max(0.0, self.guard_timer - dt)
        self.parry_window = max(0.0, self.parry_window - dt)
        self.flourish_timer = max(0.0, self.flourish_timer - dt)
        self.damage_flash = max(0.0, self.damage_flash - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.parry_flash = max(0.0, self.parry_flash - dt)
        self.pickup_flash = max(0.0, self.pickup_flash - dt)
        if self.status_timer > 0.0:
            self.status_timer = max(0.0, self.status_timer - dt)
        if self.combo_timer > 0.0:
            self.combo_timer = max(0.0, self.combo_timer - dt)
            if self.combo_timer <= 0.0:
                self.combo_count = 0

        # Active dash movement burst
        if self.dash_timer > 0.0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            dash_speed = 11.5
            vx = self.dash_dir[0] * dash_speed * dt
            vy = self.dash_dir[1] * dash_speed * dt
            if self.can_stand(self.player.x + vx, self.player.y):
                self.player.x += vx
            if self.can_stand(self.player.x, self.player.y + vy):
                self.player.y += vy

        self._update_props()
        self._update_enemies(dt)
        self._check_realm_gate()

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
                    self.set_status(f"Opened Koban Chest! +{gold} Koban (Press [U] to Forge)", 2.8)
                elif prop.kind == "orb":
                    self.player.spirit_orbs += 1
                    self.score += 200
                    self.set_status("Claimed SPIRIT ORB! Imbue elemental auras in Forge [U]", 2.8)
                elif prop.kind == "tea":
                    if self.player.hp >= self.player.max_hp:
                        continue
                    self.player.hp = min(self.player.max_hp, self.player.hp + 45)
                    self.set_status("Drank Matcha Elixir! +45 HP", 2.0)
                elif prop.kind == "seal":
                    self.player.has_seal = True
                    self.score += 350
                    self.set_status("SACRED JADE SEAL claimed! The Torii Gate (G) is unlocked!", 3.5)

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

            # Burn damage over time (Flame Katana)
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
                    # Dash grants brief i-frames
                    if self.dash_timer > 0.0:
                        continue
                    if self.parry_window > 0.0:
                        # Perfect Parry!
                        reflect = int(18 + self.katana.spirit * 8)
                        enemy.hp -= reflect
                        enemy.stun_timer = 1.15
                        enemy.hurt_timer = 0.22
                        self.player.koban += 25
                        self.parry_flash = 0.22
                        self.set_status(
                            f"PERFECT PARRY! Countered {enemy.name} for {reflect} DMG (+25 Koban)",
                            2.2,
                        )
                        if enemy.hp <= 0:
                            self._on_enemy_defeated(enemy)
                    elif self.guard_timer > 0.0:
                        reduced = max(2, int(enemy.damage * 0.22))
                        self.player.hp = max(0, self.player.hp - reduced)
                        self.parry_flash = 0.12
                        self.set_status(f"Guarded {enemy.name}'s strike (-{reduced} HP)", 1.5)
                    else:
                        self.player.hp = max(0, self.player.hp - enemy.damage)
                        self.damage_flash = 0.22
                        self.set_status(f"Struck by {enemy.name}! (-{enemy.damage} HP)", 1.6)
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

                # Soft separation between enemies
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

        # Realm 3 also requires defeating Kurogane, Demon Shogun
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
