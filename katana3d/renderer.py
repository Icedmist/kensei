"""HD 24-bit TrueColor Half-Block 3D Renderer & Procedural Katana Viewmodel."""

import math
from typing import List, Optional, Tuple

from katana3d.engine import SamuraiEngine, normalize_angle
from katana3d.katana import KatanaConfig
from katana3d.textures import PixelSprite, SPRITES, TEX_SIZE, WALL_TEXTURES

RGB = Tuple[int, int, int]
ASCII_RAMP = " .:-=+*#%@"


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
    """Renders 3D realms + procedural HD Katana at 2x vertical pixel resolution."""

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

        # True HD pixel height = 2x terminal rows using half-block character '▀'
        pw = width
        ph = view_rows * 2 if not self.ascii_mode else view_rows

        fb: List[List[RGB]] = [[(0, 0, 0)] * pw for _ in range(ph)]
        z_buffer: List[float] = [999.0] * pw

        realm = engine.realm_def
        player = engine.player
        fov = engine.FOV
        half_fov = fov * 0.5
        t_now = engine.elapsed_time

        bob_y = int(round(math.sin(player.walk_bob) * (1.4 if not self.ascii_mode else 0.7)))
        horizon = (ph // 2) + bob_y

        # Precompute sky & floor vertical gradients once per frame
        sky_top = realm.sky_top
        sky_hor = realm.sky_horizon
        flr_near = realm.floor_near
        flr_far = realm.floor_far
        fog_rgb = realm.fog_rgb
        lantern_boost = 0.42 if player.lantern_on else 0.0

        sky_rows: List[RGB] = [
            _lerp_rgb(sky_top, sky_hor, y / max(1, horizon))
            for y in range(max(1, horizon + 1))
        ]
        floor_rows: List[RGB] = [
            _lerp_rgb(flr_far, flr_near, max(0.0, (y - horizon) / max(1, ph - horizon)) ** 1.15)
            for y in range(ph)
        ]

        # Moon screen position rotates smoothly with player yaw
        moon_angle = normalize_angle(0.75 - player.angle)
        moon_cx = int((0.5 + moon_angle / fov) * pw)
        moon_cy = int(horizon * 0.34)
        moon_rx = max(3, int(pw * 0.042))
        moon_ry = max(3, int(ph * 0.085)) if not self.ascii_mode else max(2, int(ph * 0.09))

        # 1. Raycast 3D environment column by column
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

            # Sky above wall
            for y in range(0, draw_start):
                fb[y][col] = sky_rows[min(y, len(sky_rows) - 1)]

            # Wall texture column
            if wall_h > 0:
                tex = WALL_TEXTURES.get(hit.tile, WALL_TEXTURES["#"])
                tx = int(hit.wall_u * TEX_SIZE) & (TEX_SIZE - 1)
                fog_t = min(0.92, (perp_dist / 15.5) ** 1.25)
                lantern_light = max(0.0, 1.0 - perp_dist / 8.5) * lantern_boost
                shade = min(1.15, realm.ambient + lantern_light)
                if hit.side == 1:
                    shade *= 0.80  # crisp 3D face contrast

                # Warm lantern tint on close walls
                warm = max(0.0, 1.0 - perp_dist / 5.5) * (0.14 if player.lantern_on else 0.0)
                wall_top = horizon - wall_h // 2
                inv_wh = TEX_SIZE / max(1, wall_h)

                for y in range(draw_start, draw_end + 1):
                    ty = int((y - wall_top) * inv_wh)
                    if ty >= TEX_SIZE:
                        ty = TEX_SIZE - 1
                    elif ty < 0:
                        ty = 0
                    tc = tex[ty][tx]
                    r = tc[0] * shade + warm * 60
                    g = tc[1] * shade + warm * 30
                    b = tc[2] * shade
                    # Blend into realm atmospheric fog
                    inv_f = 1.0 - fog_t
                    fb[y][col] = (
                        max(0, min(255, int(r * inv_f + fog_rgb[0] * fog_t))),
                        max(0, min(255, int(g * inv_f + fog_rgb[1] * fog_t))),
                        max(0, min(255, int(b * inv_f + fog_rgb[2] * fog_t))),
                    )

            # Floor below wall with subtle lantern glow & perspective grid
            for y in range(draw_end + 1, ph):
                base_flr = floor_rows[y]
                if lantern_boost > 0.0:
                    ratio = (y - horizon) / max(1, ph - horizon)
                    glow = ratio * 0.25
                    fb[y][col] = (
                        min(255, int(base_flr[0] + 55 * glow)),
                        min(255, int(base_flr[1] + 35 * glow)),
                        min(255, int(base_flr[2] + 15 * glow)),
                    )
                else:
                    fb[y][col] = base_flr

        # 2. Render full moon & drifting petals in open sky
        self._draw_sky_details(fb, z_buffer, pw, ph, horizon, moon_cx, moon_cy, moon_rx, moon_ry, realm, t_now)

        # 3. Render depth-sorted Z-buffered HD 3D sprites
        self._draw_world_sprites(engine, fb, z_buffer, pw, ph, horizon)

        # 4. Render dramatic glowing slash trail if mid-swing
        if engine.swing_timer > 0.0:
            self._draw_slash_arc(engine, fb, pw, ph)

        # 5. Render HD Procedural Customized Katana in Samurai's Hand!
        self._draw_hd_katana(engine, fb, pw, ph)

        # 6. Render crisp center reticle + screen edge flashes
        self._draw_reticle_and_flashes(engine, fb, pw, ph)

        # 7. Render subtle translucent minimap in top-left pixel buffer
        if engine.show_minimap:
            self._draw_pixel_minimap(engine, fb, pw, ph)

        # 8. Encode pixel buffer to ANSI string
        lines = self._encode_buffer(fb, pw, ph)

        # 9. Append TrueColor Samurai HUD
        lines.extend(self._render_hud(engine, width))
        return "\x1b[H" + "\n".join(lines)

    def _draw_sky_details(
        self,
        fb: List[List[RGB]],
        z_buffer: List[float],
        pw: int,
        ph: int,
        horizon: int,
        moon_cx: int,
        moon_cy: int,
        moon_rx: int,
        moon_ry: int,
        realm,
        t_now: float,
    ) -> None:
        # Glowing Moon (only visible where sky is not occluded by walls)
        for dy in range(-moon_ry - 3, moon_ry + 4):
            y = moon_cy + dy
            if not (0 <= y < horizon):
                continue
            for dx in range(-moon_rx - 3, moon_rx + 4):
                x = moon_cx + dx
                if not (0 <= x < pw):
                    continue
                # Check if this pixel is above the wall
                wall_h = int((ph * 1.02) / z_buffer[x])
                wall_top = horizon - wall_h // 2
                if y >= wall_top:
                    continue
                norm = (dx / max(1, moon_rx)) ** 2 + (dy / max(1, moon_ry)) ** 2
                if norm <= 1.0:
                    fb[y][x] = (248, 244, 224)
                elif norm <= 2.1:
                    glow = max(0.0, 1.0 - (norm - 1.0) / 1.1) * 0.45
                    fb[y][x] = _blend_rgb(fb[y][x], (225, 215, 245), glow)

        # Drifting sakura petals / embers across the sky
        if realm.petals:
            pcol = realm.petal_rgb
            for i in range(18):
                px = int((i * 29.7 + t_now * (5.5 + (i % 3) * 2.2)) % pw)
                py = int((i * 11.3 + t_now * (3.0 + (i % 4)) + math.sin(t_now * 2.0 + i) * 3.0) % max(4, horizon))
                wall_h = int((ph * 1.02) / z_buffer[px])
                if py < horizon - wall_h // 2:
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

        # (dist, x, y, sprite, extra_bob, hurt, status_tint, hp_ratio)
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

        # Torii Gate
        gx, gy = engine.gate_pos
        gate_dist = math.hypot(gx - player.x, gy - player.y)
        boss_alive = any(e.alive and e.kind == "shogun" for e in engine.enemies)
        unlocked = player.has_seal and not boss_alive
        gate_sprite = SPRITES["gate_unlocked" if unlocked else "gate_locked"]
        items.append((gate_dist, gx, gy, gate_sprite, 0.0, False, None, None))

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
            # Pixel aspect: in half-block mode pixels are ~square; in ascii mode chars are ~2x tall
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
            shade = min(1.1, engine.realm_def.ambient + (0.35 if player.lantern_on and perp_dist < 8.0 else 0.0))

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
                            lit = _blend_rgb(lit, status_tint, 0.35)
                        fb[row][col] = _lerp_rgb(lit, fog_rgb, fog_t)

            # Floating HD HP bar above wounded enemies
            if hp_ratio is not None and top >= 3 and perp_dist < 10.0:
                bar_w = max(8, min(22, sp_w))
                bar_l = max(1, screen_cx - bar_w // 2)
                bar_r = min(pw - 2, bar_l + bar_w)
                bar_y = top - 2
                filled = int(bar_w * max(0.0, min(1.0, hp_ratio)))
                for bx in range(bar_l, bar_r):
                    if perp_dist < z_buffer[bx]:
                        fb[bar_y][bx] = (235, 52, 58) if (bx - bar_l) < filled else (42, 22, 26)

    def _draw_slash_arc(self, engine: SamuraiEngine, fb: List[List[RGB]], pw: int, ph: int) -> None:
        progress = 1.0 - (engine.swing_timer / max(0.01, engine.swing_duration))
        trail_rgb = engine.katana.aura.slash_trail_rgb
        style = engine.swing_style

        steps = 44
        for i in range(steps):
            s = i / steps
            if s > progress + 0.12 or s < progress - 0.58:
                continue
            fade = max(0.0, 1.0 - abs(progress - s) * 2.1)
            if style == 0:  # Right-to-left diagonal slash
                x = pw * (0.86 - 0.72 * s)
                y = ph * (0.28 + 0.42 * s - 0.14 * math.sin(s * math.pi))
            elif style == 1:  # Left-to-right reverse slash
                x = pw * (0.14 + 0.72 * s)
                y = ph * (0.66 - 0.38 * s - 0.12 * math.sin(s * math.pi))
            else:  # Overhead cleave
                x = pw * (0.50 + 0.08 * math.sin(s * math.pi))
                y = ph * (0.10 + 0.75 * s)

            radius = 2 if not self.ascii_mode else 1
            ix, iy = int(x), int(y)
            for dy in range(-radius, radius + 1):
                for dx in range(-radius, radius + 1):
                    px, py = ix + dx, iy + dy
                    if 0 <= px < pw and 0 <= py < ph:
                        core = 0.92 if (dx == 0 and dy == 0) else 0.52
                        fb[py][px] = _blend_rgb(fb[py][px], trail_rgb, fade * core)

    def _draw_hd_katana(self, engine: SamuraiEngine, fb: List[List[RGB]], pw: int, ph: int) -> None:
        """Procedurally render the Samurai's customized & upgraded Katana in HD RGB."""
        katana: KatanaConfig = engine.katana
        steel = katana.steel
        aura = katana.aura
        tsuba = katana.tsuba
        tsuka = katana.tsuka
        t_now = engine.elapsed_time

        # Compute base hilt anchor (hx, hy) and blade angle depending on stance/animation
        sway_x = math.cos(engine.player.walk_bob * 0.5) * (pw * 0.018)
        sway_y = abs(math.sin(engine.player.walk_bob * 0.5)) * (ph * 0.025)
        breath = math.sin(t_now * 2.4) * (ph * 0.012)

        # Default samurai chudan-no-kamae ready stance (right hand holding katana angled up-left)
        hx = pw * 0.74 + sway_x
        hy = ph * 0.84 + sway_y + breath
        angle = -2.18  # pointing upward & slightly toward center

        if engine.flourish_timer > 0.0:
            # Dramatic Sword Inspect / Flourish: hold katana across center screen to admire customization!
            p = 1.0 - (engine.flourish_timer / 1.6)
            ease = math.sin(min(1.0, p * 2.2) * math.pi * 0.5) if p < 0.8 else max(0.0, (1.0 - p) * 5.0)
            hx = pw * (0.74 - 0.50 * ease)
            hy = ph * (0.84 - 0.20 * ease) + math.sin(t_now * 5.0) * 1.5
            angle = -2.18 + (1.88 * ease) + math.sin(t_now * 4.5) * 0.08 * ease
        elif engine.guard_timer > 0.0:
            # Defensive Parry Stance: blade raised horizontally across upper center
            hx = pw * 0.28
            hy = ph * 0.64
            angle = -0.32
        elif engine.swing_timer > 0.0:
            p = 1.0 - (engine.swing_timer / max(0.01, engine.swing_duration))
            if engine.swing_style == 0:
                hx = pw * (0.82 - 0.52 * p)
                hy = ph * (0.64 + 0.24 * p)
                angle = -1.15 - 1.55 * p
            elif engine.swing_style == 1:
                hx = pw * (0.24 + 0.56 * p)
                hy = ph * (0.86 - 0.18 * p)
                angle = -2.65 + 1.65 * p
            else:
                hx = pw * 0.56
                hy = ph * (0.45 + 0.45 * p)
                angle = -1.55 + 0.35 * (p - 0.5)

        dir_x = math.cos(angle)
        dir_y = math.sin(angle)
        # Normal perpendicular to blade (points toward cutting edge)
        norm_x = -dir_y
        norm_y = dir_x

        scale_unit = min(pw * 0.9, ph * 1.15)
        blade_len = scale_unit * 0.56 * katana.visual_length_factor
        hilt_len = scale_unit * 0.17
        blade_half_w = max(1.6, scale_unit * 0.022)
        curve_amt = scale_unit * 0.032  # authentic katana sori curvature

        def put(px: float, py: float, rgb: RGB, alpha: float = 1.0) -> None:
            ix, iy = int(round(px)), int(round(py))
            if 0 <= ix < pw and 0 <= iy < ph:
                if alpha >= 0.99:
                    fb[iy][ix] = rgb
                else:
                    fb[iy][ix] = _blend_rgb(fb[iy][ix], rgb, alpha)

        # A. Draw Samurai Sleeve & Gauntlet Hand behind hilt
        hand_len = hilt_len * 0.65
        for s in range(0, int(hand_len) + 3):
            cx = hx - dir_x * (s * 0.85)
            cy = hy - dir_y * (s * 0.85)
            hw = int(blade_half_w * 2.2)
            for n in range(-hw, hw + 1):
                px = cx + norm_x * n
                py = cy + norm_y * n
                if s > hand_len * 0.65:
                    # Indigo haori sleeve cuff with gold trim
                    col = (212, 172, 62) if s == int(hand_len * 0.72) else (36, 52, 98)
                else:
                    # Dark leather samurai kote glove
                    col = (44, 38, 46) if abs(n) < hw else (26, 22, 30)
                put(px, py, col)

        # B. Draw Tsuka (Diamond-wrapped Katana Handle)
        steps_hilt = max(10, int(hilt_len * 1.5))
        hilt_w = max(1.8, blade_half_w * 1.15)
        for i in range(steps_hilt + 1):
            frac = i / steps_hilt
            dist = -hilt_len * (1.0 - frac)
            cx = hx + dir_x * dist
            cy = hy + dir_y * dist
            for ni in range(-int(hilt_w + 1), int(hilt_w + 2)):
                px = cx + norm_x * ni
                py = cy + norm_y * ni
                if i <= 2:
                    col = tsuka.pommel_rgb
                else:
                    # Diamond ito wrap pattern
                    diamond = ((i // 2) + abs(ni)) % 2 == 0
                    col = tsuka.wrap_rgb if diamond else tsuka.under_rgb
                put(px, py, col)

        # C. Draw Habaki (Golden blade collar right above guard)
        for i in range(1, 5):
            cx = hx + dir_x * i
            cy = hy + dir_y * i
            for ni in range(-int(blade_half_w + 1), int(blade_half_w + 2)):
                put(cx + norm_x * ni, cy + norm_y * ni, (226, 184, 68))

        # D. Draw Curved Katana Blade with Steel Material, Damascus Waves, Hamon Edge & Glint!
        steps_blade = max(24, int(blade_len * 1.7))
        glint_pos = (t_now * 0.55) % 1.35

        for i in range(4, steps_blade + 1):
            t = i / steps_blade  # 0 at guard -> 1 at tip
            # Sori curve bends subtly back toward spine
            curve = (t * t) * curve_amt
            cx = hx + dir_x * (t * blade_len) - norm_x * curve
            cy = hy + dir_y * (t * blade_len) - norm_y * curve

            # Kissaki tip taper over the last 16% of the blade
            taper = 1.0 if t < 0.84 else max(0.15, (1.0 - t) / 0.16)
            half_w = blade_half_w * taper

            # Traveling specular sheen highlight
            glint = max(0.0, 1.0 - abs(t - glint_pos) * 9.0)

            n_min = -int(math.ceil(half_w))
            n_max = int(math.ceil(half_w))
            for ni in range(n_min, n_max + 1):
                if abs(ni) > half_w + 0.35:
                    continue
                px = cx + norm_x * ni
                py = cy + norm_y * ni

                # Edge (positive normal) -> Body -> Dark Spine (negative normal)
                if ni >= half_w - 0.7:
                    col = steel.edge_rgb
                elif ni <= -half_w + 0.7:
                    col = steel.spine_rgb
                else:
                    col = steel.body_rgb
                    if steel.id == "damascus":
                        wave = math.sin(t * 28.0 + ni * 1.8) * 0.5 + 0.5
                        col = _lerp_rgb(steel.spine_rgb, steel.edge_rgb, 0.35 + wave * 0.45)

                if glint > 0.05:
                    col = _lerp_rgb(col, steel.sheen_rgb, glint * 0.8)

                # Subtle elemental sheen along edge
                if aura.id != "none" and ni >= 0:
                    pulse = 0.22 + 0.14 * math.sin(t_now * 7.0 + t * 10.0)
                    col = _lerp_rgb(col, aura.glow_rgb, pulse)

                put(px, py, col)

        # E. Draw Tsuba (Customizable Handguard Geometry)
        tsuba_span = int(blade_half_w * (3.6 if tsuba.shape == "shogun" else 3.1))
        for ni in range(-tsuba_span, tsuba_span + 1):
            for ti in range(-1, 3):
                # Custom silhouettes for each tsuba style
                if tsuba.shape == "dragon":
                    # Swept dragon wings curve slightly forward at tips
                    wing_shift = abs(ni) * 0.35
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
                else:  # Classic round iron disc
                    if abs(ni) == tsuba_span and ti != 0:
                        continue
                    px = hx + dir_x * ti + norm_x * ni
                    py = hy + dir_y * ti + norm_y * ni
                    col = tsuba.accent_rgb if abs(ni) >= tsuba_span - 1 else tsuba.primary_rgb
                put(px, py, col)

        # F. Animated Elemental Aura Particles along the Katana Blade!
        if aura.id != "none":
            num_particles = 14 + katana.spirit * 3
            for idx in range(num_particles):
                phase = (t_now * (1.8 if aura.id != "lightning" else 5.2) + idx * 0.27) % 1.0
                t = 0.12 + 0.84 * ((idx * 0.19 + phase * 0.35) % 1.0)
                curve = (t * t) * curve_amt
                cx = hx + dir_x * (t * blade_len) - norm_x * curve
                cy = hy + dir_y * (t * blade_len) - norm_y * curve

                if aura.id == "flame":
                    ox = math.sin(t_now * 9.0 + idx) * 2.2
                    oy = -phase * 6.0
                    pcol = aura.particle_rgb if phase < 0.55 else aura.glow_rgb
                elif aura.id == "frost":
                    ox = math.cos(t_now * 3.5 + idx * 1.7) * 3.2
                    oy = phase * 3.5 - 1.5
                    pcol = aura.particle_rgb if (idx % 2 == 0) else (235, 252, 255)
                elif aura.id == "lightning":
                    jitter = ((idx * 17 + int(t_now * 24)) % 7) - 3
                    ox = norm_x * jitter * 1.3
                    oy = norm_y * jitter * 1.3
                    pcol = aura.particle_rgb if (idx % 2 == 0) else aura.glow_rgb
                else:  # sakura petals
                    ox = math.sin(t_now * 4.0 + idx) * 4.5
                    oy = phase * 4.5 - 2.0
                    pcol = aura.particle_rgb if (idx % 2 == 0) else (255, 220, 236)

                put(cx + ox, cy + oy, pcol, alpha=0.88)

    def _draw_reticle_and_flashes(
        self,
        engine: SamuraiEngine,
        fb: List[List[RGB]],
        pw: int,
        ph: int,
    ) -> None:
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

        # Border flashes for damage, perfect parry, or pickup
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

        # Plot props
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

        # Plot enemies
        for e in engine.enemies:
            if not e.alive:
                continue
            rx, ry = int(e.x) - ox, int(e.y) - oy
            if 0 <= rx < map_w and 0 <= ry < map_h:
                fb[ry + 2][rx + 2] = (196, 162, 92) if e.passive else (255, 58, 66)

        # Plot Samurai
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

        # HD TrueColor Half-Block Encoding: 2 vertical pixels per terminal character '▀'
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
            r"  _  __    _  _____  _    _   _    _      _____ ___  ",
            r" | |/ /   / \|_   _|/ \  | \ | |  / \    |___ /|  _ \ ",
            r" | ' /   / _ \ | | / _ \ |  \| | / _ \     |_ \| | | |",
            r" | . \  / ___ \| |/ ___ \| |\  |/ ___ \   ___) | |_| |",
            r" |_|\_\/_/   \_\_/_/   \_\_| \_/_/   \_\ |____/|____/ ",
        ]
        lines = ["\x1b[H\x1b[2J", ""]
        for i, row in enumerate(banner):
            r = 255
            g = 90 + i * 28
            b = 110 + i * 24
            lines.append(f"\x1b[38;2;{r};{g};{b}m{row[:width].center(width)}\x1b[0m")

        lines.extend([
            "",
            f"\x1b[38;2;248;206;62m{'HD TRUECOLOR 3D SAMURAI & KATANA FORGE IN THE TERMINAL'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;230;236;248m{'Walk moonlit Japanese realms, duel Ronin & Oni, and forge your dream katana.'.center(width)}\x1b[0m",
            f"\x1b[38;2;255;166;204m{'Customize Steel, Elemental Auras, Tsuba Guard & Tsuka Wrap - live in HD!'.center(width)}\x1b[0m",
            "",
            f"\x1b[38;2;126;226;255m{'CONTROLS'.center(width)}\x1b[0m",
            f"\x1b[38;2;200;206;222m{'W/S/A/D : Walk & Strafe   |   Left/Right or Q/E : Turn Camera'.center(width)}\x1b[0m",
            f"\x1b[38;2;200;206;222m{'Space : 3-Hit Katana Slash   |   C / Enter : Iaijutsu Dash-Slash'.center(width)}\x1b[0m",
            f"\x1b[38;2;200;206;222m{'G : Parry / Guard   |   T : Inspect / Flourish Sword   |   U : OPEN KATANA FORGE'.center(width)}\x1b[0m",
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
            title = "LEGEND OF THE BLADE - VICTORY!"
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
