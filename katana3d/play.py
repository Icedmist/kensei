"""Interactive 30 FPS HD terminal runner for KATANA TERMINAL 3D."""

import argparse
import os
import select
import shutil
import sys
import termios
import time
import tty
from typing import Dict, List

from katana3d.engine import SamuraiEngine
from katana3d.forge_ui import ForgeUI
from katana3d.katana import KatanaConfig
from katana3d.renderer import HDRenderer


class RawTerminal:
    """Non-blocking cbreak TTY context with alternate screen buffer restoration."""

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


def run_interactive(start_realm: int = 0, ascii_mode: bool = False, fresh: bool = False) -> None:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Error: KATANA TERMINAL 3D requires an interactive terminal (TTY).")
        sys.exit(1)

    save_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "save_katana.json")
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

            # Forge Menu Mode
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

            # Decay movement hold timers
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


def run_demo(ascii_mode: bool = False) -> None:
    """Short animated HD flythrough demonstrating the samurai walking, flourishing, and slashing."""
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


def main() -> None:
    parser = argparse.ArgumentParser(description="KATANA TERMINAL 3D — HD 3D Samurai & Katana Forge")
    parser.add_argument("--realm", type=int, default=1, choices=[1, 2, 3], help="Starting realm (1-3)")
    parser.add_argument("--ascii", action="store_true", help="Use classic ASCII shading instead of HD half-blocks")
    parser.add_argument("--fresh", action="store_true", help="Start with a fresh starter katana (ignore saved blade)")
    parser.add_argument("--preview", action="store_true", help="Render a single HD frame to stdout and exit")
    parser.add_argument("--demo", action="store_true", help="Play a short automated HD demo sequence")
    parser.add_argument("--width", type=int, default=100, help="Preview width in columns")
    parser.add_argument("--height", type=int, default=30, help="Preview height in rows")
    args = parser.parse_args()

    if args.preview:
        engine = SamuraiEngine(realm_index=args.realm - 1)
        renderer = HDRenderer(ascii_mode=args.ascii)
        print(renderer.render_frame(engine, args.width, args.height))
        return

    if args.demo:
        run_demo(ascii_mode=args.ascii)
        return

    run_interactive(start_realm=args.realm - 1, ascii_mode=args.ascii, fresh=args.fresh)


if __name__ == "__main__":
    main()
