"""KENSEI (Sword Saint) — Terminal CLI & Full-Screen 3D ASCII Samurai Game Runner."""

import argparse
import os
import select
import shutil
import signal
import sys
import termios
import time
import tty
from typing import Dict, List, Optional

from katana3d import __version__
from katana3d.engine import SamuraiEngine
from katana3d.forge_ui import ForgeUI
from katana3d.katana import KatanaConfig, MAX_UPGRADE_LEVEL
from katana3d.realms import REALMS
from katana3d.renderer import AsciiRenderer, QUALITY_MODES
from katana3d.skills import SamuraiSkillSet
from katana3d.skills_ui import SkillsUI, format_skills_dossier


def default_save_path() -> str:
    env_override = os.environ.get("KENSEI_SAVE_PATH")
    if env_override:
        return env_override
    cfg_dir = os.path.join(os.path.expanduser("~"), ".config", "kensei")
    os.makedirs(cfg_dir, exist_ok=True)
    return os.path.join(cfg_dir, "katana.json")


def default_skills_path() -> str:
    env_override = os.environ.get("KENSEI_SKILLS_PATH")
    if env_override:
        return env_override
    save_dir = os.path.dirname(default_save_path())
    os.makedirs(save_dir, exist_ok=True)
    return os.path.join(save_dir, "skills.json")


class RawTerminal:
    """Non-blocking cbreak TTY context with clean alternate-screen restoration & SIGWINCH tracking."""

    def __init__(self) -> None:
        self.fd = sys.stdin.fileno()
        self.old_settings = None
        self.resized = False
        self._prev_winch = None

    def _on_winch(self, signum, frame) -> None:
        self.resized = True

    def __enter__(self) -> "RawTerminal":
        self.old_settings = termios.tcgetattr(self.fd)
        tty.setcbreak(self.fd)
        if hasattr(signal, "SIGWINCH"):
            self._prev_winch = signal.signal(signal.SIGWINCH, self._on_winch)
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J\x1b[H")
        sys.stdout.flush()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if hasattr(signal, "SIGWINCH") and self._prev_winch is not None:
            signal.signal(signal.SIGWINCH, self._prev_winch)
        if self.old_settings is not None:
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old_settings)
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()

    def poll_keys(self) -> List[str]:
        keys: List[str] = []
        while select.select([self.fd], [], [], 0.0)[0]:
            ch = os.read(self.fd, 1)
            if not ch:
                break
            if ch == b"\x1b":
                if select.select([self.fd], [], [], 0.004)[0]:
                    seq1 = os.read(self.fd, 1)
                    if seq1 in (b"[", b"O") and select.select([self.fd], [], [], 0.004)[0]:
                        seq2 = os.read(self.fd, 1)
                        arrows = {b"A": "UP", b"B": "DOWN", b"C": "RIGHT", b"D": "LEFT"}
                        if seq2 in arrows:
                            keys.append(arrows[seq2])
                            continue
                keys.append("ESC")
            elif ch in (b"\r", b"\n"):
                keys.append("ENTER")
            elif ch == b" ":
                keys.append("SPACE")
            elif ch == b"\t":
                keys.append("TAB")
            elif ch == b"\x03":
                keys.append("QUIT")
            else:
                try:
                    keys.append(ch.decode("utf-8", errors="ignore").lower())
                except Exception:
                    pass
        return keys


def run_interactive(
    start_realm: int = 0,
    quality: str = "auto",
    camera_view: str = "3rd",
    fresh: bool = False,
    start_in_forge: bool = False,
    start_in_skills: bool = False,
) -> None:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Error: KENSEI requires an interactive terminal (TTY). Try `kensei katana`, `kensei skills`, or `kensei preview`.")
        sys.exit(1)

    save_path = default_save_path()
    skills_path = default_skills_path()
    katana = KatanaConfig() if fresh else KatanaConfig.load_from_file(save_path)
    skills = SamuraiSkillSet() if fresh else SamuraiSkillSet.load_from_file(skills_path)

    engine = SamuraiEngine(realm_index=start_realm, katana=katana, skills=skills)
    engine.camera_mode = camera_view
    renderer = AsciiRenderer(quality=quality)
    forge_ui = ForgeUI(save_path=save_path)
    skills_ui = SkillsUI(save_path=skills_path)

    target_fps = 30.0
    frame_budget = 1.0 / target_fps

    hold_timers: Dict[str, float] = {
        "forward": 0.0,
        "backward": 0.0,
        "strafe_left": 0.0,
        "strafe_right": 0.0,
        "turn_left": 0.0,
        "turn_right": 0.0,
    }
    HOLD_DURATION = 0.14

    try:
        with RawTerminal() as term:
            if start_in_forge:
                engine.forge_open = True
            elif start_in_skills:
                engine.skills_open = True
            else:
                last_size = (0, 0)
                while True:
                    cols, rows = shutil.get_terminal_size((108, 34))
                    if (cols, rows) != last_size or term.resized:
                        term.resized = False
                        sys.stdout.write(renderer.render_title_screen(cols, rows))
                        sys.stdout.flush()
                        last_size = (cols, rows)

                    start = False
                    for k in term.poll_keys():
                        if k in ("SPACE", "ENTER"):
                            start = True
                            break
                        if k in ("u", "TAB"):
                            engine.forge_open = True
                            start = True
                            break
                        if k == "k":
                            engine.skills_open = True
                            start = True
                            break
                        if k in ("ESC", "QUIT", "x"):
                            return
                    if start:
                        break
                    time.sleep(0.03)

            sys.stdout.write("\x1b[2J\x1b[H")
            sys.stdout.flush()

            prev_time = time.monotonic()
            prev_size = shutil.get_terminal_size((108, 34))
            forge_dirty = True
            skills_dirty = True
            help_dirty = True

            while True:
                now = time.monotonic()
                dt = max(0.001, min(0.1, now - prev_time))
                prev_time = now

                cols, rows = shutil.get_terminal_size((108, 34))
                if (cols, rows) != prev_size or term.resized:
                    term.resized = False
                    sys.stdout.write("\x1b[2J\x1b[H")
                    prev_size = (cols, rows)
                    forge_dirty = True
                    skills_dirty = True
                    help_dirty = True

                keys = term.poll_keys()

                # Help Overlay
                if engine.help_open:
                    for k in keys:
                        if k == "QUIT":
                            return
                        if k in ("h", "ESC", "SPACE", "ENTER"):
                            engine.help_open = False
                            sys.stdout.write("\x1b[2J\x1b[H")
                            break
                    if engine.help_open and help_dirty:
                        sys.stdout.write(renderer.render_frame(engine, cols, rows))
                        sys.stdout.flush()
                        help_dirty = False
                    time.sleep(0.025)
                    continue

                # Katana Forge UI
                if engine.forge_open:
                    for k in keys:
                        if k == "QUIT":
                            return
                        still_open = forge_ui.handle_key(k, engine)
                        forge_dirty = True
                        if not still_open:
                            sys.stdout.write("\x1b[2J\x1b[H")
                            break
                    if engine.forge_open and forge_dirty:
                        sys.stdout.write(forge_ui.render(engine, cols, rows))
                        sys.stdout.flush()
                        forge_dirty = False
                    time.sleep(0.025)
                    continue

                # Samurai Skill Dojo UI ([K])
                if engine.skills_open:
                    for k in keys:
                        if k == "QUIT":
                            return
                        still_open = skills_ui.handle_key(k, engine)
                        skills_dirty = True
                        if not still_open:
                            sys.stdout.write("\x1b[2J\x1b[H")
                            break
                    if engine.skills_open and skills_dirty:
                        sys.stdout.write(skills_ui.render(engine, cols, rows))
                        sys.stdout.flush()
                        skills_dirty = False
                    time.sleep(0.025)
                    continue

                for act in hold_timers:
                    hold_timers[act] = max(0.0, hold_timers[act] - dt)

                for k in keys:
                    if k in ("ESC", "QUIT", "x"):
                        return
                    elif k in ("u", "TAB"):
                        engine.toggle_forge()
                        forge_dirty = True
                        for act in hold_timers:
                            hold_timers[act] = 0.0
                        break
                    elif k == "k":
                        engine.toggle_skills()
                        skills_dirty = True
                        for act in hold_timers:
                            hold_timers[act] = 0.0
                        break
                    elif k == "h":
                        engine.toggle_help()
                        help_dirty = True
                        for act in hold_timers:
                            hold_timers[act] = 0.0
                        break
                    elif k in ("1", "2", "3", "4", "5"):
                        engine.use_skill_slot(k)
                    elif k == "p":
                        new_q = renderer.cycle_quality()
                        eff = renderer.effective_quality(cols, max(10, rows - 4))
                        label = f"AUTO ({eff.upper()})" if new_q == "auto" else new_q.upper()
                        engine.set_status(f"Display Quality: {label} [{cols}x{rows}]", 2.2)
                    elif k == "v":
                        engine.toggle_camera()
                    elif k == "r":
                        engine.restart(reset_katana=False, reset_skills=False)
                        sys.stdout.write("\x1b[2J\x1b[H")
                    elif k == "m":
                        engine.show_minimap = not engine.show_minimap
                    elif k == "l":
                        engine.player.lantern_on = not engine.player.lantern_on
                        state = "LIT" if engine.player.lantern_on else "DIMMED"
                        engine.set_status(f"Samurai Paper Lantern: {state}", 1.5)
                    elif k == "t":
                        engine.trigger_flourish()
                    elif k == "g":
                        engine.trigger_guard()
                    elif k == "SPACE":
                        engine.slash()
                    elif k in ("c", "ENTER"):
                        engine.use_skill("iaijutsu")
                    elif k in ("w", "UP"):
                        hold_timers["forward"] = HOLD_DURATION
                        hold_timers["backward"] = 0.0
                    elif k in ("s", "DOWN"):
                        hold_timers["backward"] = HOLD_DURATION
                        hold_timers["forward"] = 0.0
                    elif k == "a":
                        hold_timers["strafe_left"] = HOLD_DURATION
                        hold_timers["strafe_right"] = 0.0
                    elif k == "d":
                        hold_timers["strafe_right"] = HOLD_DURATION
                        hold_timers["strafe_left"] = 0.0
                    elif k in ("LEFT", "q", "j"):
                        hold_timers["turn_left"] = HOLD_DURATION
                        hold_timers["turn_right"] = 0.0
                    elif k in ("RIGHT", "e"):
                        hold_timers["turn_right"] = HOLD_DURATION
                        hold_timers["turn_left"] = 0.0

                if engine.forge_open or engine.skills_open or engine.help_open:
                    continue

                forward = (1.0 if hold_timers["forward"] > 0.0 else 0.0) - (
                    1.0 if hold_timers["backward"] > 0.0 else 0.0
                )
                strafe = (1.0 if hold_timers["strafe_right"] > 0.0 else 0.0) - (
                    1.0 if hold_timers["strafe_left"] > 0.0 else 0.0
                )
                turn = (1.0 if hold_timers["turn_right"] > 0.0 else 0.0) - (
                    1.0 if hold_timers["turn_left"] > 0.0 else 0.0
                )

                engine.move_player(forward, strafe, turn, dt)
                engine.update(dt)

                frame = renderer.render_frame(engine, cols, rows)
                sys.stdout.write(frame)
                sys.stdout.flush()

                elapsed = time.monotonic() - now
                renderer.last_fps = 1.0 / max(0.001, elapsed)
                sleep_for = frame_budget - elapsed
                if sleep_for > 0.0:
                    time.sleep(sleep_for)
    finally:
        # Persist latest XP, level, and skill unlocks on clean exit
        try:
            engine.skills.save_to_file(skills_path)
            engine.katana.save_to_file(save_path)
        except OSError:
            pass


def format_katana_card(katana: KatanaConfig, width: int = 86) -> str:
    """Build a crisp pure-ASCII TrueColor terminal dossier card for the saved Katana."""
    engine = SamuraiEngine(realm_index=0, katana=katana)
    ui = ForgeUI()
    w = max(68, min(width, 98))

    lines: List[str] = [
        f"\x1b[38;2;240;240;240m{'=' * w}\x1b[0m",
        f"\x1b[38;2;252;252;252m{f'KENSEI BLADE DOSSIER : {katana.name.upper()}  [{katana.rank_title}]'.center(w)}\x1b[0m",
        f"\x1b[38;2;240;240;240m{'=' * w}\x1b[0m",
    ]
    lines.extend(ui._render_live_katana_preview(engine, w))
    lines.append(f"\x1b[38;2;92;92;92m{'-' * w}\x1b[0m")

    def stat_bar(lvl: int) -> str:
        return "[" + ("#" * lvl) + ("-" * (MAX_UPGRADE_LEVEL - lvl)) + f"] Lv.{lvl}/{MAX_UPGRADE_LEVEL}"

    lines.extend([
        f"  \x1b[38;2;232;232;232mBlade Steel :\x1b[0m \x1b[38;2;204;204;204m{katana.steel.name:<22}\x1b[0m  \x1b[38;2;232;232;232mSharpness :\x1b[0m \x1b[38;2;244;244;244m{stat_bar(katana.sharpness)}\x1b[0m",
        f"  \x1b[38;2;232;232;232mElem. Aura  :\x1b[0m \x1b[38;2;204;204;204m{katana.aura.name:<22}\x1b[0m  \x1b[38;2;232;232;232mReach     :\x1b[0m \x1b[38;2;244;244;244m{stat_bar(katana.reach)}\x1b[0m",
        f"  \x1b[38;2;232;232;232mTsuba Guard :\x1b[0m \x1b[38;2;204;204;204m{katana.tsuba.name:<22}\x1b[0m  \x1b[38;2;232;232;232mSwiftness :\x1b[0m \x1b[38;2;244;244;244m{stat_bar(katana.swiftness)}\x1b[0m",
        f"  \x1b[38;2;232;232;232mTsuka Wrap  :\x1b[0m \x1b[38;2;204;204;204m{katana.tsuka.name:<22}\x1b[0m  \x1b[38;2;232;232;232mSpirit    :\x1b[0m \x1b[38;2;244;244;244m{stat_bar(katana.spirit)}\x1b[0m",
        f"\x1b[38;2;92;92;92m{'-' * w}\x1b[0m",
        f"  \x1b[38;2;226;226;226mSlash DMG: {katana.slash_damage}   |   Iaijutsu Dash DMG: {katana.dash_damage}   |   Reach: {katana.attack_reach:.2f}m   |   Swing: {katana.swing_cooldown:.2f}s\x1b[0m",
        f"  \x1b[38;2;148;148;148mRun `kensei forge` to customize, `kensei skills` for Bushido arts, or `kensei` to play!\x1b[0m",
        f"\x1b[38;2;240;240;240m{'=' * w}\x1b[0m",
    ])
    return "\n".join(lines)


def format_realms_guide() -> str:
    lines = [
        "\x1b[38;2;248;248;248m=== KENSEI : THE THREE REALMS ===\x1b[0m",
        "",
    ]
    for idx, r in enumerate(REALMS, start=1):
        lines.append(f"\x1b[38;2;238;238;238m[{idx}] {r.name}\x1b[0m")
        lines.append(f"    \x1b[38;2;186;186;186m{r.subtitle}\x1b[0m")
        lines.append(f"    \x1b[38;2;132;132;132mLaunch directly: `kensei play --realm {idx}`\x1b[0m")
        lines.append("")
    return "\n".join(lines)


def run_demo(quality: str = "auto", camera_view: str = "3rd") -> None:
    katana = KatanaConfig(
        name="Muramasa",
        steel_id="crimson_oni",
        aura_id="flame",
        tsuba_id="dragon",
        tsuka_id="crimson",
        sharpness=3,
        reach=3,
    )
    engine = SamuraiEngine(realm_index=0, katana=katana)
    engine.camera_mode = camera_view
    renderer = AsciiRenderer(quality=quality)

    sys.stdout.write("\x1b[?25l\x1b[2J")
    try:
        for step in range(55):
            if step == 8:
                engine.trigger_flourish()
            elif step == 20:
                engine.use_skill("spirit_wave")
            elif step == 32:
                engine.use_skill("whirlwind")
            elif step == 44:
                engine.use_skill("dragon_tempest")
            engine.move_player(0.45 if step < 26 else 0.0, 0.0, 0.35 if step > 18 else 0.0, 0.06)
            engine.update(0.06)
            cols, rows = shutil.get_terminal_size((100, 30))
            sys.stdout.write(renderer.render_frame(engine, cols, rows))
            sys.stdout.flush()
            time.sleep(0.06)
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\n")
        sys.stdout.flush()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kensei",
        description="KENSEI (Sword Saint) - Full-Screen 3D Pure-ASCII Samurai, Katana Forge & Bushido Skill Sets CLI.",
        epilog=(
            "Examples:\n"
            "  kensei                            Launch full-screen 3D ASCII Samurai game\n"
            "  kensei play --quality ultra       Play with Ultra ASCII detail\n"
            "  kensei forge                      Open Katana Forge & Customization screen\n"
            "  kensei skills                     View your Bushido Skill Tree & Active Arts dossier\n"
            "  kensei skills --open              Launch directly into the interactive Skill Dojo\n"
            "  kensei katana                     Print your forged Katana ASCII dossier card\n"
            "  kensei realms                     List all 3 Japanese realms & boss intel\n"
            "  kensei demo                       Watch an automated full-screen ASCII skill showcase\n"
            "  kensei reset                      Reset saved katana & skill progression"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-v", "--version", action="version", version=f"KENSEI {__version__}")
    parser.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Starting realm (1-3)")
    parser.add_argument(
        "-q", "--quality",
        default="auto",
        choices=list(QUALITY_MODES),
        help="ASCII rendering quality (auto, low, medium, high, ultra)",
    )
    parser.add_argument(
        "--view",
        default="3rd",
        choices=["3rd", "1st"],
        help="Camera view: '3rd' (visible Samurai) or '1st' (blade close-up)",
    )
    parser.add_argument("--ascii", action="store_true", help="Pure ASCII mode (default)")
    parser.add_argument("--fresh", action="store_true", help="Start with fresh starter katana & skills")
    parser.add_argument("--preview", action="store_true", help="Render a single ASCII frame and exit")
    parser.add_argument("--demo", action="store_true", help="Play a short automated ASCII flythrough")
    parser.add_argument("--width", type=int, default=0, help="Preview columns (0 = auto-detect)")
    parser.add_argument("--height", type=int, default=0, help="Preview rows (0 = auto-detect)")

    sub = parser.add_subparsers(dest="command", title="Terminal Commands")

    p_play = sub.add_parser("play", help="Launch the interactive full-screen 3D ASCII Samurai game")
    p_play.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Starting realm (1-3)")
    p_play.add_argument("-q", "--quality", default="auto", choices=list(QUALITY_MODES), help="Quality preset")
    p_play.add_argument("--view", default="3rd", choices=["3rd", "1st"], help="3rd-person Samurai or 1st-person view")
    p_play.add_argument("--fresh", action="store_true", help="Ignore saved katana & skills")

    p_forge = sub.add_parser("forge", help="Open directly into the Katana Forge & Customization screen")
    p_forge.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Realm to enter after forging")
    p_forge.add_argument("-q", "--quality", default="auto", choices=list(QUALITY_MODES), help="Quality preset")
    p_forge.add_argument("--view", default="3rd", choices=["3rd", "1st"], help="Camera view")

    p_skills = sub.add_parser("skills", help="View your Samurai Skill Tree dossier or open the Skill Dojo")
    p_skills.add_argument("--open", action="store_true", help="Open directly into the interactive Skill Dojo")
    p_skills.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Realm to enter after training")
    p_skills.add_argument("-q", "--quality", default="auto", choices=list(QUALITY_MODES), help="Quality preset")
    p_skills.add_argument("--view", default="3rd", choices=["3rd", "1st"], help="Camera view")

    sub.add_parser("katana", aliases=["status"], help="Show your currently forged Katana ASCII dossier card")
    sub.add_parser("realms", help="List all 3 Japanese realms & lore")

    p_demo = sub.add_parser("demo", help="Play a short automated full-screen 3D ASCII skill showcase")
    p_demo.add_argument("-q", "--quality", default="auto", choices=list(QUALITY_MODES), help="Quality preset")
    p_demo.add_argument("--view", default="3rd", choices=["3rd", "1st"], help="Camera view")

    p_prev = sub.add_parser("preview", help="Print a single full-screen ASCII 3D frame")
    p_prev.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Realm to preview")
    p_prev.add_argument("-q", "--quality", default="high", choices=list(QUALITY_MODES), help="Quality preset")
    p_prev.add_argument("--view", default="3rd", choices=["3rd", "1st"], help="Camera view")
    p_prev.add_argument("--width", type=int, default=0, help="Columns (0 = auto-detect)")
    p_prev.add_argument("--height", type=int, default=0, help="Rows (0 = auto-detect)")

    sub.add_parser("reset", help="Reset saved katana & skill progression back to starter build")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    cmd = args.command
    if cmd is None:
        if args.preview:
            cmd = "preview"
        elif args.demo:
            cmd = "demo"
        else:
            cmd = "play"

    if cmd == "preview":
        katana = KatanaConfig.load_from_file(default_save_path())
        skills = SamuraiSkillSet.load_from_file(default_skills_path())
        engine = SamuraiEngine(realm_index=args.realm - 1, katana=katana, skills=skills)
        engine.camera_mode = getattr(args, "view", "3rd")
        renderer = AsciiRenderer(quality=getattr(args, "quality", "high"))
        tcols, trows = shutil.get_terminal_size((100, 30))
        w = args.width if args.width > 0 else tcols
        h = args.height if args.height > 0 else trows
        print(renderer.render_frame(engine, w, h))
        return 0

    if cmd == "demo":
        run_demo(quality=getattr(args, "quality", "auto"), camera_view=getattr(args, "view", "3rd"))
        return 0

    if cmd in ("katana", "status"):
        katana = KatanaConfig.load_from_file(default_save_path())
        cols = shutil.get_terminal_size((88, 30)).columns
        print(format_katana_card(katana, width=cols))
        return 0

    if cmd == "skills":
        if getattr(args, "open", False):
            run_interactive(
                start_realm=args.realm - 1,
                quality=getattr(args, "quality", "auto"),
                camera_view=getattr(args, "view", "3rd"),
                start_in_skills=True,
            )
            return 0
        skills = SamuraiSkillSet.load_from_file(default_skills_path())
        cols = shutil.get_terminal_size((88, 30)).columns
        print(format_skills_dossier(skills, width=cols))
        return 0

    if cmd == "realms":
        print(format_realms_guide())
        return 0

    if cmd == "reset":
        for p in (default_save_path(), default_skills_path()):
            if os.path.exists(p):
                os.remove(p)
        print("KENSEI: Saved katana and Bushido skill tree reset to starter build.")
        return 0

    if cmd == "forge":
        run_interactive(
            start_realm=args.realm - 1,
            quality=getattr(args, "quality", "auto"),
            camera_view=getattr(args, "view", "3rd"),
            fresh=False,
            start_in_forge=True,
        )
        return 0

    run_interactive(
        start_realm=args.realm - 1,
        quality=getattr(args, "quality", "auto"),
        camera_view=getattr(args, "view", "3rd"),
        fresh=getattr(args, "fresh", False),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
