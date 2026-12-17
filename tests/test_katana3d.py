"""Comprehensive test suite for KENSEI (Sword Saint) Full-Screen Pure-ASCII 3D."""

from collections import deque
import contextlib
import io
import os
import re
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from katana3d.ascii_sprites import (
    ASCII_SPRITES,
    SAMURAI_GUARD,
    SAMURAI_IDLE,
    SAMURAI_SLASH,
    SAMURAI_WALK_A,
    SAMURAI_WALK_B,
)
from katana3d.engine import SamuraiEngine, WALL_TILES
from katana3d.forge_ui import ForgeUI
from katana3d.katana import (
    BLADE_STEELS,
    ELEMENTAL_AURAS,
    KatanaConfig,
    TSUBA_STYLES,
    TSUKA_WRAPS,
)
from katana3d.play import format_katana_card, format_realms_guide, main as cli_main
from katana3d.realms import REALMS
from katana3d.renderer import AsciiRenderer, QUALITY_MODES

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def _assert_pure_ascii_no_grid(testcase: unittest.TestCase, output: str, label: str) -> None:
    testcase.assertNotIn("\u2580", output, f"{label} should not use half-block pixel grids")
    testcase.assertNotIn("\x1b[48;", output, f"{label} should not use background grid color fills")
    stripped = ANSI_RE.sub("", output)
    testcase.assertTrue(
        all(ord(c) < 128 for c in stripped),
        f"{label} contained non-ASCII characters",
    )


class TestKensei(unittest.TestCase):
    def test_all_ascii_sprites_and_samurai_poses_rectangular(self) -> None:
        for name, sp in ASCII_SPRITES.items():
            self.assertEqual(len(sp.rows), len(sp.color_rows), f"Sprite {name} row/color mismatch")
            widths = {len(r) for r in sp.rows}
            cwidths = {len(r) for r in sp.color_rows}
            self.assertEqual(len(widths), 1, f"Sprite {name} has jagged rows")
            self.assertEqual(widths, cwidths, f"Sprite {name} color width mismatch")

        for pose in (SAMURAI_IDLE, SAMURAI_WALK_A, SAMURAI_WALK_B, SAMURAI_SLASH, SAMURAI_GUARD):
            self.assertEqual(len(pose.rows), len(pose.color_rows))
            self.assertEqual(len({len(r) for r in pose.rows}), 1)

    def test_all_realms_rectangular_and_fully_reachable(self) -> None:
        for idx, realm in enumerate(REALMS):
            widths = {len(row) for row in realm.grid}
            self.assertEqual(len(widths), 1, f"Realm {idx + 1} has jagged rows")

            engine = SamuraiEngine(realm_index=idx)
            start = (int(engine.player.x), int(engine.player.y))
            visited = {start}
            q = deque([start])

            while q:
                cx, cy = q.popleft()
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if (
                        0 <= nx < engine.width
                        and 0 <= ny < engine.height
                        and (nx, ny) not in visited
                        and engine.tile_at(nx, ny) not in WALL_TILES
                    ):
                        visited.add((nx, ny))
                        q.append((nx, ny))

            gx, gy = int(engine.gate_pos[0]), int(engine.gate_pos[1])
            self.assertIn((gx, gy), visited, f"Torii Gate unreachable in realm {idx + 1}")

            seals = [p for p in engine.props if p.kind == "seal"]
            forges = [p for p in engine.props if p.kind == "forge"]
            self.assertEqual(len(seals), 1, f"Realm {idx + 1} must have 1 Jade Seal")
            self.assertGreaterEqual(len(forges), 1, f"Realm {idx + 1} must have >=1 Forge Shrine")

            for p in engine.props:
                self.assertIn((int(p.x), int(p.y)), visited)
            for e in engine.enemies:
                self.assertIn((int(e.x), int(e.y)), visited)

    def test_katana_customization_upgrades_and_persistence(self) -> None:
        k = KatanaConfig()
        base_dmg = k.slash_damage
        base_len = k.visual_length_factor
        base_cd = k.swing_cooldown

        ok, koban, orbs, _ = k.upgrade_stat("sharpness", 500, 5, shrine_discount=True)
        self.assertTrue(ok)
        self.assertEqual(k.sharpness, 2)
        self.assertGreater(k.slash_damage, base_dmg)

        ok, koban, orbs, _ = k.upgrade_stat("reach", koban, orbs, shrine_discount=False)
        self.assertTrue(ok)
        self.assertGreater(k.visual_length_factor, base_len)

        ok, koban, orbs, _ = k.upgrade_stat("swiftness", koban, orbs)
        self.assertTrue(ok)
        self.assertLess(k.swing_cooldown, base_cd)

        ok, koban, _ = k.select_or_buy_steel("damascus", 400)
        self.assertTrue(ok)
        ok, koban, orbs, _ = k.select_or_buy_aura("flame", 400, 2)
        self.assertTrue(ok)
        ok, koban, _ = k.select_or_buy_tsuba("dragon", 400)
        self.assertTrue(ok)
        ok, koban, _ = k.select_or_buy_tsuka("crimson", 400)
        self.assertTrue(ok)

        ok, rem_k, _ = k.select_or_buy_steel("celestial", 10)
        self.assertFalse(ok)
        self.assertEqual(rem_k, 10)

        k.name = "Muramasa"
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "katana.json")
            k.save_to_file(path)
            loaded = KatanaConfig.load_from_file(path)
            self.assertEqual(loaded.name, "Muramasa")
            self.assertEqual(loaded.steel_id, "damascus")
            self.assertEqual(loaded.aura_id, "flame")
            self.assertEqual(loaded.tsuba_id, "dragon")
            self.assertEqual(loaded.tsuka_id, "crimson")

    def test_samurai_slash_elemental_burn_dash_and_parry(self) -> None:
        k = KatanaConfig(aura_id="flame", steel_id="crimson_oni", sharpness=2)
        engine = SamuraiEngine(realm_index=0, katana=k, rng_seed=42)

        dummy = next(e for e in engine.enemies if e.kind == "dummy")
        engine.player.x = dummy.x - 1.3
        engine.player.y = dummy.y
        engine.player.angle = 0.0

        init_hp = dummy.hp
        self.assertTrue(engine.slash())
        self.assertLess(dummy.hp, init_hp)
        self.assertGreater(dummy.burn_timer, 0.0)

        hp_after_slash = dummy.hp
        for _ in range(10):
            engine.update(0.1)
        self.assertLess(dummy.hp, hp_after_slash)

        start_x = engine.player.x
        engine.dash_cooldown = 0.0
        self.assertTrue(engine.iaijutsu_dash())
        for _ in range(5):
            engine.update(0.05)
        self.assertNotEqual(engine.player.x, start_x)

        ronin = next(e for e in engine.enemies if e.kind == "ronin")
        ronin.x = engine.player.x + 0.6
        ronin.y = engine.player.y
        ronin.alerted = True
        ronin.attack_cooldown = 0.0
        ronin_hp = ronin.hp
        koban_before = engine.player.koban
        engine.dash_timer = 0.0
        engine.trigger_guard()
        engine.update(0.05)
        self.assertLess(ronin.hp, ronin_hp)
        self.assertGreater(ronin.stun_timer, 0.0)
        self.assertEqual(engine.player.koban, koban_before + 25)

    def test_realm_progression_and_shogun_boss_gate(self) -> None:
        engine = SamuraiEngine(realm_index=0)
        engine.player.x, engine.player.y = engine.gate_pos
        engine.update(0.05)
        self.assertEqual(engine.realm_index, 0)

        for expected in (0, 1):
            self.assertEqual(engine.realm_index, expected)
            seal = next(p for p in engine.props if p.kind == "seal")
            engine.player.x, engine.player.y = seal.x, seal.y
            engine.update(0.05)
            engine.player.x, engine.player.y = engine.gate_pos
            engine.update(0.05)

        self.assertEqual(engine.realm_index, 2)
        seal = next(p for p in engine.props if p.kind == "seal")
        engine.player.x, engine.player.y = seal.x, seal.y
        engine.update(0.05)
        engine.player.x, engine.player.y = engine.gate_pos
        engine.update(0.05)
        self.assertFalse(engine.victory)

        for e in engine.enemies:
            if e.kind == "shogun":
                e.alive = False
        engine.update(0.05)
        self.assertTrue(engine.victory)

    def test_forge_ui_pure_ascii_interaction(self) -> None:
        engine = SamuraiEngine(realm_index=0)
        engine.player.koban = 1000
        engine.player.spirit_orbs = 5
        engine.toggle_forge()

        ui = ForgeUI()
        ui.handle_key("ENTER", engine)
        self.assertEqual(engine.katana.sharpness, 2)

        ui.handle_key("2", engine)
        ui.handle_key("DOWN", engine)
        ui.handle_key("ENTER", engine)
        self.assertEqual(engine.katana.steel_id, "damascus")

        ui.handle_key("3", engine)
        ui.handle_key("DOWN", engine)
        ui.handle_key("DOWN", engine)
        ui.handle_key("ENTER", engine)
        self.assertEqual(engine.katana.aura_id, "frost")

        screen = ui.render(engine, 110, 34)
        _assert_pure_ascii_no_grid(self, screen, "Forge UI")
        self.assertIn("KATANA FORGE", screen)

        self.assertFalse(ui.handle_key("ESC", engine))
        self.assertFalse(engine.forge_open)

    def test_fullscreen_ascii_samurai_resolutions_and_quality_switching(self) -> None:
        engine = SamuraiEngine(realm_index=0)
        renderer = AsciiRenderer(quality="auto")

        # Title screen must show ASCII Samurai & be pure ASCII
        title = renderer.render_title_screen(100, 32)
        _assert_pure_ascii_no_grid(self, title, "Title screen")
        self.assertIn("SWORD SAINT", title)

        # Auto-resolution adaptation across tiny, standard, and large fullscreen displays!
        for cols, rows in ((60, 18), (100, 30), (180, 50)):
            frame = renderer.render_frame(engine, cols, rows)
            _assert_pure_ascii_no_grid(self, frame, f"Fullscreen {cols}x{rows}")
            lines = frame.split("\n")
            self.assertEqual(len(lines), rows, f"Frame must fill all {rows} terminal rows")

        # Verify visible Samurai straw hat & armor in 3rd-person default view
        stripped_3rd = ANSI_RE.sub("", renderer.render_frame(engine, 100, 30))
        self.assertIn("_.---._", stripped_3rd)
        self.assertIn("RRRRRRR", stripped_3rd)

        # Toggle to 1st-person view & back
        engine.toggle_camera()
        self.assertEqual(engine.camera_mode, "1st")
        frame_1st = renderer.render_frame(engine, 100, 30)
        _assert_pure_ascii_no_grid(self, frame_1st, "1st-person view")
        engine.toggle_camera()
        self.assertEqual(engine.camera_mode, "3rd")

        # Cycle through every quality preset
        seen = set()
        for _ in range(len(QUALITY_MODES)):
            q = renderer.cycle_quality()
            seen.add(q)
            t0 = time.monotonic()
            frame = renderer.render_frame(engine, 120, 36)
            self.assertLess(time.monotonic() - t0, 0.5)
            _assert_pure_ascii_no_grid(self, frame, f"Quality {q}")
        self.assertEqual(seen, set(QUALITY_MODES))

        # Test all katana steels, auras, tsubas & stances
        for i in range(len(BLADE_STEELS)):
            engine.katana.steel_id = BLADE_STEELS[i].id
            engine.katana.aura_id = ELEMENTAL_AURAS[i % len(ELEMENTAL_AURAS)].id
            engine.katana.tsuba_id = TSUBA_STYLES[i % len(TSUBA_STYLES)].id
            engine.katana.tsuka_id = TSUKA_WRAPS[i % len(TSUKA_WRAPS)].id
            engine.katana.reach = (i % 5) + 1
            if i == 0:
                engine.trigger_flourish()
            elif i == 1:
                engine.trigger_guard()
            else:
                engine.swing_cooldown = 0.0
                engine.slash()
            _assert_pure_ascii_no_grid(self, renderer.render_frame(engine, 108, 34), f"Build {i}")

        # Help Overlay, Game Over, Victory
        engine.toggle_help()
        help_frame = renderer.render_frame(engine, 100, 30)
        _assert_pure_ascii_no_grid(self, help_frame, "Help overlay")
        self.assertIn("SAMURAI MANUAL", help_frame)
        engine.toggle_help()

        engine.game_over = True
        _assert_pure_ascii_no_grid(self, renderer.render_frame(engine, 100, 30), "Game Over")
        engine.game_over = False
        engine.victory = True
        vic = renderer.render_frame(engine, 100, 30)
        _assert_pure_ascii_no_grid(self, vic, "Victory")
        self.assertIn("SWORD SAINT", vic)

    def test_kensei_cli_subcommands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["KENSEI_SAVE_PATH"] = os.path.join(tmp, "katana.json")
            try:
                k = KatanaConfig(name="Raikiri", steel_id="obsidian", aura_id="lightning")
                k.save_to_file(os.environ["KENSEI_SAVE_PATH"])

                card = format_katana_card(k, width=86)
                _assert_pure_ascii_no_grid(self, card, "Katana Dossier Card")
                self.assertIn("RAIKIRI", card)
                self.assertIn("Obsidian Nightblade", card)

                guide = format_realms_guide()
                self.assertIn("SAKURA COURTYARD", guide)

                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    self.assertEqual(cli_main(["katana"]), 0)
                    self.assertEqual(cli_main(["realms"]), 0)
                    self.assertEqual(cli_main(["preview", "-q", "ultra", "--width", "90", "--height", "26"]), 0)
                    self.assertEqual(cli_main(["reset"]), 0)
                self.assertFalse(os.path.exists(os.environ["KENSEI_SAVE_PATH"]))
            finally:
                os.environ.pop("KENSEI_SAVE_PATH", None)


if __name__ == "__main__":
    unittest.main()
