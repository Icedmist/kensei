"""KENSEI Ultra-Detailed HD TrueColor Half-Block 3D Renderer & Two-Handed Katana Viewmodel."""

import math
from typing import List, Optional, Tuple

from katana3d.engine import SamuraiEngine, normalize_angle
from katana3d.katana import KatanaConfig
from katana3d.textures import (
    FLOOR_TEX_SIZE,
    FLOOR_TEXTURES,
    PixelSprite,
    SPRITES,
    TEX_SIZE,
    WALL_TEXTURES,
)

RGB = Tuple[int, int, int]
ASCII_RAMP = " .:-=+*#%@"

# Precomputed fixed celestial star positions (azimuth_radians, elevation_0_to_1, brightness)
SKY_STARS: List[Tuple[float, float, int]] = [
    (((i * 1.6180339) % 1.0) * 2.0 * math.pi, 0.06 + ((i * 0.37) % 0.62), 185 + (i * 23) % 70)
    for i in range(48)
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


def _blend_rgb(base: RGB, overlay: RGB, alpha: float) -> RGB:
    inv = 1.0 - alpha
    return (
        max(0, min(255, int(base[0] * inv + overlay[0] * alpha))),
        max(0, min(255, int(base[1] * inv + overlay[1] * alpha))),
        max(0, min(255, int(base[2] * inv + overlay[2] * alpha))),
    )


class HDRenderer:
    """Ultra-detailed 24-bit TrueColor half-block 3D renderer for KENSEI."""

    def __init__(self, ascii_mode: bool = False) -> None:
        self.ascii_mode = ascii_mode

    def render_frame(self, engine: SamuraiEngine, term_cols: int, term_rows: int) -> str:
        width = max(60, min(term_cols, 136))
        hud_rows = 4
        view_rows = max(16, min(term_rows - hud_rows - 1, 38))

        if engine.game_over:
            return self._render_end_screen(engine, width, view_rows + hud_rows, victory=False)
        if engine.victory:
            return self._render_end_screen(engine, width, view_rows + hud_rows, victory=True)

        pw = width
        ph = view_rows * 2 if not self.ascii_mode else view_rows

        fb: List[List[RGB]] = [[(0, 0, 0)] * pw for _ in range(ph)]
        z_buffer: List[float] = [999.0] * pw
        wall_tops: List[int] = [ph] * pw
        wall_bots: List[int] = [0] * pw

        realm = engine.realm_def
        player = engine.player
        fov = engine.FOV
        half_fov = fov * 0.5
        t_now = engine.elapsed_time

        bob_y = int(round(math.sin(player.walk_bob) * (1.4 if not self.ascii_mode else 0.7)))
        horizon = max(4, min(ph - 4, (ph // 2) + bob_y))

        sky_top = realm.sky_top
        sky_hor = realm.sky_horizon
        fog_rgb = realm.fog_rgb
        lantern_boost = 0.44 if player.lantern_on else 0.0

        sky_rows: List[RGB] = [
            _lerp_rgb(sky_top, sky_hor, y / max(1, horizon))
            for y in range(max(1, horizon + 1))
        ]

        # 1. Raycast 3D textured walls + sky background
        for col in range(pw):
            cam_x = (col / pw) - 0.5
            ray_offset = cam_x * fov
            ray_angle = player.angle + ray_offset

            hit = engine.cast_ray(player.x, player.y, ray_angle, max_dist=20.0)
            perp_dist = max(0.08, hit.distance * math.cos(ray_offset))
            z_buffer[col] = perp_dist

            wall_h = int((ph * 1.02) / perp_dist)
            draw_start = max(0, horizon - wall_h // 2)
            draw_end = min(ph - 1, horizon + wall_h // 2)
            wall_tops[col] = draw_start
            wall_bots[col] = draw_end

            # Sky above wall
            for y in range(0, draw_start):
                fb[y][col] = sky_rows[min(y, len(sky_rows) - 1)]

            # 64x64 Textured wall column
            if wall_h > 0:
                tex = WALL_TEXTURES.get(hit.tile, WALL_TEXTURES["#"])
                tx = int(hit.wall_u * TEX_SIZE) & (TEX_SIZE - 1)
                fog_t = min(0.92, (perp_dist / 15.5) ** 1.25)
                lantern_light = max(0.0, 1.0 - perp_dist / 8.8) * lantern_boost
                shade = min(1.18, realm.ambient + lantern_light)
                if hit.side == 1:
                    shade *= 0.80

                warm = max(0.0, 1.0 - perp_dist / 5.5) * (0.16 if player.lantern_on else 0.0)
                wall_top_exact = horizon - wall_h // 2
                inv_wh = TEX_SIZE / max(1, wall_h)
                inv_f = 1.0 - fog_t
                fr0, fr1, fr2 = fog_rgb[0] * fog_t, fog_rgb[1] * fog_t, fog_rgb[2] * fog_t

                for y in range(draw_start, draw_end + 1):
                    ty = int((y - wall_top_exact) * inv_wh)
                    if ty >= TEX_SIZE:
                        ty = TEX_SIZE - 1
                    elif ty < 0:
                        ty = 0
                    tc = tex[ty][tx]
                    r = (tc[0] * shade + warm * 62) * inv_f + fr0
                    g = (tc[1] * shade + warm * 32) * inv_f + fr1
                    b = (tc[2] * shade) * inv_f + fr2
                    fb[y][col] = (
                        255 if r > 255 else (0 if r < 0 else int(r)),
                        255 if g > 255 else (0 if g < 0 else int(g)),
                        255 if b > 255 else (0 if b < 0 else int(b)),
                    )

        # 2. Perspective-correct 3D Textured Floor Casting!
        self._draw_textured_floor(engine, fb, wall_bots, pw, ph, horizon)

        # 3. Moonlit Sky: Twinkling Stars, Full Moon, Snow-Capped Mt. Fuji & Drifting Petals!
        self._draw_sky_vista(engine, fb, wall_tops, pw, ph, horizon)

        # 4. Depth-sorted Z-buffered 24x24 HD World Sprites
        self._draw_world_sprites(engine, fb, z_buffer, pw, ph, horizon)

        # 5. Sweeping Elemental Slash Arc & Hit Spark Burst
        if engine.swing_timer > 0.0:
            self._draw_slash_arc(engine, fb, pw, ph)
        if engine.hit_flash > 0.0:
            self._draw_hit_sparks(engine, fb, pw, ph)

        # 6. Ultra-Detailed Two-Handed Armored Samurai Katana Viewmodel!
        self._draw_hd_katana(engine, fb, pw, ph)

        # 7. Boss HP Banner (when facing Kurogane, Demon Shogun), Reticle & Flashes
        self._draw_boss_bar_and_flashes(engine, fb, pw, ph)

        # 8. Translucent Pixel Minimap
        if engine.show_minimap:
            self._draw_pixel_minimap(engine, fb, pw, ph)

        # 9. Encode RGB framebuffer -> ANSI TrueColor Half-Blocks & append HUD
        lines = self._encode_buffer(fb, pw, ph)
        lines.extend(self._render_hud(engine, width))
        return "\x1b[H" + "\n".join(lines)

    def _draw_textured_floor(
        self,
        engine: SamuraiEngine,
        fb: List[List[RGB]],
        wall_bots: List[int],
        pw: int,
        ph: int,
        horizon: int,
    ) -> None:
        """Fast scanline perspective floor texture mapping."""
        player = engine.player
        realm = engine.realm_def
        fog_rgb = realm.fog_rgb
        ftex = FLOOR_TEXTURES[engine.realm_index % len(FLOOR_TEXTURES)]
        fmask = FLOOR_TEX_SIZE - 1

        half_fov = engine.FOV * 0.5
        left_angle = player.angle - half_fov
        right_angle = player.angle + half_fov
        lx, ly = math.cos(left_angle), math.sin(left_angle)
        rx, ry = math.cos(right_angle), math.sin(right_angle)
        dx_ray = rx - lx
        dy_ray = ry - ly

        proj_z = ph * 0.51
        px0, py0 = player.x, player.y
        lantern_on = player.lantern_on
        ambient = realm.ambient

        for y in range(horizon + 1, ph):
            p = y - horizon
            row_dist = proj_z / p
            fog_t = min(0.92, (row_dist / 13.5) ** 1.2)
            inv_f = 1.0 - fog_t
            fr0, fr1, fr2 = fog_rgb[0] * fog_t, fog_rgb[1] * fog_t, fog_rgb[2] * fog_t
            lantern = (max(0.0, 1.0 - row_dist / 7.5) * 0.45) if lantern_on else 0.0
            shade = min(1.15, ambient + lantern)
            warm_r = lantern * 48.0
            warm_g = lantern * 24.0

            step_x = row_dist * dx_ray / pw
            step_y = row_dist * dy_ray / pw
            fx = px0 + row_dist * lx
            fy = py0 + row_dist * ly

            fb_row = fb[y]
            for x in range(pw):
                if y > wall_bots[x]:
                    tx = int(fx * FLOOR_TEX_SIZE) & fmask
                    ty = int(fy * FLOOR_TEX_SIZE) & fmask
                    tc = ftex[ty][tx]
                    r = (tc[0] * shade + warm_r) * inv_f + fr0
                    g = (tc[1] * shade + warm_g) * inv_f + fr1
                    b = (tc[2] * shade) * inv_f + fr2
                    fb_row[x] = (
                        255 if r > 255 else (0 if r < 0 else int(r)),
                        255 if g > 255 else (0 if g < 0 else int(g)),
                        255 if b > 255 else (0 if b < 0 else int(b)),
                    )
                fx += step_x
                fy += step_y

    def _draw_sky_vista(
        self,
        engine: SamuraiEngine,
        fb: List[List[RGB]],
        wall_tops: List[int],
        pw: int,
        ph: int,
        horizon: int,
    ) -> None:
        player = engine.player
        realm = engine.realm_def
        fov = engine.FOV
        half_fov = fov * 0.5
        t_now = engine.elapsed_time

        # A. Twinkling starfield across upper sky
        for az, elev, bright in SKY_STARS:
            ang = normalize_angle(az - player.angle)
            if abs(ang) > half_fov:
                continue
            sx = int((0.5 + ang / fov) * pw)
            sy = int(elev * horizon)
            if 0 <= sx < pw and 0 <= sy < wall_tops[sx]:
                twinkle = 0.72 + 0.28 * math.sin(t_now * 3.2 + az * 5.0)
                v = int(bright * twinkle)
                fb[sy][sx] = (v, v, min(255, v + 22))

        # B. Distant Snow-Capped Mt. Fuji Silhouette on the horizon!
        fuji_angle = normalize_angle(0.45 - player.angle)
        if abs(fuji_angle) < half_fov + 0.6:
            fuji_cx = int((0.5 + fuji_angle / fov) * pw)
            fuji_half_w = int(pw * 0.34)
            fuji_h = max(5, int(horizon * 0.52))
            base_col = _lerp_rgb(realm.sky_top, (42, 46, 78), 0.65)
            snow_col = (224, 232, 248)
            for dx in range(-fuji_half_w, fuji_half_w + 1):
                x = fuji_cx + dx
                if not (0 <= x < pw):
                    continue
                norm = abs(dx) / max(1, fuji_half_w)
                # Iconic graceful concave Fuji slope with flat crater summit
                if norm < 0.08:
                    profile = 1.0
                else:
                    profile = max(0.0, ((1.0 - norm) / 0.92) ** 1.45)
                peak_y = horizon - int(profile * fuji_h)
                snow_line = horizon - int(fuji_h * 0.66) + int(math.sin(dx * 0.45) * 1.4)
                y_limit = min(horizon, wall_tops[x])
                for y in range(max(0, peak_y), y_limit):
                    if y < snow_line:
                        fb[y][x] = snow_col
                    else:
                        fb[y][x] = base_col

        # C. Full Moon with Luminous Halo
        moon_angle = normalize_angle(0.85 - player.angle)
        moon_cx = int((0.5 + moon_angle / fov) * pw)
        moon_cy = int(horizon * 0.30)
        moon_rx = max(3, int(pw * 0.044))
        moon_ry = max(3, int(ph * 0.088)) if not self.ascii_mode else max(2, int(ph * 0.09))

        for dy in range(-moon_ry - 4, moon_ry + 5):
            y = moon_cy + dy
            if not (0 <= y < horizon):
                continue
            for dx in range(-moon_rx - 4, moon_rx + 5):
                x = moon_cx + dx
                if not (0 <= x < pw) or y >= wall_tops[x]:
                    continue
                norm = (dx / max(1, moon_rx)) ** 2 + (dy / max(1, moon_ry)) ** 2
                if norm <= 1.0:
                    # Subtle lunar crater shading
                    crater = 14 if ((dx + 1) ** 2 + (dy - 1) ** 2) <= max(2, moon_rx // 2) else 0
                    fb[y][x] = (250 - crater, 245 - crater, 224 - crater)
                elif norm <= 2.3:
                    glow = max(0.0, 1.0 - (norm - 1.0) / 1.3) * 0.42
                    fb[y][x] = _blend_rgb(fb[y][x], (235, 224, 248), glow)

        # D. Drifting Sakura Petals / Pagoda Embers / Spirit Motes
        if realm.petals:
            pcol = realm.petal_rgb
            for i in range(22):
                px = int((i * 27.3 + t_now * (5.2 + (i % 3) * 2.1)) % pw)
                py = int((i * 11.7 + t_now * (2.8 + (i % 4)) + math.sin(t_now * 2.2 + i) * 3.0) % max(4, horizon))
                if py < wall_tops[px]:
                    fb[py][px] = pcol

    def _draw_world_sprites(
        self,
        engine: SamuraiEngine,
        fb: List[List[RGB]],
        z_buffer: List[float],
        pw: int,
        ph: int,
        horizon: int,
    ) -> None:
        player = engine.player
        fov = engine.FOV
        half_fov = fov * 0.5
        fog_rgb = engine.realm_def.fog_rgb
        t_now = engine.elapsed_time

        items: List[Tuple[float, float, float, PixelSprite, float, bool, Optional[RGB], Optional[float]]] = []

        for e in engine.enemies:
            if not e.alive:
                continue
            dist = math.hypot(e.x - player.x, e.y - player.y)
            bob = 0.0 if e.passive else math.sin(e.bob_phase) * 0.02
            tint: Optional[RGB] = None
            if e.burn_timer > 0.0:
                tint = (255, 110, 30)
            elif e.slow_timer > 0.0:
                tint = (90, 220, 255)
            elif e.stun_timer > 0.0:
                tint = (255, 240, 80)
            hp_ratio = (e.hp / e.max_hp) if e.hp < e.max_hp else None
            items.append((dist, e.x, e.y, SPRITES[e.kind], bob, e.hurt_timer > 0.0, tint, hp_ratio))

        for p in engine.props:
            if p.collected:
                continue
            dist = math.hypot(p.x - player.x, p.y - player.y)
            bob = math.sin(t_now * 3.8 + p.x) * (0.04 if p.kind in ("orb", "seal") else 0.0)
            items.append((dist, p.x, p.y, SPRITES[p.kind], bob, False, None, None))

        gx, gy = engine.gate_pos
        gate_dist = math.hypot(gx - player.x, gy - player.y)
        boss_alive = any(e.alive and e.kind == "shogun" for e in engine.enemies)
        unlocked = player.has_seal and not boss_alive
        items.append((gate_dist, gx, gy, SPRITES["gate_unlocked" if unlocked else "gate_locked"], 0.0, False, None, None))

        items.sort(key=lambda it: it[0], reverse=True)

        for dist, sx, sy, sp, extra_bob, is_hurt, status_tint, hp_ratio in items:
            if dist < 0.24 or dist > 18.0:
                continue
            dx = sx - player.x
            dy = sy - player.y
            ang = normalize_angle(math.atan2(dy, dx) - player.angle)
            if abs(ang) > half_fov + 0.4:
                continue

            perp_dist = max(0.24, dist * math.cos(ang))
            screen_cx = int((0.5 + ang / fov) * pw)

            sp_h = int((ph * 1.02 * sp.scale) / perp_dist)
            aspect = (sp.width / sp.height) * (1.05 if not self.ascii_mode else 1.75)
            sp_w = int(sp_h * aspect)
            if sp_h < 2 or sp_w < 2:
                continue

            v_shift = int(((sp.v_offset + extra_bob) * ph * 1.02) / perp_dist)
            top = horizon - sp_h // 2 + v_shift
            bottom = top + sp_h
            left = screen_cx - sp_w // 2
            right = left + sp_w

            fog_t = min(0.85, (perp_dist / 15.0) ** 1.3)
            shade = min(1.12, engine.realm_def.ambient + (0.38 if player.lantern_on and perp_dist < 8.5 else 0.0))

            c0 = max(0, left)
            c1 = min(pw - 1, right - 1)
            r0 = max(0, top)
            r1 = min(ph - 1, bottom - 1)

            for col in range(c0, c1 + 1):
                if perp_dist >= z_buffer[col]:
                    continue
                tx = int(((col - left) / sp_w) * sp.width)
                tx = max(0, min(sp.width - 1, tx))
                for row in range(r0, r1 + 1):
                    ty = int(((row - top) / sp_h) * sp.height)
                    ty = max(0, min(sp.height - 1, ty))
                    pix = sp.pixels[ty][tx]
                    if pix is None:
                        continue
                    if is_hurt:
                        fb[row][col] = (255, 245, 240)
                    elif sp.glow[ty][tx]:
                        fb[row][col] = pix
                    else:
                        lit = _scale_rgb(pix, shade)
                        if status_tint is not None:
                            lit = _blend_rgb(lit, status_tint, 0.38)
                        fb[row][col] = _lerp_rgb(lit, fog_rgb, fog_t)

            # Floating HD HP bar above wounded enemies
            if hp_ratio is not None and top >= 3 and perp_dist < 10.5:
                bar_w = max(8, min(24, sp_w))
                bar_l = max(1, screen_cx - bar_w // 2)
                bar_r = min(pw - 2, bar_l + bar_w)
                bar_y = top - 2
                filled = int(bar_w * max(0.0, min(1.0, hp_ratio)))
                for bx in range(bar_l, bar_r):
                    if perp_dist < z_buffer[bx]:
                        fb[bar_y][bx] = (238, 52, 58) if (bx - bar_l) < filled else (42, 22, 26)

    def _draw_slash_arc(self, engine: SamuraiEngine, fb: List[List[RGB]], pw: int, ph: int) -> None:
        progress = 1.0 - (engine.swing_timer / max(0.01, engine.swing_duration))
        trail_rgb = engine.katana.aura.slash_trail_rgb
        core_rgb = (255, 255, 255)
        style = engine.swing_style

        steps = 48
        for i in range(steps):
            s = i / steps
            if s > progress + 0.12 or s < progress - 0.62:
                continue
            fade = max(0.0, 1.0 - abs(progress - s) * 1.9)
            if style == 0:
                x = pw * (0.88 - 0.76 * s)
                y = ph * (0.26 + 0.44 * s - 0.14 * math.sin(s * math.pi))
            elif style == 1:
                x = pw * (0.12 + 0.76 * s)
                y = ph * (0.68 - 0.40 * s - 0.12 * math.sin(s * math.pi))
            else:
                x = pw * (0.50 + 0.08 * math.sin(s * math.pi))
                y = ph * (0.08 + 0.78 * s)

            radius = 2 if not self.ascii_mode else 1
            ix, iy = int(x), int(y)
            for dy in range(-radius, radius + 1):
                for dx in range(-radius, radius + 1):
                    px, py = ix + dx, iy + dy
                    if 0 <= px < pw and 0 <= py < ph:
                        if dx == 0 and dy == 0:
                            fb[py][px] = _blend_rgb(fb[py][px], core_rgb, fade * 0.92)
                        else:
                            fb[py][px] = _blend_rgb(fb[py][px], trail_rgb, fade * 0.56)

    def _draw_hit_sparks(self, engine: SamuraiEngine, fb: List[List[RGB]], pw: int, ph: int) -> None:
        """Crisp steel/elemental impact spark burst around center reticle on hit."""
        cx, cy = pw // 2, ph // 2
        progress = 1.0 - (engine.hit_flash / 0.14)
        spark_col = engine.katana.aura.particle_rgb if engine.katana.aura_id != "none" else (255, 232, 140)
        for i in range(10):
            ang = i * (2.0 * math.pi / 10.0) + 0.3
            rad = (2.0 + progress * 9.0) * (0.7 + (i % 3) * 0.25)
            sx = int(cx + math.cos(ang) * rad)
            sy = int(cy + math.sin(ang) * rad * (1.0 if not self.ascii_mode else 0.55))
            if 0 <= sx < pw and 0 <= sy < ph:
                fb[sy][sx] = spark_col

    def _draw_hd_katana(self, engine: SamuraiEngine, fb: List[List[RGB]], pw: int, ph: int) -> None:
        """Ultra-detailed two-handed armored Samurai holding customized Katana with wavy Hamon & Bo-Hi."""
        katana: KatanaConfig = engine.katana
        steel = katana.steel
        aura = katana.aura
        tsuba = katana.tsuba
        tsuka = katana.tsuka
        t_now = engine.elapsed_time

        sway_x = math.cos(engine.player.walk_bob * 0.5) * (pw * 0.018)
        sway_y = abs(math.sin(engine.player.walk_bob * 0.5)) * (ph * 0.025)
        breath = math.sin(t_now * 2.4) * (ph * 0.011)

        hx = pw * 0.72 + sway_x
        hy = ph * 0.80 + sway_y + breath
        angle = -2.14

        if engine.flourish_timer > 0.0:
            p = 1.0 - (engine.flourish_timer / 1.6)
            ease = math.sin(min(1.0, p * 2.2) * math.pi * 0.5) if p < 0.8 else max(0.0, (1.0 - p) * 5.0)
            hx = pw * (0.72 - 0.46 * ease)
            hy = ph * (0.80 - 0.16 * ease) + math.sin(t_now * 5.0) * 1.5
            angle = -2.14 + (1.84 * ease) + math.sin(t_now * 4.5) * 0.08 * ease
        elif engine.guard_timer > 0.0:
            hx = pw * 0.28
            hy = ph * 0.64
            angle = -0.32
        elif engine.swing_timer > 0.0:
            p = 1.0 - (engine.swing_timer / max(0.01, engine.swing_duration))
            if engine.swing_style == 0:
                hx = pw * (0.82 - 0.54 * p)
                hy = ph * (0.62 + 0.24 * p)
                angle = -1.12 - 1.58 * p
            elif engine.swing_style == 1:
                hx = pw * (0.24 + 0.58 * p)
                hy = ph * (0.84 - 0.18 * p)
                angle = -2.65 + 1.68 * p
            else:
                hx = pw * 0.56
                hy = ph * (0.44 + 0.44 * p)
                angle = -1.55 + 0.35 * (p - 0.5)

        dir_x = math.cos(angle)
        dir_y = math.sin(angle)
        norm_x = -dir_y
        norm_y = dir_x

        scale_unit = min(pw * 0.92, ph * 1.18)
        blade_len = scale_unit * 0.57 * katana.visual_length_factor
        hilt_len = scale_unit * 0.21
        blade_half_w = max(1.8, scale_unit * 0.024)
        curve_amt = scale_unit * 0.036

        def put(px: float, py: float, rgb: RGB, alpha: float = 1.0) -> None:
            ix, iy = int(round(px)), int(round(py))
            if 0 <= ix < pw and 0 <= iy < ph:
                if alpha >= 0.99:
                    fb[iy][ix] = rgb
                else:
                    fb[iy][ix] = _blend_rgb(fb[iy][ix], rgb, alpha)

        # A. Draw Tsuka (Long Two-Handed Katana Hilt with Menuki, Fuchi & Kashira)
        steps_hilt = max(14, int(hilt_len * 1.6))
        hilt_w = max(1.9, blade_half_w * 1.15)
        for i in range(steps_hilt + 1):
            frac = i / steps_hilt
            dist = -hilt_len * (1.0 - frac)
            cx = hx + dir_x * dist
            cy = hy + dir_y * dist
            for ni in range(-int(hilt_w + 1), int(hilt_w + 2)):
                px = cx + norm_x * ni
                py = cy + norm_y * ni
                if i <= 2 or i >= steps_hilt - 1:
                    col = tsuka.pommel_rgb  # Kashira pommel & Fuchi collar
                elif abs(frac - 0.52) < 0.08 and abs(ni) <= 1:
                    col = (242, 198, 66)    # Golden Menuki ornament tucked in wrap!
                else:
                    diamond = ((i // 2) + abs(ni)) % 2 == 0
                    col = tsuka.wrap_rgb if diamond else tsuka.under_rgb
                put(px, py, col)

        # B. Draw Two-Handed Armored Samurai Hands & Kimono Sleeves gripping the Tsuka!
        # Upper hand (right) near tsuba + lower hand (left) near pommel
        for hand_frac, is_upper in ((0.22, True), (0.78, False)):
            hand_center_dist = -hilt_len * hand_frac
            hc_x = hx + dir_x * hand_center_dist
            hc_y = hy + dir_y * hand_center_dist
            gw = int(blade_half_w * 1.85)
            gl = max(3, int(hilt_len * 0.22))
            for ti in range(-gl // 2, gl // 2 + 1):
                for ni in range(-gw, gw + 1):
                    px = hc_x + dir_x * ti + norm_x * ni
                    py = hc_y + dir_y * ti + norm_y * ni
                    # Finger ridges & armored kote knuckles
                    if abs(ni) >= gw - 1:
                        col = (28, 24, 34)
                    elif ti % 2 == 0:
                        col = (56, 48, 62) if is_upper else (48, 42, 54)
                    else:
                        col = (38, 34, 44)
                    put(px, py, col)

        # Forearm kote armor & indigo haori sleeve extending downward from lower hand
        sleeve_base_x = hx - dir_x * (hilt_len * 0.92)
        sleeve_base_y = hy - dir_y * (hilt_len * 0.92)
        sleeve_len = int(hilt_len * 0.72)
        for s in range(0, sleeve_len):
            cx = sleeve_base_x - dir_x * (s * 0.8) + norm_x * (s * 0.15)
            cy = sleeve_base_y - dir_y * (s * 0.8) + norm_y * (s * 0.15)
            sw = int(blade_half_w * (2.2 + s * 0.08))
            for ni in range(-sw, sw + 1):
                if s < 3:
                    col = (226, 182, 64)  # Gold brocade sleeve cuff trim
                elif s % 4 == 0 and abs(ni) < sw - 1:
                    col = (52, 74, 134)   # Subtle indigo weave highlight
                else:
                    col = (32, 48, 94)    # Deep samurai indigo kimono sleeve
                put(cx + norm_x * ni, cy + norm_y * ni, col)

        # C. Draw Habaki (Golden Blade Collar)
        for i in range(1, 5):
            cx = hx + dir_x * i
            cy = hy + dir_y * i
            for ni in range(-int(blade_half_w + 1), int(blade_half_w + 2)):
                col = (248, 212, 86) if i == 2 else (196, 152, 44)
                put(cx + norm_x * ni, cy + norm_y * ni, col)

        # D. Draw Curved Katana Blade with Wavy Hamon Temper Line & Bo-Hi Groove!
        steps_blade = max(28, int(blade_len * 1.8))
        glint_pos = (t_now * 0.55) % 1.35

        for i in range(4, steps_blade + 1):
            t = i / steps_blade
            curve = (t * t) * curve_amt
            cx = hx + dir_x * (t * blade_len) - norm_x * curve
            cy = hy + dir_y * (t * blade_len) - norm_y * curve

            taper = 1.0 if t < 0.84 else max(0.15, (1.0 - t) / 0.16)
            half_w = blade_half_w * taper
            glint = max(0.0, 1.0 - abs(t - glint_pos) * 9.0)

            # Authentic wavy Hamon temper line threshold along the edge
            hamon_wave = 0.25 + 0.22 * math.sin(t * 34.0)

            n_min = -int(math.ceil(half_w))
            n_max = int(math.ceil(half_w))
            for ni in range(n_min, n_max + 1):
                if abs(ni) > half_w + 0.35:
                    continue
                px = cx + norm_x * ni
                py = cy + norm_y * ni
                n_frac = ni / max(0.5, half_w)  # -1 (spine) .. +1 (cutting edge)

                if n_frac >= hamon_wave:
                    col = steel.edge_rgb
                elif n_frac <= -0.68:
                    col = steel.spine_rgb
                elif -0.58 <= n_frac <= -0.25 and 0.08 < t < 0.78:
                    # Etched Bo-Hi blood groove / fuller along the spine
                    col = _lerp_rgb(steel.spine_rgb, steel.body_rgb, 0.35)
                else:
                    col = steel.body_rgb
                    if steel.id == "damascus":
                        wave = math.sin(t * 30.0 + ni * 1.9) * 0.5 + 0.5
                        col = _lerp_rgb(steel.spine_rgb, steel.edge_rgb, 0.35 + wave * 0.45)

                if glint > 0.05:
                    col = _lerp_rgb(col, steel.sheen_rgb, glint * 0.82)

                if aura.id != "none" and n_frac >= 0.0:
                    pulse = 0.24 + 0.14 * math.sin(t_now * 7.0 + t * 10.0)
                    col = _lerp_rgb(col, aura.glow_rgb, pulse)

                put(px, py, col)

        # E. Draw Tsuba (Customizable Handguard)
        tsuba_span = int(blade_half_w * (3.7 if tsuba.shape == "shogun" else 3.2))
        for ni in range(-tsuba_span, tsuba_span + 1):
            for ti in range(-1, 3):
                if tsuba.shape == "dragon":
                    wing_shift = abs(ni) * 0.38
                    px = hx + dir_x * (ti + wing_shift) + norm_x * ni
                    py = hy + dir_y * (ti + wing_shift) + norm_y * ni
                    col = tsuba.accent_rgb if abs(ni) >= tsuba_span - 1 or ti == 1 else tsuba.primary_rgb
                elif tsuba.shape == "lotus":
                    if abs(ni) == tsuba_span and ti in (-1, 2):
                        continue
                    px = hx + dir_x * ti + norm_x * ni
                    py = hy + dir_y * ti + norm_y * ni
                    col = tsuba.accent_rgb if (abs(ni) % 2 == 1) else tsuba.primary_rgb
                elif tsuba.shape == "shogun":
                    px = hx + dir_x * ti + norm_x * ni
                    py = hy + dir_y * ti + norm_y * ni
                    col = tsuba.accent_rgb if (ti == 0 or abs(ni) == tsuba_span) else tsuba.primary_rgb
                else:
                    if abs(ni) == tsuba_span and ti != 0:
                        continue
                    px = hx + dir_x * ti + norm_x * ni
                    py = hy + dir_y * ti + norm_y * ni
                    col = tsuba.accent_rgb if abs(ni) >= tsuba_span - 1 else tsuba.primary_rgb
                put(px, py, col)

        # F. Animated Elemental Aura Particles along the Blade
        if aura.id != "none":
            num_particles = 16 + katana.spirit * 3
            for idx in range(num_particles):
                phase = (t_now * (1.8 if aura.id != "lightning" else 5.2) + idx * 0.27) % 1.0
                t = 0.12 + 0.84 * ((idx * 0.19 + phase * 0.35) % 1.0)
                curve = (t * t) * curve_amt
                cx = hx + dir_x * (t * blade_len) - norm_x * curve
                cy = hy + dir_y * (t * blade_len) - norm_y * curve

                if aura.id == "flame":
                    ox = math.sin(t_now * 9.0 + idx) * 2.2
                    oy = -phase * 6.5
                    pcol = aura.particle_rgb if phase < 0.55 else aura.glow_rgb
                elif aura.id == "frost":
                    ox = math.cos(t_now * 3.5 + idx * 1.7) * 3.4
                    oy = phase * 3.5 - 1.5
                    pcol = aura.particle_rgb if (idx % 2 == 0) else (235, 252, 255)
                elif aura.id == "lightning":
                    jitter = ((idx * 17 + int(t_now * 24)) % 7) - 3
                    ox = norm_x * jitter * 1.4
                    oy = norm_y * jitter * 1.4
                    pcol = aura.particle_rgb if (idx % 2 == 0) else aura.glow_rgb
                else:
                    ox = math.sin(t_now * 4.0 + idx) * 4.6
                    oy = phase * 4.6 - 2.0
                    pcol = aura.particle_rgb if (idx % 2 == 0) else (255, 224, 238)

                put(cx + ox, cy + oy, pcol, alpha=0.88)

    def _draw_boss_bar_and_flashes(
        self,
        engine: SamuraiEngine,
        fb: List[List[RGB]],
        pw: int,
        ph: int,
    ) -> None:
        # Boss Health Bar across top-center if Kurogane is alive & alerted
        boss = next((e for e in engine.enemies if e.kind == "shogun" and e.alive and e.alerted), None)
        if boss is not None and ph > 8:
            bar_w = min(pw - 16, 48)
            x0 = (pw - bar_w) // 2
            ratio = max(0.0, boss.hp / boss.max_hp)
            filled = int(bar_w * ratio)
            for y in (2, 3):
                for dx in range(-1, bar_w + 1):
                    x = x0 + dx
                    if 0 <= x < pw:
                        if dx == -1 or dx == bar_w:
                            fb[y][x] = (246, 200, 62)
                        elif dx < filled:
                            fb[y][x] = (212, 62, 245) if y == 2 else (162, 32, 198)
                        else:
                            fb[y][x] = (34, 18, 42)

        cx, cy = pw // 2, ph // 2
        if engine.hit_flash > 0.0:
            col = (255, 86, 72)
            for d in (-1, 0, 1):
                if 0 <= cy + d < ph and 0 <= cx + d < pw:
                    fb[cy + d][cx + d] = col
                if 0 <= cy + d < ph and 0 <= cx - d < pw:
                    fb[cy + d][cx - d] = col
        else:
            col = engine.katana.aura.particle_rgb if engine.katana.aura_id != "none" else (210, 235, 255)
            fb[cy][cx] = col

        flash_col: Optional[RGB] = None
        if engine.damage_flash > 0.0:
            flash_col = (220, 32, 36)
        elif engine.parry_flash > 0.0:
            flash_col = (255, 224, 72)
        elif engine.pickup_flash > 0.0:
            flash_col = (82, 240, 152)

        if flash_col is not None:
            for x in range(pw):
                fb[0][x] = flash_col
                fb[ph - 1][x] = flash_col
            for y in range(ph):
                fb[y][0] = flash_col
                fb[y][pw - 1] = flash_col

    def _draw_pixel_minimap(
        self,
        engine: SamuraiEngine,
        fb: List[List[RGB]],
        pw: int,
        ph: int,
    ) -> None:
        map_w = min(engine.width, pw // 4)
        map_h = min(engine.height, ph // 3)
        if map_w < 6 or map_h < 6:
            return

        px, py = int(engine.player.x), int(engine.player.y)
        ox = max(0, min(engine.width - map_w, px - map_w // 2))
        oy = max(0, min(engine.height - map_h, py - map_h // 2))

        for my in range(map_h):
            sy = my + 2
            if sy >= ph - 1:
                break
            for mx in range(map_w):
                sx = mx + 2
                if sx >= pw - 1:
                    break
                tile = engine.tile_at(ox + mx, oy + my)
                if tile == "#":
                    c = (120, 126, 138)
                elif tile == "S":
                    c = (212, 194, 150)
                elif tile == "T":
                    c = (196, 48, 44)
                elif tile == "B":
                    c = (56, 148, 72)
                elif tile == "O":
                    c = (86, 62, 128)
                elif tile == "G":
                    c = (72, 245, 225) if engine.player.has_seal else (235, 62, 58)
                else:
                    c = (16, 18, 26)
                fb[sy][sx] = _blend_rgb(fb[sy][sx], c, 0.78)

        for p in engine.props:
            if p.collected:
                continue
            rx, ry = int(p.x) - ox, int(p.y) - oy
            if 0 <= rx < map_w and 0 <= ry < map_h:
                if p.kind == "forge":
                    fb[ry + 2][rx + 2] = (255, 136, 36)
                elif p.kind == "seal":
                    fb[ry + 2][rx + 2] = (82, 255, 168)
                elif p.kind == "chest":
                    fb[ry + 2][rx + 2] = (248, 212, 62)
                elif p.kind == "orb":
                    fb[ry + 2][rx + 2] = (146, 220, 255)

        for e in engine.enemies:
            if not e.alive:
                continue
            rx, ry = int(e.x) - ox, int(e.y) - oy
            if 0 <= rx < map_w and 0 <= ry < map_h:
                fb[ry + 2][rx + 2] = (196, 162, 92) if e.passive else (255, 58, 66)

        prx, pry = px - ox, py - oy
        if 0 <= prx < map_w and 0 <= pry < map_h:
            fb[pry + 2][prx + 2] = (255, 255, 255)

    def _encode_buffer(self, fb: List[List[RGB]], pw: int, ph: int) -> List[str]:
        lines: List[str] = []
        if self.ascii_mode:
            ramp_len = len(ASCII_RAMP)
            for y in range(ph):
                row = fb[y]
                parts: List[str] = []
                prev_fg: Optional[RGB] = None
                for x in range(pw):
                    rgb = row[x]
                    lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255.0
                    ch = ASCII_RAMP[min(ramp_len - 1, int(lum * ramp_len))]
                    if rgb != prev_fg:
                        parts.append(f"\x1b[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m")
                        prev_fg = rgb
                    parts.append(ch)
                parts.append("\x1b[0m")
                lines.append("".join(parts))
            return lines

        for y in range(0, ph, 2):
            top_row = fb[y]
            bot_row = fb[y + 1] if y + 1 < ph else top_row
            parts = []
            prev_fg = None
            prev_bg = None
            for x in range(pw):
                fg = top_row[x]
                bg = bot_row[x]
                if fg != prev_fg:
                    parts.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                    prev_fg = fg
                if bg != prev_bg:
                    parts.append(f"\x1b[48;2;{bg[0]};{bg[1]};{bg[2]}m")
                    prev_bg = bg
                parts.append("\u2580")
            parts.append("\x1b[0m")
            lines.append("".join(parts))
        return lines

    def _render_hud(self, engine: SamuraiEngine, width: int) -> List[str]:
        p = engine.player
        k = engine.katana
        hp_bar = _bar(p.hp, p.max_hp, 10)
        hp_rgb = "72;235;112" if p.hp > 60 else ("248;212;62" if p.hp > 30 else "245;68;68")

        dash_ready = "READY" if engine.dash_cooldown <= 0.0 else f"{engine.dash_cooldown:3.1f}s"
        dash_rgb = "96;240;255" if engine.dash_cooldown <= 0.0 else "140;145;160"

        seal_txt = "\x1b[38;2;96;255;168mSEAL: YES\x1b[0m" if p.has_seal else "\x1b[38;2;130;134;148mSEAL: NO \x1b[0m"
        shrine_tag = "  \x1b[38;2;255;164;52m[FORGE SHRINE: -20%]\x1b[0m" if engine.near_forge_shrine() else ""
        combo_tag = f"  \x1b[38;2;255;115;175m{engine.combo_count}x COMBO!\x1b[0m" if engine.combo_count >= 2 else ""

        sep = f"\x1b[38;2;92;98;120m{'=' * width}\x1b[0m"

        line1 = (
            f"\x1b[38;2;{hp_rgb}mHP {hp_bar} {p.hp:3d}\x1b[0m  "
            f"\x1b[38;2;248;206;62mKOBAN:{p.koban:4d}\x1b[0m  "
            f"\x1b[38;2;126;226;255mORBS:{p.spirit_orbs:2d}\x1b[0m  "
            f"\x1b[38;2;{dash_rgb}mDASH:{dash_ready}\x1b[0m  "
            f"{seal_txt}{shrine_tag}{combo_tag}"
        )

        katana_badge = (
            f"{k.name} [{k.rank_title}] "
            f"| {k.steel.name} + {k.aura.name} "
            f"| DMG:{k.slash_damage} RCH:{k.attack_reach:.1f}"
        )
        status = engine.status_message if engine.status_timer > 0.0 else katana_badge
        status_w = max(16, width - 27)
        clipped = status[: status_w - 2] if len(status) > status_w - 2 else status
        line2 = (
            f"\x1b[38;2;240;244;252m{clipped:<{status_w}}\x1b[0m"
            f"\x1b[38;2;248;206;62mSCORE:{engine.score:5d}\x1b[0m  "
            f"\x1b[38;2;245;82;86mFOES:{engine.remaining_hostiles():2d}\x1b[0m"
        )

        controls = "[WASD] Move [Q/E or Arrows] Turn [Space] Slash [C/Enter] Dash [G] Parry [T] Flourish [U] FORGE [L] Lantern [Esc] Quit"
        line3 = f"\x1b[38;2;152;158;178m{controls[:width]}\x1b[0m"

        return [sep, line1 + "\x1b[K", line2 + "\x1b[K", line3 + "\x1b[K"]

    def render_title_screen(self, term_cols: int, term_rows: int) -> str:
        width = max(60, min(term_cols, 108))
        banner = [
            r"  _  _______ _   _ ____  _____ ___  ",
            r" | |/ / ____| \ | / ___|| ____|_ _| ",
            r" | ' /|  _| |  \| \___ \|  _|  | |  ",
            r" | . \| |___| |\  |___) | |___ | |  ",
            r" |_|\_\_____|_| \_|____/|_____|___| ",
        ]
        lines = ["\x1b[H\x1b[2J", ""]
        for i, row in enumerate(banner):
            r = 255
            g = 86 + i * 32
            b = 104 + i * 26
            lines.append(f"\x1b[38;2;{r};{g};{b}m{row[:width].center(width)}\x1b[0m")

        lines.extend([
            "",
            f"\x1b[38;2;248;206;62m{'SWORD SAINT  -  HD TRUECOLOR 3D SAMURAI & KATANA FORGE'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;230;236;248m{'Walk moonlit Japanese realms beneath Mt. Fuji, duel Ronin & Oni, and forge your blade.'.center(width)}\x1b[0m",
            f"\x1b[38;2;255;166;204m{'Customize Steel, Elemental Auras, Tsuba Guard & Tsuka Wrap - live in TrueColor HD!'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;126;226;255m{'SAMURAI CONTROLS'.center(width)}\x1b[0m",
            f"\x1b[38;2;200;206;222m{'W/S/A/D : Walk & Strafe   |   Left/Right or Q/E : Turn Camera'.center(width)}\x1b[0m",
            f"\x1b[38;2;200;206;222m{'Space : 3-Hit Katana Slash   |   C / Enter : Iaijutsu Dash-Slash'.center(width)}\x1b[0m",
            f"\x1b[38;2;200;206;222m{'G : Parry / Guard   |   T : Flourish / Inspect Blade   |   U : OPEN KATANA FORGE'.center(width)}\x1b[0m",
            f"\x1b[38;2;200;206;222m{'L : Lantern   |   M : Minimap   |   R : Restart   |   Esc : Quit'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;96;255;168m{'>>> PRESS [SPACE] OR [ENTER] TO DRAW YOUR KATANA <<<'.center(width)}\x1b[0m",
        ])
        return "\n".join(lines)

    def _render_end_screen(self, engine: SamuraiEngine, width: int, height: int, victory: bool) -> str:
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
        return "\n".join(lines)


def _bar(value: int, maximum: int, length: int) -> str:
    filled = int(round(max(0.0, min(1.0, value / max(1, maximum))) * length))
    return "[" + ("#" * filled) + ("-" * (length - filled)) + "]"
