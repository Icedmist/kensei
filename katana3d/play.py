"""KENSEI (Sword Saint) — Terminal CLI & Interactive 30 FPS HD 3D Game Runner."""

import argparse
import os
import select
import shutil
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
from katana3d.renderer import HDRenderer


def default_save_path() -> str:
    env_override = os.environ.get("KENSEI_SAVE_PATH")
    if env_override:
        return env_override
    cfg_dir = os.path.join(os.path.expanduser("~"), ".config", "kensei")
    os.makedirs(cfg_dir, exist_ok=True)
    return os.path.join(cfg_dir, "katana.json")


class RawTerminal:
    """Non-blocking cbreak TTY context with clean alternate-screen restoration."""

    def __init__(self) -> None:
        self.fd = sys.stdin.fileno()
        self.old_settings = None

    def __enter__(self) -> "RawTerminal":
        self.old_settings = termios.tcgetattr(self.fd)
        tty.setcbreak(self.fd)
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J\x1b[H")
        sys.stdout.flush()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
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
    ascii_mode: bool = False,
    fresh: bool = False,
    start_in_forge: bool = False,
) -> None:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Error: KENSEI requires an interactive terminal (TTY). Try `kensei katana` or `kensei preview`.")
        sys.exit(1)

    save_path = default_save_path()
    katana = KatanaConfig() if fresh else KatanaConfig.load_from_file(save_path)
    engine = SamuraiEngine(realm_index=start_realm, katana=katana)
    renderer = HDRenderer(ascii_mode=ascii_mode)
    forge_ui = ForgeUI(save_path=save_path)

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

    with RawTerminal() as term:
        if start_in_forge:
            engine.forge_open = True
        else:
            # 1. Title screen
            last_size = (0, 0)
            while True:
                cols, rows = shutil.get_terminal_size((108, 34))
                if (cols, rows) != last_size:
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
                    if k in ("ESC", "QUIT", "x"):
                        return
                if start:
                    break
                time.sleep(0.03)

        sys.stdout.write("\x1b[2J\x1b[H")
        sys.stdout.flush()

        # 2. Main HD 3D + Forge loop
        prev_time = time.monotonic()
        prev_size = shutil.get_terminal_size((108, 34))
        forge_dirty = True

        while True:
            now = time.monotonic()
            dt = max(0.001, min(0.1, now - prev_time))
            prev_time = now

            cols, rows = shutil.get_terminal_size((108, 34))
            if (cols, rows) != prev_size:
                sys.stdout.write("\x1b[2J")
                prev_size = (cols, rows)
                forge_dirty = True

            keys = term.poll_keys()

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
                    sys.stdout.write(forge_ui.render(engine, cols, rows, ascii_mode=ascii_mode))
                    sys.stdout.flush()
                    forge_dirty = False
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
                elif k == "r":
                    engine.restart(reset_katana=False)
                    sys.stdout.write("\x1b[2J\x1b[H")
                elif k == "m":
                    engine.show_minimap = not engine.show_minimap
                elif k == "l":
                    engine.player.lantern_on = not engine.player.lantern_on
                    state = "LIT" if engine.player.lantern_on else "DIMMED"
                    engine.set_status(f"Samurai Paper Lantern: {state}", 1.5)
                elif k == "t":
                    engine.trigger_flourish()
                elif k in ("g", "v"):
                    engine.trigger_guard()
                elif k == "SPACE":
                    engine.slash()
                elif k in ("c", "ENTER"):
                    engine.iaijutsu_dash()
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

            if engine.forge_open:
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
            sleep_for = frame_budget - elapsed
            if sleep_for > 0.0:
                time.sleep(sleep_for)


def format_katana_card(katana: KatanaConfig, width: int = 86, ascii_mode: bool = False) -> str:
    """Build a TrueColor HD terminal inspection card for the player's current Katana."""
    engine = SamuraiEngine(realm_index=0, katana=katana)
    ui = ForgeUI()
    w = max(68, min(width, 96))

    lines: List[str] = [
        f"\x1b[38;2;248;206;62m{'=' * w}\x1b[0m",
        f"\x1b[38;2;255;110;126m{f'KENSEI BLADE DOSSIER : {katana.name.upper()}  [{katana.rank_title}]'.center(w)}\x1b[0m",
        f"\x1b[38;2;248;206;62m{'=' * w}\x1b[0m",
    ]
    lines.extend(ui._render_live_katana_preview(engine, w, ascii_mode=ascii_mode))
    lines.append(f"\x1b[38;2;92;98;120m{'-' * w}\x1b[0m")

    def stat_bar(lvl: int) -> str:
        return "[" + ("#" * lvl) + ("-" * (MAX_UPGRADE_LEVEL - lvl)) + f"] Lv.{lvl}/{MAX_UPGRADE_LEVEL}"

    lines.extend([
        f"  \x1b[38;2;240;244;252mBlade Steel :\x1b[0m \x1b[38;2;152;226;255m{katana.steel.name:<22}\x1b[0m  \x1b[38;2;240;244;252mSharpness :\x1b[0m \x1b[38;2;96;255;168m{stat_bar(katana.sharpness)}\x1b[0m",
        f"  \x1b[38;2;240;244;252mElem. Aura  :\x1b[0m \x1b[38;2;255;166;204m{katana.aura.name:<22}\x1b[0m  \x1b[38;2;240;244;252mReach     :\x1b[0m \x1b[38;2;96;255;168m{stat_bar(katana.reach)}\x1b[0m",
        f"  \x1b[38;2;240;244;252mTsuba Guard :\x1b[0m \x1b[38;2;248;206;62m{katana.tsuba.name:<22}\x1b[0m  \x1b[38;2;240;244;252mSwiftness :\x1b[0m \x1b[38;2;96;255;168m{stat_bar(katana.swiftness)}\x1b[0m",
        f"  \x1b[38;2;240;244;252mTsuka Wrap  :\x1b[0m \x1b[38;2;200;210;230m{katana.tsuka.name:<22}\x1b[0m  \x1b[38;2;240;244;252mSpirit    :\x1b[0m \x1b[38;2;96;255;168m{stat_bar(katana.spirit)}\x1b[0m",
        f"\x1b[38;2;92;98;120m{'-' * w}\x1b[0m",
        f"  \x1b[38;2;248;206;62mSlash DMG: {katana.slash_damage}   |   Iaijutsu Dash DMG: {katana.dash_damage}   |   Reach: {katana.attack_reach:.2f}m   |   Swing: {katana.swing_cooldown:.2f}s\x1b[0m",
        f"  \x1b[38;2;152;158;178mLaunch `kensei forge` to customize & upgrade, or `kensei play` to enter the 3D realms!\x1b[0m",
        f"\x1b[38;2;248;206;62m{'=' * w}\x1b[0m",
    ])
    return "\n".join(lines)


def format_realms_guide() -> str:
    lines = [
        "\x1b[38;2;248;206;62m=== KENSEI : THE THREE REALMS ===\x1b[0m",
        "",
    ]
    for idx, r in enumerate(REALMS, start=1):
        lines.append(f"\x1b[38;2;255;116;132m[{idx}] {r.name}\x1b[0m")
        lines.append(f"    \x1b[38;2;215;222;238m{r.subtitle}\x1b[0m")
        lines.append(f"    \x1b[38;2;138;146;166mLaunch directly: `kensei play --realm {idx}`\x1b[0m")
        lines.append("")
    return "\n".join(lines)


def run_demo(ascii_mode: bool = False) -> None:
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
    renderer = HDRenderer(ascii_mode=ascii_mode)
    cols, rows = shutil.get_terminal_size((100, 30))

    sys.stdout.write("\x1b[?25l\x1b[2J")
    try:
        for step in range(45):
            if step == 10:
                engine.trigger_flourish()
            elif step == 28:
                engine.slash()
            engine.move_player(0.45 if step < 24 else 0.0, 0.0, 0.35 if step > 18 else 0.0, 0.06)
            engine.update(0.06)
            sys.stdout.write(renderer.render_frame(engine, cols, rows))
            sys.stdout.flush()
            time.sleep(0.06)
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\n")
        sys.stdout.flush()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kensei",
        description="KENSEI (Sword Saint) - Ultra-Detailed HD TrueColor 3D Samurai & Katana Forge in your Terminal.",
        epilog=(
            "Examples:\n"
            "  kensei                     Launch the full HD 3D Samurai game\n"
            "  kensei play --realm 2      Enter Realm II (Crimson Pagoda)\n"
            "  kensei forge               Open the Katana Forge & Customization screen\n"
            "  kensei katana              Display your forged Katana HD dossier card\n"
            "  kensei realms              List all 3 Japanese realms & launch commands\n"
            "  kensei demo                Watch a short automated HD 3D flythrough\n"
            "  kensei reset               Reset saved katana to starter Tamahagane steel"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-v", "--version", action="version", version=f"KENSEI {__version__}")
    # Backwards-compatible top-level flags (so `python3 play.py --preview` still works too!)
    parser.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Starting realm (1-3)")
    parser.add_argument("--ascii", action="store_true", help="Use classic ASCII shading instead of HD half-blocks")
    parser.add_argument("--fresh", action="store_true", help="Start with a fresh starter katana")
    parser.add_argument("--preview", action="store_true", help="Render a single HD 3D frame and exit")
    parser.add_argument("--demo", action="store_true", help="Play a short automated HD demo sequence")
    parser.add_argument("--width", type=int, default=100, help="Preview width in columns")
    parser.add_argument("--height", type=int, default=30, help="Preview height in rows")

    sub = parser.add_subparsers(dest="command", title="Terminal Commands")

    p_play = sub.add_parser("play", help="Launch the interactive HD 3D Samurai adventure")
    p_play.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Starting realm (1-3)")
    p_play.add_argument("--ascii", action="store_true", help="Classic ASCII fallback mode")
    p_play.add_argument("--fresh", action="store_true", help="Ignore saved katana")

    p_forge = sub.add_parser("forge", help="Open directly into the Katana Forge & Customization screen")
    p_forge.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Realm to enter after forging")
    p_forge.add_argument("--ascii", action="store_true", help="Classic ASCII fallback mode")

    p_katana = sub.add_parser("katana", aliases=["status"], help="Show your currently forged Katana HD dossier card")
    p_katana.add_argument("--ascii", action="store_true", help="ASCII preview mode")

    sub.add_parser("realms", help="List all 3 Japanese realms & lore")

    p_demo = sub.add_parser("demo", help="Play a short automated HD 3D flythrough")
    p_demo.add_argument("--ascii", action="store_true", help="ASCII mode")

    p_prev = sub.add_parser("preview", help="Print a single HD rendered 3D frame")
    p_prev.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Realm to preview")
    p_prev.add_argument("--ascii", action="store_true", help="ASCII mode")
    p_prev.add_argument("--width", type=int, default=100, help="Columns")
    p_prev.add_argument("--height", type=int, default=30, help="Rows")

    sub.add_parser("reset", help="Reset saved katana back to starter Tamahagane steel")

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
        engine = SamuraiEngine(realm_index=args.realm - 1, katana=katana)
        renderer = HDRenderer(ascii_mode=args.ascii)
        print(renderer.render_frame(engine, args.width, args.height))
        return 0

    if cmd == "demo":
        run_demo(ascii_mode=args.ascii)
        return 0

    if cmd in ("katana", "status"):
        katana = KatanaConfig.load_from_file(default_save_path())
        cols = shutil.get_terminal_size((88, 30)).columns
        print(format_katana_card(katana, width=cols, ascii_mode=args.ascii))
        return 0

    if cmd == "realms":
        print(format_realms_guide())
        return 0

    if cmd == "reset":
        path = default_save_path()
        if os.path.exists(path):
            os.remove(path)
        print("KENSEI: Saved katana reset to starter Tamahagane Steel (Kaze-Maru).")
        return 0

    if cmd == "forge":
        run_interactive(start_realm=args.realm - 1, ascii_mode=args.ascii, fresh=False, start_in_forge=True)
        return 0

    run_interactive(start_realm=args.realm - 1, ascii_mode=args.ascii, fresh=getattr(args, "fresh", False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
