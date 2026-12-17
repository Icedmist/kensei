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
from katana3d.skills import ACTIVE_SKILLS, PASSIVE_SKILLS, SamuraiSkillSet
from katana3d.skills_ui import SkillsUI, format_skills_dossier

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
RGB_RE = re.compile(r"\x1b\[38;2;(\d+);(\d+);(\d+)m")


def _assert_pure_ascii_no_grid(testcase: unittest.TestCase, output: str, label: str) -> None:
    testcase.assertNotIn("\u2580", output, f"{label} should not use half-block pixel grids")
    testcase.assertNotIn("\x1b[48;", output, f"{label} should not use background grid color fills")
    stripped = ANSI_RE.sub("", output)
    testcase.assertTrue(
        all(ord(c) < 128 for c in stripped),
        f"{label} contained non-ASCII characters",
    )


def _assert_noir_monochrome(testcase: unittest.TestCase, output: str, label: str) -> None:
    """Assert every emitted RGB color in a calm frame is strictly grayscale (R == G == B)."""
    for r_s, g_s, b_s in RGB_RE.findall(output):
        r, g, b = int(r_s), int(g_s), int(b_s)
        testcase.assertTrue(
            r == g == b,
            f"{label} emitted non-monochrome color ({r},{g},{b}) outside blood/spit/spark combat!",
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
                self.assertFalse(e.passive, f"Realm {idx + 1} must contain real foes, not passive decoy dummies!")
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

        ronin = next(e for e in engine.enemies if e.kind == "ronin")
        engine.player.x = ronin.x - 1.3
        engine.player.y = ronin.y
        engine.player.angle = 0.0

        init_hp = ronin.hp
        self.assertTrue(engine.slash())
        self.assertLess(ronin.hp, init_hp)
        self.assertGreater(ronin.burn_timer, 0.0)
        self.assertGreater(engine.blade_blood, 0.0)
        self.assertGreater(len(engine.blood_stains), 0)
        self.assertTrue(any(p.kind == "blood" for p in engine.particles))
        self.assertTrue(any(p.kind == "spit" for p in engine.particles))

        # Chiburi [T] flicks blood off blade & restores Ki
        engine.player.ki = 50.0
        engine.trigger_flourish()
        self.assertEqual(engine.blade_blood, 0.0)
        self.assertGreater(engine.player.ki, 50.0)

        hp_after_slash = ronin.hp
        for _ in range(10):
            engine.update(0.1)
        self.assertLess(ronin.hp, hp_after_slash)

        start_x = engine.player.x
        engine.dash_cooldown = 0.0
        self.assertTrue(engine.iaijutsu_dash())
        for _ in range(5):
            engine.update(0.05)
        self.assertNotEqual(engine.player.x, start_x)

        ronin.alive = True
        ronin.hp = 85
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
        # Calm world MUST be 100% pure Kurosawa Noir Black & White (R == G == B)!
        for cols, rows in ((60, 18), (100, 30), (180, 50)):
            frame = renderer.render_frame(engine, cols, rows)
            _assert_pure_ascii_no_grid(self, frame, f"Fullscreen {cols}x{rows}")
            _assert_noir_monochrome(self, frame, f"Calm noir world {cols}x{rows}")
            lines = frame.split("\n")
            self.assertEqual(len(lines), rows, f"Frame must fill all {rows} terminal rows")

        # Verify real human Samurai (topknot & belted kimono — NOT straw-hat decoy!)
        stripped_3rd = ANSI_RE.sub("", renderer.render_frame(engine, 100, 30))
        self.assertIn("_( )_", stripped_3rd)
        self.assertIn("|==+==|", stripped_3rd)

        # Verify blood crimson appears ONLY when combat blood/spit erupts!
        engine.spawn_combat_burst("blood", count=18, origin_x=0.50, origin_y=0.45)
        engine.blade_blood = 0.85
        blood_frame = renderer.render_frame(engine, 100, 30)
        _assert_pure_ascii_no_grid(self, blood_frame, "Blood combat frame")
        self.assertIn("228;22;32m", blood_frame)
        engine.particles.clear()
        engine.blade_blood = 0.0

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
                self.assertIn("MOONLIT COURTYARD", guide)

                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    self.assertEqual(cli_main(["katana"]), 0)
                    self.assertEqual(cli_main(["skills"]), 0)
                    self.assertEqual(cli_main(["realms"]), 0)
                    self.assertEqual(cli_main(["preview", "-q", "ultra", "--width", "90", "--height", "26"]), 0)
                    self.assertEqual(cli_main(["reset"]), 0)
                self.assertFalse(os.path.exists(os.environ["KENSEI_SAVE_PATH"]))
            finally:
                os.environ.pop("KENSEI_SAVE_PATH", None)

    def test_full_samurai_skill_sets_leveling_and_combat_arts(self) -> None:
        skills = SamuraiSkillSet()
        self.assertEqual(skills.level, 1)
        self.assertEqual(skills.skill_points, 2)

        # Grant XP -> level up & earn SP
        gained = skills.add_xp(130)
        self.assertEqual(gained, 1)
        self.assertEqual(skills.level, 2)
        self.assertEqual(skills.skill_points, 3)

        # Upgrade Iron Body passive & Whirlwind active
        ok, _ = skills.upgrade_skill("iron_body")
        self.assertTrue(ok)
        self.assertGreater(skills.bonus_max_hp, 10)
        ok, _ = skills.upgrade_skill("whirlwind")
        self.assertTrue(ok)
        self.assertEqual(skills.skill_level("whirlwind"), 2)

        # JSON round-trip persistence
        with tempfile.TemporaryDirectory() as tmp:
            sp_path = os.path.join(tmp, "skills.json")
            skills.save_to_file(sp_path)
            loaded = SamuraiSkillSet.load_from_file(sp_path)
            self.assertEqual(loaded.level, 2)
            self.assertEqual(loaded.skill_level("iron_body"), 1)
            self.assertEqual(loaded.skill_level("whirlwind"), 2)

        engine = SamuraiEngine(realm_index=0, skills=skills, rng_seed=7)
        renderer = AsciiRenderer(quality="high")
        self.assertEqual(engine.player.max_hp, 120 + skills.bonus_max_hp)

        # [2] Whirlwind Cleave: 360-degree hit strikes enemy BEHIND the Samurai!
        ronin = next(e for e in engine.enemies if e.kind == "ronin")
        engine.player.x = ronin.x - 1.2
        engine.player.y = ronin.y
        engine.player.angle = 3.14159  # facing completely AWAY from ronin
        hp_before = ronin.hp
        self.assertTrue(engine.use_skill_slot("2"))
        self.assertLess(ronin.hp, hp_before)
        _assert_pure_ascii_no_grid(self, renderer.render_frame(engine, 100, 30), "Whirlwind VFX")

        # [3] Spirit Wave: fires piercing 3D projectile that travels & hits enemy!
        engine.player.ki = 100.0
        engine.player.angle = 0.0  # face ronin
        ronin.hp = 120
        hp_before = ronin.hp
        self.assertTrue(engine.use_skill_slot("3"))
        self.assertEqual(len(engine.projectiles), 1)
        _assert_pure_ascii_no_grid(self, renderer.render_frame(engine, 100, 30), "Spirit Wave 3D projectile")
        for _ in range(10):
            engine.update(0.05)
        self.assertLess(ronin.hp, hp_before)

        # [4] Shadow Step: cloaks Samurai, drops enemy aggro & arms 2x Ambush Crit!
        engine.player.ki = 100.0
        ronin.alerted = True
        self.assertTrue(engine.use_skill_slot("4"))
        self.assertGreater(engine.shadow_cloak_timer, 0.0)
        self.assertTrue(engine.ambush_ready)
        self.assertFalse(ronin.alerted)
        _assert_pure_ascii_no_grid(self, renderer.render_frame(engine, 100, 30), "Shadow Step cloak VFX")

        # [5] Dragon Tempest Ultimate: hits & stuns enemies within 6.5 tiles!
        engine.player.ki = 100.0
        ronin.x = engine.player.x + 1.5
        ronin.y = engine.player.y
        ronin_hp = ronin.hp
        self.assertTrue(engine.use_skill_slot("5"))
        self.assertLess(ronin.hp, ronin_hp)
        if ronin.alive:
            self.assertGreater(ronin.stun_timer, 0.0)
        _assert_pure_ascii_no_grid(self, renderer.render_frame(engine, 100, 30), "Dragon Tempest Ultimate VFX")

        # Interactive Skill Dojo UI ([K]) & `kensei skills` dossier card
        engine.toggle_skills()
        self.assertTrue(engine.skills_open)
        sui = SkillsUI()
        _assert_pure_ascii_no_grid(self, sui.render(engine, 100, 30), "Skills Dojo Tab 1")
        sui.handle_key("RIGHT", engine)
        _assert_pure_ascii_no_grid(self, sui.render(engine, 100, 30), "Skills Dojo Tab 2")
        sui.handle_key("ENTER", engine)
        self.assertFalse(sui.handle_key("ESC", engine))

        dossier = format_skills_dossier(engine.skills, width=88)
        _assert_pure_ascii_no_grid(self, dossier, "Skills CLI Dossier")
        self.assertIn("WHIRLWIND CLEAVE".lower(), dossier.lower())
        self.assertIn("DRAGON TEMPEST".lower(), dossier.lower())


if __name__ == "__main__":
    unittest.main()
