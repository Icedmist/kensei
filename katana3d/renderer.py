"""KENSEI Full-Screen Pure-ASCII 3D Renderer with Animated Samurai, Auto-Scaling & Quality Switching."""

import math
from typing import List, Optional, Tuple

from katana3d.ascii_sprites import (
    ASCII_SPRITES,
    AsciiSprite,
    SAMURAI_GUARD,
    SAMURAI_IDLE,
    SAMURAI_PALETTE,
    SAMURAI_SLASH,
    SAMURAI_TITLE_ART,
    SAMURAI_WALK_A,
    SAMURAI_WALK_B,
    SamuraiPose,
)
from katana3d.engine import SamuraiEngine, normalize_angle
from katana3d.katana import KatanaConfig
from katana3d.skills import ACTIVE_SKILLS
from katana3d.textures import (
    FLOOR_TEX_SIZE,
    FLOOR_TEXTURES,
    TEX_SIZE,
    WALL_TEXTURES,
)

RGB = Tuple[int, int, int]

QUALITY_MODES = ("auto", "low", "medium", "high", "ultra")

# Pure ASCII density ramps (strictly printable 7-bit ASCII 0x20..0x7E)
RAMP_STANDARD = " .:-=+*#%@"
RAMP_ULTRA = " .'`^\",:;!i~+_-?][}{1)(|/tfjrxnuvcz*#MW&8%B@$"

SKY_STARS: List[Tuple[float, float, int, str]] = [
    (
        ((i * 1.6180339) % 1.0) * 2.0 * math.pi,
        0.05 + ((i * 0.37) % 0.60),
        175 + (i * 23) % 80,
        "*" if i % 5 == 0 else ("+" if i % 3 == 0 else "."),
    )
    for i in range(56)
]


def _lerp_rgb(a: RGB, b: RGB, t: float) -> RGB:
    if t <= 0.0:
        return a
    if t >= 1.0:
        return b
    inv = 1.0 - t
    return (
        int(a[0] * inv + b[0] * t),
        int(a[1] * inv + b[1] * t),
        int(a[2] * inv + b[2] * t),
    )


def _scale_rgb(c: RGB, factor: float) -> RGB:
    return (
        max(0, min(255, int(c[0] * factor))),
        max(0, min(255, int(c[1] * factor))),
        max(0, min(255, int(c[2] * factor))),
    )


def _clamp_rgb(r: float, g: float, b: float) -> RGB:
    return (
        255 if r > 255 else (0 if r < 0 else int(r)),
        255 if g > 255 else (0 if g < 0 else int(g)),
        255 if b > 255 else (0 if b < 0 else int(b)),
    )


def _wall_ascii_char(tile: str, tx: int, ty: int, lum: float, ultra: bool) -> str:
    """Pick an expressive architectural pure-ASCII glyph for each Japanese wall material."""
    if lum < 0.06:
        return " "
    if tile == "S":  # Shoji rice paper screen with wooden kumiko lattice
        if ty >= 50:
            return "=" if ty == 50 else ("|" if tx % 16 == 0 else "#")
        if tx <= 2 or tx >= 61 or ty <= 2:
            return "#"
        if (tx % 12 == 0) and (ty % 12 == 0):
            return "+"
        if tx % 12 == 0:
            return "|"
        if ty % 12 == 0:
            return "-"
        return ":" if lum > 0.55 else "."
    if tile == "B":  # Lush Bamboo Grove
        if ty < 18 and ((tx + ty * 2) % 19 in (0, 1, 2)):
            return "/" if (tx % 2 == 0) else "\\"
        sx = tx % 16
        node_y = (ty + (tx // 16) * 9) % 18
        if sx <= 2 or sx >= 14:
            return ":" if lum > 0.25 else " "
        if node_y == 0:
            return "="
        return "|" if lum > 0.38 else "!"
    if tile == "T":  # Vermilion Torii Lacquer Pillar with Gold Mon Crest
        if ty <= 5 or ty >= 59:
            return "="
        if ty in (8, 9, 10) or ty in (54, 55):
            return "*"
        dist = math.hypot(tx - 32, ty - 32)
        if 9.0 <= dist <= 11.5:
            return "O"
        if tx <= 5 or tx >= 58:
            return "|"
        return "H" if lum > 0.62 else ("#" if lum > 0.35 else ":")
    if tile == "O":  # Obsidian Shogun Keep with glowing arcane runes
        dist = math.hypot(tx - 32, ty - 32)
        if 11.5 <= dist <= 13.5:
            return "*" if (tx + ty) % 2 == 0 else "@"
        if (ty % 16 == 0) or ((tx + (ty // 16) * 10) % 24 == 0):
            return "_" if ty % 16 == 0 else "|"
        return "%" if lum > 0.45 else (":" if lum > 0.22 else ".")
    # '#' Castle Stone Masonry
    brick_row = ty // 12
    by = ty % 12
    bx = (tx + (brick_row % 2) * 12) % 24
    if by == 0:
        return "_"
    if bx == 0:
        return "|"
    ramp = RAMP_ULTRA if ultra else RAMP_STANDARD
    idx = min(len(ramp) - 1, max(0, int(lum * len(ramp))))
    return ramp[idx]


class AsciiRenderer:
    """Full-screen pure-ASCII 3D renderer with auto-resolution adaptation and quality switching."""

    def __init__(self, quality: str = "auto", ascii_mode: bool = True) -> None:
        # `ascii_mode` kept for backward-compatibility; KENSEI now defaults to pure full-screen ASCII!
        self.quality_setting: str = quality if quality in QUALITY_MODES else "auto"
        self.ascii_mode: bool = True
        self.last_fps: float = 30.0
        self.last_effective_quality: str = "high"

    def set_quality(self, quality: str) -> str:
        if quality in QUALITY_MODES:
            self.quality_setting = quality
        return self.quality_setting

    def cycle_quality(self) -> str:
        idx = QUALITY_MODES.index(self.quality_setting)
        self.quality_setting = QUALITY_MODES[(idx + 1) % len(QUALITY_MODES)]
        return self.quality_setting

    def effective_quality(self, width: int, view_rows: int) -> str:
        if self.quality_setting != "auto":
            self.last_effective_quality = self.quality_setting
            return self.quality_setting
        cells = width * view_rows
        if cells <= 2800:
            q = "ultra"
        elif cells <= 6200:
            q = "high"
        elif cells <= 11500:
            q = "medium"
        else:
            q = "low"
        self.last_effective_quality = q
        return q

    def render_frame(self, engine: SamuraiEngine, term_cols: int, term_rows: int) -> str:
        # True FULL-SCREEN auto-adaptation (no artificial 136x38 cap!)
        width = max(48, term_cols)
        compact_hud = term_rows < 20 or width < 72
        hud_rows = 2 if compact_hud else 4
        view_rows = max(10, term_rows - hud_rows)

        if engine.game_over:
            return self._render_end_screen(engine, width, term_rows, victory=False)
        if engine.victory:
            return self._render_end_screen(engine, width, term_rows, victory=True)
        if engine.help_open:
            return self._render_help_overlay(engine, width, term_rows)

        qual = self.effective_quality(width, view_rows)
        is_low = qual == "low"
        is_high_or_ultra = qual in ("high", "ultra")
        is_ultra = qual == "ultra"

        chars: List[List[str]] = [[" "] * width for _ in range(view_rows)]
        colors: List[List[RGB]] = [[(18, 20, 28)] * width for _ in range(view_rows)]
        z_buffer: List[float] = [999.0] * width
        wall_tops: List[int] = [view_rows] * width
        wall_bots: List[int] = [0] * width

        realm = engine.realm_def
        player = engine.player
        # Adaptive FOV widens gracefully on ultrawide monitors
        aspect_ratio = width / max(1.0, view_rows * 2.0)
        fov = min(math.pi * 0.52, max(math.pi / 3.2, engine.FOV * (0.86 + 0.16 * min(2.4, aspect_ratio))))
        half_fov = fov * 0.5

        bob_y = int(round(math.sin(player.walk_bob) * 0.65)) if engine.is_moving else 0
        horizon = max(3, min(view_rows - 4, (view_rows // 2) + bob_y))
        fog_rgb = realm.fog_rgb
        lantern_boost = 0.48 if player.lantern_on else 0.0

        # 1. Raycast 3D Textured ASCII Walls
        col_step = 2 if is_low else 1
        for col in range(0, width, col_step):
            cam_x = (col / width) - 0.5
            ray_offset = cam_x * fov
            ray_angle = player.angle + ray_offset

            hit = engine.cast_ray(player.x, player.y, ray_angle, max_dist=22.0)
            perp_dist = max(0.08, hit.distance * math.cos(ray_offset))

            wall_h = int((view_rows * 1.12) / perp_dist)
            draw_start = max(0, horizon - wall_h // 2)
            draw_end = min(view_rows - 1, horizon + wall_h // 2)

            tex = WALL_TEXTURES.get(hit.tile, WALL_TEXTURES["#"])
            tx = int(hit.wall_u * TEX_SIZE) & (TEX_SIZE - 1)
            fog_t = min(0.90, (perp_dist / 16.5) ** 1.2)
            lantern_light = max(0.0, 1.0 - perp_dist / 9.2) * lantern_boost
            shade = min(1.25, realm.ambient + lantern_light)
            if hit.side == 1:
                shade *= 0.78

            warm = max(0.0, 1.0 - perp_dist / 5.8) * (0.18 if player.lantern_on else 0.0)
            wall_top_exact = horizon - wall_h // 2
            inv_wh = TEX_SIZE / max(1, wall_h)
            inv_f = 1.0 - fog_t
            fr0, fr1, fr2 = fog_rgb[0] * fog_t, fog_rgb[1] * fog_t, fog_rgb[2] * fog_t

            target_cols = (col, col + 1) if (col_step == 2 and col + 1 < width) else (col,)
            for tc_idx in target_cols:
                z_buffer[tc_idx] = perp_dist
                wall_tops[tc_idx] = draw_start
                wall_bots[tc_idx] = draw_end

            if wall_h > 0:
                for y in range(draw_start, draw_end + 1):
                    ty = int((y - wall_top_exact) * inv_wh)
                    if ty >= TEX_SIZE:
                        ty = TEX_SIZE - 1
                    elif ty < 0:
                        ty = 0
                    tcol = tex[ty][tx]
                    r = (tcol[0] * shade + warm * 68) * inv_f + fr0
                    g = (tcol[1] * shade + warm * 34) * inv_f + fr1
                    b = (tcol[2] * shade) * inv_f + fr2
                    rgb = _clamp_rgb(r, g, b)
                    lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255.0

                    if is_low:
                        idx = min(len(RAMP_STANDARD) - 1, max(0, int(lum * len(RAMP_STANDARD))))
                        ch = RAMP_STANDARD[idx]
                    else:
                        ch = _wall_ascii_char(hit.tile, tx, ty, lum, ultra=is_ultra)

                    for tc_idx in target_cols:
                        chars[y][tc_idx] = ch
                        colors[y][tc_idx] = rgb

        # 2. Render ASCII Floor (Perspective Textured in HIGH/ULTRA, Depth Lines in LOW/MEDIUM)
        if is_high_or_ultra:
            self._draw_textured_ascii_floor(engine, chars, colors, wall_bots, width, view_rows, horizon, fov, is_ultra)
        else:
            self._draw_fast_ascii_floor(engine, chars, colors, wall_bots, width, view_rows, horizon)

        # 3. Render Moonlit ASCII Sky (Stars, Moon, Mt. Fuji Silhouette & Drifting Petals)
        self._draw_ascii_sky(engine, chars, colors, wall_tops, width, view_rows, horizon, fov, qual)

        # 4. Render Depth-Sorted Z-Buffered Pure-ASCII World Sprites
        self._draw_world_sprites(engine, chars, colors, z_buffer, width, view_rows, horizon, fov)

        # 5. Active Skill Visual Effects: Dash, Whirlwind Cyclone, Shadow Cloak, Dragon Tempest & Slash Arc
        if engine.dash_timer > 0.0:
            self._draw_dash_speedlines(engine, chars, colors, width, view_rows)
        if engine.whirlwind_timer > 0.0:
            self._draw_whirlwind_effect(engine, chars, colors, width, view_rows)
        if engine.shadow_cloak_timer > 0.0:
            self._draw_shadow_wisps(engine, chars, colors, width, view_rows)
        if engine.tempest_timer > 0.0:
            self._draw_dragon_tempest_effect(engine, chars, colors, width, view_rows)
        if engine.swing_timer > 0.0:
            self._draw_slash_arc(engine, chars, colors, width, view_rows, is_ultra)
        if engine.hit_flash > 0.0:
            self._draw_hit_sparks(engine, chars, colors, width, view_rows)

        # 6. Render Visible Animated Samurai + Customized ASCII Katana! (3rd-Person default or 1st-Person)
        if engine.camera_mode == "3rd":
            self._draw_third_person_samurai(engine, chars, colors, width, view_rows, is_ultra)
        else:
            self._draw_first_person_katana(engine, chars, colors, width, view_rows, is_ultra)

        # 7. Boss HP Banner, Reticle & Screen Border Flash
        self._draw_overlays(engine, chars, colors, width, view_rows)

        # 8. Adaptive ASCII Minimap (auto-scales or hides on very narrow terminals)
        if engine.show_minimap and width >= 58 and view_rows >= 14:
            self._draw_ascii_minimap(engine, chars, colors, width, view_rows)

        # 9. Serialize pure-ASCII viewport (foreground TrueColor ONLY — zero background grid fill!)
        output_lines: List[str] = []
        for y in range(view_rows):
            row_c = chars[y]
            row_col = colors[y]
            parts: List[str] = []
            prev_rgb: Optional[RGB] = None
            for x in range(width):
                ch = row_c[x]
                if ch == " ":
                    parts.append(" ")
                    continue
                rgb = row_col[x]
                if rgb != prev_rgb:
                    parts.append(f"\x1b[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m")
                    prev_rgb = rgb
                parts.append(ch)
            parts.append("\x1b[0m")
            output_lines.append("".join(parts))

        # 10. Append Adaptive HUD
        output_lines.extend(self._render_hud(engine, width, compact=compact_hud, active_qual=qual))
        return "\x1b[H" + "\n".join(output_lines)

    def _draw_fast_ascii_floor(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        wall_bots: List[int],
        width: int,
        view_rows: int,
        horizon: int,
    ) -> None:
        flr_near = engine.realm_def.floor_near
        flr_far = engine.realm_def.floor_far
        span = max(1, view_rows - horizon)
        for y in range(horizon + 1, view_rows):
            ratio = (y - horizon) / span
            ch = "=" if ratio > 0.72 else ("-" if ratio > 0.45 else (":" if ratio > 0.22 else "."))
            col = _lerp_rgb(flr_far, flr_near, ratio)
            row_c = chars[y]
            row_col = colors[y]
            for x in range(width):
                if y > wall_bots[x]:
                    row_c[x] = ch
                    row_col[x] = col

    def _draw_textured_ascii_floor(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        wall_bots: List[int],
        width: int,
        view_rows: int,
        horizon: int,
        fov: float,
        is_ultra: bool,
    ) -> None:
        player = engine.player
        realm = engine.realm_def
        fog_rgb = realm.fog_rgb
        ftex = FLOOR_TEXTURES[engine.realm_index % len(FLOOR_TEXTURES)]
        fmask = FLOOR_TEX_SIZE - 1

        half_fov = fov * 0.5
        lx, ly = math.cos(player.angle - half_fov), math.sin(player.angle - half_fov)
        rx, ry = math.cos(player.angle + half_fov), math.sin(player.angle + half_fov)
        dx_ray = rx - lx
        dy_ray = ry - ly

        proj_z = view_rows * 0.56
        px0, py0 = player.x, player.y
        lantern_on = player.lantern_on
        ambient = realm.ambient

        for y in range(horizon + 1, view_rows):
            p = y - horizon
            row_dist = proj_z / p
            fog_t = min(0.92, (row_dist / 13.0) ** 1.15)
            inv_f = 1.0 - fog_t
            fr0, fr1, fr2 = fog_rgb[0] * fog_t, fog_rgb[1] * fog_t, fog_rgb[2] * fog_t
            lantern = (max(0.0, 1.0 - row_dist / 7.5) * 0.48) if lantern_on else 0.0
            shade = min(1.2, ambient + lantern)

            step_x = row_dist * dx_ray / width
            step_y = row_dist * dy_ray / width
            fx = px0 + row_dist * lx
            fy = py0 + row_dist * ly

            row_c = chars[y]
            row_col = colors[y]
            for x in range(width):
                if y > wall_bots[x]:
                    tx = int(fx * FLOOR_TEX_SIZE) & fmask
                    ty = int(fy * FLOOR_TEX_SIZE) & fmask
                    tc = ftex[ty][tx]
                    rgb = _clamp_rgb(
                        tc[0] * shade * inv_f + fr0,
                        tc[1] * shade * inv_f + fr1,
                        tc[2] * shade * inv_f + fr2,
                    )
                    # Expressive ASCII floor tiles (flagstones, petals, planks, runes)
                    if tc[0] > 210 and tc[2] > 165:
                        ch = "*"  # Fallen cherry blossom petal!
                    elif (tx % 16 == 0) or (ty % 16 == 0):
                        ch = "+" if (tx % 16 == 0 and ty % 16 == 0) else ("-" if ty % 16 == 0 else "|")
                    elif row_dist < 3.2:
                        ch = "," if is_ultra and (tx + ty) % 3 == 0 else ":"
                    elif row_dist < 6.5:
                        ch = "."
                    else:
                        ch = "." if (x + y) % 2 == 0 else " "
                    row_c[x] = ch
                    row_col[x] = rgb
                fx += step_x
                fy += step_y

    def _draw_ascii_sky(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        wall_tops: List[int],
        width: int,
        view_rows: int,
        horizon: int,
        fov: float,
        qual: str,
    ) -> None:
        player = engine.player
        realm = engine.realm_def
        half_fov = fov * 0.5
        t_now = engine.elapsed_time

        # A. Twinkling ASCII Stars
        star_limit = 16 if qual == "low" else (32 if qual == "medium" else len(SKY_STARS))
        for az, elev, bright, glyph in SKY_STARS[:star_limit]:
            ang = normalize_angle(az - player.angle)
            if abs(ang) > half_fov:
                continue
            sx = int((0.5 + ang / fov) * width)
            sy = int(elev * horizon)
            if 0 <= sx < width and 0 <= sy < wall_tops[sx]:
                twinkle = 0.70 + 0.30 * math.sin(t_now * 3.0 + az * 5.0)
                v = int(bright * twinkle)
                chars[sy][sx] = glyph
                colors[sy][sx] = (v, v, min(255, v + 28))

        # B. Snow-Capped Mt. Fuji ASCII Silhouette (Medium/High/Ultra)
        if qual != "low":
            fuji_ang = normalize_angle(0.45 - player.angle)
            if abs(fuji_ang) < half_fov + 0.65:
                fuji_cx = int((0.5 + fuji_ang / fov) * width)
                fuji_hw = max(12, int(width * 0.30))
                fuji_h = max(4, int(horizon * 0.58))
                base_col = _lerp_rgb(realm.sky_horizon, (96, 108, 152), 0.55)
                snow_col = (232, 240, 255)
                for dx in range(-fuji_hw, fuji_hw + 1):
                    x = fuji_cx + dx
                    if not (0 <= x < width):
                        continue
                    norm = abs(dx) / max(1, fuji_hw)
                    profile = 1.0 if norm < 0.09 else max(0.0, ((1.0 - norm) / 0.91) ** 1.4)
                    peak_y = horizon - int(profile * fuji_h)
                    snow_y = horizon - int(fuji_h * 0.64)
                    y_lim = min(horizon, wall_tops[x])
                    for y in range(max(0, peak_y), y_lim):
                        if y == peak_y:
                            chars[y][x] = "_" if norm < 0.09 else ("/" if dx < 0 else "\\")
                            colors[y][x] = snow_col if y <= snow_y else base_col
                        elif y <= snow_y:
                            chars[y][x] = "^" if (x + y) % 2 == 0 else "*"
                            colors[y][x] = snow_col
                        else:
                            chars[y][x] = ":" if (x + y) % 2 == 0 else "."
                            colors[y][x] = base_col

        # C. Crisp ASCII Full Moon
        moon_ang = normalize_angle(0.85 - player.angle)
        if abs(moon_ang) < half_fov + 0.25:
            mcx = int((0.5 + moon_ang / fov) * width)
            mcy = max(2, int(horizon * 0.28))
            moon_art = (
                "  .---.  ",
                " / o O \\ ",
                "| O   o |",
                " \\ o O / ",
                "  '---'  ",
            )
            m_col = (252, 246, 218)
            for ry, line in enumerate(moon_art):
                y = mcy - 2 + ry
                if not (0 <= y < horizon):
                    continue
                for rx, ch in enumerate(line):
                    if ch == " ":
                        continue
                    x = mcx - 4 + rx
                    if 0 <= x < width and y < wall_tops[x]:
                        chars[y][x] = ch
                        colors[y][x] = m_col

        # D. Drifting Cherry Blossom Petals / Pagoda Embers
        if realm.petals and qual != "low":
            count = 14 if qual == "medium" else (24 if qual == "high" else 36)
            pcol = realm.petal_rgb
            for i in range(count):
                px = int((i * 23.7 + t_now * (5.5 + (i % 3) * 2.0)) % width)
                py = int((i * 7.3 + t_now * (2.2 + (i % 4) * 0.7) + math.sin(t_now * 2.0 + i) * 1.5) % max(3, horizon))
                if 0 <= px < width and 0 <= py < wall_tops[px]:
                    chars[py][px] = "*" if i % 3 == 0 else ("~" if i % 2 == 0 else ",")
                    colors[py][px] = pcol

    def _draw_world_sprites(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        z_buffer: List[float],
        width: int,
        view_rows: int,
        horizon: int,
        fov: float,
    ) -> None:
        player = engine.player
        half_fov = fov * 0.5
        fog_rgb = engine.realm_def.fog_rgb
        t_now = engine.elapsed_time

        items: List[Tuple[float, float, float, AsciiSprite, float, bool, Optional[RGB], Optional[float], str]] = []

        for e in engine.enemies:
            if not e.alive:
                continue
            dist = math.hypot(e.x - player.x, e.y - player.y)
            bob = 0.0 if e.passive else math.sin(e.bob_phase) * 0.02
            tint: Optional[RGB] = None
            if e.burn_timer > 0.0:
                tint = (255, 118, 36)
            elif e.slow_timer > 0.0:
                tint = (96, 228, 255)
            elif e.stun_timer > 0.0:
                tint = (255, 242, 86)
            hp_ratio = (e.hp / e.max_hp) if e.hp < e.max_hp else None
            items.append((dist, e.x, e.y, ASCII_SPRITES[e.kind], bob, e.hurt_timer > 0.0, tint, hp_ratio, e.name))

        for p in engine.props:
            if p.collected:
                continue
            dist = math.hypot(p.x - player.x, p.y - player.y)
            bob = math.sin(t_now * 3.8 + p.x) * (0.04 if p.kind in ("orb", "seal") else 0.0)
            items.append((dist, p.x, p.y, ASCII_SPRITES[p.kind], bob, False, None, None, ""))

        # Flying 3D Spirit Wave Projectiles ([3])
        aura_col = engine.katana.aura.slash_trail_rgb
        for proj in engine.projectiles:
            if not proj.alive:
                continue
            dist = math.hypot(proj.x - player.x, proj.y - player.y)
            items.append((dist, proj.x, proj.y, ASCII_SPRITES["spirit_wave"], 0.0, False, aura_col, None, ""))

        gx, gy = engine.gate_pos
        gate_dist = math.hypot(gx - player.x, gy - player.y)
        boss_alive = any(e.alive and e.kind == "shogun" for e in engine.enemies)
        unlocked = player.has_seal and not boss_alive
        items.append(
            (gate_dist, gx, gy, ASCII_SPRITES["gate_unlocked" if unlocked else "gate_locked"], 0.0, False, None, None, "")
        )

        items.sort(key=lambda it: it[0], reverse=True)

        for dist, sx, sy, sp, extra_bob, is_hurt, status_tint, hp_ratio, label in items:
            if dist < 0.28 or dist > 18.0:
                continue
            dx = sx - player.x
            dy = sy - player.y
            ang = normalize_angle(math.atan2(dy, dx) - player.angle)
            if abs(ang) > half_fov + 0.4:
                continue

            perp_dist = max(0.28, dist * math.cos(ang))
            screen_cx = int((0.5 + ang / fov) * width)

            sp_h = int((view_rows * 1.08 * sp.scale) / perp_dist)
            art_h = len(sp.rows)
            art_w = len(sp.rows[0])
            sp_w = int(sp_h * (art_w / max(1, art_h)) * 1.45)
            if sp_h < 2 or sp_w < 2:
                continue

            v_shift = int(((sp.v_offset + extra_bob) * view_rows * 1.08) / perp_dist)
            top = horizon - sp_h // 2 + v_shift
            bottom = top + sp_h
            left = screen_cx - sp_w // 2
            right = left + sp_w

            fog_t = min(0.82, (perp_dist / 15.5) ** 1.3)
            shade = min(1.20, engine.realm_def.ambient + (0.42 if player.lantern_on and perp_dist < 9.0 else 0.0))

            c0 = max(0, left)
            c1 = min(width - 1, right - 1)
            r0 = max(0, top)
            r1 = min(view_rows - 1, bottom - 1)

            for col in range(c0, c1 + 1):
                if perp_dist >= z_buffer[col]:
                    continue
                tx = max(0, min(art_w - 1, int(((col - left) / sp_w) * art_w)))
                for row in range(r0, r1 + 1):
                    ty = max(0, min(art_h - 1, int(((row - top) / sp_h) * art_h)))
                    ch = sp.rows[ty][tx]
                    if ch == " ":
                        continue
                    ckey = sp.color_rows[ty][tx]
                    base_rgb = sp.palette.get(ckey, (215, 220, 232))
                    if is_hurt:
                        chars[row][col] = "@" if ch not in ("|", "/", "\\") else ch
                        colors[row][col] = (255, 245, 240)
                    elif ckey in sp.glow_keys:
                        chars[row][col] = ch
                        colors[row][col] = base_rgb
                    else:
                        lit = _scale_rgb(base_rgb, shade)
                        if status_tint is not None:
                            lit = _lerp_rgb(lit, status_tint, 0.42)
                        chars[row][col] = ch
                        colors[row][col] = _lerp_rgb(lit, fog_rgb, fog_t)

            # Floating ASCII HP bar above wounded enemies
            if hp_ratio is not None and top >= 2 and perp_dist < 10.5:
                bar_w = max(8, min(16, sp_w))
                filled = int((bar_w - 2) * max(0.0, min(1.0, hp_ratio)))
                bar_str = "[" + ("#" * filled) + ("-" * (bar_w - 2 - filled)) + "]"
                bx0 = screen_cx - len(bar_str) // 2
                by = top - 1
                for i, bch in enumerate(bar_str):
                    bx = bx0 + i
                    if 0 <= bx < width and perp_dist < z_buffer[bx]:
                        chars[by][bx] = bch
                        colors[by][bx] = (245, 72, 76) if bch == "#" else (120, 68, 72)

    def _draw_third_person_samurai(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
        is_ultra: bool,
    ) -> None:
        """Render the clearly visible, animated ASCII Samurai holding his customized Katana!"""
        t_now = engine.elapsed_time
        # Pick animated Samurai pose
        if engine.guard_timer > 0.0:
            pose: SamuraiPose = SAMURAI_GUARD
        elif engine.swing_timer > 0.0 or engine.dash_timer > 0.0:
            pose = SAMURAI_SLASH
        elif engine.is_moving:
            pose = SAMURAI_WALK_A if int(engine.player.walk_bob * 1.4) % 2 == 0 else SAMURAI_WALK_B
        else:
            pose = SAMURAI_IDLE

        pose_h = len(pose.rows)
        pose_w = len(pose.rows[0])

        # Auto-scale Samurai on large fullscreen displays so he always looks heroic & proportional!
        scale = 2 if (width >= 132 and view_rows >= 36) else 1
        draw_w = pose_w * scale
        draw_h = pose_h * scale

        # Position Samurai in lower-center-left so the 3D corridor & crosshair remain crystal clear!
        sway_x = int(round(math.cos(engine.player.walk_bob * 0.5) * 1.2)) if engine.is_moving else 0
        bob_y = int(round(abs(math.sin(engine.player.walk_bob * 0.5)))) if engine.is_moving else 0
        base_x = int(width * 0.42) - draw_w // 2 + sway_x
        base_y = view_rows - draw_h + bob_y

        if engine.flourish_timer > 0.0:
            # Step proudly toward center during Sword Flourish / Inspect!
            base_x = (width - draw_w) // 2 - (4 * scale)

        # Draw the Samurai character (ethereal violet-mist tint during Shadow Step Cloak!)
        cloaked = engine.shadow_cloak_timer > 0.0
        for r in range(draw_h):
            sy = base_y + r
            if not (0 <= sy < view_rows):
                continue
            pr = r // scale
            row_str = pose.rows[pr]
            col_str = pose.color_rows[pr]
            for c in range(draw_w):
                sx = base_x + c
                if not (0 <= sx < width):
                    continue
                pc = c // scale
                ch = row_str[pc]
                if ch == " ":
                    continue
                ckey = col_str[pc]
                base_col = SAMURAI_PALETTE.get(ckey, (220, 224, 236))
                if cloaked:
                    chars[sy][sx] = ":" if (r + c) % 3 == 0 else ch
                    colors[sy][sx] = _lerp_rgb(base_col, (148, 96, 224), 0.65)
                else:
                    chars[sy][sx] = ch
                    colors[sy][sx] = base_col

        # Now draw the Samurai's CUSTOMIZED & UPGRADED Katana directly attached to his hand!
        hand_x = base_x + pose.hand_col * scale
        hand_y = base_y + pose.hand_row * scale
        self._draw_katana_from_hand(engine, chars, colors, width, view_rows, hand_x, hand_y, scale, is_ultra)

    def _draw_first_person_katana(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
        is_ultra: bool,
    ) -> None:
        """1st-person close-up katana mode toggled with [V]."""
        sway_x = int(round(math.cos(engine.player.walk_bob * 0.5) * 1.8)) if engine.is_moving else 0
        hand_x = int(width * 0.72) + sway_x
        hand_y = view_rows - 3
        scale = 2 if (width >= 132 and view_rows >= 36) else 1
        self._draw_katana_from_hand(engine, chars, colors, width, view_rows, hand_x, hand_y, scale, is_ultra, first_person=True)

    def _draw_katana_from_hand(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
        hx: float,
        hy: float,
        scale: int,
        is_ultra: bool,
        first_person: bool = False,
    ) -> None:
        """Render the player's customized Katana (Steel, Reach length, Tsuba, Tsuka, Elemental Aura) in crisp pure ASCII."""
        k: KatanaConfig = engine.katana
        steel = k.steel
        aura = k.aura
        tsuba = k.tsuba
        tsuka = k.tsuka
        t_now = engine.elapsed_time

        # Base angle in character-cell space (note terminal chars are ~2x taller than wide!)
        angle = -0.50 if not first_person else -2.18
        if engine.flourish_timer > 0.0:
            # Display sword horizontally across screen so you can inspect every custom detail!
            angle = -0.08 + math.sin(t_now * 4.0) * 0.08
        elif engine.guard_timer > 0.0:
            angle = -0.18
        elif engine.swing_timer > 0.0:
            p = 1.0 - (engine.swing_timer / max(0.01, engine.swing_duration))
            if engine.swing_style == 0:
                angle = -1.35 + 2.15 * p
            elif engine.swing_style == 1:
                angle = 0.75 - 2.15 * p
            else:
                angle = -1.55 + 1.50 * p

        # Length physically scales with Reach upgrade (Lv 1..5) AND terminal scale!
        blade_len = int((10 + (k.reach - 1) * 2.5) * (1.35 if first_person else 1.0) * (1.45 if scale == 2 else 1.0))
        hilt_len = max(3, int(3.5 * (1.3 if scale == 2 else 1.0)))

        dx = math.cos(angle) * 1.85  # horizontal aspect compensation for tall terminal cells
        dy = math.sin(angle)

        def put(x: float, y: float, ch: str, col: RGB) -> None:
            ix, iy = int(round(x)), int(round(y))
            if 0 <= ix < width and 0 <= iy < view_rows:
                chars[iy][ix] = ch
                colors[iy][ix] = col

        # Pick directional ASCII blade character based on angle
        norm_a = abs(angle % math.pi)
        if norm_a < 0.32 or norm_a > math.pi - 0.32:
            blade_ch = "="
            edge_ch = "-"
        elif 1.20 < norm_a < 1.94:
            blade_ch = "|"
            edge_ch = "!"
        elif (dx * dy) < 0:
            blade_ch = "/"
            edge_ch = "/"
        else:
            blade_ch = "\\"
            edge_ch = "\\"

        # 1. Draw Tsuka (Custom Silk Wrapped Handle) behind the hand
        for i in range(1, hilt_len + 1):
            px = hx - dx * i * 0.65
            py = hy - dy * i * 0.65
            if i == hilt_len:
                put(px, py, "o", tsuka.pommel_rgb)
            else:
                ch = "#" if i % 2 == 0 else "="
                col = tsuka.wrap_rgb if i % 2 == 0 else tsuka.under_rgb
                put(px, py, ch, col)

        # 2. Draw Custom Tsuba Handguard
        tsuba_glyphs = {
            "round": "(+)",
            "dragon": "<*>",
            "lotus": "{@}",
            "shogun": "[#]",
        }
        tg = tsuba_glyphs.get(tsuba.shape, "(+)")
        put(hx - 1, hy, tg[0], tsuba.primary_rgb)
        put(hx, hy, tg[1], tsuba.accent_rgb)
        put(hx + 1, hy, tg[2], tsuba.primary_rgb)

        # 3. Draw Curved Katana Blade with Steel Material, Glint & Elemental Sheen!
        glint_pos = (t_now * 0.65) % 1.35
        for i in range(1, blade_len + 1):
            frac = i / blade_len
            # Subtle katana sori curve
            curve = (frac * frac) * 1.15
            px = hx + dx * i * 0.72
            py = hy + dy * i * 0.72 - curve

            glint = abs(frac - glint_pos) < 0.11
            if i == blade_len:
                ch = ">" if blade_ch == "=" else ("^" if blade_ch == "|" else blade_ch)
                col = steel.sheen_rgb
            elif glint:
                ch = "*" if is_ultra else blade_ch
                col = steel.sheen_rgb
            else:
                ch = blade_ch
                col = steel.edge_rgb if (i % 2 == 0) else steel.body_rgb
                if steel.id == "damascus" and i % 3 == 0:
                    ch = "~" if blade_ch == "=" else blade_ch
                    col = steel.edge_rgb
                if aura.id != "none" and i % 3 == 1:
                    col = _lerp_rgb(col, aura.glow_rgb, 0.45)

            put(px, py, ch, col)
            # Thick dual-edge detail in 1st-person or large fullscreen!
            if (first_person or scale == 2) and i < blade_len:
                put(px + 1, py, edge_ch, steel.spine_rgb)

            # 4. Live Elemental Aura ASCII Particles along the blade!
            if aura.id != "none" and (i % (2 if is_ultra else 3) == 0):
                phase = (t_now * (4.0 if aura.id == "lightning" else 2.2) + i * 0.41) % 1.0
                if aura.id == "flame":
                    ach = "^" if phase < 0.4 else ("*" if phase < 0.75 else "~")
                    put(px + math.sin(t_now * 8 + i) * 1.1, py - 1.0 - phase * 1.6, ach, aura.particle_rgb)
                elif aura.id == "frost":
                    ach = "*" if i % 2 == 0 else "+"
                    put(px + math.cos(t_now * 3 + i) * 1.6, py + phase * 1.4 - 0.6, ach, aura.particle_rgb)
                elif aura.id == "lightning":
                    ach = "/" if int(t_now * 20 + i) % 2 == 0 else "\\"
                    jitter = ((i * 7 + int(t_now * 22)) % 5) - 2
                    put(px + jitter, py + (jitter % 2) - 0.5, ach, aura.particle_rgb)
                else:  # sakura petals
                    ach = "*" if i % 2 == 0 else ","
                    put(px + math.sin(t_now * 4 + i) * 2.2, py + phase * 1.8 - 0.8, ach, aura.particle_rgb)

    def _draw_slash_arc(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
        is_ultra: bool,
    ) -> None:
        progress = 1.0 - (engine.swing_timer / max(0.01, engine.swing_duration))
        trail_rgb = engine.katana.aura.slash_trail_rgb
        style = engine.swing_style
        steps = 40 if is_ultra else 28
        for i in range(steps):
            s = i / steps
            if s > progress + 0.14 or s < progress - 0.60:
                continue
            if style == 0:
                x = width * (0.84 - 0.68 * s)
                y = view_rows * (0.24 + 0.44 * s - 0.12 * math.sin(s * math.pi))
                ch = "/" if s < 0.5 else "~"
            elif style == 1:
                x = width * (0.16 + 0.68 * s)
                y = view_rows * (0.64 - 0.40 * s - 0.12 * math.sin(s * math.pi))
                ch = "\\" if s < 0.5 else "~"
            else:
                x = width * (0.50 + 0.06 * math.sin(s * math.pi))
                y = view_rows * (0.08 + 0.72 * s)
                ch = "|" if s < 0.7 else "*"
            ix, iy = int(x), int(y)
            if 0 <= ix < width and 0 <= iy < view_rows:
                chars[iy][ix] = "*" if abs(progress - s) < 0.08 else ch
                colors[iy][ix] = (255, 255, 255) if abs(progress - s) < 0.08 else trail_rgb
                if ix + 1 < width:
                    chars[iy][ix + 1] = "="
                    colors[iy][ix + 1] = trail_rgb

    def _draw_dash_speedlines(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
    ) -> None:
        col = engine.katana.aura.slash_trail_rgb
        for y in range(2, view_rows - 2, 3):
            for x in range(1, min(14, width // 5)):
                chars[y][x] = "=" if x % 2 == 0 else "-"
                colors[y][x] = col
                rx = width - 1 - x
                chars[y][rx] = "=" if x % 2 == 0 else "-"
                colors[y][rx] = col

    def _draw_whirlwind_effect(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
    ) -> None:
        """360-degree swirling ASCII cyclone rings for Skill [2] Whirlwind Cleave."""
        col = engine.katana.aura.slash_trail_rgb
        phase = engine.elapsed_time * 26.0
        cx, cy = width // 2, int(view_rows * 0.56)
        glyphs = ("~", "=", "-", "/", "\\", "*")
        for ring in range(2, 5):
            rx = int(width * 0.09 * ring)
            ry = max(2, int(view_rows * 0.08 * ring))
            for i in range(28):
                ang = (i / 28.0) * 2.0 * math.pi + phase * (1 if ring % 2 == 0 else -1)
                x = int(cx + math.cos(ang) * rx)
                y = int(cy + math.sin(ang) * ry)
                if 0 <= x < width and 0 <= y < view_rows:
                    chars[y][x] = glyphs[(i + ring) % len(glyphs)]
                    colors[y][x] = (255, 255, 255) if i % 7 == 0 else col

    def _draw_shadow_wisps(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
    ) -> None:
        """Ethereal drifting shadow-cloak wisps around screen edges during Skill [4]."""
        t = engine.elapsed_time
        for i in range(16):
            side_x = (i * 5) % max(4, width // 6)
            x = side_x if i % 2 == 0 else (width - 1 - side_x)
            y = int((i * 3.7 + t * 5.0) % max(3, view_rows - 2)) + 1
            if 0 <= x < width and 0 <= y < view_rows:
                chars[y][x] = "~" if i % 2 == 0 else "("
                colors[y][x] = (176, 118, 255)

    def _draw_dragon_tempest_effect(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
    ) -> None:
        """Ultimate Skill [5] Dragon Tempest cascading elemental ASCII storm arcs."""
        t = engine.elapsed_time * 30.0
        c1 = engine.katana.aura.particle_rgb if engine.katana.aura_id != "none" else (255, 224, 86)
        c2 = engine.katana.aura.glow_rgb if engine.katana.aura_id != "none" else (112, 236, 255)
        for bolt in range(6):
            bx = int(((bolt + 0.5) / 6.0) * width + math.sin(t + bolt * 2.1) * 6.0)
            for y in range(1, view_rows - 1):
                jitter = int(math.sin(y * 0.7 + t + bolt) * 3.0)
                x = bx + jitter
                if 0 <= x < width:
                    chars[y][x] = "*" if (y + bolt) % 4 == 0 else ("/" if jitter < 0 else "\\")
                    colors[y][x] = (255, 255, 255) if y % 5 == 0 else (c1 if bolt % 2 == 0 else c2)

    def _draw_hit_sparks(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
    ) -> None:
        cx, cy = width // 2, view_rows // 2
        progress = 1.0 - (engine.hit_flash / 0.14)
        col = engine.katana.aura.particle_rgb if engine.katana.aura_id != "none" else (255, 236, 130)
        for i in range(8):
            ang = i * (2.0 * math.pi / 8.0) + 0.25
            rad = 2.0 + progress * 6.0
            sx = int(cx + math.cos(ang) * rad * 1.6)
            sy = int(cy + math.sin(ang) * rad * 0.85)
            if 0 <= sx < width and 0 <= sy < view_rows:
                chars[sy][sx] = "*" if i % 2 == 0 else "+"
                colors[sy][sx] = col

    def _draw_overlays(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
    ) -> None:
        # Boss Health Bar for Kurogane, Demon Shogun
        boss = next((e for e in engine.enemies if e.kind == "shogun" and e.alive and e.alerted), None)
        if boss is not None and view_rows > 6:
            bar_len = min(width - 28, 36)
            filled = int(bar_len * max(0.0, boss.hp / boss.max_hp))
            text = f" KUROGANE [{'#' * filled}{'-' * (bar_len - filled)}] {boss.hp}/{boss.max_hp} "
            x0 = max(0, (width - len(text)) // 2)
            for i, ch in enumerate(text):
                if x0 + i < width:
                    chars[1][x0 + i] = ch
                    colors[1][x0 + i] = (232, 96, 255) if ch == "#" else (248, 206, 68)

        # Center Crosshair
        cx, cy = width // 2, view_rows // 2
        if engine.hit_flash > 0.0:
            chars[cy][cx] = "X"
            colors[cy][cx] = (255, 86, 76)
        else:
            chars[cy][cx] = "+"
            colors[cy][cx] = engine.katana.aura.particle_rgb if engine.katana.aura_id != "none" else (142, 236, 255)

        # Crisp ASCII border flash on damage, parry, level-up, or pickup
        flash: Optional[Tuple[str, RGB]] = None
        if engine.damage_flash > 0.0:
            flash = ("!", (240, 56, 60))
        elif engine.level_up_flash > 0.0:
            flash = ("*", (255, 218, 72))
        elif engine.parry_flash > 0.0:
            flash = ("*", (255, 224, 72))
        elif engine.pickup_flash > 0.0:
            flash = ("+", (92, 248, 162))
        if flash is not None:
            fch, fcol = flash
            for x in range(width):
                chars[0][x] = fch
                colors[0][x] = fcol
                chars[view_rows - 1][x] = fch
                colors[view_rows - 1][x] = fcol
            for y in range(view_rows):
                chars[y][0] = fch
                colors[y][0] = fcol
                chars[y][width - 1] = fch
                colors[y][width - 1] = fcol

    def _draw_ascii_minimap(
        self,
        engine: SamuraiEngine,
        chars: List[List[str]],
        colors: List[List[RGB]],
        width: int,
        view_rows: int,
    ) -> None:
        map_w = min(engine.width, max(8, width // 5))
        map_h = min(engine.height, max(6, view_rows // 3))
        px, py = int(engine.player.x), int(engine.player.y)
        ox = max(0, min(engine.width - map_w, px - map_w // 2))
        oy = max(0, min(engine.height - map_h, py - map_h // 2))

        border_col = (112, 118, 142)
        for x in range(map_w + 2):
            if x < width:
                chars[0][x] = "-"
                colors[0][x] = border_col
                if map_h + 1 < view_rows:
                    chars[map_h + 1][x] = "-"
                    colors[map_h + 1][x] = border_col

        for my in range(map_h):
            sy = my + 1
            if sy >= view_rows:
                break
            chars[sy][0] = "|"
            colors[sy][0] = border_col
            if map_w + 1 < width:
                chars[sy][map_w + 1] = "|"
                colors[sy][map_w + 1] = border_col
            for mx in range(map_w):
                sx = mx + 1
                tile = engine.tile_at(ox + mx, oy + my)
                if tile == "#":
                    chars[sy][sx], colors[sy][sx] = "#", (132, 138, 152)
                elif tile == "S":
                    chars[sy][sx], colors[sy][sx] = "S", (222, 204, 156)
                elif tile == "T":
                    chars[sy][sx], colors[sy][sx] = "T", (214, 58, 52)
                elif tile == "B":
                    chars[sy][sx], colors[sy][sx] = "B", (76, 174, 92)
                elif tile == "O":
                    chars[sy][sx], colors[sy][sx] = "O", (132, 92, 186)
                elif tile == "G":
                    chars[sy][sx] = "G"
                    colors[sy][sx] = (86, 248, 224) if engine.player.has_seal else (245, 72, 68)
                else:
                    chars[sy][sx], colors[sy][sx] = " ", (30, 32, 40)

        for p in engine.props:
            if p.collected:
                continue
            rx, ry = int(p.x) - ox, int(p.y) - oy
            if 0 <= rx < map_w and 0 <= ry < map_h:
                cmap = {
                    "forge": ("F", (255, 146, 46)),
                    "seal": ("J", (92, 255, 172)),
                    "chest": ("C", (248, 212, 62)),
                    "orb": ("Q", (126, 226, 255)),
                    "tea": ("+", (96, 242, 128)),
                }
                if p.kind in cmap:
                    chars[ry + 1][rx + 1], colors[ry + 1][rx + 1] = cmap[p.kind]

        for e in engine.enemies:
            if not e.alive:
                continue
            rx, ry = int(e.x) - ox, int(e.y) - oy
            if 0 <= rx < map_w and 0 <= ry < map_h:
                chars[ry + 1][rx + 1] = "D" if e.passive else e.kind[0].upper()
                colors[ry + 1][rx + 1] = (206, 176, 102) if e.passive else (255, 68, 76)

        prx, pry = px - ox, py - oy
        if 0 <= prx < map_w and 0 <= pry < map_h:
            ang = engine.player.angle % (2.0 * math.pi)
            arrow = "v" if 0.25 * math.pi <= ang < 0.75 * math.pi else (
                "<" if 0.75 * math.pi <= ang < 1.25 * math.pi else (
                    "^" if 1.25 * math.pi <= ang < 1.75 * math.pi else ">"
                )
            )
            chars[pry + 1][prx + 1] = arrow
            colors[pry + 1][prx + 1] = (255, 255, 255)

    def _render_hud(
        self,
        engine: SamuraiEngine,
        width: int,
        compact: bool,
        active_qual: str,
    ) -> List[str]:
        p = engine.player
        k = engine.katana
        s = engine.skills
        hp_bar = _bar(p.hp, p.max_hp, 8 if compact else 10)
        hp_rgb = "72;235;112" if p.hp > p.max_hp * 0.5 else ("248;212;62" if p.hp > p.max_hp * 0.25 else "245;68;68")
        ki_bar = _bar(int(p.ki), int(p.max_ki), 6 if compact else 8)
        qual_tag = f"AUTO({active_qual.upper()})" if self.quality_setting == "auto" else active_qual.upper()
        cam_tag = "3RD" if engine.camera_mode == "3rd" else "1ST"

        if compact:
            l1 = (
                f"\x1b[38;2;{hp_rgb}mHP:{p.hp}\x1b[0m "
                f"\x1b[38;2;96;232;255mKI:{int(p.ki)}\x1b[0m "
                f"\x1b[38;2;248;206;62mLV.{s.level}(SP:{s.skill_points})\x1b[0m "
                f"\x1b[38;2;245;82;86mFOES:{engine.remaining_hostiles()}\x1b[0m"
            )
            l2 = f"\x1b[38;2;152;158;178m{'[1-5]Skills [Spc]Slash [U]Forge [K]Tree [P]Qual [V]View [H]Help'[:width]}\x1b[0m"
            return [l1 + "\x1b[K", l2 + "\x1b[K"]

        seal_txt = "\x1b[38;2;96;255;168mSEAL:YES\x1b[0m" if p.has_seal else "\x1b[38;2;130;134;148mSEAL:NO \x1b[0m"
        sp_tag = f" \x1b[38;2;96;255;168m(SP:{s.skill_points}!)\x1b[0m" if s.skill_points > 0 else ""
        cloak_tag = "  \x1b[38;2;196;138;255m[CLOAK:2xCRIT]\x1b[0m" if engine.shadow_cloak_timer > 0.0 else ""
        shrine_tag = "  \x1b[38;2;255;164;52m[SHRINE:-20%]\x1b[0m" if engine.near_forge_shrine() else ""
        combo_tag = f"  \x1b[38;2;255;115;175m{engine.combo_count}x COMBO\x1b[0m" if engine.combo_count >= 2 else ""

        sep = f"\x1b[38;2;92;98;120m{'=' * width}\x1b[0m"
        line1 = (
            f"\x1b[38;2;{hp_rgb}mHP {hp_bar} {p.hp:3d}/{p.max_hp}\x1b[0m  "
            f"\x1b[38;2;96;232;255mKI {ki_bar} {int(p.ki):3d}\x1b[0m  "
            f"\x1b[38;2;248;206;62mLV.{s.level}\x1b[0m{sp_tag}  "
            f"\x1b[38;2;248;206;62mKOBAN:{p.koban:4d}\x1b[0m  "
            f"\x1b[38;2;126;226;255mORBS:{p.spirit_orbs:2d}\x1b[0m  "
            f"{seal_txt}{cloak_tag}{shrine_tag}{combo_tag}"
        )

        # Live [1]-[5] Active Samurai Skill Hotbar!
        skill_parts: List[str] = []
        for act in ACTIVE_SKILLS:
            cd = engine.skill_cooldowns.get(act.id, 0.0)
            cost = s.ki_cost(act.id)
            if cd > 0.0:
                skill_parts.append(f"\x1b[38;2;118;122;138m[{act.slot}]{act.short_tag}:{cd:.1f}s\x1b[0m")
            elif p.ki < cost:
                skill_parts.append(f"\x1b[38;2;142;108;108m[{act.slot}]{act.short_tag}({cost})\x1b[0m")
            else:
                col = "255;214;72" if act.slot == "5" else "96;242;255"
                skill_parts.append(f"\x1b[38;2;{col}m[{act.slot}]{act.short_tag}\x1b[0m")

        hotbar = " ".join(skill_parts)
        status = engine.status_message if engine.status_timer > 0.0 else (
            f"{k.name} [{k.steel.name}+{k.aura.name}] DMG:{k.slash_damage}"
        )
        max_stat = max(12, width - 58)
        line2 = (
            f"{hotbar}  \x1b[38;2;92;98;120m|\x1b[0m  "
            f"\x1b[38;2;240;244;252m{status[:max_stat]}\x1b[0m"
        )

        controls = (
            f"[WASD]Move [Spc]Slash [1-5]Skills [G]Parry [T]Flourish [U]Forge [K]Skills "
            f"[V]Cam:{cam_tag} [P]Qual:{qual_tag} [H]Help [Esc]Quit"
        )
        line3 = f"\x1b[38;2;152;158;178m{controls[:width]}\x1b[0m"
        return [sep, line1 + "\x1b[K", line2 + "\x1b[K", line3 + "\x1b[K"]

    def render_title_screen(self, term_cols: int, term_rows: int) -> str:
        width = max(56, term_cols)
        banner = [
            r"  _  _______ _   _ ____  _____ ___  ",
            r" | |/ / ____| \ | / ___|| ____|_ _| ",
            r" | ' /|  _| |  \| \___ \|  _|  | |  ",
            r" | . \| |___| |\  |___) | |___ | |  ",
            r" |_|\_\_____|_| \_|____/|_____|___| ",
        ]
        lines = ["\x1b[H\x1b[2J"]
        for i, row in enumerate(banner):
            lines.append(f"\x1b[38;2;255;{86 + i * 32};{104 + i * 26}m{row[:width].center(width)}\x1b[0m")

        lines.append(f"\x1b[38;2;248;206;62m{'SWORD SAINT - FULL-SCREEN 3D ASCII SAMURAI & KATANA FORGE'.center(width)}\x1b[0m")

        if term_rows >= 26:
            lines.append("")
            for i, srow in enumerate(SAMURAI_TITLE_ART):
                col = "222;192;110" if i < 3 else ("214;48;58" if i == 7 else "140;186;242")
                lines.append(f"\x1b[38;2;{col}m{srow[:width].center(width)}\x1b[0m")

        lines.extend([
            "",
            f"\x1b[38;2;200;206;222m{'[WASD] Walk  [Q/E|Arrows] Turn  [Space] Slash  [C] Dash  [G] Parry  [T] Flourish'.center(width)}\x1b[0m",
            f"\x1b[38;2;255;166;204m{'[U] Open Katana Forge   |   [V] 3rd/1st Camera   |   [P] Switch Quality   |   [H] Help'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;96;255;168m{'>>> PRESS [SPACE] OR [ENTER] TO PLAY  |  PRESS [U] TO ENTER FORGE <<<'.center(width)}\x1b[0m",
        ])
        return "\n".join(lines)

    def _render_help_overlay(self, engine: SamuraiEngine, width: int, term_rows: int) -> str:
        lines = [
            "\x1b[H\x1b[2J",
            "",
            f"\x1b[38;2;248;206;62m{'=== KENSEI : SAMURAI MANUAL & CONTROLS ==='.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;126;226;255m{'MOVEMENT & CAMERA'.center(width)}\x1b[0m",
            f"\x1b[38;2;220;226;240m{'W / S or Up / Down    : Walk Forward / Backward'.center(width)}\x1b[0m",
            f"\x1b[38;2;220;226;240m{'A / D                 : Strafe Left / Right'.center(width)}\x1b[0m",
            f"\x1b[38;2;220;226;240m{'Left / Right or Q / E : Turn Camera'.center(width)}\x1b[0m",
            f"\x1b[38;2;220;226;240m{'V                     : Toggle 3rd-Person Samurai / 1st-Person Blade View'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;255;116;132m{'SAMURAI COMBAT & SKILL ARTS ([1]-[5] & [K])'.center(width)}\x1b[0m",
            f"\x1b[38;2;220;226;240m{'Space : 3-Hit Slash  |  G : Guard/Parry  |  T : Flourish  |  U : Katana Forge'.center(width)}\x1b[0m",
            f"\x1b[38;2;126;236;255m{'[1] Iaijutsu Flash (Dash)  |  [2] Whirlwind Cleave (360)  |  [3] Spirit Wave (3D Arc)'.center(width)}\x1b[0m",
            f"\x1b[38;2;196;148;255m{'[4] Shadow Step (Cloak + 2x Crit)  |  [5] Dragon Tempest (ULTIMATE)  |  [K] Skill Tree'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;96;255;168m{'DISPLAY & QUALITY'.center(width)}\x1b[0m",
            f"\x1b[38;2;220;226;240m{'P                     : Cycle Quality (AUTO -> LOW -> MEDIUM -> HIGH -> ULTRA)'.center(width)}\x1b[0m",
            f"\x1b[38;2;220;226;240m{'L : Paper Lantern   |   M : Minimap   |   R : Restart   |   Esc / X : Quit'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;248;206;62m{'>>> PRESS [H], [SPACE], OR [ESC] TO RETURN TO GAME <<<'.center(width)}\x1b[0m",
        ]
        return "\n".join(lines[:term_rows])

    def _render_end_screen(self, engine: SamuraiEngine, width: int, term_rows: int, victory: bool) -> str:
        mins = int(engine.elapsed_time // 60)
        secs = int(engine.elapsed_time % 60)
        k = engine.katana
        if victory:
            col = "96;255;168"
            title = "KENSEI - LEGEND OF THE SWORD SAINT!"
            sub = "Kurogane has fallen. Your katana's name will echo for eternity."
        else:
            col = "245;68;74"
            title = "FALLEN IN BATTLE - GAME OVER"
            sub = "Your blade rests in the blossoms... rise again and reforge your destiny."

        lines = [
            "\x1b[H\x1b[2J",
            "",
            "",
            f"\x1b[38;2;{col}m{('=' * min(width - 4, 62)).center(width)}\x1b[0m",
            f"\x1b[38;2;{col}m{title.center(width)}\x1b[0m",
            f"\x1b[38;2;{col}m{('=' * min(width - 4, 62)).center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;248;206;62m{sub[:width].center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;240;244;252m{f'KATANA : {k.name} [{k.rank_title}]'.center(width)}\x1b[0m",
            f"\x1b[38;2;200;210;228m{f'BUILD  : {k.steel.name} | {k.aura.name} | {k.tsuba.name}'.center(width)}\x1b[0m",
            f"\x1b[38;2;248;206;62m{f'SCORE  : {engine.score}   |   KILLS : {engine.kills}   |   TIME : {mins:02d}:{secs:02d}'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;126;226;255m{'Press [R] to Play Again (keeps Katana)   |   [Esc] or [X] to Quit'.center(width)}\x1b[0m",
        ]
        return "\n".join(lines[:term_rows])


# Backwards-compatible alias
HDRenderer = AsciiRenderer


def _bar(value: int, maximum: int, length: int) -> str:
    filled = int(round(max(0.0, min(1.0, value / max(1, maximum))) * length))
    return "[" + ("#" * filled) + ("-" * (length - filled)) + "]"
