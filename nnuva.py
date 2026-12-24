#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only

# NNUVA (Nic's Nearly Universal Video Analyzer)
# Copyright (C) 2026 Nic
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

# ==============================================================================
# CHANGELOG
# ==============================================================================
# v6.2.4 (2026-12-21) - PERF/FIX: Replaced os.walk()+stat() discovery with fast iterative os.scandir() (extension-first check, skip hidden/VCS/node_modules, live directory progress, instant Ctrl+C cancellation); lazy-loaded ffprobe_cache.json inside spinner; switched CacheManager.save() to atomic compact JSON (temp file + os.replace) so Ctrl+C can never stall on a blank screen or corrupt the cache.
# v6.2.3 (2026-12-20) - UI/UX: Adopted ncrush v1.5.0 root symmetric bottom border (╰─⠋───⬡─╯) combining persistent border-toned bottom-left Braille heartbeat with bottom-right ⬡/⬢ signature in one atomic surgical pulse.
# v6.2.2 (2026-12-20) - UX: Adopted ncrush v1.4.0 Unix/Emacs/less/Vim navigation (viewport-aware v/Ctrl+V/Ctrl+F/PgDn & V/Alt+V/Ctrl+B/PgUp paging, d/Ctrl+D & u/Ctrl+U half-page, g/Home/< & G/End/> top/bottom, Ctrl+N/Ctrl+P line stepping, Ctrl+L Emacs recenter-top-bottom + full redraw, and ? boxed keymap overlay).
# v6.2.1 (2026-12-20) - FIX: Constrained find_ncrush_marker() to match only the bottom-right box border signature ('─⬡─╯'/'─⬢─╯'/'-⬡-+'/'-⬢-+') so NQI hexagon glyphs in the footer legend or scrolled table rows never pulse.
# v6.2.0 (2026-12-20) - UI/UX: Integrated full ncrush v1.3.0 Terminal UI/UX design system (matching dockver & mdamn) with interactive L0->L1->L2 drill-down, collapsible folders, 2-row hover preview, L1 file stream inspector, L1 quality summary & cache hygiene views, L2 safe action checkpoints, live Braille progress spinner, auto light/dark OSC 11 adaptation, -l/--list & -s/--summary rounded-box static modes, --json output, and border-toned breathing ⬡/⬢ signature.
# v6.1.0 (2026-12-19) - DOCS/AUDIT: Upgraded nnuva CLI and nnuva-report package to nclear VISIBILITY audit-grade documentation contracts with zero behavioral changes.
# v6.0.4 (2026-10-23) - UI/UX: Synchronized suite version with nnuva-report integrated footer kebab menu.
# v6.0.3 (2026-10-23) - UI/UX: Synchronized suite version with nnuva-report system health modal and header layout.
# v6.0.2 (2026-10-23) - FIX: Synchronized suite version with bundled dashboard templates and installer hardening.
# v6.0.1 (2026-10-23) - FIX: General maintenance, sanitized default paths, improved installer environment handling.
# v6.0.0 (2026-10-23) - MAJOR: Merged nnuva-report into unified NNUVA Suite monorepo, with standalone CLI scanner and interactive dashboard engine in one repository.
# v2.9.38 (2026-10-23) - ARCH: Standalone mode by default (in-memory, zero filesystem pollution without --install or --cache), added --prune for stale cache cleanup, and unified curl|bash installer.
# v2.9.37 (2026-05-09) - UX: Summary NQI rows now align correctly (ANSI-aware width). NQI labels renamed to Sub-/Sub/Sub+/Acceptable/Optimal/Optimal+/Bloat for consistency with nnuva-report.
# v2.9.36 (2026-05-05) - UX: Added -s/--summary flag, prompt default flipped to [Y/n], summary footer alignment fixed.
# v2.9.35 (2026-05-05) - UX: Bottom recap row now reports session cache adds in the FILE column (truncated if needed).
# v2.9.34 (2026-05-05) - SUMMARY: Auto-summary mode for >50 results with NQI/res/codec distributions; --full to bypass.
# v2.9.33 (2026-05-05) - NQI: Rescaled scoring from 1-7 to 0-6 with new color ramp (gray/red/orange/yellow/green/cyan/white).
# v2.9.32 (2026-05-05) - UI: Reverted NQI indicators to hexagon glyphs (⬡⬢✪) restoring column alignment and brand consistency.
# v2.9.31 (2026-05-05) - SEARCH: Replaced difflib fuzzy with Levenshtein sliding-window + 3-char prefix anchor for far better precision.
# v2.9.30 (2026-05-05) - SEARCH: Added -f/-p short flags and difflib fuzzy fallback for typo tolerance.
# v2.9.29 (2026-05-05) - SEARCH: Added --find for substring path filtering and --paths for piping absolute paths.
# v2.9.28 (2026-04-13) - INFO: Added number of entries to -i
# v2.9.27 (2026-04-13) - CORE: Overhauled NQI engine with FPS scaling, TrueHD payload isolation, and 8-bit HEVC penalties.
# v2.9.26 (2026-04-11) - UI: Simplified progress indicator to a clean, single ⬢
# v2.9.25 (2026-04-11) - FIX: Handled KeyboardInterrupt gracefully during file discovery (os.walk)
# v2.9.24 (2026-04-11) - UI: Implemented the colourful ⬢/⬡ dynamic progress bar
# v2.9.14 (2026-04-11) - UI: Updated NQI 7 (Overkill) visualizer to BOLD WHITE '✪✪✪'
# [ PASTE HISTORICAL CHANGELOGS HERE ]
# ==============================================================================
"""
NNUVA (Nic's Nearly Universal Video Analyzer) Core CLI, Scoring Engine, and ncrush TUI.

Purpose:
  Discover local video files across target paths, extract stream/container
  metadata via ffprobe (with optional persistent JSON caching), compute the
  0-6 NNUVA Quality Index (NQI), and present results through the zero-
  dependency ncrush v1.3.0 Terminal UI/UX system (matching dockver and mdamn):
  interactive L0 -> L1 -> L2 progressive drill-down on TTYs, non-interactive
  rounded-box list (-l/--list or piped stdout), rounded-box quality summary
  (-s/--summary), structured JSON (--json), or newline-delimited paths (-p).

Architecture & Data Flow:
  CLI args (main) -> apply_ncrush_theme() (OSC 11 / NCRUSH_THEME / COLORFGBG) ->
  run_with_spinner(collect_media_telemetry) [path discovery + --find filter +
  ThreadPoolExecutor(analyze_file) -> CacheManager or ffprobe subprocess ->
  parse_ffprobe_data() + NQI.calculate()] -> dispatch to --json, -s/--summary
  (render_summary_view), -l/--list or piped (render_overview_card static), or
  interactive ncrush TUI loop (run_interactive).

External Dependencies & Touchpoints:
  - Python 3 standard library only (zero third-party packages; uses termios,
    tty, select, shutil, signal, threading, unicodedata, math).
  - External binary: ffprobe (from FFmpeg) invoked read-only with a 15s
    per-file timeout; optional adjacent install.sh via bash for --install /
    --uninstall.
  - Persistent state (only when installed, --cache, --prune, --clear-cache,
    or confirmed via L2 Action Checkpoint): ~/.nnuva/homebase.json and
    ~/.nnuva/ffprobe_cache.json.

Security & Trust Boundaries:
  - Read-only against media libraries; never modifies or deletes media files.
  - Passes media file paths as argv list elements to subprocess.run (no shell
    interpolation) to prevent command injection from arbitrary filenames.
  - Standalone mode defaults to in-memory caching (zero disk writes unless
    installed, --cache, --prune, --clear-cache, --install, --uninstall, or
    explicitly confirmed in an L2 Action Checkpoint).
  - Interactive mode saves and restores termios attributes and exits the
    alternate screen buffer cleanly on q, Ctrl+C, SIGINT, and SIGTERM.

Exit Codes:
  - 0: Scan, interactive TUI session, -l list, -s summary, --json, -p paths,
    -i info, --prune, --clear-cache, --install, or --uninstall completed
    cleanly.
  - 1 / non-zero message exit: Missing ffprobe, no matching media files,
    user abort (Ctrl+C), or failed uninstallation.
"""

import sys
import os
import json
import subprocess
import shutil
import math
import argparse
import unicodedata
import re
import select
import signal
import termios
import textwrap
import threading
import time
import tty
import uuid
import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
from typing import Optional, Dict, Any, Generator

# ==============================================================================
# CONFIGURATION & NCRUSH v1.3.0 ENGINE
# ==============================================================================
VERSION = "6.3.1"
CACHE_VERSION = 4

SUPPORTED_EXTS = {'.mkv', '.mp4', '.avi', '.ts', '.mov', '.webm', '.flv', '.m4v'}
MAX_THREADS = min(16, (os.cpu_count() or 4) * 2)

THEME_DARK = {
    'RED':       '\033[38;5;203m',
    'ORANGE':    '\033[38;5;208m',
    'GREEN':     '\033[38;5;150m',
    'YELLOW':    '\033[38;5;221m',
    'BLUE':      '\033[38;5;111m',
    'CYAN':      '\033[38;5;117m',
    'MAGENTA':   '\033[38;5;183m',
    'GRAY':      '\033[38;5;245m',
    'DARK_GRAY': '\033[38;5;238m',
    'WHITE':     '\033[39m',
    'BG_SEL':    '\033[48;5;236m',
    'SIG_LO':    28,
    'SIG_HI':    78,
}
THEME_LIGHT = {
    'RED':       '\033[38;5;160m',
    'ORANGE':    '\033[38;5;166m',
    'GREEN':     '\033[38;5;28m',
    'YELLOW':    '\033[38;5;136m',
    'BLUE':      '\033[38;5;25m',
    'CYAN':      '\033[38;5;31m',
    'MAGENTA':   '\033[38;5;127m',
    'GRAY':      '\033[38;5;242m',
    'DARK_GRAY': '\033[38;5;250m',
    'WHITE':     '\033[39m',
    'BG_SEL':    '\033[48;5;254m',
    'SIG_LO':    232,
    'SIG_HI':    168,
}

RED = ORANGE = GREEN = YELLOW = BLUE = CYAN = MAGENTA = GRAY = DARK_GRAY = WHITE = BG_SEL = ''
SIG_LO, SIG_HI = 28, 78
BOLD, DIM, RESET = '\033[1m', '\033[2m', '\033[0m'
ANSI_RE = re.compile(r'\x1b\[[0-9;]*[a-zA-Z]')
SPINNER_FRAMES = ('⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏')
WIDE_AMBIGUOUS = os.environ.get('NCRUSH_WIDE_AMBIGUOUS', '').strip().lower() in ('1', 'true', 'yes')
_ASCII_BOX_MAP = str.maketrans('╭╮╰╯│─├┤┬┴┼', '++++|-+++++')


class Color:
    """Adaptive ANSI SGR palette synchronized dynamically with ncrush dark/light theme."""

    RESET   = '\033[0m'
    BOLD    = '\033[1m'
    BLACK   = '\033[30m'
    RED     = THEME_DARK['RED']
    ORANGE  = THEME_DARK['ORANGE']
    GREEN   = THEME_DARK['GREEN']
    YELLOW  = THEME_DARK['YELLOW']
    BLUE    = THEME_DARK['BLUE']
    MAGENTA = THEME_DARK['MAGENTA']
    CYAN    = THEME_DARK['CYAN']
    GRAY    = THEME_DARK['GRAY']
    WHITE   = THEME_DARK['WHITE']


# NQI 0-6 scale: 0 = useless, 1-3 = hexagon tier (low), 4-6 = star tier (high)
NQI_INDICATORS = ['⬡⬡⬡', '⬢⬡⬡', '⬢⬢⬡', '⬢⬢⬢', '✪⬡⬡', '✪✪⬡', '✪✪✪']
NQI_COLORS = [Color.GRAY, Color.RED, Color.ORANGE, Color.YELLOW, Color.GREEN, Color.CYAN, f"{Color.WHITE}{Color.BOLD}"]
NQI_LABELS = ['Sub-', 'Sub', 'Sub+', 'Acceptable', 'Optimal', 'Optimal+', 'Bloat']

EXPLANATIONS = {
    'SIZE': 'Size', 'DUR': 'Runtime', 'RES': 'Res', 'NQI': 'NQI',
    'VIDEO': 'Video', 'BITRATE': 'Bitrate', 'FPS': 'FPS', 'DEPTH': 'Depth',
    'AUDIO': 'Audio', 'LANG': 'Lang', 'SUBS': 'Subs', 'HDR': 'HDR'
}

_ANSI_ESCAPE = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')


def set_wide_ambiguous(enabled: bool) -> None:
    """
    Input:
      - Parameters:
          * enabled (bool): True to count Unicode East Asian Ambiguous ('A')
            characters as 2 cells and switch box borders to 1-cell ASCII.
      - External Sources: None (updates module global WIDE_AMBIGUOUS).

    Objective:
      Toggle CJK double-width ambiguous character compatibility mode so box
      frames and progress bars remain aligned on terminals configured to
      render East Asian Ambiguous glyphs as 2 cells wide.

    Output:
      - Return (None): Updates WIDE_AMBIGUOUS in place.
      - Side Effects: Mutates module global WIDE_AMBIGUOUS.

    Example Output:
      None
    """
    global WIDE_AMBIGUOUS
    WIDE_AMBIGUOUS = bool(enabled)


def supports_truecolor() -> bool:
    """
    Input:
      - Parameters: None.
      - External Sources:
          * Environment variables TERM_PROGRAM, TERM, and COLORTERM.

    Objective:
      Determine whether the active terminal emulator supports 24-bit RGB SGR
      escape sequences (38;2;r;g;b). Return False on macOS Apple_Terminal or
      dumb/unset terminals so ncrush_sig() cleanly falls back to the 256-color
      grayscale ramp.

    Output:
      - Return (bool): True when 24-bit color is supported; False otherwise.
      - Side Effects: Read-only environment variable lookups.

    Example Output:
      True
    """
    if os.environ.get('TERM_PROGRAM') == 'Apple_Terminal' or os.environ.get('TERM', '') in ('', 'dumb'):
        return False
    ct = os.environ.get('COLORTERM', '').lower()
    if ct in ('truecolor', '24bit'):
        return True
    return os.environ.get('TERM_PROGRAM', '') in (
        'iTerm.app', 'WezTerm', 'vscode', 'ghostty', 'Alacritty', 'kitty', 'Hyper',
    )


def _parse_osc11_lum(resp: str) -> Optional[float]:
    """
    Input:
      - Parameters:
          * resp (str): Raw ASCII response buffer read from terminal after an
            OSC 11 background color query.
      - External Sources: None (pure regex parsing).

    Objective:
      Extract hexadecimal RGB channel values (2-digit or 4-digit per channel)
      from an OSC 11 reply ('rgb:RRRR/GGGG/BBBB') and compute perceived
      relative luminance (Rec. 709) in the range [0.0, 1.0].

    Output:
      - Return (float | None): Perceived luminance between 0.0 (black) and
        1.0 (white), or None if no valid rgb: payload is present.
      - Side Effects: None (pure function).

    Example Output:
      0.082
    """
    m = re.search(r'rgb:([0-9a-fA-F]+)/([0-9a-fA-F]+)/([0-9a-fA-F]+)', resp)
    if not m:
        return None
    r, g, b = (int(ch, 16) / max(1, (16 ** len(ch)) - 1) for ch in m.groups())
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def detect_terminal_theme(timeout: float = 0.12) -> str:
    """
    Input:
      - Parameters:
          * timeout (float): Maximum seconds to wait for an OSC 11 reply on
            direct TTYs (default 0.12; capped to 0.04 inside tmux).
      - External Sources:
          * Environment variables NCRUSH_THEME, TERM, STY, TMUX, COLORFGBG.
          * Controlling TTY (/dev/tty or sys.stdin/sys.stderr) for transient
            non-blocking OSC 11 query with termios restoration.

    Objective:
      Auto-detect whether the user's terminal uses a light or dark background
      without requiring a manual theme selector. Follow the 3-layer ncrush
      probe: (1) instant NCRUSH_THEME override, (2) fast non-blocking OSC 11
      query (capped to 40ms in tmux, skipped under bare GNU screen), and
      (3) COLORFGBG fallback, defaulting safely to 'dark'.

    Output:
      - Return (str): Either 'light' or 'dark'.
      - Side Effects: Temporarily toggles terminal ECHO/ICANON and writes
        OSC 11 probe sequence to stderr or /dev/tty, always restoring prior
        termios state in finally.

    Example Output:
      "dark"
    """
    # Step 1: Check explicit NCRUSH_THEME override first (0ms)
    forced = os.environ.get('NCRUSH_THEME', '').strip().lower()
    if forced in ('dark', 'light'):
        return forced

    # Step 2: Run fast non-blocking OSC 11 query when TTY is safe (tmux/screen aware)
    term = os.environ.get('TERM', '')
    in_screen = bool(os.environ.get('STY')) or term.startswith('screen')
    in_tmux = bool(os.environ.get('TMUX'))
    eff_timeout = min(timeout, 0.04) if in_tmux else timeout

    if term not in ('', 'dumb') and not (in_screen and not in_tmux):
        in_fd = out_fd = None
        close_fd = False
        try:
            if sys.stdin.isatty() and sys.stderr.isatty():
                in_fd, out_fd = sys.stdin.fileno(), sys.stderr.fileno()
            else:
                in_fd = out_fd = os.open('/dev/tty', os.O_RDWR | os.O_NOCTTY)
                close_fd = True
        except OSError:
            in_fd = None

        if in_fd is not None:
            old = None
            try:
                old = termios.tcgetattr(in_fd)
                new = termios.tcgetattr(in_fd)
                new[3] &= ~(termios.ECHO | termios.ICANON)
                new[6][termios.VMIN] = 0
                new[6][termios.VTIME] = 0
                termios.tcsetattr(in_fd, termios.TCSANOW, new)
                os.write(out_fd, b'\033]11;?\007')
                buf = bytearray()
                deadline = time.monotonic() + eff_timeout
                while time.monotonic() < deadline:
                    rem = deadline - time.monotonic()
                    if not select.select([in_fd], [], [], min(0.02, max(0.001, rem)))[0]:
                        if buf and (b'\007' in buf or b'\033\\' in buf):
                            break
                        continue
                    chunk = os.read(in_fd, 256)
                    if not chunk:
                        break
                    buf.extend(chunk)
                    if b'\007' in buf or b'\033\\' in buf:
                        break
                lum = _parse_osc11_lum(buf.decode('ascii', errors='ignore'))
                if lum is not None:
                    return 'light' if lum >= 0.5 else 'dark'
            except Exception:
                # Fail-open on unsupported TTY or interrupted OSC 11 read: fall through to COLORFGBG/dark default.
                pass
            finally:
                if old is not None:
                    try:
                        termios.tcsetattr(in_fd, termios.TCSANOW, old)
                    except Exception:
                        # Fail-open on termios restore error during TTY teardown.
                        pass
                if close_fd:
                    try:
                        os.close(in_fd)
                    except OSError:
                        pass

    # Step 3: Fall back to COLORFGBG background index, defaulting to 'dark'
    fgbg = os.environ.get('COLORFGBG', '')
    if ';' in fgbg:
        try:
            bg = int(fgbg.rsplit(';', 1)[-1])
            if bg in (7, 15) or (244 <= bg <= 255):
                return 'light'
        except ValueError:
            pass
    return 'dark'


def apply_ncrush_theme(mode: Optional[str] = None) -> str:
    """
    Input:
      - Parameters:
          * mode (str | None): Explicit 'dark' or 'light' theme name, or None
            to auto-detect via detect_terminal_theme().
      - External Sources:
          * Module theme palettes THEME_DARK, THEME_LIGHT.
          * Terminal background probe via detect_terminal_theme() when mode is
            None.

    Objective:
      Bind all module-level ncrush ANSI color globals, signature pulse bounds
      (SIG_LO, SIG_HI), Color class attributes, and NQI_COLORS to the chosen
      light or dark palette so every UI component adapts seamlessly at runtime.

    Output:
      - Return (str): Active theme mode ('dark' or 'light').
      - Side Effects: Mutates module palette globals, Color class attributes,
        and NQI_COLORS in place.

    Example Output:
      "dark"
    """
    global RED, ORANGE, GREEN, YELLOW, BLUE, CYAN, MAGENTA, GRAY, DARK_GRAY, WHITE, BG_SEL, SIG_LO, SIG_HI, NQI_COLORS
    chosen = mode if mode in ('dark', 'light') else detect_terminal_theme()
    pal = THEME_LIGHT if chosen == 'light' else THEME_DARK
    RED, ORANGE, GREEN, YELLOW = pal['RED'], pal['ORANGE'], pal['GREEN'], pal['YELLOW']
    BLUE, CYAN, MAGENTA = pal['BLUE'], pal['CYAN'], pal['MAGENTA']
    GRAY, DARK_GRAY, WHITE, BG_SEL = pal['GRAY'], pal['DARK_GRAY'], pal['WHITE'], pal['BG_SEL']
    SIG_LO, SIG_HI = pal['SIG_LO'], pal['SIG_HI']

    Color.RED, Color.ORANGE, Color.GREEN, Color.YELLOW = RED, ORANGE, GREEN, YELLOW
    Color.BLUE, Color.MAGENTA, Color.CYAN = BLUE, MAGENTA, CYAN
    Color.GRAY, Color.WHITE = GRAY, WHITE
    NQI_COLORS = [GRAY, RED, ORANGE, YELLOW, GREEN, CYAN, f'{WHITE}{BOLD}']
    return chosen


apply_ncrush_theme('dark')


def char_width(ch: str) -> int:
    """
    Input:
      - Parameters:
          * ch (str): Single Unicode character to measure.
      - External Sources:
          * Module flag WIDE_AMBIGUOUS and Python unicodedata tables.

    Objective:
      Return the exact terminal cell width (0, 1, or 2) of a single Unicode
      character, respecting zero-width combining marks, East Asian Wide and
      Fullwidth characters, and optional double-width Ambiguous mode.

    Output:
      - Return (int): 0 for combining marks, 2 for wide/fullwidth (or
        ambiguous when WIDE_AMBIGUOUS is True), 1 otherwise.
      - Side Effects: None (pure function).

    Example Output:
      1
    """
    if unicodedata.combining(ch):
        return 0
    ea = unicodedata.east_asian_width(ch)
    return 2 if (ea in ('W', 'F') or (WIDE_AMBIGUOUS and ea == 'A')) else 1


def row_prefix(selected: bool, interactive: bool = True) -> str:
    """
    Input:
      - Parameters:
          * selected (bool): True if the current row holds keyboard focus.
          * interactive (bool): False in non-interactive list mode (omits the
            2-cell selection gutter).
      - External Sources:
          * Module theme globals CYAN, BOLD, RESET.

    Objective:
      Produce the canonical strictly 2-cell ncrush selection gutter ('❯ ' for
      selected rows, '  ' for unselected rows) in interactive mode, or '' in
      static list mode, keeping column 0 flush across all rows.

    Output:
      - Return (str): Styled 2-cell selection prefix or empty string.
      - Side Effects: None (pure function).

    Example Output:
      "\x1b[38;5;117m\x1b[1m❯\x1b[0m "
    """
    if not interactive:
        return ''
    return f'{CYAN}{BOLD}❯{RESET} ' if selected else '  '


def vis_len(s: str) -> int:
    """
    Input:
      - Parameters:
          * s (str): Plain or ANSI-styled string to measure.
      - External Sources: None (uses ANSI_RE and char_width()).

    Objective:
      Compute the exact visible terminal cell width of s after stripping ANSI
      escape sequences and summing East-Asian-aware character widths.

    Output:
      - Return (int): Non-negative visible column count.
      - Side Effects: None (pure function).

    Example Output:
      14
    """
    return sum(char_width(c) for c in ANSI_RE.sub('', s))


def truncate_ansi(text: str, max_w: int) -> str:
    """
    Input:
      - Parameters:
          * text (str): Plain or ANSI-styled string to clip.
          * max_w (int): Maximum allowed visible terminal cell width.
      - External Sources:
          * Module theme globals GRAY, RESET.

    Objective:
      Clip text to at most max_w visible terminal cells while preserving ANSI
      color codes intact, appending a muted '..' ellipsis when max_w >= 4 and
      always closing styling cleanly.

    Output:
      - Return (str): Original text if vis_len(text) <= max_w, otherwise an
        ANSI-safe truncated string of visible width <= max_w.
      - Side Effects: None (pure function).

    Example Output:
      "Planet.Earth.II.."
    """
    if max_w <= 0:
        return ''
    if vis_len(text) <= max_w:
        return text
    limit = max(0, max_w - 2) if max_w >= 4 else max_w
    out, vis, pos, done = [], 0, 0, False
    for m in ANSI_RE.finditer(text):
        for ch in text[pos:m.start()]:
            cw = char_width(ch)
            if vis + cw > limit:
                done = True
                break
            out.append(ch)
            vis += cw
        if done:
            break
        out.append(m.group(0))
        pos = m.end()
    if not done:
        for ch in text[pos:]:
            cw = char_width(ch)
            if vis + cw > limit:
                break
            out.append(ch)
            vis += cw
    return ''.join(out) + (f'{GRAY}..{RESET}' if max_w >= 4 else RESET)


def pad_cell(s: str, width: int, align: str = 'left', bg: str = '') -> str:
    """
    Input:
      - Parameters:
          * s (str): Cell text (may contain ANSI SGR codes).
          * width (int): Exact target cell width in terminal columns.
          * align (str): Alignment mode ('left', 'right', or 'center').
          * bg (str): Optional row-highlight background escape (BG_SEL) kept
            continuous across embedded RESET codes.
      - External Sources:
          * Module constant RESET.

    Objective:
      Truncate s if wider than width, re-inject bg after any internal RESET so
      full-row selection bars never show background gaps, and pad with spaces
      to achieve an exact visible cell width of width.

    Output:
      - Return (str): Exact-width padded ANSI cell string.
      - Side Effects: None (pure function).

    Example Output:
      "  12.4GB"
    """
    if vis_len(s) > width:
        s = truncate_ansi(s, width)
    pad = max(0, width - vis_len(s))
    if bg:
        s = s.replace(RESET, RESET + bg)
    if align == 'right':
        return f'{bg}{" " * pad}{s}{RESET if bg else ""}'
    if align == 'center':
        lp = pad // 2
        return f'{bg}{" " * lp}{s}{" " * (pad - lp)}{RESET if bg else ""}'
    return f'{bg}{s}{" " * pad}{RESET if bg else ""}'


def ncrush_braille(t: Optional[float] = None, animated: bool = True, truecolor: Optional[bool] = None) -> str:
    """
    Input:
      - Parameters:
          * t (float | None): Optional monotonic timestamp override in seconds.
          * animated (bool): True for border-toned 8 fps Braille heartbeat
            ('⠋'..'⠏') in interactive mode; False for dim static '⠋' in static
            or piped mode.
          * truecolor (bool | None): Optional override for 24-bit vs 256-color
            grayscale output (auto-detected via supports_truecolor() if None).
      - External Sources:
          * Monotonic clock time.monotonic() and module globals DARK_GRAY,
            SPINNER_FRAMES, SIG_LO, SIG_HI, RESET.

    Objective:
      Render the root ncrush bottom-left Braille border heartbeat ('╰─⠋─...')
      bounded within border-line luminance (SIG_LO..SIG_HI) using 24-bit RGB
      or automatic 256-color grayscale fallback on Terminal.app.

    Output:
      - Return (str): Single visible-cell ANSI-styled Braille glyph.
      - Side Effects: None (pure function of time and theme globals).

    Example Output:
      "\x1b[38;5;238m⠋\x1b[0m"
    """
    if not animated:
        return f'{DARK_GRAY}{SPINNER_FRAMES[0]}{RESET}'
    now = time.monotonic() if t is None else t
    glyph = SPINNER_FRAMES[int(now * 8.0) % len(SPINNER_FRAMES)]
    s = math.sin(-now * 3.0)
    v = max(0, min(255, int(SIG_LO + (SIG_HI - SIG_LO) / (1.0 + math.exp(-5.0 * s)))))
    use_tc = supports_truecolor() if truecolor is None else truecolor
    if use_tc:
        return f'\033[38;2;{v};{v};{v}m{glyph}{RESET}'
    idx = 232 + max(0, min(23, int(round((v - 8) / 10.0))))
    return f'\033[38;5;{idx}m{glyph}{RESET}'


def ncrush_sig(t: Optional[float] = None, animated: bool = True, truecolor: Optional[bool] = None) -> str:
    """
    Input:
      - Parameters:
          * t (float | None): Optional phase angle override (defaults to
            -time.monotonic() * 3.0 matching the ~2.1s nhex.c cycle).
          * animated (bool): True for border-toned breathing ⬡/⬢ pulse in
            interactive mode; False for dim static ⬡ in non-interactive mode.
          * truecolor (bool | None): Optional override for 24-bit vs 256-color
            grayscale output (auto-detected via supports_truecolor() if None).
      - External Sources:
          * Monotonic clock time.monotonic() and module globals DARK_GRAY,
            SIG_LO, SIG_HI, RESET.

    Objective:
      Render the signature ncrush bottom-right ⬡/⬢ marker constrained strictly
      within border-line luminance bounds (SIG_LO..SIG_HI) using a sigmoid
      pulse curve, falling back automatically to the 256-color grayscale cube
      (232..255) on macOS Terminal.app and 256-color-only TTYs.

    Output:
      - Return (str): Single visible-cell ANSI-styled ⬡ or ⬢ glyph.
      - Side Effects: None (pure function of time and theme globals).

    Example Output:
      "\x1b[38;5;238m⬡\x1b[0m"
    """
    if not animated:
        return f'{DARK_GRAY}⬡{RESET}'
    if t is None:
        t = -time.monotonic() * 3.0
    s = math.sin(t)
    v = max(0, min(255, int(SIG_LO + (SIG_HI - SIG_LO) / (1.0 + math.exp(-5.0 * s)))))
    glyph = '⬢' if s > 0 else '⬡'
    use_tc = supports_truecolor() if truecolor is None else truecolor
    if use_tc:
        return f'\033[38;2;{v};{v};{v}m{glyph}{RESET}'
    idx = 232 + max(0, min(23, int(round((v - 8) / 10.0))))
    return f'\033[38;5;{idx}m{glyph}{RESET}'


def render_junction_line(
    top_widths: list,
    bot_widths: list,
    left_ch: str,
    right_ch: str,
    fill_ch: str = '─',
    col: Optional[str] = None,
    indent: str = '  ',
    sig: bool = False,
    sig_animated: bool = False,
) -> str:
    """
    Input:
      - Parameters:
          * top_widths (list[int]): Column widths of the row above (yields ┴).
          * bot_widths (list[int]): Column widths of the row below (yields ┬).
          * left_ch (str): Left border glyph (e.g., '╭', '├', '╰').
          * right_ch (str): Right border glyph (e.g., '╮', '┤', '╯').
          * fill_ch (str): Horizontal fill glyph (default '─').
          * col (str | None): Border color ANSI escape (defaults to runtime
            DARK_GRAY).
          * indent (str): Leading indentation spaces (default '  ').
          * sig (bool): Embed the bottom-right ncrush ⬡/⬢ signature at [-2].
          * sig_animated (bool): Animate the embedded signature when True.
      - External Sources:
          * Module theme globals DARK_GRAY, RESET, WIDE_AMBIGUOUS.

    Objective:
      Construct an exact-width horizontal rule or table divider placing ┼, ┴,
      or ┬ junctions precisely where column dividers meet above and below,
      auto-translating to 1-cell ASCII borders when WIDE_AMBIGUOUS is active.

    Output:
      - Return (str): Exact-width ANSI-styled horizontal box border line.
      - Side Effects: None (pure function).

    Example Output:
      "  ╰──────────────────────────────────────────────────────────────────────────⬡─╯"
    """
    if col is None:
        col = DARK_GRAY
    if WIDE_AMBIGUOUS:
        left_ch = left_ch.translate(_ASCII_BOX_MAP)
        right_ch = right_ch.translate(_ASCII_BOX_MAP)
        fill_ch = fill_ch.translate(_ASCII_BOX_MAP)
    top_cuts, pos = set(), 0
    for w in top_widths[:-1]:
        pos += w + 2
        top_cuts.add(pos)
        pos += 1
    bot_cuts, pos = set(), 0
    for w in bot_widths[:-1]:
        pos += w + 2
        bot_cuts.add(pos)
        pos += 1

    ref = top_widths if top_widths else bot_widths
    total_inner = sum(ref) + 2 * len(ref) + max(0, len(ref) - 1)
    ch_cr, ch_up, ch_dn = ('+', '+', '+') if WIDE_AMBIGUOUS else ('┼', '┴', '┬')
    chars = []
    for i in range(total_inner):
        in_t, in_b = i in top_cuts, i in bot_cuts
        chars.append(ch_cr if (in_t and in_b) else ch_up if in_t else ch_dn if in_b else fill_ch)

    if sig and len(chars) >= 6 and chars[1] == fill_ch and chars[-2] == fill_ch:
        body = (
            f'{chars[0]}{RESET}{ncrush_braille(animated=sig_animated)}{col}'
            f'{"".join(chars[2:-2])}{RESET}{ncrush_sig(animated=sig_animated)}{col}{chars[-1]}'
        )
    elif sig and len(chars) >= 3 and chars[-2] == fill_ch:
        body = f'{"".join(chars[:-2])}{RESET}{ncrush_sig(animated=sig_animated)}{col}{chars[-1]}'
    else:
        body = ''.join(chars)
    return f'{indent}{col}{left_ch}{body}{right_ch}{RESET}'


def render_full_span_row(text: str, total_inner_w: int, col: Optional[str] = None, indent: str = '  ', bg: str = '') -> str:
    """
    Input:
      - Parameters:
          * text (str): Content rendered across the full inner width of a box.
          * total_inner_w (int): Exact inner width between left and right
            outer border glyphs.
          * col (str | None): Border color ANSI escape (defaults to DARK_GRAY).
          * indent (str): Leading indentation spaces (default '  ').
          * bg (str): Optional row-highlight background escape (BG_SEL).
      - External Sources:
          * Module theme globals DARK_GRAY, RESET, WIDE_AMBIGUOUS.

    Objective:
      Render a single full-width boxed row padded to exact interior width
      (total_inner_w - 2 plus 1-space inner margins) so banners, anchored
      action bars, preview strips, and L1/L2 focus rows align flush with every
      grid border.

    Output:
      - Return (str): Exact-width ANSI-styled full-span box row.
      - Side Effects: None (pure function).

    Example Output:
      "  │ NNUVA — /mnt/media · 42 files · 312.4GB                                   │"
    """
    if col is None:
        col = DARK_GRAY
    vbar = '|' if WIDE_AMBIGUOUS else '│'
    padded = pad_cell(text, max(0, total_inner_w - 2), 'left', bg=bg)
    return f'{indent}{col}{vbar}{RESET}{bg} {padded} {RESET if bg else ""}{col}{vbar}{RESET}'


def render_grid_row(
    cells: list,
    widths: list,
    aligns: Optional[list] = None,
    col: Optional[str] = None,
    indent: str = '  ',
    selected: bool = False,
) -> str:
    """
    Input:
      - Parameters:
          * cells (list[str]): Ordered cell strings for each table column.
          * widths (list[int]): Target visible widths for each column.
          * aligns (list[str] | None): Per-column alignment ('left'/'right'/
            'center'; defaults to all 'left').
          * col (str | None): Border/divider ANSI color (defaults to DARK_GRAY).
          * indent (str): Leading indentation spaces (default '  ').
          * selected (bool): When True, highlights the entire row with BG_SEL.
      - External Sources:
          * Module theme globals DARK_GRAY, BG_SEL, RESET, WIDE_AMBIGUOUS.

    Objective:
      Format a multi-column rounded-box table row with exact cell padding and
      continuous BG_SEL highlight across internal column dividers when
      selected.

    Output:
      - Return (str): Exact-width ANSI-styled multi-column table row.
      - Side Effects: None (pure function).

    Example Output:
      "  │ ▸ Planet.Earth/ (25)       │  0.3TB │ 21h 41m │ 4K    │ HEVC  │ HDR10     │ ⬢⬢⬢ Acceptable │"
    """
    if col is None:
        col = DARK_GRAY
    vbar = '|' if WIDE_AMBIGUOUS else '│'
    aligns = aligns or ['left'] * len(cells)
    bg = BG_SEL if selected else ''
    sep = f'{RESET}{bg}{col}{vbar}{RESET}{bg}' if selected else f'{col}{vbar}{RESET}'
    inner = sep.join(f'{bg} {pad_cell(c, w, al, bg=bg)} {RESET if bg else ""}' for c, w, al in zip(cells, widths, aligns))
    return f'{indent}{col}{vbar}{RESET}{inner}{col}{vbar}{RESET}'


def find_ncrush_marker(visible_lines: list) -> Optional[tuple]:
    """
    Input:
      - Parameters:
          * visible_lines (list[str]): Currently rendered screen rows in top-
            to-bottom order.
      - External Sources: None (uses ANSI_RE and char_width()).

    Objective:
      Locate the 1-based terminal (row, col) coordinates of the bottom-most
      visible ncrush box border signature ('─⬡─╯', '─⬢─╯', '-⬡-+', or '-⬢-+')
      so read_key_pulsed() pulses only that single border cell in place and
      never matches NQI hexagon glyphs inside table rows or the footer legend.

    Output:
      - Return (tuple[int, int] | None): 1-based (row, col) position, or None
        if the box bottom border is scrolled out of the current viewport.
      - Side Effects: None (pure function).

    Example Output:
      (24, 98)
    """
    for r_idx in range(len(visible_lines) - 1, -1, -1):
        plain = ANSI_RE.sub('', visible_lines[r_idx]).rstrip()
        for suffix in ('─⬡─╯', '─⬢─╯', '-⬡-+', '-⬢-+'):
            if plain.endswith(suffix):
                pos = len(plain) - 3
                return (r_idx + 1, sum(char_width(c) for c in plain[:pos]) + 1)
    return None


def find_ncrush_braille(visible_lines: list) -> Optional[tuple]:
    """
    Input:
      - Parameters:
          * visible_lines (list[str]): Currently rendered screen rows in top-
            to-bottom order.
      - External Sources: None (uses ANSI_RE, SPINNER_FRAMES, char_width()).

    Objective:
      Locate the 1-based terminal (row, col) coordinates of the bottom-left
      root Braille border glyph ('╰─⠋─...' or '+-⠋-...') so read_key_pulsed()
      animates only that exact border cell and never matches body/footer text.

    Output:
      - Return (tuple[int, int] | None): 1-based (row, col) position, or None
        if the box bottom border is scrolled out of the current viewport.
      - Side Effects: None (pure function).

    Example Output:
      (24, 5)
    """
    for r_idx in range(len(visible_lines) - 1, -1, -1):
        plain = ANSI_RE.sub('', visible_lines[r_idx])
        stripped = plain.lstrip(' ')
        lead = len(plain) - len(stripped)
        if len(stripped) >= 4 and stripped[2] in SPINNER_FRAMES:
            if (stripped.startswith('╰─') and stripped[3] == '─') or (stripped.startswith('+-') and stripped[3] == '-'):
                pos = lead + 2
                return (r_idx + 1, sum(char_width(c) for c in plain[:pos]) + 1)
    return None


def recenter_scroll(sel_line: int, total_lines: int, avail_h: int, cycle_step: int = 0) -> int:
    """
    Input:
      - Parameters:
          * sel_line (int): 0-based line index of the selected row inside the
            rendered body buffer.
          * total_lines (int): Total line count of the rendered body buffer.
          * avail_h (int): Available visible body rows in the terminal.
          * cycle_step (int): Consecutive Ctrl+L tap counter (0=center,
            1=top, 2=bottom, modulo 3).
      - External Sources: None.

    Objective:
      Compute the new scroll_top offset for Emacs-style Ctrl+L
      recenter-top-bottom positioning, clamping strictly within valid viewport
      bounds [0, max(0, total_lines - avail_h)].

    Output:
      - Return (int): Clamped 0-based scroll_top row offset.
      - Side Effects: None (pure function).

    Example Output:
      12
    """
    max_top = max(0, total_lines - avail_h)
    mode = cycle_step % 3
    if mode == 0:
        target = sel_line - (avail_h // 2)
    elif mode == 1:
        target = sel_line - 2
    else:
        target = sel_line - avail_h + 3
    return max(0, min(max_top, target))


def _parse_key_from_fd(fd: int) -> str:
    """
    Input:
      - Parameters:
          * fd (int): Open raw-mode stdin file descriptor ready for reading.
      - External Sources:
          * Raw byte reads from fd via os.read() and select.select().

    Objective:
      Decode a single keystroke, Unix/Emacs control key, Meta/Alt combo, or
      ANSI CSI/SS3 escape sequence (arrows, Home/End, PgUp/PgDn, Alt+V, Esc,
      Enter, Space, Backspace, Ctrl+B/C/D/F/L/N/P/U/V, or printable UTF-8
      character) from raw terminal input.

    Output:
      - Return (str): Canonical key token ('UP', 'DOWN', 'LEFT', 'RIGHT',
        'HOME', 'END', 'PGUP', 'PGDN', 'ALT_V', 'ESC', 'ENTER', 'SPACE',
        'BACKSPACE', 'CTRL_B', 'CTRL_C', 'CTRL_D', 'CTRL_F', 'CTRL_L',
        'CTRL_N', 'CTRL_P', 'CTRL_U', 'CTRL_V', or single character string).
      - Side Effects: Consumes 1 to 4 bytes from fd.

    Example Output:
      "CTRL_L"
    """
    ch = os.read(fd, 1).decode('utf-8', errors='ignore')
    if ch == '\x1b':
        if select.select([fd], [], [], 0.04)[0]:
            ch2 = os.read(fd, 1).decode('utf-8', errors='ignore')
            if ch2 in ('v', 'V'):
                return 'ALT_V'
            if ch2 in ('[', 'O') and select.select([fd], [], [], 0.04)[0]:
                ch3 = os.read(fd, 1).decode('utf-8', errors='ignore')
                if ch3 == 'A': return 'UP'
                if ch3 == 'B': return 'DOWN'
                if ch3 == 'C': return 'RIGHT'
                if ch3 == 'D': return 'LEFT'
                if ch3 == 'H': return 'HOME'
                if ch3 == 'F': return 'END'
                if ch3 in ('1', '4', '5', '6', '7', '8'):
                    if select.select([fd], [], [], 0.02)[0]:
                        os.read(fd, 1)
                    if ch3 in ('1', '7'): return 'HOME'
                    if ch3 in ('4', '8'): return 'END'
                    return 'PGUP' if ch3 == '5' else 'PGDN'
        return 'ESC'
    if ch in ('\r', '\n'): return 'ENTER'
    if ch == ' ': return 'SPACE'
    if ch in ('\x7f', '\x08'): return 'BACKSPACE'
    if ch == '\x02': return 'CTRL_B'
    if ch == '\x03': return 'CTRL_C'
    if ch == '\x04': return 'CTRL_D'
    if ch == '\x06': return 'CTRL_F'
    if ch == '\x0c': return 'CTRL_L'
    if ch == '\x0e': return 'CTRL_N'
    if ch == '\x10': return 'CTRL_P'
    if ch == '\x15': return 'CTRL_U'
    if ch == '\x16': return 'CTRL_V'
    return ch


def read_key_pulsed(
    timeout: float = 0.5,
    marker_pos: Optional[tuple] = None,
    term_size: Optional[tuple] = None,
    braille_pos: Optional[tuple] = None,
) -> Optional[str]:
    """
    Input:
      - Parameters:
          * timeout (float): Maximum seconds to poll before returning None.
          * marker_pos (tuple[int, int] | None): Optional 1-based (row, col)
            of the bottom-right ncrush ⬡/⬢ signature to animate in place.
          * term_size (tuple[int, int] | None): Previous terminal dimensions
            used to detect resize events immediately.
          * braille_pos (tuple[int, int] | None): Optional 1-based (row, col)
            of the bottom-left ncrush Braille heartbeat cell to animate.
      - External Sources:
          * sys.stdin, sys.stdout, shutil.get_terminal_size(), time.monotonic().

    Objective:
      Wait for user keyboard input in 60ms slices (~16.6 fps) while pulsing
      both the bottom-left Braille cell and bottom-right ⬡/⬢ cell in one
      atomic CSI cursor-jump write without flickering or background threads.

    Output:
      - Return (str | None): Decoded key token, 'RESIZE' on terminal size
        change, or None when timeout expires.
      - Side Effects: Writes 1-cell cursor-jump ANSI updates to sys.stdout;
        reads from sys.stdin when input arrives.

    Example Output:
      "ENTER"
    """
    fd = sys.stdin.fileno()
    deadline = time.monotonic() + timeout
    tick = 0.06
    while True:
        rem = deadline - time.monotonic()
        if rem <= 0:
            return None
        rlist, _, _ = select.select([fd], [], [], min(tick, rem))
        if rlist:
            return _parse_key_from_fd(fd)
        if term_size is not None and shutil.get_terminal_size(term_size) != term_size:
            return 'RESIZE'
        pulse_buf = []
        if braille_pos is not None:
            br, bc = braille_pos
            pulse_buf.append(f'\033[{br};{bc}H{ncrush_braille(animated=True)}')
        if marker_pos is not None:
            r, c = marker_pos
            pulse_buf.append(f'\033[{r};{c}H{ncrush_sig(animated=True)}')
        if pulse_buf:
            sys.stdout.write(''.join(pulse_buf))
            sys.stdout.flush()


def run_with_spinner(
    label: str,
    fn,
    *args,
    color: Optional[str] = None,
    clear_screen: bool = False,
    enabled: bool = True,
    progress: bool = False,
    **kwargs,
):
    """
    Input:
      - Parameters:
          * label (str): Short action label shown next to the Braille spinner.
          * fn (callable): Blocking task executed in a daemon worker thread.
          * *args: Positional arguments forwarded to fn.
          * color (str | None): Spinner and bar ANSI color (defaults to CYAN).
          * clear_screen (bool): True when running inside the interactive alt
            screen buffer; False for single-line inline TTY progress.
          * enabled (bool): Disable spinner output explicitly when False.
          * progress (bool): When True, inject on_progress(pct, detail, done,
            total) and cancel_event (threading.Event) callbacks into fn kwargs
            for live percentage/phase updates and instant Ctrl+C cancellation.
          * **kwargs: Keyword arguments forwarded to fn.
      - External Sources:
          * sys.stdout TTY status and shutil.get_terminal_size().

    Objective:
      Execute a blocking scan or probe task while rendering a smooth 10-frame
      Braille spinner (⠋..⠏) with optional 10-cell progress bar, percentage,
      and active phase label on interactive TTYs. Emit zero spinner bytes when
      stdout is piped or enabled is False, signal cancel_event immediately on
      KeyboardInterrupt so background traversal stops cleanly, and re-raise any
      worker exception faithfully after restoring cursor visibility.

    Output:
      - Return (Any): Exact return value produced by fn(*args, **kwargs).
      - Side Effects: Spawns a daemon thread and writes/clears live spinner
        lines on sys.stdout when running on a TTY.

    Example Output:
      {'root_label': '/mnt/media', 'files': [...], 'scanned_at': '22:15:04'}
    """
    # Step 1: Bypass animation cleanly when disabled or stdout is non-TTY
    if not enabled or not sys.stdout.isatty():
        return fn(*args, **kwargs)
    if color is None:
        color = CYAN

    # Step 2: Launch worker thread with thread-safe progress and cancellation bridges
    state = {'pct': None, 'detail': ''}
    state_lock = threading.Lock()
    result, err = [None], [None]
    finished = threading.Event()
    cancel_event = threading.Event()

    def _report(pct=None, detail=None, done=None, total=None):
        """Input: progress metrics -> Objective: thread-safely update spinner state -> Output: None."""
        with state_lock:
            if done is not None and total:
                pct = int(round((done / total) * 100))
            if pct is not None:
                state['pct'] = max(0, min(100, int(pct)))
            if detail is not None:
                state['detail'] = str(detail)

    call_kwargs = dict(kwargs)
    if progress:
        call_kwargs['on_progress'] = _report
        call_kwargs['cancel_event'] = cancel_event

    def _worker():
        """Input: closure fn/args -> Objective: execute task and capture return or exception -> Output: None."""
        try:
            result[0] = fn(*args, **call_kwargs)
        except BaseException as exc:
            # Fail-closed propagation: capture any exception (including KeyboardInterrupt) and re-raise on main thread after TTY cleanup.
            err[0] = exc
        finally:
            finished.set()

    t = threading.Thread(target=_worker, daemon=True)
    t.start()

    # Step 3: Animate 10-frame Braille spinner + percentage bar until worker finishes
    if clear_screen:
        sys.stdout.write('\033[H\033[J')
    else:
        sys.stdout.write('\033[?25l')

    idx = 0
    try:
        while True:
            frame = SPINNER_FRAMES[idx % len(SPINNER_FRAMES)]
            with state_lock:
                cur_pct = state['pct']
                cur_detail = state['detail']
            cols = shutil.get_terminal_size((80, 24)).columns
            bar_part = ''
            if cur_pct is not None:
                if cols >= 72:
                    filled = int(round((cur_pct / 100.0) * 10))
                    bf, be = ('#', '-') if WIDE_AMBIGUOUS else ('█', '░')
                    bar_part = f'  {color}{bf * filled}{DARK_GRAY}{be * (10 - filled)}{RESET} {WHITE}{cur_pct:3d}%{RESET}'
                else:
                    bar_part = f'  {WHITE}{cur_pct:3d}%{RESET}'
            dot = '.' if WIDE_AMBIGUOUS else '·'
            detail_part = f'  {GRAY}{dot} {cur_detail}{RESET}' if cur_detail else ''
            if clear_screen:
                raw_line = f'  {color}{BOLD}{frame} {label}{RESET}{bar_part}{detail_part}'
                sys.stdout.write(f'\033[2;1H\033[2K{truncate_ansi(raw_line, max(20, cols - 1))}')
            else:
                raw_line = f'  {color}{BOLD}{frame}{RESET} {label}{bar_part}{detail_part}'
                sys.stdout.write(f'\r\033[2K{truncate_ansi(raw_line, max(20, cols - 1))}')
            sys.stdout.flush()
            if finished.wait(0.08):
                break
            idx += 1
    except BaseException:
        # Signal immediate cancellation to background worker on KeyboardInterrupt or signal before restoring TTY.
        cancel_event.set()
        raise
    finally:
        if not clear_screen:
            sys.stdout.write('\033[2K\r\033[?25h')
            sys.stdout.flush()

    # Step 4: Re-raise any worker failure or return computed result
    if err[0] is not None:
        raise err[0]
    return result[0]

# ==============================================================================
# HOMEBASE & CACHING
# ==============================================================================

class HomebaseManager:
    """Manages ~/.nnuva/homebase.json instance identity metadata and system info output."""

    def __init__(self):
        """
        Input:
          - Parameters:
              * self: Uninitialized HomebaseManager instance.
          - External Sources:
              * User home directory via Path.home().
              * Optional existing ~/.nnuva/homebase.json loaded via load().

        Objective:
          Configure the ~/.nnuva homebase directory and JSON path, initialize
          an empty metadata dictionary, and immediately attempt a read-only
          load of any existing homebase.json file.

        Output:
          - Return (None): Populates self.dir, self.filepath, and self.data.
          - Side Effects: Read-only access to ~/.nnuva/homebase.json if present.

        Example Output:
          # HomebaseManager().filepath -> PosixPath('/home/hu5h/.nnuva/homebase.json')
        """
        self.dir = Path.home() / '.nnuva'
        self.filepath = self.dir / 'homebase.json'
        self.data = {}
        self.load()

    def load(self):
        """
        Input:
          - Parameters:
              * self: HomebaseManager instance.
          - External Sources:
              * Local file ~/.nnuva/homebase.json (if it exists).

        Objective:
          Read and deserialize homebase.json into self.data. If the file is
          absent, unreadable, or malformed JSON, silently keep self.data as
          an empty dictionary so standalone CLI execution never fails.

        Output:
          - Return (None): Updates self.data in place.
          - Side Effects: Read-only open/read of ~/.nnuva/homebase.json.

        Example Output:
          # self.data == {"instance_id": "NNUVA-AABBCCDDEEFF-11223344", ...}
        """
        if self.filepath.exists():
            try:
                with open(self.filepath, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
            except Exception:
                # Fail-open on corrupt or unreadable homebase.json: continue in standalone mode with empty metadata.
                pass

    def initialize(self):
        """
        Input:
          - Parameters:
              * self: HomebaseManager instance.
          - External Sources:
              * Existing ~/.nnuva/homebase.json (checked to avoid overwriting).
              * System time and host node via uuid.uuid1() and datetime.now().
              * Module constant VERSION.

        Objective:
          Idempotently create and persist a unique NNUVA instance identity
          record (instance_id, installed_at, version_at_install) to
          ~/.nnuva/homebase.json during installation. Preserve any valid
          existing record instead of regenerating the instance_id.

        Output:
          - Return (None): Updates self.data and writes homebase.json.
          - Side Effects:
              * Creates ~/.nnuva directory if missing.
              * Writes ~/.nnuva/homebase.json on first installation.

        Example Output:
          # ~/.nnuva/homebase.json written with {"instance_id": "NNUVA-...", "version_at_install": "6.1.0"}
        """
        if self.filepath.exists() and not self.data:
            self.load()
            if self.data: return
        raw_uuid = uuid.uuid1()
        self.data = {
            "instance_id": f"NNUVA-{raw_uuid.hex[-12:].upper()}-{raw_uuid.hex[:8].upper()}",
            "installed_at": datetime.datetime.now().isoformat(),
            "version_at_install": VERSION
        }
        
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=4)
        except Exception:
            # Fail-open on read-only filesystem: keep generated identity in memory without crashing installation.
            pass

    def display_info(self, cache_filepath: Path, exe_path: str, cached_files_count: int):
        """
        Input:
          - Parameters:
              * self: HomebaseManager instance.
              * cache_filepath (Path): Path to ~/.nnuva/ffprobe_cache.json.
              * exe_path (str): Resolved path of the running nnuva script.
              * cached_files_count (int): Number of entries currently loaded
                in the ffprobe cache.
          - External Sources:
              * Filesystem stat() on cache_filepath (if it exists).
              * Module constant VERSION and self.data metadata.

        Objective:
          Render the formatted 'NNUVA SYSTEM INFO' diagnostic summary block
          for the -i/--info flag, displaying version, binary location,
          instance ID, install date, database directory, cache byte size, and
          cached entry count.

        Output:
          - Return (None): Prints formatted lines directly to stdout.
          - Side Effects: Read-only stat() on cache_filepath; writes to stdout.

        Example Output:
          # ⬢ NNUVA SYSTEM INFO ⬢
          # ----------------------------------------
          #  Version:       v6.1.0
          #  Binary:        /home/hu5h/.local/bin/nnuva
          #  Instance ID:   NNUVA-AABBCCDDEEFF-11223344
          #  Installed:     2026-10-23
          #  Database Path: /home/hu5h/.nnuva
          #  Cache Size:    14.3MB
          #  Cached Files:  1842
          # ----------------------------------------
        """
        cache_size = format_size(cache_filepath.stat().st_size) if cache_filepath.exists() else "0B"
        tcols = shutil.get_terminal_size((84, 24)).columns
        inner_w = max(62, min(88, tcols - 6))
        lines = [
            render_junction_line([], [inner_w - 2], '╭', '╮', '─', DARK_GRAY, '  '),
            render_full_span_row(f'{CYAN}{BOLD}NNUVA SYSTEM INFO{RESET}  {GRAY}— v{VERSION} (ncrush v1.5.0){RESET}', inner_w, DARK_GRAY, '  '),
            render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, '  '),
            render_full_span_row(f'  {GRAY}Version:      {RESET}{WHITE}v{VERSION}{RESET}', inner_w, DARK_GRAY, '  '),
            render_full_span_row(f'  {GRAY}Binary:       {RESET}{WHITE}{exe_path}{RESET}', inner_w, DARK_GRAY, '  '),
            render_full_span_row(f'  {GRAY}Instance ID:  {RESET}{WHITE}{self.data.get("instance_id", "STANDALONE")}{RESET}', inner_w, DARK_GRAY, '  '),
            render_full_span_row(f'  {GRAY}Installed:    {RESET}{WHITE}{self.data.get("installed_at", "STANDALONE")[:10]}{RESET}', inner_w, DARK_GRAY, '  '),
            render_full_span_row(f'  {GRAY}Database Dir: {RESET}{WHITE}{self.dir.absolute()}{RESET}', inner_w, DARK_GRAY, '  '),
            render_full_span_row(f'  {GRAY}Cache Size:   {RESET}{WHITE}{cache_size}{RESET}', inner_w, DARK_GRAY, '  '),
            render_full_span_row(f'  {GRAY}Cached Files: {RESET}{WHITE}{cached_files_count:,}{RESET}', inner_w, DARK_GRAY, '  '),
            render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, '  ', sig=True, sig_animated=False),
        ]
        print('\n' + '\n'.join(lines) + '\n')
        
    
class CacheManager:
    """Thread-safe JSON cache for raw ffprobe payloads keyed by version, path, size, and mtime."""

    def __init__(self, enabled: bool = True):
        """
        Input:
          - Parameters:
              * self: Uninitialized CacheManager instance.
              * enabled (bool): Whether disk persistence is allowed on save()
                (default True; toggled by main() based on install/CLI flags).
          - External Sources:
              * User home directory via Path.home().

        Objective:
          Initialize the thread lock, dirty/session counters, and cache file
          location without performing blocking multi-megabyte JSON reads at
          module import time. Disk loading is deferred lazily to
          ensure_loaded() when cache access is actually needed.

        Output:
          - Return (None): Initializes CacheManager state in place.
          - Side Effects: None (lazy disk load deferred to ensure_loaded()).

        Example Output:
          # CacheManager(enabled=False).filepath -> PosixPath('/home/hu5h/.nnuva/ffprobe_cache.json')
        """
        self.dir = Path.home() / '.nnuva'
        self.filepath = self.dir / 'ffprobe_cache.json'
        self.data = {}
        self.lock = threading.Lock()
        self.is_dirty = False
        self.additions_this_session = 0
        self.enabled = enabled
        self._loaded = False

    def ensure_loaded(self):
        """
        Input:
          - Parameters:
              * self: CacheManager instance.
          - External Sources:
              * Local ~/.nnuva/ffprobe_cache.json via load() on first call.

        Objective:
          Thread-safely load ffprobe_cache.json once on first access using a
          double-checked lock so CLI startup (--version, --help, spinner launch)
          never stalls before the UI renders.

        Output:
          - Return (None): Guarantees self._loaded is True and self.data is
            populated.
          - Side Effects: Invokes self.load() on the first call only.

        Example Output:
          # global_cache.ensure_loaded() -> None
        """
        if self._loaded:
            return
        with self.lock:
            if not self._loaded:
                self.load()

    def load(self):
        """
        Input:
          - Parameters:
              * self: CacheManager instance.
          - External Sources:
              * Deprecated ~/.nnuva/ffprobe_cache.enc (unlinked if present).
              * Local ~/.nnuva/ffprobe_cache.json (read if present).
              * Module constant CACHE_VERSION.

        Objective:
          Remove any deprecated encrypted cache file from older NNUVA
          releases, load ffprobe_cache.json, and retain only entries matching
          the current v{CACHE_VERSION}_ key prefix. Mark is_dirty=True if
          stale-version keys were dropped, or reset to {} if JSON is corrupt.

        Output:
          - Return (None): Populates self.data, self._loaded, and self.is_dirty
            in place.
          - Side Effects:
              * Unlinks ~/.nnuva/ffprobe_cache.enc if present.
              * Reads ~/.nnuva/ffprobe_cache.json if present.

        Example Output:
          # len(self.data) == 1842
        """
        legacy_enc = self.dir / 'ffprobe_cache.enc'
        if legacy_enc.exists():
            try:
                legacy_enc.unlink()
            except Exception:
                # Fail-open on legacy cache cleanup: inability to delete old .enc file must not block scanning.
                pass

        if self.filepath.exists():
            try:
                with open(self.filepath, 'r', encoding='utf-8') as f:
                    raw_data = json.load(f)
                prefix = f"v{CACHE_VERSION}_"
                self.data = {k: v for k, v in raw_data.items() if k.startswith(prefix)}
                if len(self.data) < len(raw_data):
                    self.is_dirty = True
            except Exception:
                # Fail-open on corrupt or unreadable cache JSON: discard broken cache and re-probe cleanly.
                self.data = {}
        self._loaded = True

    def get(self, key):
        """
        Input:
          - Parameters:
              * self: CacheManager instance.
              * key (str): Composite cache key formatted as
                v{CACHE_VERSION}_{abs_path}_{size_bytes}_{mtime}.
          - External Sources: Local cache JSON lazily loaded via ensure_loaded().

        Objective:
          Look up a previously cached raw ffprobe JSON payload by its
          composite key, returning None on a cache miss.

        Output:
          - Return (dict | None): Cached raw ffprobe dictionary, or None if
            key is not present.
          - Side Effects: Triggers lazy cache load on first call.

        Example Output:
          {"format": {"duration": "7200.5", "bit_rate": "12500000"}, "streams": [...]}
        """
        self.ensure_loaded()
        return self.data.get(key)

    def set(self, key, val):
        """
        Input:
          - Parameters:
              * self: CacheManager instance.
              * key (str): Composite cache key for the probed media file.
              * val (dict): Raw JSON dictionary returned by ffprobe.
          - External Sources: Local cache JSON lazily loaded via ensure_loaded().

        Objective:
          Thread-safely store a raw ffprobe payload in self.data, increment
          additions_this_session when the key is new, and mark is_dirty=True
          when disk caching is enabled.

        Output:
          - Return (None): Mutates self.data, additions_this_session, and
            is_dirty in place.
          - Side Effects: Acquires self.lock; mutates in-memory cache state.

        Example Output:
          # global_cache.additions_this_session incremented by 1
        """
        self.ensure_loaded()
        with self.lock:
            if key not in self.data:
                self.additions_this_session += 1
            self.data[key] = val
            if self.enabled:
                self.is_dirty = True

    def save(self, force: bool = False):
        """
        Input:
          - Parameters:
              * self: CacheManager instance.
              * force (bool): When True, flush dirty entries even if
                self.enabled is False (used by explicit --prune runs).
          - External Sources:
              * Local filesystem path ~/.nnuva/ffprobe_cache.json and a sibling
                temporary file for atomic POSIX replacement.

        Objective:
          Atomically persist self.data to ~/.nnuva/ffprobe_cache.json as
          compact JSON when caching is enabled (or forced) and self.is_dirty
          is True. Write to a sibling temporary file and os.replace() so a
          mid-write Ctrl+C or crash can never truncate or corrupt the cache.

        Output:
          - Return (None): Writes compact JSON atomically to disk or prints a
            non-fatal warning on write failure.
          - Side Effects:
              * Creates ~/.nnuva directory if absent.
              * Writes temp file and atomically replaces ffprobe_cache.json.

        Example Output:
          # Atomically replaces /home/hu5h/.nnuva/ffprobe_cache.json with compact JSON
        """
        if not self.enabled and not force:
            return
        if not self.is_dirty:
            return
        tmp_path = self.dir / f'.ffprobe_cache.{os.getpid()}.{threading.get_ident()}.tmp'
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            with self.lock:
                snapshot = dict(self.data)
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(snapshot, f, separators=(',', ':'))
                f.flush()
            os.replace(tmp_path, self.filepath)
            self.is_dirty = False
        except BaseException as e:
            # Clean up partial temp file on any error or KeyboardInterrupt so ffprobe_cache.json stays intact.
            try:
                if tmp_path.exists():
                    tmp_path.unlink()
            except OSError:
                # Fail-open on temp file cleanup error after aborted write.
                pass
            if isinstance(e, (KeyboardInterrupt, SystemExit)):
                raise
            print(f"{Color.RED}Warning: Could not save cache to {self.filepath} ({e}){Color.RESET}")

    def prune(self) -> int:
        """
        Input:
          - Parameters:
              * self: CacheManager instance.
          - External Sources:
              * Live filesystem existence checks via os.path.exists() for
                every cached media path.
              * Local ~/.nnuva/ffprobe_cache.json rewritten via save(force=True).

        Objective:
          Scan all in-memory cache keys, identify any entries with an old
          cache version prefix, malformed key structure, or a media path that
          no longer exists on disk, remove them under self.lock, and persist
          the cleaned cache immediately.

        Output:
          - Return (int): Count of stale cache entries removed.
          - Side Effects:
              * Mutates self.data and forces an atomic write to
                ffprobe_cache.json when at least one stale entry is removed.

        Example Output:
          14
        """
        self.ensure_loaded()
        prefix = f"v{CACHE_VERSION}_"
        stale_keys = []
        for key in list(self.data.keys()):
            if not key.startswith(prefix):
                stale_keys.append(key)
                continue
            try:
                parts = key[len(prefix):].split('_')
                parts.pop()
                parts.pop()
                file_path_str = '_'.join(parts)
                if not os.path.exists(file_path_str):
                    stale_keys.append(key)
            except Exception:
                # Fail-open by pruning malformed cache keys that cannot be parsed back to a valid path.
                stale_keys.append(key)
        
        if stale_keys:
            with self.lock:
                for k in stale_keys:
                    self.data.pop(k, None)
                self.is_dirty = True
            self.save(force=True)
        return len(stale_keys)

global_homebase = HomebaseManager()
global_cache = CacheManager()

# ==============================================================================
# DISPLAY & STRING UTILITIES
# ==============================================================================

def get_display_width(text: str) -> int:
    """
    Input:
      - Parameters:
          * text (str): Plain or ANSI-styled text string to measure.
      - External Sources: None (uses unicodedata tables and _ANSI_ESCAPE).

    Objective:
      Calculate the visible terminal column width of text by stripping ANSI
      escape sequences, normalizing to NFC, ignoring zero-width combining and
      format characters (Mn, Me, Cf), and counting East Asian Wide/Fullwidth
      glyphs (W, F) as 2 columns and all other characters as 1 column.

    Output:
      - Return (int): Non-negative visible display width in terminal cells.
      - Side Effects: None (pure function).

    Example Output:
      11
    """
    if not text: return 0
    clean = _ANSI_ESCAPE.sub('', str(text))
    text = unicodedata.normalize('NFC', clean)
    return sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in text if unicodedata.category(c) not in ('Mn', 'Me', 'Cf'))

def align_string(text: str, target_width: int, align: str = 'left') -> str:
    """
    Input:
      - Parameters:
          * text (str): Plain or ANSI-styled cell string.
          * target_width (int): Desired visible cell width.
          * align (str): Alignment mode ('left', 'right', or 'center').
      - External Sources: None.

    Objective:
      Pad text with ASCII spaces to target_width using ANSI- and CJK-aware
      visible width measurement via get_display_width(). Never truncates if
      text already exceeds target_width (pad clamps to 0).

    Output:
      - Return (str): Padded string aligned according to align.
      - Side Effects: None (pure function).

    Example Output:
      "  1080p   "
    """
    text_str = str(text)
    pad = max(0, target_width - get_display_width(text_str))
    if align == 'right': return (' ' * pad) + text_str
    elif align == 'center': return (' ' * (pad // 2)) + text_str + (' ' * (pad - pad // 2))
    return text_str + (' ' * pad)

def truncate(string: str, max_width: int) -> str:
    """
    Input:
      - Parameters:
          * string (str): Plain text string (filename or folder path).
          * max_width (int): Maximum allowed terminal column width.
      - External Sources: None.

    Objective:
      Shorten string to at most max_width visible cells using middle
      ellipsis ('...') so both the leading prefix and trailing filename or
      extension remain recognizable, respecting East Asian double-width
      characters. Return NFC-normalized string unchanged if it already fits.

    Output:
      - Return (str): Original string if within max_width, or middle-elided
        string formatted as '<left>...<right>'.
      - Side Effects: None (pure function).

    Example Output:
      "Blade.Runner...2160p.mkv"
    """
    string = unicodedata.normalize('NFC', str(string))
    if get_display_width(string) <= max_width: return string
    keep = (max_width - 3) // 2
    left, left_w = '', 0
    for c in string:
        w = 2 if unicodedata.east_asian_width(c) in 'WF' else 1
        if left_w + w <= keep: left += c; left_w += w
        else: break
    right, right_w = '', 0
    for c in reversed(string):
        w = 2 if unicodedata.east_asian_width(c) in 'WF' else 1
        if right_w + w <= keep: right = c + right; right_w += w
        else: break
    return left + '...' + right

def format_size(size_bytes: int) -> str:
    """
    Input:
      - Parameters:
          * size_bytes (int): Non-negative file or directory size in bytes.
      - External Sources: None.

    Objective:
      Convert a raw byte count into a compact human-readable binary unit
      string (B, KB, MB, GB, TB). Values >= 100 GiB are formatted directly in
      TB with 1 decimal place to keep wide library tables aligned.

    Output:
      - Return (str): Compact formatted size string (e.g., '0B', '4.2GB',
        '1.4TB').
      - Side Effects: None (pure function).

    Example Output:
      "12.4GB"
    """
    if size_bytes == 0: return '0B'
    if size_bytes >= 100 * 1024**3: return f'{size_bytes / (1024**4):.1f}TB'
    size_name = ('B', 'KB', 'MB', 'GB', 'TB')
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    return f'{round(size_bytes / p, 1):g}{size_name[i]}'

def format_duration(seconds: Optional[str]) -> str:
    """
    Input:
      - Parameters:
          * seconds (str | float | None): Duration in seconds from ffprobe
            format metadata (may be None or non-numeric).
      - External Sources: None.

    Objective:
      Format a duration in seconds as H:MM:SS (when >= 1 hour) or MM:SS
      (when under 1 hour), falling back cleanly to 'N/A' when seconds is
      missing or unparseable.

    Output:
      - Return (str): Formatted runtime string or 'N/A'.
      - Side Effects: None (pure function).

    Example Output:
      "2:14:05"
    """
    if not seconds: return 'N/A'
    try:
        m, s = divmod(float(seconds), 60)
        h, m = divmod(m, 60)
        return f'{int(h)}:{int(m):02d}:{int(s):02d}' if h > 0 else f'{int(m):02d}:{int(s):02d}'
    except Exception:
        # Fail-open on malformed ffprobe duration string: render 'N/A' instead of crashing table output.
        return 'N/A'

def style_text(text: str, col_name: str) -> str:
    """
    Input:
      - Parameters:
          * text (str): Raw cell value string.
          * col_name (str): Column identifier (e.g., 'NQI', 'RES', 'VIDEO').
      - External Sources:
          * Module palettes NQI_COLORS, NQI_INDICATORS, and Color constants.

    Objective:
      Apply semantic ANSI color styling to a table cell: render numeric NQI
      scores (0-6) as colored hexagon/star indicators, highlight 1080p in
      yellow, 720p/480p in red, errors/PGS burn-in in bold red, and modern
      high-tier tokens (4K, HEVC, AV1, 10b) in green.

    Output:
      - Return (str): ANSI-styled string or unchanged text if no rule matches.
      - Side Effects: None (pure function).

    Example Output:
      "\x1b[96m✪✪⬡\x1b[0m"
    """
    if not text: return text
    s = text.strip()
    if col_name == 'NQI' and s.isdigit():
        idx = min(6, max(0, int(s)))
        return f'{NQI_COLORS[idx]}{NQI_INDICATORS[idx]}{Color.RESET}'
    if s == '1080p': return f'{Color.YELLOW}{text}{Color.RESET}'
    if s in ('720p', '480p'): return f'{Color.RED}{text}{Color.RESET}'
    if any(x in text for x in ('ERROR', 'CORRUPT', '[BURN]')): return f'{Color.BOLD}{Color.RED}{text}{Color.RESET}'
    if any(x in text for x in ('4K', 'HEVC', 'AV1', '10b')): return f'{Color.GREEN}{text}{Color.RESET}'
    return text

def style_folder_line(path_str: str, file_width: int, prefix: str) -> str:
    """
    Input:
      - Parameters:
          * path_str (str): Directory name or 'CURRENT DIRECTORY' sentinel.
          * file_width (int): Available terminal column width for the FILE
            column.
          * prefix (str): Tree connector prefix (e.g., '├─ ', '│  └─ ', or '').
      - External Sources: None.

    Objective:
      Format a directory header cell for the N-tier tree view by appending a
      trailing slash (or './' for current directory), truncating with middle
      ellipsis if wider than file_width, coloring the tree prefix gray and
      the folder name bold white, and padding to file_width.

    Output:
      - Return (str): ANSI-styled, fixed-width directory cell string.
      - Side Effects: None (pure function).

    Example Output:
      "\x1b[90m├─ \x1b[0m\x1b[97m\x1b[1mSeason 01/\x1b[0m        "
    """
    folder_name = './' if path_str == 'CURRENT DIRECTORY' else f'{Path(path_str).name}/'
    full_string = f'{prefix}{folder_name}'
    if get_display_width(full_string) > file_width:
        full_string = truncate(full_string, file_width)
    
    if full_string.startswith(prefix) and len(prefix) > 0:
        styled = f'{Color.GRAY}{prefix}{Color.RESET}{Color.WHITE}{Color.BOLD}{full_string[len(prefix):]}{Color.RESET}'
    else:
        styled = f'{Color.WHITE}{Color.BOLD}{full_string}{Color.RESET}'
    return align_string(styled, file_width)

def render_columns(data_dict: Dict, cw: Dict, cols: list, div: str) -> str:
    """
    Input:
      - Parameters:
          * data_dict (dict): Either a parsed media row dict or a directory
            summary sentinel dict containing 'is_dir_size'.
          * cw (dict): Mapping of column name -> computed integer column width.
          * cols (list): Ordered list of column names to render.
          * div (str): Styled vertical column divider string (e.g., ' | ').
      - External Sources: None.

    Objective:
      Format all non-FILE columns for a single table row. For directory rows
      ('is_dir_size' present), display bold white total size under SIZE and
      leave remaining columns blank; for media rows, apply style_text() and
      align SIZE/DUR right and all other columns centered.

    Output:
      - Return (str): Concatenated ANSI-styled column string starting with div.
      - Side Effects: None (pure function).

    Example Output:
      " \x1b[90m|\x1b[0m  12.4GB \x1b[90m|\x1b[0m 2:14:05 \x1b[90m|\x1b[0m  \x1b[92m4K\x1b[0m  "
    """
    row = ""
    for c in cols:
        if 'is_dir_size' in data_dict and c == 'SIZE':
            aligned = align_string(data_dict['is_dir_size'], cw[c], "right")
            row += f'{div}{Color.WHITE}{Color.BOLD}{aligned}{Color.RESET}'
        elif 'is_dir_size' in data_dict:
            row += f'{div}{align_string("", cw[c])}'
        else:
            raw_val = data_dict.get(c, "N/A")
            styled_val = style_text(str(raw_val), c)
            row += f'{div}{align_string(styled_val, cw[c], "right" if c in ("SIZE", "DUR") else "center")}'
    return row

def prompt_yes_no(prompt: str) -> bool:
    """
    Input:
      - Parameters:
          * prompt (str): Confirmation prompt text displayed to the user.
      - External Sources:
          * Interactive user input read from sys.stdin via input().

    Objective:
      Request an explicit affirmative ('y' or 'yes', case-insensitive)
      confirmation before destructive or system-modifying operations such as
      installation or uninstallation. Treat any other response or Ctrl+C as
      False and print an abort notice.

    Output:
      - Return (bool): True only when user enters 'y' or 'yes'; False
        otherwise.
      - Side Effects: Reads from stdin and writes prompt/abort messages to
        stdout.

    Example Output:
      True
    """
    try:
        resp = input(prompt).strip().lower()
        if resp not in ['y', 'yes']:
            print(f"{Color.GRAY}Operation aborted.{Color.RESET}")
            return False
        return True
    except KeyboardInterrupt:
        print(f"\n{Color.RED}Aborted.{Color.RESET}")
        return False

def _levenshtein(a: str, b: str) -> int:
    """
    Input:
      - Parameters:
          * a (str): First string to compare.
          * b (str): Second string to compare.
      - External Sources: None.

    Objective:
      Compute the exact Levenshtein edit distance (minimum single-character
      insertions, deletions, or substitutions) between strings a and b using
      a two-row O(min(len(a), len(b))) dynamic programming algorithm.

    Output:
      - Return (int): Non-negative integer edit distance between a and b.
      - Side Effects: None (pure function).

    Example Output:
      1
    """
    if len(a) < len(b): a, b = b, a
    if not b: return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (ca != cb)))
        prev = curr
    return prev[-1]

def _fuzzy_token_match(token: str, words: list, max_dist: int = 1) -> bool:
    """
    Input:
      - Parameters:
          * token (str): Lowercased search token from --find.
          * words (list): Lowercased alphanumeric words split from a file path.
          * max_dist (int): Maximum Levenshtein edit distance allowed
            (default 1).
      - External Sources: None.

    Objective:
      Determine whether token fuzzy-matches any candidate path word for the
      --find fallback. Skip tokens shorter than 4 characters to prevent noise,
      require a 3-character prefix anchor inside the candidate word, and test
      sliding windows of lengths n-1, n, and n+1 against _levenshtein().

    Output:
      - Return (bool): True if a candidate window is within max_dist edits of
        token; False otherwise.
      - Side Effects: None (pure function).

    Example Output:
      True
    """
    if len(token) < 4: return False
    n = len(token)
    prefix = token[:3]
    candidates = [w for w in words if prefix in w]
    if not candidates: return False
    for w in candidates:
        for wl in (n - 1, n, n + 1):
            if wl < 1 or len(w) < wl: continue
            for i in range(len(w) - wl + 1):
                if _levenshtein(token, w[i:i + wl]) <= max_dist:
                    return True
    return False

# ==============================================================================
# QUALITY INDEX
# ==============================================================================

class NQI:
    """NNUVA Quality Index (0-6) heuristic scoring table and calculator."""

    DB = {
        'base_scores': {'4K': 3.0, '1080p': 2.0, '720p': 1.0, '480p': 0.0, 'N/A': 0.0},
        'bitrate_targets_kbps': {
            '4K':    {'efficient': 15000, 'standard': 35000},
            '1080p': {'efficient': 5000,  'standard': 12000},
            '720p':  {'efficient': 2500,  'standard': 5000},
            '480p':  {'efficient': 1000,  'standard': 2000},
            'N/A':   {'efficient': 1000,  'standard': 1000}
        },
        'bonuses': {'modern_codec': 0.5, 'color_volume': 0.5, 'surround': 0.5, 'lossless_extra': 0.5},
        'labels': {
            'efficient_codecs': ['HEVC', 'H265', 'AV1'],
            'color_volume': ['HDR', 'DV', '10b'],
            'surround': ['5.1', '7.1', 'TRUEHD', 'DTS-HD', 'FLAC', 'EAC3', 'ATMOS'],
            'lossless': ['TRUEHD', 'DTS-HD', 'FLAC']
        }
    }

    @classmethod
    def calculate(cls, total_bitrate: Optional[float], res_label: str, v_codec: str, hdr_label: str, a_codec: str, fps_str: str, depth_str: str, score_audio: bool = False) -> str:
        """
        Input:
          - Parameters:
              * cls: NQI class reference holding DB scoring weights.
              * total_bitrate (float | None): Container total bitrate in bps.
              * res_label (str): Normalized resolution tier ('4K', '1080p',
                '720p', '480p', or 'N/A').
              * v_codec (str): Uppercase video codec name (e.g., 'HEVC').
              * hdr_label (str): HDR/SDR descriptor string (e.g., 'HDR10').
              * a_codec (str): Uppercase audio codec + channels string (e.g.,
                'TRUEHD 7.1').
              * fps_str (str): Parsed frame rate string (e.g., '23.976').
              * depth_str (str): Bit depth string (e.g., '10b' or '8b').
              * score_audio (bool): When True, award +0.5 lossless audio bonus.
          - External Sources: None (pure computation using cls.DB).

        Objective:
          Compute the normalized 0-6 NNUVA Quality Index string for a video
          file. Return 'N/A' when total_bitrate is missing or res_label is
          'N/A'; otherwise isolate estimated video bitrate by deducting audio
          overhead, apply a 1.5x bitrate target multiplier for high-frame-rate
          (>=48 fps) streams, scale the resolution base score logarithmically
          against codec-appropriate bitrate targets, apply codec/HDR/surround/
          lossless bonuses and the 8-bit HEVC/AV1 banding penalty, and clamp
          the rounded result to '0'..'6'.

        Output:
          - Return (str): Single digit string '0' through '6', or 'N/A'.
          - Side Effects: None (pure function).

        Example Output:
          "5"
        """
        # Step 1: Validate required bitrate/resolution inputs and map resolution tier
        if not total_bitrate or res_label == 'N/A': return 'N/A'
        actual_total_kbps = float(total_bitrate) / 1000
        res_key = next((k for k in ['4K', '1080p', '720p', '480p'] if k in res_label), 'N/A')
        
        # Step 2: Isolate estimated video bitrate by deducting audio track overhead
        # --- MODULE 1: Audio Discrepancy Isolation ---
        audio_deduction_kbps = 192 # Default stereo assumption
        if any(x in a_codec for x in cls.DB['labels']['lossless']): audio_deduction_kbps = 3500
        elif any(x in a_codec for x in ['EAC3', 'DTS', 'PCM']): audio_deduction_kbps = 768
        elif '5.1' in a_codec or '7.1' in a_codec: audio_deduction_kbps = 448
        
        est_video_kbps = max(100, actual_total_kbps - audio_deduction_kbps)

        # Step 3: Apply high-frame-rate target multiplier (>= 48 fps)
        # --- MODULE 2: FPS Target Scaling ---
        try:
            fps_val = float(fps_str)
        except Exception:
            # Fail-open on missing or 'N/A' FPS string: assume standard 24.0 fps cinema cadence.
            fps_val = 24.0
        fps_multiplier = 1.5 if fps_val >= 48 else 1.0

        # Step 4: Score bitrate health logarithmically against codec/resolution target
        # --- MODULE 3: Core Health Calculation ---
        is_eff = any(x in v_codec for x in cls.DB['labels']['efficient_codecs'])
        base_target_kbps = cls.DB['bitrate_targets_kbps'][res_key]['efficient' if is_eff else 'standard']
        adjusted_target = base_target_kbps * fps_multiplier
        
        bitrate_ratio = est_video_kbps / adjusted_target
        health_modifier = math.log10(bitrate_ratio * 9 + 1)
        score = cls.DB['base_scores'][res_key] * health_modifier
        
        # Step 5: Apply feature bonuses, 8-bit efficient-codec penalty, and clamp to 0-6
        # --- MODULE 4: Bonuses and Penalties ---
        if is_eff: score += cls.DB['bonuses']['modern_codec']
        if any(x in hdr_label for x in cls.DB['labels']['color_volume']): score += cls.DB['bonuses']['color_volume']
        if any(x in a_codec for x in cls.DB['labels']['surround']): score += cls.DB['bonuses']['surround']
        if score_audio and any(x in a_codec for x in cls.DB['labels']['lossless']): score += cls.DB['bonuses']['lossless_extra']
        
        # Penalty: HEVC/AV1 encoded in 8-bit is an anti-pattern that introduces banding.
        if is_eff and '8b' in depth_str: score -= 0.5 

        final_score = int(math.floor(score + 0.5)) - 1
        return str(min(6, max(0, final_score)))

# ==============================================================================
# SYSTEM MANAGEMENT
# ==============================================================================

def get_system_paths():
    """
    Input:
      - Parameters: None.
      - External Sources:
          * User home directory via Path.home() and platform via sys.platform.
          * Filesystem existence checks on ~/.local/bin and ~/bin.

    Objective:
      Resolve the platform-appropriate user executable directory (preferring
      ~/.local/bin, falling back to ~/bin on iOS/iSH or when only ~/bin
      exists), the target nnuva binary path, and the ~/.nnuva homebase
      directory.

    Output:
      - Return (tuple[Path, Path, Path]): (target_dir, target_binary_path,
        cache_dir).
      - Side Effects: Read-only Path.exists() checks.

    Example Output:
      (PosixPath('/home/hu5h/.local/bin'), PosixPath('/home/hu5h/.local/bin/nnuva'), PosixPath('/home/hu5h/.nnuva'))
    """
    home_dir = Path.home()
    target_dir = home_dir / '.local' / 'bin'
    if 'ios' in sys.platform.lower() or '/var/mobile' in str(home_dir): target_dir = home_dir / 'bin'
    elif not target_dir.exists() and (home_dir / 'bin').exists(): target_dir = home_dir / 'bin'
    return target_dir, target_dir / 'nnuva', home_dir / '.nnuva'

def is_installed_environment() -> bool:
    """
    Input:
      - Parameters: None.
      - External Sources:
          * Current script location via __file__ and Path.resolve().
          * Target install paths from get_system_paths() and existence check
            on ~/.nnuva/homebase.json.

    Objective:
      Determine whether NNUVA is executing in an installed environment (either
      launched from the user bin directory or paired with an initialized
      ~/.nnuva/homebase.json) so main() can automatically enable persistent
      disk caching while keeping standalone invocations in-memory.

    Output:
      - Return (bool): True if installed or homebase.json exists; False for
        standalone runs.
      - Side Effects: Read-only filesystem resolve/exists checks.

    Example Output:
      True
    """
    target_dir, target_path, cache_dir = get_system_paths()
    try:
        resolved_self = Path(__file__).resolve()
        if resolved_self == target_path.resolve() or resolved_self.parent == target_dir.resolve():
            return True
    except Exception:
        # Fail-open on symlink/path resolution failure: fall through to homebase.json existence check.
        pass
    if (cache_dir / 'homebase.json').exists():
        return True
    return False

def get_installed_version(target_path: str) -> Optional[str]:
    """
    Input:
      - Parameters:
          * target_path (str): Filesystem path to an installed nnuva script.
      - External Sources:
          * File existence check and read of target_path.

    Objective:
      Inspect an existing installed nnuva binary and extract its VERSION
      constant string without executing the file, returning None if not
      installed or 'Unknown' if unreadable.

    Output:
      - Return (str | None): Version string (e.g., '6.0.4'), 'Unknown' on
        read failure, or None if absent or VERSION line not found.
      - Side Effects: Read-only file read on target_path.

    Example Output:
      "6.0.4"
    """
    if not os.path.exists(target_path): return None
    try:
        with open(target_path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith('VERSION ='): return line.split('=')[1].strip().strip('\'"')
    except Exception:
        # Fail-open on unreadable binary (e.g. compiled or permission-restricted): report 'Unknown' in installer banner.
        return 'Unknown'
    return None

def check_write_access(p: Path) -> bool:
    """
    Input:
      - Parameters:
          * p (Path): Target file or directory path to test for writability.
      - External Sources:
          * Filesystem existence and os.W_OK permission check via os.access().

    Objective:
      Walk upward from p until the nearest existing ancestor directory is
      found and test whether the current process has OS write permission on
      it, enabling pre-flight permission verification before installation.

    Output:
      - Return (bool): True if the nearest existing ancestor is writable;
        False otherwise.
      - Side Effects: Read-only filesystem existence and permission probes.

    Example Output:
      True
    """
    curr = p
    while not curr.exists() and curr.parent != curr: curr = curr.parent
    return os.access(curr, os.W_OK)

def perform_installation(force=False) -> bool:
    """
    Input:
      - Parameters:
          * force (bool): When True, bypass interactive confirmation and
            pre-flight permission abort (default False).
      - External Sources:
          * Adjacent install.sh script (delegated via bash if present).
          * Target binary and homebase paths via get_system_paths().
          * Current script path via __file__ and user confirmation via stdin.

    Objective:
      Install NNUVA globally for the current user. If an adjacent install.sh
      exists alongside nnuva.py, delegate to it for the unified suite install;
      otherwise display current vs. proposed versions, validate write access
      and prompt for confirmation (unless force=True), copy nnuva.py to
      target_path with mode 0o755, and initialize ~/.nnuva/homebase.json.

    Output:
      - Return (bool): True on successful installation; False if aborted,
        lacking permissions, or if install failed.
      - Side Effects:
          * May run 'bash install.sh' subprocess.
          * Creates target_dir and ~/.nnuva, copies executable, chmods 0o755,
            and writes homebase.json.
          * Prints status messages to stdout.

    Example Output:
      True
    """
    # Step 1: Delegate to adjacent unified suite install.sh when present
    adjacent_installer = Path(__file__).parent / 'install.sh'
    if adjacent_installer.exists():
        res = subprocess.run(['bash', str(adjacent_installer)], timeout=120)
        return res.returncode == 0

    # Step 2: Resolve target paths and display version/permission summary
    target_dir, target_path, cache_dir = get_system_paths()
    inst_ver = get_installed_version(str(target_path))
    bin_ok, cache_ok = check_write_access(target_dir), check_write_access(cache_dir)

    print(f"\n{Color.CYAN}{Color.BOLD}=== NNUVA SYSTEM INSTALLER ==={Color.RESET}")
    print(f"  {Color.BOLD}Current Version:{Color.RESET}  {f'v{inst_ver}' if inst_ver else 'Not installed'}")
    print(f"  {Color.BOLD}Proposed Version:{Color.RESET} v{VERSION}\n")
    print(f"  {Color.BOLD}Target Binary:{Color.RESET}    {target_path}")
    print(f"  {Color.BOLD}Target Homebase:{Color.RESET}  {cache_dir}\n")

    # Step 3: Enforce permission check and interactive confirmation unless forced
    if not (bin_ok and cache_ok) and not force:
        print(f"{Color.RED}Error: Insufficient permissions.{Color.RESET}")
        return False

    if not force and not prompt_yes_no(f"Install NNUVA v{VERSION} globally? [y/N]: "):
        return False

    # Step 4: Copy executable with 0755 permissions and establish homebase.json
    try:
        os.makedirs(target_dir, exist_ok=True)
        shutil.copy(os.path.abspath(__file__), target_path)
        os.chmod(target_path, 0o755)
        print(f'{Color.GREEN}✓ Executable installed.{Color.RESET}')
        cache_dir.mkdir(exist_ok=True)
        global_homebase.initialize()
        print(f'{Color.GREEN}✓ Homebase established.{Color.RESET}')
        return True
    except Exception as e:
        # Fail-closed on copy/chmod/mkdir failure: print exact OS error and return False to caller.
        print(f'{Color.RED}Install failed: {e}{Color.RESET}')
        return False

def perform_uninstallation(force=False) -> None:
    """
    Input:
      - Parameters:
          * force (bool): When True, skip the confirmation prompt and remove
            installed binaries and ~/.nnuva immediately (default False).
      - External Sources:
          * Adjacent install.sh (delegated with --uninstall if present).
          * Target binary path, ~/.local/bin/nnuva, and ~/.nnuva directory.
          * User confirmation via stdin when force=False.

    Objective:
      Uninstall NNUVA binaries and destroy the ~/.nnuva homebase/cache
      directory. Delegate to adjacent install.sh --uninstall when present;
      otherwise list discovered targets, require explicit confirmation unless
      force=True, and unlink each binary and remove ~/.nnuva while reporting
      per-item errors cleanly.

    Output:
      - Return (None): Always returns None after printing removal results.
      - Side Effects:
          * May run 'bash install.sh --uninstall' subprocess.
          * Deletes installed nnuva binary file(s) and ~/.nnuva directory tree.
          * Prints removal status lines to stdout.

    Example Output:
      # stdout:
      # ✓ Removed /home/hu5h/.local/bin/nnuva
      # ✓ Destroyed Homebase
    """
    # Step 1: Delegate to adjacent unified suite install.sh --uninstall when present
    adjacent_installer = Path(__file__).parent / 'install.sh'
    if adjacent_installer.exists():
        subprocess.run(['bash', str(adjacent_installer), '--uninstall'], timeout=120)
        return

    # Step 2: Discover installed artifacts and confirm deletion unless forced
    _, target_path, cache_dir = get_system_paths()
    paths_to_remove = [p for p in [target_path, Path.home() / '.local' / 'bin' / 'nnuva'] if p.exists()]
    
    if not force:
        print(f"\n{Color.RED}{Color.BOLD}=== NNUVA UNINSTALLATION ==={Color.RESET}")
        for p in paths_to_remove: print(f"  {Color.BOLD}Binary:{Color.RESET}   {p}")
        print(f"  {Color.BOLD}Homebase:{Color.RESET} {cache_dir if cache_dir.exists() else 'Not found'}\n")
        
        if not paths_to_remove and not cache_dir.exists():
            print(f"{Color.GREEN}NNUVA is not installed.{Color.RESET}")
            return
        if not prompt_yes_no(f"{Color.RED}Absolutely sure you want to delete these? [y/N]: {Color.RESET}"):
            return
            
    # Step 3: Remove discovered binaries and destroy ~/.nnuva homebase directory
    for p in paths_to_remove:
        try:
            p.unlink()
            print(f'{Color.GREEN}✓ Removed {p}{Color.RESET}')
        except Exception as e:
            # Fail-open per artifact: report unlink failure and continue removing remaining targets.
            print(f'{Color.RED}Failed to remove {p}: {e}{Color.RESET}')
                
    if cache_dir.exists():
        try:
            shutil.rmtree(cache_dir)
            print(f'{Color.GREEN}✓ Destroyed Homebase{Color.RESET}')
        except Exception as e:
            # Fail-open on homebase removal failure: print exact OS error without unhandled traceback.
            print(f'{Color.RED}Failed to remove Homebase: {e}{Color.RESET}')

def smart_install_prompt() -> None:
    """
    Input:
      - Parameters: None.
      - External Sources: None.

    Objective:
      Preserved no-op lifecycle hook called by main() so standalone runs
      execute immediately without interrupting stdout or blocking scripted
      pipelines with an interactive installation prompt.

    Output:
      - Return (None): Returns immediately.
      - Side Effects: None (no-op).

    Example Output:
      None
    """
    # Standalone mode runs cleanly without blocking interactive prompts
    return

# ==============================================================================
# FFPROBE PARSER & ENGINE
# ==============================================================================

def is_valid_dir(dirpath: Path) -> bool:
    """
    Input:
      - Parameters:
          * dirpath (Path): Candidate directory path encountered during traversal.
      - External Sources: None.

    Objective:
      Filter out release sample directories (case-insensitive directory name
      'sample') from recursive discovery so test clips do not pollute library
      counts or quality averages.

    Output:
      - Return (bool): False if dirpath.name.lower() == 'sample'; True
        otherwise.
      - Side Effects: None (pure function).

    Example Output:
      True
    """
    if dirpath.name.lower() == 'sample': return False
    return True

def is_valid_media(filepath: Path) -> bool:
    """
    Input:
      - Parameters:
          * filepath (Path): Candidate filesystem path to test.
      - External Sources:
          * Filesystem file-type check via filepath.is_file().
          * Module constant SUPPORTED_EXTS.

    Objective:
      Return True only when filepath is a regular file with a supported video
      extension (.mkv, .mp4, .avi, .ts, .mov, .webm, .flv, .m4v) and its path
      does not contain a standalone 'sample' token bounded by non-word or
      underscore separators.

    Output:
      - Return (bool): True if filepath should be probed as a media file;
        False otherwise.
      - Side Effects: Read-only stat/is_file check on filepath.

    Example Output:
      True
    """
    if filepath.suffix.lower() not in SUPPORTED_EXTS: return False
    path_lower = str(filepath).lower()
    if 'sample' in path_lower and re.search(r'(^|[\W_])sample([\W_]|$)', path_lower): return False
    return filepath.is_file()

def parse_ffprobe_data(data: dict, filepath: Path, size_bytes: int, dir_name: str, nqi_audio: bool) -> dict:
    """
    Input:
      - Parameters:
          * data (dict): Raw JSON dictionary produced by ffprobe containing
            'format' and 'streams'.
          * filepath (Path): Path to the media file (used for basename).
          * size_bytes (int): Media file size in bytes (used for display and
            bitrate fallback).
          * dir_name (str): Display directory path associated with filepath.
          * nqi_audio (bool): Whether to enable lossless audio bonus in
            NQI.calculate().
      - External Sources: None (pure transformation over ffprobe JSON).

    Objective:
      Normalize raw ffprobe stream/format JSON into a flat NNUVA telemetry
      dictionary. Select the highest-pixel-count video stream (avoiding
      embedded cover-art thumbnails), capture primary audio codec/channels
      and unique non-'und' audio/subtitle languages, classify resolution tier
      (4K/1080p/720p/480p) and HDR/Dolby Vision/HDR10+/SDR stack, and compute
      NQI. Return {'skip': True} when no video stream is present.

    Output:
      - Return (dict): Parsed telemetry dict with keys 'file', 'dir',
        'size_bytes', 'error', 'skip', 'duration_sec', 'SIZE', 'DUR', 'RES',
        'NQI', 'VIDEO', 'AUDIO', 'SUBS', 'HDR', 'BITRATE', 'DEPTH', 'FPS',
        'LANG'; or {'skip': True} for non-video containers.
      - Side Effects: None (pure function).

    Example Output:
      {
          'file': 'Movie.2160p.mkv', 'dir': 'Movies', 'size_bytes': 24500000000,
          'error': False, 'skip': False, 'duration_sec': 7420.0, 'SIZE': '22.8GB',
          'DUR': '2:03:40', 'RES': '4K', 'NQI': '5', 'VIDEO': 'HEVC',
          'AUDIO': 'TRUEHD 7.1', 'SUBS': 'SUBRIP', 'HDR': 'DV P8 (HDR10)',
          'BITRATE': '26.4M', 'DEPTH': '10b', 'FPS': '23.976', 'LANG': 'A:EN S:EN,JA'
      }
    """
    # Step 1: Extract container duration and compute fallback bitrate from file size
    fmt = data.get('format', {})
    dur_raw = fmt.get('duration')
    bitrate = float(fmt['bit_rate']) if fmt.get('bit_rate') else ((size_bytes * 8) / float(dur_raw) if dur_raw and size_bytes else None)

    v_codec, width, height, dv_profile, hdr10plus, fps, depth = 'N/A', 0, 0, None, False, 'N/A', 'N/A'
    transfer, primaries, a_codec, a_ch = '', '', 'N/A', ''
    a_langs, s_langs, s_codecs = [], [], []
    has_video = False

    # Step 2: Inspect video, audio, and subtitle streams (largest video plane wins)
    for s in data.get('streams', []):
        stype = s.get('codec_type')
        lang = s.get('tags', {}).get('language', 'und').upper()[:2]

        if stype == 'video':
            has_video = True
            curr_w = s.get('width') or 0
            curr_h = s.get('height') or 0
            if (curr_w * curr_h) >= (width * height):
                width, height = curr_w, curr_h
                v_codec = s.get('codec_name', 'N/A').upper()
                transfer, primaries = s.get('color_transfer', ''), s.get('color_primaries', '')
                if '/' in (rf := s.get('r_frame_rate', '0/1')):
                    n, d = rf.split('/')
                    if d != '0': fps = f'{float(n)/float(d):.3f}'.rstrip('0').rstrip('.')
                depth = f"{s.get('bits_per_raw_sample')}b" if s.get('bits_per_raw_sample') else ('10b' if '10' in s.get('pix_fmt', '') else '8b')
                for sd in s.get('side_data_list', []):
                    if sd.get('side_data_type') == 'DOVI configuration record': dv_profile = sd.get('dv_profile')
                    if 'HDR10+' in sd.get('side_data_type', ''): hdr10plus = True

        elif stype == 'audio':
            if a_codec == 'N/A':
                a_codec = s.get('codec_name', 'N/A').upper()
                ch = s.get('channels', 0)
                a_ch = '7.1' if ch == 8 else '5.1' if ch == 6 else '2.0'
            if lang != 'UN': a_langs.append(lang)

        elif stype == 'subtitle':
            c = s.get('codec_name', '').lower()
            label = 'PGS [BURN]' if 'pgs' in c else (c.upper() if c else '')
            if label and label not in s_codecs: s_codecs.append(label)
            if lang != 'UN': s_langs.append(lang)

    # Step 3: Skip audio-only containers and normalize resolution and HDR labels
    if not has_video: return {'skip': True}

    if width >= 3800 or height >= 2100: res_label = '4K'
    elif width >= 1900 or height >= 1000: res_label = '1080p'
    elif width >= 1200 or height >= 700: res_label = '720p'
    else: res_label = '480p'
    
    hdr_label = f'DV P{dv_profile}' if dv_profile else ''
    hdr_label = f'{hdr_label}+' if hdr_label and hdr10plus else 'HDR10+' if hdr10plus else hdr_label
    base = 'HDR10' if transfer == 'smpte2084' or primaries == 'bt2020' else 'SDR'
    hdr_label = f'{hdr_label} ({base})' if hdr_label else base

    # Step 4: Deduplicate language tags, score NQI, and assemble output record
    a_uniq = list(dict.fromkeys(a_langs))
    s_uniq = list(dict.fromkeys(s_langs))
    a_full = f'{a_codec} {a_ch}'.strip()

    return {
        'file': filepath.name, 'dir': dir_name, 'size_bytes': size_bytes, 'error': False, 'skip': False,
        'duration_sec': float(dur_raw) if dur_raw else 0,
        'SIZE': format_size(size_bytes), 'DUR': format_duration(dur_raw), 'RES': res_label,
        'NQI': NQI.calculate(bitrate, res_label, v_codec, hdr_label, a_full, fps, depth, nqi_audio),
        'VIDEO': v_codec, 'AUDIO': a_full, 'SUBS': s_codecs[0] if s_codecs else '', 'HDR': hdr_label,
        'BITRATE': f'{round(bitrate / 1_000_000, 1)}M' if bitrate else 'N/A',
        'DEPTH': depth, 'FPS': fps, 'LANG': f"A:{','.join(a_uniq[:3])} S:{','.join(s_uniq[:3])}".strip(),
    }

def analyze_file(filepath: Path, nqi_audio: bool = False) -> dict:
    """
    Input:
      - Parameters:
          * filepath (Path): Path to the video file to inspect.
          * nqi_audio (bool): Forwarded to parse_ffprobe_data() to toggle the
            lossless audio NQI bonus (default False).
      - External Sources:
          * Current working directory (Path.cwd()) for relative display dir.
          * File stat() metadata (st_size, st_mtime).
          * Thread-safe global_cache lookup/write.
          * External subprocess 'ffprobe' (15s timeout, read-only) on cache miss.

    Objective:
      Obtain normalized media telemetry for filepath. Check global_cache
      using key v{CACHE_VERSION}_{abs_path}_{size}_{mtime} first; on a cache
      miss, invoke ffprobe via subprocess.run without shell interpolation,
      cache the raw JSON payload, and parse it via parse_ffprobe_data(). On
      ffprobe timeout, corrupt container, or JSON failure, return a safe
      error sentinel dict ('error': True, 'NQI': 'ERR') so worker threads
      never abort the scan.

    Output:
      - Return (dict): Parsed telemetry dict from parse_ffprobe_data(), or an
        error sentinel dict with keys 'file', 'dir', 'size_bytes', 'error',
        'SIZE', 'NQI'.
      - Side Effects:
          * Spawns ffprobe subprocess on cache miss.
          * Inserts raw ffprobe payload into global_cache on success.

    Example Output:
      {'file': 'Episode01.mkv', 'dir': 'Shows/S01', 'size_bytes': 4294967296, 'error': False, 'skip': False, 'NQI': '4', ...}
    """
    try: dir_name = str(filepath.parent.relative_to(Path.cwd()))
    except ValueError: dir_name = str(filepath.parent)
    if dir_name == '.': dir_name = 'CURRENT DIRECTORY'

    try:
        st = filepath.stat()
        size_bytes, mtime = st.st_size, st.st_mtime
    except Exception:
        # Fail-open on transient stat error (e.g. broken symlink or race): fall back to 0 size/mtime so ffprobe error path handles it cleanly.
        size_bytes, mtime = 0, 0

    err_res = {'file': filepath.name, 'dir': dir_name, 'size_bytes': size_bytes, 'error': True, 'SIZE': format_size(size_bytes), 'NQI': 'ERR'}
    
    cache_key = f"v{CACHE_VERSION}_{filepath.absolute()}_{size_bytes}_{mtime}"
    
    if cached_data := global_cache.get(cache_key):
        return parse_ffprobe_data(cached_data, filepath, size_bytes, dir_name, nqi_audio)

    cmd = ['ffprobe', '-v', 'error', '-show_entries', 
           'format=duration,bit_rate:stream=codec_type,codec_name,width,height,color_transfer,color_primaries,channels,r_frame_rate,bits_per_raw_sample,pix_fmt:stream_side_data=side_data_type,dv_profile:stream_tags=language', 
           '-print_format', 'json', str(filepath)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        data = json.loads(proc.stdout)
        global_cache.set(cache_key, data)
        return parse_ffprobe_data(data, filepath, size_bytes, dir_name, nqi_audio)
    except Exception:
        # Fail-open per media file on ffprobe timeout, corrupt container, or invalid JSON: emit ERR row instead of aborting pool.
        return err_res

# ==============================================================================
# N-TIER TREE DISPLAY GENERATOR
# ==============================================================================

class TreeNode:
    """In-memory directory/file tree node used to aggregate sizes and emit box-drawn rows."""

    def __init__(self, name, is_dir=False):
        """
        Input:
          - Parameters:
              * self: Uninitialized TreeNode instance.
              * name (str): File or directory basename.
              * is_dir (bool): True for directory nodes, False for media file
                leaves (default False).
          - External Sources: None.

        Objective:
          Initialize a tree node with empty child mapping, zero byte size,
          and None file_data reference.

        Output:
          - Return (None): Initializes node attributes in place.
          - Side Effects: None (pure constructor).

        Example Output:
          # TreeNode('Season 01', is_dir=True)
        """
        self.name = name
        self.is_dir = is_dir
        self.children = {}
        self.size = 0
        self.file_data = None

def calc_tree_size(node: TreeNode) -> int:
    """
    Input:
      - Parameters:
          * node (TreeNode): Root or subtree node whose cumulative byte size
            should be calculated.
      - External Sources: None.

    Objective:
      Recursively sum byte sizes of all descendant leaves for every directory
      node in the tree, storing each computed total on node.size in place.

    Output:
      - Return (int): Total size in bytes of node (and its descendants if
        node.is_dir is True).
      - Side Effects: Mutates node.size on directory TreeNode instances.

    Example Output:
      48318382080
    """
    if not node.is_dir: return node.size
    node.size = sum(calc_tree_size(c) for c in node.children.values())
    return node.size

def build_and_yield_tree(grouped_results: dict, top_dirs: list) -> Generator[Dict, None, None]:
    """
    Input:
      - Parameters:
          * grouped_results (dict): Mapping of top-level directory name ->
            list of parsed media result dicts (each carrying 'sub_path',
            'file', and 'size_bytes').
          * top_dirs (list): Ordered list of top-level directory keys to
            render.
      - External Sources: None.

    Objective:
      Construct an in-memory N-tier TreeNode hierarchy for each top-level
      directory, compute recursive folder byte totals via calc_tree_size(),
      and lazily yield structured row descriptors ('top_dir', 'sub_dir',
      'file') with Unicode box-drawing prefixes ('├─ ', '└─ ', '│  ') sorted
      files-first then subdirectories alphabetically.

    Output:
      - Return (Generator[dict, None, None]): Yields dicts with 'type' in
        ('top_dir', 'sub_dir', 'file') plus 'name', 'size'/'data', and
        'prefix' (for sub_dir/file).
      - Side Effects: None (pure generator over in-memory dicts).

    Example Output:
      {'type': 'file', 'name': 'Movie.mkv', 'data': {...}, 'prefix': '└─ '}
    """
    # Step 1: Define recursive depth-first traversal with files-before-dirs ordering
    def traverse(node: TreeNode, prefix_list: list):
        """Recursively yield sorted file and subdirectory descriptors with tree branch prefixes."""
        files = []
        dirs = []
        for c in node.children.values():
            if c.is_dir: dirs.append(c)
            else: files.append(c)
            
        files.sort(key=lambda x: x.name.lower())
        dirs.sort(key=lambda x: x.name.lower())
        children = files + dirs
        total = len(children)
        
        for i, child in enumerate(children):
            is_last = (i == total - 1)
            base_pref = "".join(prefix_list)
            branch = "└─ " if is_last else "├─ "
            full_pref = base_pref + branch
            
            if child.is_dir:
                yield {
                    'type': 'sub_dir',
                    'name': child.name,
                    'size': child.size,
                    'prefix': full_pref
                }
                next_pref = "   " if is_last else "│  "
                yield from traverse(child, prefix_list + [next_pref])
            else:
                yield {
                    'type': 'file',
                    'name': child.name,
                    'data': child.file_data,
                    'prefix': full_pref
                }

    # Step 2: Build TreeNode hierarchy per top-level directory, aggregate sizes, and stream rows
    for td in top_dirs:
        td_size = sum(r['size_bytes'] for r in grouped_results[td])
        yield {'type': 'top_dir', 'name': td, 'size': td_size}
        
        td_root = TreeNode(td, is_dir=True)
        for r in grouped_results[td]:
            sp = r['sub_path']
            parts = list(Path(sp).parts) if sp else []
            
            curr = td_root
            for p in parts:
                if p not in curr.children:
                    curr.children[p] = TreeNode(p, is_dir=True)
                curr = curr.children[p]
                
            curr.children[r['file']] = TreeNode(r['file'], is_dir=False)
            curr.children[r['file']].file_data = r
            curr.children[r['file']].size = r['size_bytes']
            
        calc_tree_size(td_root)
        yield from traverse(td_root, [])

# ==============================================================================
# SUMMARY RENDERER
# ==============================================================================

def render_summary(results: list, top_sizes: dict, find_query: Optional[str] = None) -> None:
    """
    Input:
      - Parameters:
          * results (list): Parsed media result dicts produced by
            analyze_file().
          * top_sizes (dict): Mapping of top-level directory name -> total
            bytes.
          * find_query (str | None): Optional --find filter string displayed
            in the summary header banner.
      - External Sources:
          * Terminal width via os.get_terminal_size() (falls back to 80 cols
            when stdout is piped).
          * Module state global_cache (enabled flag and session additions).

    Objective:
      Render a compact, ANSI-formatted library summary instead of a multi-
      screen table (triggered automatically for >50 files or explicitly via
      -s/--summary). Display aggregate file count, total size, total runtime,
      top 5 largest directories, horizontal NQI 0-6 bar chart, single-line
      resolution/codec/HDR breakdowns, and cache mode notice.

    Output:
      - Return (None): Prints formatted summary lines directly to stdout.
      - Side Effects: Queries terminal width and writes ANSI text to stdout.

    Example Output:
      # ⬢ NNUVA SUMMARY ⬢
      #  142 files  ·  1.2TB  ·  ~218h 15m runtime  ·  4 top-level dirs
    """
    # Step 1: Compute aggregate totals and terminal separator width
    valid = [r for r in results if not r.get('error')]
    total_size = sum(r['size_bytes'] for r in results)
    total_dur = sum(r.get('duration_sec', 0) or 0 for r in valid)
    
    try:
        tw = min(96, os.get_terminal_size().columns - 1)
    except OSError:
        tw = 80
    sep = f'{Color.GRAY}{"─" * tw}{Color.RESET}'
    
    title = f'⬢ NNUVA SUMMARY ⬢'
    if find_query:
        title += f' {Color.GRAY}— filtered by "{find_query}"{Color.RESET}'
    print(f'\n{sep}\n{Color.BOLD}{title}{Color.RESET}\n{sep}')
    
    # Step 2: Print headline counts, total size, runtime, and top directories
    # Top-line stats
    h, m = int(total_dur // 3600), int((total_dur % 3600) // 60)
    runtime_str = f'~{h}h {m}m' if h else f'~{m}m'
    n_dirs = len(top_sizes)
    print(f' {Color.BOLD}{len(results):,}{Color.RESET} files  ·  '
          f'{Color.BOLD}{format_size(total_size)}{Color.RESET}  ·  '
          f'{Color.BOLD}{runtime_str}{Color.RESET} runtime  ·  '
          f'{Color.BOLD}{n_dirs}{Color.RESET} top-level dir{"s" if n_dirs != 1 else ""}')
    
    # Top directories
    if n_dirs > 1:
        sorted_dirs = sorted(top_sizes.items(), key=lambda x: -x[1])
        n_show = min(5, len(sorted_dirs))
        print(f'\n {Color.BOLD}Top directories:{Color.RESET}')
        dir_counts = defaultdict(int)
        for r in results: dir_counts[r['top_dir']] += 1
        max_dirname = max(get_display_width(d) for d, _ in sorted_dirs[:n_show])
        max_dirname = min(max_dirname, 40)
        for d, sz in sorted_dirs[:n_show]:
            dn = truncate(d, max_dirname) if get_display_width(d) > max_dirname else d
            padding = max_dirname - get_display_width(dn)
            print(f'   {dn}{" " * padding}  {Color.GRAY}{dir_counts[d]:>4} files{Color.RESET}  {format_size(sz):>8}')
        if len(sorted_dirs) > n_show:
            print(f'   {Color.GRAY}…{len(sorted_dirs) - n_show} more{Color.RESET}')
    
    # Step 3: Render horizontal 0-6 NQI quality distribution histogram
    # NQI distribution
    nqi_counts = defaultdict(int)
    for r in valid:
        v = r.get('NQI', '')
        if v.isdigit(): nqi_counts[int(v)] += 1
    if nqi_counts:
        print(f'\n {Color.BOLD}Quality (NQI):{Color.RESET}')
        max_count = max(nqi_counts.values()) if nqi_counts else 1
        bar_width = 24
        label_width = max(get_display_width(l) for l in NQI_LABELS)
        for i in range(7):
            n = nqi_counts.get(i, 0)
            ind = f'{NQI_COLORS[i]}{NQI_INDICATORS[i]}{Color.RESET}'
            bar_len = int((n / max_count) * bar_width) if max_count else 0
            bar = f'{NQI_COLORS[i]}{"█" * bar_len}{Color.RESET}'
            label = f'{Color.GRAY}{align_string(NQI_LABELS[i], label_width)}{Color.RESET}'
            print(f'   {ind}  {label}  {align_string(bar, bar_width)}  {n:>5}')
    
    # Step 4: Print single-line Resolution, Codec, and HDR distribution breakdowns
    # Resolution and codec breakdowns on one line each
    res_counts = defaultdict(int)
    codec_counts = defaultdict(int)
    hdr_counts = defaultdict(int)
    for r in valid:
        if r.get('RES'): res_counts[r['RES']] += 1
        if r.get('VIDEO'): codec_counts[r['VIDEO']] += 1
        if r.get('HDR'): hdr_counts[r['HDR']] += 1
    
    def fmt_dist(counts: dict, label: str) -> None:
        """Print a frequency dictionary sorted descending as a single labeled 'key=count' line."""
        items = sorted(counts.items(), key=lambda x: -x[1])
        parts = [f'{Color.BOLD}{k}{Color.RESET}={v}' for k, v in items]
        print(f' {Color.BOLD}{label}:{Color.RESET}  ' + '  '.join(parts))
    
    if res_counts:   fmt_dist(res_counts, 'Resolution')
    if codec_counts: fmt_dist(codec_counts, 'Codec     ')
    if hdr_counts and len(hdr_counts) > 1: fmt_dist(hdr_counts, 'HDR       ')
    
    # Step 5: Print cache session status and --full hint footer
    added = global_cache.additions_this_session
    if global_cache.enabled and added > 0:
        print(f' {Color.GRAY}⬢ {added} new entr{"y" if added == 1 else "ies"} cached this run{Color.RESET}')
    elif not global_cache.enabled:
        print(f' {Color.GRAY}⬢ Standalone mode (in-memory run){Color.RESET}')
    
    print(f'\n {Color.GRAY}{len(results):,} files matched. Use{Color.RESET} {Color.BOLD}--full{Color.RESET} {Color.GRAY}to see the full table.{Color.RESET}')
    print(f'{sep}')

# ==============================================================================
# NCRUSH UI/UX LAYOUT, BADGES, TELEMETRY & PROGRESSIVE L0 -> L1 -> L2 SCREENS
# ==============================================================================

SORT_MODES = [
    ('name', 'Name A-Z'),
    ('size', 'Size ↓'),
    ('nqi_asc', 'NQI ↑ (Worst)'),
    ('nqi_desc', 'NQI ↓ (Best)'),
]


def compute_nnuva_layout(
    term_cols: int,
    extended: bool = False,
    max_outer: int = None,
    min_outer: int = 84,
    indent_w: int = 2,
) -> dict:
    """
    Input:
      - Parameters:
          * term_cols (int): Live terminal width in columns.
          * extended (bool): When True (-a/--all in wide list mode), include
            BITRATE and AUDIO columns.
          * max_outer (int | None): Optional maximum outer width (None = dynamic
            full terminal width with zero upper cap).
          * min_outer (int): Minimum box outer width floor (84).
          * indent_w (int): Left/right margin indent width (default 2).
      - External Sources: None (pure geometry calculation).

    Objective:
      Derive exact column widths and total interior box width (inner_w)
      dynamically from full term_cols so every horizontal divider, junction
      line, grid row, and full-span banner shares an identical outer width at
      every terminal size.

    Output:
      - Return (dict): Layout specification with keys 'headers' (list[str]),
        'aligns' (list[str]), 'widths' (list[int]), and 'inner_w' (int).
      - Side Effects: None (pure function).

    Example Output:
      {
          'headers': ['FILE / FOLDER', 'SIZE', 'DUR', 'RES', 'VIDEO', 'HDR', 'NQI'],
          'aligns': ['left', 'right', 'right', 'left', 'left', 'left', 'left'],
          'widths': [34, 7, 7, 5, 5, 9, 14],
          'inner_w': 101,
      }
    """
    if extended and term_cols >= 120:
        col_specs = [
            ('FILE / FOLDER', 'left',  None, 20, 1.0),
            ('SIZE',          'right', 7,    7,  0.0),
            ('DUR',           'right', 7,    7,  0.0),
            ('RES',           'left',  5,    5,  0.0),
            ('VIDEO',         'left',  5,    5,  0.0),
            ('BITRATE',       'right', 7,    7,  0.0),
            ('AUDIO',         'left',  10,   10, 0.0),
            ('HDR',           'left',  9,    9,  0.0),
            ('NQI',           'left',  14,   14, 0.0),
        ]
    else:
        col_specs = [
            ('FILE / FOLDER', 'left',  None, 22, 1.0),
            ('SIZE',          'right', 7,    7,  0.0),
            ('DUR',           'right', 7,    7,  0.0),
            ('RES',           'left',  5,    5,  0.0),
            ('VIDEO',         'left',  5,    5,  0.0),
            ('HDR',           'left',  9,    9,  0.0),
            ('NQI',           'left',  14,   14, 0.0),
        ]
    n = len(col_specs)
    dyn_outer = term_cols - indent_w * 2
    target_outer = max(min_outer, min(max_outer, dyn_outer) if max_outer is not None else dyn_outer)
    chrome = 2 + 2 * n + max(0, n - 1)
    fixed_total = sum(s[2] for s in col_specs if s[2] is not None)
    flex_w = max(col_specs[0][3], target_outer - chrome - fixed_total)
    widths = [flex_w] + [s[2] for s in col_specs[1:]]
    inner_w = sum(widths) + 2 * n + max(0, n - 1)
    return {
        'headers': [s[0] for s in col_specs],
        'aligns':  [s[1] for s in col_specs],
        'widths':  widths,
        'inner_w': inner_w,
    }


def nqi_color(nqi_val: Any) -> str:
    """
    Input:
      - Parameters:
          * nqi_val (int | str): Numeric NQI score 0..6, 'ERR', or 'N/A'.
      - External Sources:
          * Module theme globals GRAY, RED, ORANGE, YELLOW, GREEN, CYAN,
            WHITE, BOLD.

    Objective:
      Resolve the active dark/light-adapted ANSI color escape for an NQI
      score tier, mapping 'ERR' to RED and non-numeric values to GRAY.

    Output:
      - Return (str): ANSI color prefix string.
      - Side Effects: None (pure lookup against current theme globals).

    Example Output:
      "\x1b[38;5;150m"
    """
    if isinstance(nqi_val, str):
        if nqi_val == 'ERR':
            return RED
        if not nqi_val.isdigit():
            return GRAY
        idx = int(nqi_val)
    else:
        idx = int(nqi_val)
    palette = [GRAY, RED, ORANGE, YELLOW, GREEN, CYAN, f'{WHITE}{BOLD}']
    return palette[max(0, min(6, idx))]


def nqi_badge(nqi_val: Any, short: bool = False) -> str:
    """
    Input:
      - Parameters:
          * nqi_val (int | str): NQI score 0..6, 'ERR', or 'N/A'.
          * short (bool): When True, omit the text label and return only the
            3-glyph hexagon/star indicator.
      - External Sources:
          * Module constants NQI_INDICATORS, NQI_LABELS and theme globals.

    Objective:
      Format a theme-adapted NQI badge combining the iconic NNUVA hexagon/star
      tier glyphs with the standardized NQI label (Sub-..Bloat) or semantic
      error/N/A badge.

    Output:
      - Return (str): ANSI-styled NQI badge string.
      - Side Effects: None (pure function).

    Example Output:
      "\x1b[38;5;117m✪✪⬡ Optimal+\x1b[0m"
    """
    if str(nqi_val) == 'ERR':
        return f'{RED}■ ERR{RESET}'
    if not str(nqi_val).isdigit():
        return f'{GRAY}○ N/A{RESET}'
    idx = max(0, min(6, int(nqi_val)))
    col = nqi_color(idx)
    glyph = NQI_INDICATORS[idx]
    lbl = NQI_LABELS[idx]
    if short:
        return f'{col}{glyph}{RESET}'
    return f'{col}{glyph} {lbl}{RESET}'


def res_badge(res_str: str) -> str:
    """
    Input:
      - Parameters:
          * res_str (str): Normalized resolution string ('4K', '1080p',
            '720p', '480p', or empty).
      - External Sources:
          * Module theme globals CYAN, GREEN, YELLOW, GRAY, BOLD, RESET.

    Objective:
      Apply semantic dark/light-safe color styling to a video resolution tier.

    Output:
      - Return (str): ANSI-styled resolution string.
      - Side Effects: None (pure function).

    Example Output:
      "\x1b[38;5;117m\x1b[1m4K\x1b[0m"
    """
    if res_str == '4K':
        return f'{CYAN}{BOLD}4K{RESET}'
    if res_str == '1080p':
        return f'{GREEN}1080p{RESET}'
    if res_str == '720p':
        return f'{YELLOW}720p{RESET}'
    return f'{GRAY}{res_str or "-"}{RESET}'


def hdr_short(hdr_str: str) -> str:
    """
    Input:
      - Parameters:
          * hdr_str (str): Normalized HDR/SDR descriptor from
            parse_ffprobe_data() (e.g., 'DV P8 (HDR10)', 'HDR10+', 'SDR').
      - External Sources:
          * Module theme globals GRAY, MAGENTA, YELLOW, CYAN, RESET.

    Objective:
      Condense dynamic-range labels to fit cleanly in the fixed-width HDR
      table column while highlighting Dolby Vision and HDR10/HDR10+ streams.

    Output:
      - Return (str): Compact ANSI-styled HDR/SDR badge string.
      - Side Effects: None (pure function).

    Example Output:
      "\x1b[38;5;183mDV P8\x1b[0m"
    """
    if not hdr_str or hdr_str == 'SDR':
        return f'{GRAY}SDR{RESET}'
    if 'DV' in hdr_str:
        parts = hdr_str.split(' ')
        dv_tag = f'{parts[0]} {parts[1]}' if len(parts) > 1 else parts[0]
        return f'{MAGENTA}{dv_tag}{RESET}'
    if 'HDR10+' in hdr_str:
        return f'{YELLOW}HDR10+{RESET}'
    if 'HDR10' in hdr_str:
        return f'{YELLOW}HDR10{RESET}'
    return f'{CYAN}{hdr_str}{RESET}'


def fmt_runtime_hm(total_sec: float) -> str:
    """
    Input:
      - Parameters:
          * total_sec (float): Aggregate runtime in seconds.
      - External Sources: None.

    Objective:
      Format cumulative library or folder runtime compactly as 'Xh YYm' or
      'Ym' for banners and folder summary rows.

    Output:
      - Return (str): Compact hour/minute string.
      - Side Effects: None (pure function).

    Example Output:
      "137h 09m"
    """
    h = int(total_sec // 3600)
    m = int((total_sec % 3600) // 60)
    return f'{h}h {m:02d}m' if h else f'{m}m'


def _relative_group(filepath: Path, root_base: Path) -> tuple:
    """
    Input:
      - Parameters:
          * filepath (Path): Resolved absolute path to a discovered video file.
          * root_base (Path): Anchor directory used to group top-level folders.
      - External Sources: None (pure Path arithmetic).

    Objective:
      Compute the (top_folder_name, sub_relative_path) grouping tuple for
      filepath relative to root_base, returning ('(root)', '') for files
      sitting directly inside root_base.

    Output:
      - Return (tuple[str, str]): (group_folder, sub_path).
      - Side Effects: None (pure function).

    Example Output:
      ("Planet.Earth", "Season 01")
    """
    try:
        rel = filepath.parent.relative_to(root_base)
        parts = rel.parts
    except ValueError:
        parts = filepath.parent.parts[-2:] if len(filepath.parent.parts) >= 2 else filepath.parent.parts
    if not parts:
        return ('(root)', '')
    return (parts[0], '/'.join(parts[1:]))


def discover_media_files(
    paths: list,
    find_query: Optional[str] = None,
    on_progress=None,
    cancel_event: Optional[threading.Event] = None,
) -> tuple:
    """
    Input:
      - Parameters:
          * paths (list[str]): Target files, directories, or glob patterns
            (defaults to non-hidden entries in current directory when empty).
          * find_query (str | None): Optional case-insensitive substring/fuzzy
            path filter.
          * on_progress (callable | None): Optional spinner progress callback
            receiving (pct=..., detail=...) during directory traversal.
          * cancel_event (threading.Event | None): Optional cancellation event
            checked during traversal to abort promptly on Ctrl+C.
      - External Sources:
          * Local filesystem via Path.iterdir(), Path.glob(), and iterative
            os.scandir() (follow_symlinks=False, zero stat() on non-videos).

    Objective:
      Discover all unique supported video files under paths using fast
      iterative os.scandir() without following symlink loops, skipping
      hidden/VCS/cache subdirectories and sample clips while emitting live
      throttled discovery progress, then apply optional exact + Levenshtein
      fuzzy --find filtering.

    Output:
      - Return (tuple[list[Path], Path, str, bool]):
          * unique_files: Sorted list of resolved matching video Path objects.
          * root_base: Anchor directory for folder grouping.
          * root_label: Human-readable root label for card banners.
          * fuzzy_used: True if fuzzy fallback was used for find_query.
      - Side Effects: Read-only filesystem traversal.

    Example Output:
      ([PosixPath('/mnt/media/Movie.mkv')], PosixPath('/mnt/media'), '/mnt/media', False)
    """
    # Step 1: Resolve target path list and grouping anchor directory
    if not paths:
        try:
            eff_paths = sorted(f.name for f in Path('.').iterdir() if not f.name.startswith('.'))
        except Exception:
            # Fail-open on unreadable current directory: return empty discovery cleanly.
            eff_paths = []
        root_base = Path.cwd().resolve()
        root_label = str(root_base)
    else:
        eff_paths = list(paths)
        first_p = Path(eff_paths[0])
        root_base = first_p.resolve() if (len(eff_paths) == 1 and first_p.is_dir()) else Path.cwd().resolve()
        root_label = str(first_p.resolve()) if len(eff_paths) == 1 else f'{len(eff_paths)} paths'

    # Step 2: Walk directories via iterative os.scandir() checking extension before stat()
    skip_dirs = {'sample', 'node_modules', '__pycache__', '.git', '.venv', 'venv'}
    sample_re = re.compile(r'(^|[\W_])sample([\W_]|$)')
    files = []
    dirs_seen = 0
    last_report = time.monotonic()
    total_roots = max(1, len(eff_paths))

    for root_idx, p_str in enumerate(eff_paths):
        if cancel_event and cancel_event.is_set():
            raise KeyboardInterrupt
        p = Path(p_str)
        if '*' in p_str or '?' in p_str or not p.exists():
            for f in Path('.').glob(p_str):
                if cancel_event and cancel_event.is_set():
                    raise KeyboardInterrupt
                if is_valid_media(f):
                    files.append(f.resolve())
                elif f.is_dir() and is_valid_dir(f):
                    for sub in f.iterdir():
                        if is_valid_media(sub):
                            files.append(sub.resolve())
            continue
        if p.is_file() and is_valid_media(p):
            files.append(p.resolve())
            continue
        if not (p.is_dir() and is_valid_dir(p)):
            continue

        top_name = p.name or str(p)
        stack = [str(p)]
        while stack:
            if cancel_event and cancel_event.is_set():
                raise KeyboardInterrupt
            cur_dir = stack.pop()
            dirs_seen += 1
            if on_progress and (dirs_seen & 63) == 0:
                now = time.monotonic()
                if now - last_report >= 0.12:
                    last_report = now
                    pct = 2 + int(((root_idx + 0.5) / total_roots) * 14)
                    on_progress(
                        pct=min(16, pct),
                        detail=f'Scanning {top_name} · {dirs_seen:,} dirs · {len(files)} videos',
                    )
            try:
                subdirs = []
                with os.scandir(cur_dir) as it:
                    for entry in it:
                        name = entry.name
                        try:
                            is_dir = entry.is_dir(follow_symlinks=False)
                        except OSError:
                            # Fail-open on broken symlink or transient stat error during scan.
                            continue
                        if is_dir:
                            if name.startswith('.') or name.lower() in skip_dirs:
                                continue
                            subdirs.append(entry.path)
                        else:
                            dot = name.rfind('.')
                            if dot == -1 or name[dot:].lower() not in SUPPORTED_EXTS:
                                continue
                            ep_lower = entry.path.lower()
                            if 'sample' in ep_lower and sample_re.search(ep_lower):
                                continue
                            try:
                                if entry.is_file(follow_symlinks=True):
                                    files.append(Path(entry.path).resolve())
                            except OSError:
                                # Fail-open on unreadable or broken media symlink target.
                                continue
                if subdirs:
                    subdirs.sort(reverse=True)
                    stack.extend(subdirs)
            except OSError:
                # Fail-open on permission-denied or vanished subdirectories during recursive walk.
                continue

    unique_files = sorted(set(files), key=lambda x: str(x).lower())

    # Step 3: Apply optional --find exact filter with Levenshtein fuzzy fallback
    fuzzy_used = False
    if find_query and unique_files:
        tokens = find_query.lower().split()
        exact = [f for f in unique_files if all(t in str(f).lower() for t in tokens)]
        if exact:
            unique_files = exact
        else:
            fuzzy = []
            for f in unique_files:
                pl = str(f).lower()
                words = [w for w in re.split(r'[\s/_.\-\[\]\(\)]+', pl) if w]
                if all(t in pl or _fuzzy_token_match(t, words) for t in tokens):
                    fuzzy.append(f)
            unique_files = fuzzy
            fuzzy_used = bool(fuzzy)

    return unique_files, root_base, root_label, fuzzy_used


def collect_media_telemetry(
    paths: list,
    nqi_audio: bool = False,
    find_query: Optional[str] = None,
    on_progress=None,
    cancel_event: Optional[threading.Event] = None,
) -> dict:
    """
    Input:
      - Parameters:
          * paths (list[str]): Target paths or globs to scan.
          * nqi_audio (bool): Forwarded to analyze_file() to toggle lossless
            audio bonus in NQI scoring.
          * find_query (str | None): Optional --find filter query.
          * on_progress (callable | None): Optional ncrush spinner callback
            accepting (pct=..., detail=...).
          * cancel_event (threading.Event | None): Optional cancellation event
            signaled on Ctrl+C to halt discovery and probing cleanly.
      - External Sources:
          * Local ffprobe cache lazily loaded via global_cache.ensure_loaded().
          * Filesystem discovery via discover_media_files().
          * Concurrent ffprobe/cache probing via ThreadPoolExecutor(analyze_file).
          * Wall-clock timestamp via datetime.datetime.now().

    Objective:
      Lazily load the ffprobe cache, run fast os.scandir() media discovery and
      concurrent ffprobe telemetry probing with live percentage/folder spinner
      updates, persist any dirty cache entries atomically before the spinner
      clears, and return the normalized telemetry bundle.

    Output:
      - Return (dict): Telemetry bundle with keys 'root_label', 'root_base',
        'files', 'find_query', 'fuzzy_used', and 'scanned_at'.
      - Side Effects: Spawns up to MAX_THREADS worker threads executing
        analyze_file() and atomically saves ~/.nnuva/ffprobe_cache.json when
        dirty and caching is enabled.

    Example Output:
      {
          'root_label': '/mnt/shin6/video/documentaries',
          'root_base': '/mnt/shin6/video/documentaries',
          'files': [{'file': 'Ep01.mkv', 'group': 'Planet.Earth', 'nqi_num': 5, ...}],
          'find_query': None,
          'fuzzy_used': False,
          'scanned_at': '22:15:00',
      }
    """
    # Step 1: Lazily load ffprobe cache inside spinner so startup never freezes on a blank terminal
    if global_cache.enabled and not global_cache._loaded:
        if on_progress:
            on_progress(pct=1, detail='Loading ffprobe cache...')
        global_cache.ensure_loaded()

    # Step 2: Discover and filter target video files with live directory progress
    if on_progress:
        on_progress(pct=2, detail='Discovering video files...')

    unique_files, root_base, root_label, fuzzy_used = discover_media_files(
        paths, find_query, on_progress=on_progress, cancel_event=cancel_event
    )
    total = len(unique_files)
    if on_progress:
        on_progress(pct=18, detail=f'Found {total} video files · probing...')

    # Step 3: Probe all discovered files concurrently and attach grouping metadata
    results = []
    if total > 0:
        done = 0
        with ThreadPoolExecutor(max_workers=MAX_THREADS) as ex:
            fut_map = {ex.submit(analyze_file, fp, nqi_audio): fp for fp in unique_files}
            for fut in as_completed(fut_map):
                if cancel_event and cancel_event.is_set():
                    for pending in fut_map:
                        pending.cancel()
                    raise KeyboardInterrupt
                fp = fut_map[fut]
                done += 1
                res = fut.result()
                if not res.get('skip'):
                    grp, sub = _relative_group(fp, root_base)
                    res['abs_path'] = str(fp)
                    res['group'] = grp
                    res['top_dir'] = grp
                    res['sub_path'] = sub
                    res['nqi_num'] = int(res['NQI']) if str(res.get('NQI', '')).isdigit() else -1
                    results.append(res)
                if on_progress and (done == total or done % max(1, total // 40) == 0):
                    pct = 18 + int((done / total) * 78)
                    on_progress(pct=pct, detail=f'{done}/{total} · {fp.parent.name}')

    # Step 4: Sort results and atomically flush dirty cache inside the active spinner
    results.sort(key=lambda r: (r['group'].lower(), r['sub_path'].lower(), r['file'].lower()))
    if global_cache.enabled and global_cache.is_dirty:
        if on_progress:
            on_progress(pct=98, detail='Saving cache...')
        global_cache.save()

    if on_progress:
        on_progress(pct=100, detail=f'{len(results)} files analyzed')

    return {
        'root_label': root_label,
        'root_base': str(root_base),
        'files': results,
        'find_query': find_query,
        'fuzzy_used': fuzzy_used,
        'scanned_at': datetime.datetime.now().strftime('%H:%M:%S'),
    }


def compute_stats(files: list) -> dict:
    """
    Input:
      - Parameters:
          * files (list[dict]): Parsed media telemetry dicts from
            collect_media_telemetry().
      - External Sources: None.

    Objective:
      Aggregate file counts, byte size, cumulative duration, NQI 0-6 bucket
      counts, quality tier rollups (optimal/acceptable/sub/bloat/errors), and
      resolution/codec/HDR frequency tables for banners and summary views.

    Output:
      - Return (dict): Aggregate statistics dictionary containing 'count',
        'total_bytes', 'total_dur', 'nqi_counts', 'res_counts',
        'codec_counts', 'hdr_counts', 'optimal', 'acceptable', 'sub',
        'bloat', and 'errors'.
      - Side Effects: None (pure function).

    Example Output:
      {'count': 163, 'total_bytes': 1185000000000, 'optimal': 40, 'sub': 106, 'bloat': 0, ...}
    """
    valid = [r for r in files if not r.get('error')]
    total_bytes = sum(r['size_bytes'] for r in files)
    total_dur = sum(r.get('duration_sec', 0) or 0 for r in valid)
    nqi_counts = defaultdict(int)
    res_counts = defaultdict(int)
    codec_counts = defaultdict(int)
    hdr_counts = defaultdict(int)
    for r in valid:
        if r.get('nqi_num', -1) >= 0:
            nqi_counts[r['nqi_num']] += 1
        if r.get('RES'):
            res_counts[r['RES']] += 1
        if r.get('VIDEO'):
            codec_counts[r['VIDEO']] += 1
        if r.get('HDR'):
            hdr_counts[r['HDR']] += 1
    return {
        'count': len(files),
        'total_bytes': total_bytes,
        'total_dur': total_dur,
        'nqi_counts': dict(nqi_counts),
        'res_counts': dict(res_counts),
        'codec_counts': dict(codec_counts),
        'hdr_counts': dict(hdr_counts),
        'optimal': nqi_counts[4] + nqi_counts[5],
        'acceptable': nqi_counts[3],
        'sub': nqi_counts[0] + nqi_counts[1] + nqi_counts[2],
        'bloat': nqi_counts[6],
        'errors': sum(1 for r in files if r.get('error')),
    }


def build_folder_agg(group_name: str, items: list) -> dict:
    """
    Input:
      - Parameters:
          * group_name (str): Top-level folder name.
          * items (list[dict]): Parsed media records belonging to group_name.
      - External Sources: None.

    Objective:
      Summarize a multi-file media folder into a single collapsible folder
      record with cumulative size, cumulative runtime, rounded mean NQI, and
      dominant resolution/codec/HDR metadata.

    Output:
      - Return (dict): Folder aggregate dict with keys 'name', 'files',
        'count', 'total_bytes', 'total_dur', 'avg_nqi', 'top_res', 'top_vid',
        and 'top_hdr'.
      - Side Effects: None (pure function).

    Example Output:
      {'name': 'Planet.Earth', 'count': 25, 'total_bytes': 320000000000, 'avg_nqi': 3, ...}
    """
    total_bytes = sum(r['size_bytes'] for r in items)
    total_dur = sum(r.get('duration_sec', 0) or 0 for r in items if not r.get('error'))
    valid_nqis = [r['nqi_num'] for r in items if r.get('nqi_num', -1) >= 0]
    avg_nqi = int(round(sum(valid_nqis) / len(valid_nqis))) if valid_nqis else -1
    res_c, vid_c, hdr_c = defaultdict(int), defaultdict(int), defaultdict(int)
    for r in items:
        if r.get('RES'): res_c[r['RES']] += 1
        if r.get('VIDEO'): vid_c[r['VIDEO']] += 1
        if r.get('HDR'): hdr_c[r['HDR']] += 1
    return {
        'name': group_name,
        'files': items,
        'count': len(items),
        'total_bytes': total_bytes,
        'total_dur': total_dur,
        'avg_nqi': avg_nqi,
        'top_res': max(res_c.items(), key=lambda x: x[1])[0] if res_c else '-',
        'top_vid': max(vid_c.items(), key=lambda x: x[1])[0] if vid_c else '-',
        'top_hdr': max(hdr_c.items(), key=lambda x: x[1])[0] if hdr_c else 'SDR',
    }


def apply_filter_and_sort(
    files: list,
    filter_query: str = '',
    quick_filter: Optional[str] = None,
    sort_key: str = 'name',
) -> list:
    """
    Input:
      - Parameters:
          * files (list[dict]): Full media file list from telemetry.
          * filter_query (str): Live '/' substring filter matched against
            filename, folder, codec, resolution, and HDR string.
          * quick_filter (str | None): Optional quick-filter slug ('sub',
            'opt', 'bloat', '4k', or None).
          * sort_key (str): Sort mode ('name', 'size', 'nqi_asc', 'nqi_desc').
      - External Sources: None.

    Objective:
      Filter and order media file records according to active interactive
      filters and sort mode without mutating the source list.

    Output:
      - Return (list[dict]): New filtered and sorted list of media records.
      - Side Effects: None (pure function).

    Example Output:
      [{'file': 'Movie.2160p.mkv', 'size_bytes': 24500000000, 'nqi_num': 5, ...}]
    """
    out = files
    if quick_filter == 'sub':
        out = [r for r in out if 0 <= r.get('nqi_num', -1) <= 2]
    elif quick_filter == 'opt':
        out = [r for r in out if r.get('nqi_num', -1) in (4, 5)]
    elif quick_filter == 'bloat':
        out = [r for r in out if r.get('nqi_num', -1) == 6]
    elif quick_filter == '4k':
        out = [r for r in out if r.get('RES') == '4K']

    if filter_query:
        q = filter_query.lower().strip()
        out = [
            r for r in out
            if q in r['file'].lower()
            or q in r.get('group', '').lower()
            or q in r.get('VIDEO', '').lower()
            or q in r.get('RES', '').lower()
            or q in r.get('HDR', '').lower()
        ]

    if sort_key == 'size':
        return sorted(out, key=lambda r: -r['size_bytes'])
    if sort_key == 'nqi_asc':
        return sorted(out, key=lambda r: (99 if r.get('nqi_num', -1) < 0 else r['nqi_num'], -r['size_bytes']))
    if sort_key == 'nqi_desc':
        return sorted(out, key=lambda r: (-r.get('nqi_num', -1), -r['size_bytes']))
    return sorted(out, key=lambda r: (r.get('group', '').lower(), r.get('sub_path', '').lower(), r['file'].lower()))


def build_overview_entries(
    files: list,
    collapsed_folders: set,
    interactive: bool = True,
    sort_key: str = 'name',
) -> list:
    """
    Input:
      - Parameters:
          * files (list[dict]): Filtered and sorted media file records.
          * collapsed_folders (set[str]): Folder names currently folded.
          * interactive (bool): Append anchored [a] Summary and [c] Cache
            action bars when True.
          * sort_key (str): Active sort order applied to folder aggregates.
      - External Sources: None.

    Objective:
      Build the flat navigable L0 Overview row list pairing collapsible group
      folders (▸/▾) with their visible tree children (├─/└─), followed by
      anchored bottom action bars in interactive mode.

    Output:
      - Return (list[tuple[str, Any, dict]]): Ordered (entry_type, payload,
        meta) tuples where entry_type is 'folder', 'file', 'summary_bar', or
        'cache_bar'.
      - Side Effects: None (pure function).

    Example Output:
      [('folder', {'name': 'Planet.Earth', ...}, {'collapsed': True}), ('summary_bar', None, {})]
    """
    grouped = defaultdict(list)
    for r in files:
        grouped[r.get('group', '(root)')].append(r)

    aggs = [build_folder_agg(g, items) for g, items in grouped.items()]
    if sort_key == 'size':
        aggs.sort(key=lambda a: -a['total_bytes'])
    elif sort_key == 'nqi_asc':
        aggs.sort(key=lambda a: (99 if a['avg_nqi'] < 0 else a['avg_nqi'], -a['total_bytes']))
    elif sort_key == 'nqi_desc':
        aggs.sort(key=lambda a: (-a['avg_nqi'], -a['total_bytes']))
    else:
        aggs.sort(key=lambda a: (0 if a['name'] == '(root)' else 1, a['name'].lower()))

    entries = []
    for agg in aggs:
        if agg['name'] == '(root)' or (agg['count'] == 1 and not agg['files'][0].get('sub_path')):
            for r in agg['files']:
                entries.append(('file', r, {'tree': None}))
        else:
            is_col = agg['name'] in collapsed_folders
            entries.append(('folder', agg, {'collapsed': is_col}))
            if not is_col:
                f_list = agg['files']
                for i, r in enumerate(f_list):
                    tree_pos = 'last' if i == len(f_list) - 1 else 'mid'
                    entries.append(('file', r, {'tree': tree_pos}))

    if interactive:
        entries.append(('summary_bar', None, {}))
        entries.append(('cache_bar', None, {}))
    return entries


def render_checkpoint_block(
    meta: dict,
    inner_w: int,
    checkpoint_btn: int,
    show_action_info: bool,
    indent: str = '  ',
) -> tuple:
    """
    Input:
      - Parameters:
          * meta (dict): Checkpoint descriptor with keys 'title', 'risk',
            'cmd_str', 'info', and 'impact'.
          * inner_w (int): Exact inner box width.
          * checkpoint_btn (int): Focused horizontal button index (0=Yes,
            1=No, 2=Info).
          * show_action_info (bool): Toggle verbose scope/impact details.
          * indent (str): Leading margin spaces (default '  ').
      - External Sources:
          * Module theme globals DARK_GRAY, YELLOW, GRAY, WHITE, CYAN, GREEN,
            RED, BG_SEL, BOLD, RESET.

    Objective:
      Render the canonical dockver/mdamn Level 2 Safe Action Checkpoint card
      showing action title, risk badge, wrapped command/action preview,
      toggleable impact details, horizontal [Yes] / [No] / [Info] buttons,
      and closing border with animated ⬡/⬢ signature.

    Output:
      - Return (tuple[list[str], int]): (boxed_lines, button_row_offset).
      - Side Effects: None (pure rendering function).

    Example Output:
      (['  ├──...──┤', '  │ Action Checkpoint: ... │', ..., '  ╰──...⬡─╯'], 9)
    """
    lines = []
    lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(f'{BOLD}{YELLOW}Action Checkpoint: {meta["title"]}{RESET}', inner_w, DARK_GRAY, indent))
    lines.append(render_full_span_row(f'  {meta["risk"]}', inner_w, DARK_GRAY, indent))
    for ci, cln in enumerate(textwrap.wrap(meta['cmd_str'], width=max(40, inner_w - 16))):
        prefix = f'  {GRAY}Action:{RESET}  ' if ci == 0 else '           '
        lines.append(render_full_span_row(f'{prefix}{WHITE}{cln}{RESET}', inner_w, DARK_GRAY, indent))

    if show_action_info:
        lines.append(render_full_span_row('', inner_w, DARK_GRAY, indent))
        for wln in textwrap.wrap(meta['info'], width=max(40, inner_w - 10)):
            lines.append(render_full_span_row(f'  {GRAY}{wln}{RESET}', inner_w, DARK_GRAY, indent))
        lines.append(render_full_span_row(f'  {CYAN}Impact:{RESET}  {WHITE}{meta["impact"]}{RESET}', inner_w, DARK_GRAY, indent))

    lines.append(render_full_span_row('', inner_w, DARK_GRAY, indent))
    btns = [
        (' Yes, Execute (y) ', GREEN),
        (' No, Cancel (n) ',   RED),
        (' Toggle Info (i) ',  CYAN),
    ]
    btn_parts = []
    for b_i, (b_lbl, b_col) in enumerate(btns):
        if b_i == checkpoint_btn:
            btn_parts.append(f'{BG_SEL}{BOLD}{b_col}[{b_lbl}]{RESET}')
        else:
            btn_parts.append(f'{DARK_GRAY}[{RESET}{GRAY}{b_lbl}{DARK_GRAY}]{RESET}')
    sel_offset = len(lines)
    lines.append(render_full_span_row('  ' + '   '.join(btn_parts), inner_w, DARK_GRAY, indent))
    lines.append(render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, indent, sig=True, sig_animated=True))
    return lines, sel_offset


def render_overview_card(
    telemetry: dict,
    filtered_files: list,
    layout: dict,
    collapsed_folders: set,
    cursor_idx: int = 0,
    interactive: bool = False,
    filter_query: str = '',
    quick_filter: Optional[str] = None,
    sort_key: str = 'name',
    indent: str = '  ',
) -> tuple:
    """
    Input:
      - Parameters:
          * telemetry (dict): Full media scan telemetry from
            collect_media_telemetry().
          * filtered_files (list[dict]): Active filtered/sorted media rows.
          * layout (dict): Table geometry from compute_nnuva_layout().
          * collapsed_folders (set[str]): Folded folder names.
          * cursor_idx (int): Highlighted entry index in interactive mode.
          * interactive (bool): True for TUI mode (selection cursor, anchored
            [a]/[c] bars, 2-row hover preview, animated marker); False for
            -l/--list static mode (compact breakdown + cache footers + static
            ⬡ marker).
          * filter_query (str): Active '/' filter string.
          * quick_filter (str | None): Active quick-filter tag.
          * sort_key (str): Active sort mode key.
          * indent (str): Leading margin spaces (default '  ').
      - External Sources:
          * Module global_cache metadata (filepath, data count, enabled) and
            theme globals.

    Objective:
      Render the Level 0 Library Overview rounded-box card with exact outer
      alignment across banner, adaptive column headers, collapsible folders,
      tree children, and either interactive action bars + 2-row preview strip
      or static -l/--list footers.

    Output:
      - Return (tuple[list[str], int, list[tuple]]): (lines, sel_line_idx,
        entries).
      - Side Effects: Read-only stat() on ~/.nnuva/ffprobe_cache.json if
        present.

    Example Output:
      (['  ╭──────...──────╮', '  │ NNUVA — ... │', ..., '  ╰──...⬡─╯'], 5, [...])
    """
    # Step 1: Build top banner and adaptive grid header
    widths = layout['widths']
    aligns = layout['aligns']
    inner_w = layout['inner_w']
    extended = (len(widths) == 9)
    stats = compute_stats(filtered_files)
    entries = build_overview_entries(filtered_files, collapsed_folders, interactive=interactive, sort_key=sort_key)

    lines = []
    sel_line_idx = 0
    selected_entry = None

    parts = [
        f'{WHITE}{stats["count"]} files{RESET}',
        f'{WHITE}{format_size(stats["total_bytes"])}{RESET}',
        f'{GRAY}~{fmt_runtime_hm(stats["total_dur"])}{RESET}',
        f'{GREEN}{stats["optimal"]} optimal{RESET}',
    ]
    if stats['acceptable']:
        parts.append(f'{YELLOW}{stats["acceptable"]} ok{RESET}')
    if stats['sub']:
        parts.append(f'{ORANGE}{stats["sub"]} sub{RESET}')
    if stats['bloat']:
        parts.append(f'{WHITE}{BOLD}{stats["bloat"]} bloat{RESET}')
    if stats['errors']:
        parts.append(f'{RED}{stats["errors"]} err{RESET}')

    tags = []
    if quick_filter:
        tags.append(f'{YELLOW}[FILTER: {quick_filter.upper()}]{RESET}')
    if filter_query:
        tags.append(f'{CYAN}[/{filter_query}]{RESET}')
    if sort_key != 'name':
        tags.append(f'{BLUE}[SORT: {dict(SORT_MODES).get(sort_key, sort_key)}]{RESET}')
    tag_str = ('  ' + ' '.join(tags)) if tags else ''

    banner = (
        f'{BOLD}{WHITE}NNUVA{RESET} {GRAY}— {telemetry["root_label"]} · '
        + f' {DARK_GRAY}·{RESET} '.join(parts) + tag_str
    )

    lines.append(render_junction_line([], [inner_w - 2], '╭', '╮', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(banner, inner_w, DARK_GRAY, indent))
    lines.append(render_junction_line([inner_w - 2], widths, '├', '┤', '─', DARK_GRAY, indent))
    lines.append(render_grid_row([f'{BOLD}{WHITE}{h}{RESET}' for h in layout['headers']], widths, aligns, DARK_GRAY, indent))
    lines.append(render_junction_line(widths, widths, '├', '┤', '─', DARK_GRAY, indent))

    # Step 2: Render collapsible folders and file tree rows
    grid_entries = [e for e in entries if e[0] not in ('summary_bar', 'cache_bar')]
    if not grid_entries:
        lines.append(render_full_span_row(f'{YELLOW}■ No video files match the current filter.{RESET}', inner_w, DARK_GRAY, indent))
    else:
        for e_idx, (etype, eobj, emeta) in enumerate(grid_entries):
            is_sel = (interactive and e_idx == cursor_idx)
            if is_sel:
                sel_line_idx = len(lines)
                selected_entry = (etype, eobj, emeta)
            ptr = row_prefix(is_sel, interactive)

            if etype == 'folder':
                agg = eobj
                arrow = '▸' if emeta['collapsed'] else '▾'
                name_cell = f'{ptr}{CYAN}{BOLD}{arrow} {agg["name"]}/{RESET} {GRAY}({agg["count"]}){RESET}'
                if extended:
                    row_cells = [
                        name_cell,
                        f'{WHITE}{format_size(agg["total_bytes"])}{RESET}',
                        f'{GRAY}{fmt_runtime_hm(agg["total_dur"])}{RESET}',
                        res_badge(agg['top_res']),
                        f'{GRAY}{agg["top_vid"]}{RESET}',
                        f'{GRAY}-{RESET}',
                        f'{GRAY}-{RESET}',
                        hdr_short(agg['top_hdr']),
                        nqi_badge(agg['avg_nqi']),
                    ]
                else:
                    row_cells = [
                        name_cell,
                        f'{WHITE}{format_size(agg["total_bytes"])}{RESET}',
                        f'{GRAY}{fmt_runtime_hm(agg["total_dur"])}{RESET}',
                        res_badge(agg['top_res']),
                        f'{GRAY}{agg["top_vid"]}{RESET}',
                        hdr_short(agg['top_hdr']),
                        nqi_badge(agg['avg_nqi']),
                    ]
                lines.append(render_grid_row(row_cells, widths, aligns, DARK_GRAY, indent, selected=is_sel))
            else:
                r = eobj
                tree = emeta.get('tree')
                disp_name = f'{r["sub_path"]}/{r["file"]}' if (tree and r.get('sub_path')) else r['file']
                if tree == 'mid':
                    lbl = f'{DARK_GRAY}├─{RESET} {WHITE}{BOLD if is_sel else ""}{disp_name}{RESET}'
                elif tree == 'last':
                    lbl = f'{DARK_GRAY}└─{RESET} {WHITE}{BOLD if is_sel else ""}{disp_name}{RESET}'
                else:
                    lbl = f'{WHITE}{BOLD if is_sel else ""}{disp_name}{RESET}'
                if extended:
                    row_cells = [
                        f'{ptr}{lbl}',
                        f'{WHITE}{r["SIZE"]}{RESET}',
                        f'{GRAY}{r.get("DUR", "-")}{RESET}',
                        res_badge(r.get('RES', '')),
                        f'{WHITE}{r.get("VIDEO", "-")}{RESET}',
                        f'{GRAY}{r.get("BITRATE", "-")}{RESET}',
                        f'{GRAY}{r.get("AUDIO", "-")}{RESET}',
                        hdr_short(r.get('HDR', 'SDR')),
                        nqi_badge(r.get('NQI', '')),
                    ]
                else:
                    row_cells = [
                        f'{ptr}{lbl}',
                        f'{WHITE}{r["SIZE"]}{RESET}',
                        f'{GRAY}{r.get("DUR", "-")}{RESET}',
                        res_badge(r.get('RES', '')),
                        f'{WHITE}{r.get("VIDEO", "-")}{RESET}',
                        hdr_short(r.get('HDR', 'SDR')),
                        nqi_badge(r.get('NQI', '')),
                    ]
                lines.append(render_grid_row(row_cells, widths, aligns, DARK_GRAY, indent, selected=is_sel))

    # Step 3: Render interactive anchored bars + 2-row hover preview OR static -l footers
    global_cache.ensure_loaded()
    c_path = global_cache.filepath
    c_sz = format_size(c_path.stat().st_size) if c_path.exists() else '0B'
    c_cnt = len(global_cache.data)

    if interactive:
        lines.append(render_junction_line(widths if grid_entries else [inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))

        sum_idx = len(grid_entries)
        is_sum_sel = (cursor_idx == sum_idx)
        if is_sum_sel:
            sel_line_idx = len(lines)
            selected_entry = ('summary_bar', stats, {})
        sum_ptr = row_prefix(is_sum_sel, True)
        sum_hint = f'  {CYAN}[Enter: Open Breakdown & Quick-Filters]{RESET}' if is_sum_sel else ''
        top_res_s = ' · '.join(f'{k}={v}' for k, v in sorted(stats['res_counts'].items(), key=lambda x: -x[1])[:3])
        sum_line = (
            f'{sum_ptr}{YELLOW}{BOLD}[a] Quality Summary & NQI Breakdown{RESET}  '
            f'{GRAY}{top_res_s} · {stats["optimal"]} optimal · {stats["sub"]} sub{RESET}{sum_hint}'
        )
        lines.append(render_full_span_row(sum_line, inner_w, DARK_GRAY, indent, bg=(BG_SEL if is_sum_sel else '')))

        cache_idx = len(grid_entries) + 1
        is_c_sel = (cursor_idx == cache_idx)
        if is_c_sel:
            sel_line_idx = len(lines)
            selected_entry = ('cache_bar', None, {})
        c_ptr = row_prefix(is_c_sel, True)
        c_hint = f'  {CYAN}[Enter: Inspect & Prune]{RESET}' if is_c_sel else ''
        c_mode = 'persistent' if global_cache.enabled else 'in-memory'
        c_line = (
            f'{c_ptr}{GREEN}{BOLD}[c] Cache & Library Hygiene{RESET}  '
            f'{GRAY}{c_sz} ffprobe cache · {c_cnt:,} entries · {c_mode}{RESET}{c_hint}'
        )
        lines.append(render_full_span_row(c_line, inner_w, DARK_GRAY, indent, bg=(BG_SEL if is_c_sel else '')))

        lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
        if selected_entry is None:
            p1 = f'{GRAY}Select a folder or video file to preview full stream telemetry.{RESET}'
            p2 = f'{DARK_GRAY}Tip: press / to filter, s to sort, Space to fold/expand, e to toggle all folders.{RESET}'
        elif selected_entry[0] == 'folder':
            agg = selected_entry[1]
            st = compute_stats(agg['files'])
            p1 = (
                f'{CYAN}{BOLD}{agg["name"]}/{RESET}  {GRAY}({agg["count"]} files · '
                f'{format_size(agg["total_bytes"])} · ~{fmt_runtime_hm(agg["total_dur"])}){RESET}'
            )
            p2 = (
                f'{GRAY}Quality:{RESET} {GREEN}{st["optimal"]} optimal{RESET} · '
                f'{YELLOW}{st["acceptable"]} acceptable{RESET} · {ORANGE}{st["sub"]} sub{RESET}  '
                f'{DARK_GRAY}│{RESET}  {CYAN}[Enter: Focus Folder · Space: Fold/Expand]{RESET}'
            )
        elif selected_entry[0] == 'file':
            r = selected_entry[1]
            p1 = (
                f'{WHITE}{BOLD}{r["file"]}{RESET}  {DARK_GRAY}│{RESET}  '
                f'{GRAY}Bitrate:{RESET} {WHITE}{r.get("BITRATE", "-")}{RESET}  '
                f'{GRAY}FPS:{RESET} {WHITE}{r.get("FPS", "-")}{RESET}  '
                f'{GRAY}Depth:{RESET} {WHITE}{r.get("DEPTH", "-")}{RESET}'
            )
            p2 = (
                f'{GRAY}Audio:{RESET} {WHITE}{r.get("AUDIO", "-")}{RESET}  '
                f'{GRAY}Subs:{RESET} {WHITE}{r.get("SUBS") or "None"}{RESET}  '
                f'{GRAY}Lang:{RESET} {GRAY}{r.get("LANG") or "-"}{RESET}  '
                f'{DARK_GRAY}│{RESET}  {CYAN}[Enter: Deep Stream Inspector]{RESET}'
            )
        elif selected_entry[0] == 'summary_bar':
            p1 = f'{YELLOW}{BOLD}Quality Summary & Analytics{RESET}  {GRAY}— NQI 0–6 histogram, Resolution, Codec & HDR distributions{RESET}'
            p2 = f'{GRAY}Includes 1-key quick-filters to isolate Sub-optimal, Optimal+, Bloat, or 4K files.{RESET}'
        else:
            p1 = f'{GREEN}{BOLD}Cache & Library Hygiene{RESET}  {GRAY}— {global_cache.filepath}{RESET}'
            p2 = f'{GRAY}Inspect instance identity, cache footprint, or safely prune deleted/moved file entries.{RESET}'

        lines.append(render_full_span_row(p1, inner_w, DARK_GRAY, indent))
        lines.append(render_full_span_row(p2, inner_w, DARK_GRAY, indent))
        lines.append(render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, indent, sig=True, sig_animated=True))
    else:
        lines.append(render_junction_line(widths if grid_entries else [inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
        res_s = ' · '.join(f'{k}={v}' for k, v in sorted(stats['res_counts'].items(), key=lambda x: -x[1]))
        cod_s = ' · '.join(f'{k}={v}' for k, v in sorted(stats['codec_counts'].items(), key=lambda x: -x[1]))
        hdr_s = ' · '.join(f'{k}={v}' for k, v in sorted(stats['hdr_counts'].items(), key=lambda x: -x[1])[:3])
        lines.append(render_full_span_row(
            f'{BOLD}{WHITE}Breakdown:{RESET}  {GRAY}Res:{RESET} {WHITE}{res_s or "-"}{RESET}  '
            f'{DARK_GRAY}│{RESET}  {GRAY}Codec:{RESET} {WHITE}{cod_s or "-"}{RESET}  '
            f'{DARK_GRAY}│{RESET}  {GRAY}HDR:{RESET} {WHITE}{hdr_s or "-"}{RESET}',
            inner_w, DARK_GRAY, indent
        ))
        lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
        added = global_cache.additions_this_session
        add_note = f' (+{added} cached)' if (global_cache.enabled and added > 0) else ('' if global_cache.enabled else ' · in-memory')
        lines.append(render_full_span_row(
            f'{GRAY}Cache: {c_sz} ({c_cnt:,} entries{add_note})  │  '
            f'Run interactively (without -l) for L0→L1→L2 drill-down & stream inspector{RESET}',
            inner_w, DARK_GRAY, indent
        ))
        lines.append(render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, indent, sig=True, sig_animated=False))

    return lines, sel_line_idx, entries


def render_focused_folder_view(
    agg: dict,
    layout: dict,
    cursor_idx: int = 0,
    sort_key: str = 'name',
    indent: str = '  ',
) -> tuple:
    """
    Input:
      - Parameters:
          * agg (dict): Folder aggregate dict from build_folder_agg().
          * layout (dict): Table geometry from compute_nnuva_layout().
          * cursor_idx (int): Active selection index (0 is always '..').
          * sort_key (str): Active sort mode applied to child files.
          * indent (str): Leading margin spaces (default '  ').
      - External Sources:
          * Module theme globals.

    Objective:
      Render the Level 1 Focused Folder card isolating only the selected
      folder's media files with a mandatory selectable '.. (Back to Overview)'
      row at index 0 and a 2-row hover preview strip at the bottom.

    Output:
      - Return (tuple[list[str], int, list[dict]]): (lines, sel_line_idx,
        sorted_folder_files).
      - Side Effects: None (pure rendering function).

    Example Output:
      (['  ╭──────...──────╮', '  │ ▾ Planet.Earth/ ... │', ..., '  ╰──...⬡─╯'], 6, [...])
    """
    # Step 1: Build focused folder header and grid header
    widths = layout['widths']
    aligns = layout['aligns']
    inner_w = layout['inner_w']
    extended = (len(widths) == 9)
    files = apply_filter_and_sort(agg['files'], sort_key=sort_key)
    st = compute_stats(files)

    lines = []
    sel_line_idx = 0

    lines.append(render_junction_line([], [inner_w - 2], '╭', '╮', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(
        f'{CYAN}{BOLD}▾ {agg["name"]}/{RESET}  {GRAY}({st["count"]} files · {format_size(st["total_bytes"])} · '
        f'~{fmt_runtime_hm(st["total_dur"])}){RESET}  {DARK_GRAY}│{RESET}  {nqi_badge(agg["avg_nqi"])}',
        inner_w, DARK_GRAY, indent
    ))
    lines.append(render_junction_line([inner_w - 2], widths, '├', '┤', '─', DARK_GRAY, indent))
    lines.append(render_grid_row([f'{BOLD}{WHITE}{h}{RESET}' for h in layout['headers']], widths, aligns, DARK_GRAY, indent))
    lines.append(render_junction_line(widths, widths, '├', '┤', '─', DARK_GRAY, indent))

    # Step 2: Render mandatory '..' back row at index 0 followed by child video rows
    is_back_sel = (cursor_idx == 0)
    if is_back_sel:
        sel_line_idx = len(lines)
    back_cells = [f'{row_prefix(is_back_sel, True)}{CYAN}{BOLD}..{RESET} {GRAY}(Back to Overview){RESET}'] + [''] * (len(widths) - 1)
    lines.append(render_grid_row(back_cells, widths, aligns, DARK_GRAY, indent, selected=is_back_sel))

    selected_file = None
    for idx, r in enumerate(files, start=1):
        is_sel = (cursor_idx == idx)
        if is_sel:
            sel_line_idx = len(lines)
            selected_file = r
        disp_name = f'{r["sub_path"]}/{r["file"]}' if r.get('sub_path') else r['file']
        if extended:
            row_cells = [
                f'{row_prefix(is_sel, True)}{WHITE}{BOLD if is_sel else ""}{disp_name}{RESET}',
                f'{WHITE}{r["SIZE"]}{RESET}',
                f'{GRAY}{r.get("DUR", "-")}{RESET}',
                res_badge(r.get('RES', '')),
                f'{WHITE}{r.get("VIDEO", "-")}{RESET}',
                f'{GRAY}{r.get("BITRATE", "-")}{RESET}',
                f'{GRAY}{r.get("AUDIO", "-")}{RESET}',
                hdr_short(r.get('HDR', 'SDR')),
                nqi_badge(r.get('NQI', '')),
            ]
        else:
            row_cells = [
                f'{row_prefix(is_sel, True)}{WHITE}{BOLD if is_sel else ""}{disp_name}{RESET}',
                f'{WHITE}{r["SIZE"]}{RESET}',
                f'{GRAY}{r.get("DUR", "-")}{RESET}',
                res_badge(r.get('RES', '')),
                f'{WHITE}{r.get("VIDEO", "-")}{RESET}',
                hdr_short(r.get('HDR', 'SDR')),
                nqi_badge(r.get('NQI', '')),
            ]
        lines.append(render_grid_row(row_cells, widths, aligns, DARK_GRAY, indent, selected=is_sel))

    # Step 3: Render 2-row hover preview strip and signed bottom border
    lines.append(render_junction_line(widths, [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
    if selected_file:
        r = selected_file
        p1 = (
            f'{GRAY}Bitrate:{RESET} {WHITE}{r.get("BITRATE", "-")}{RESET}  '
            f'{GRAY}FPS:{RESET} {WHITE}{r.get("FPS", "-")}{RESET}  '
            f'{GRAY}Depth:{RESET} {WHITE}{r.get("DEPTH", "-")}{RESET}  '
            f'{GRAY}Audio:{RESET} {WHITE}{r.get("AUDIO", "-")}{RESET}'
        )
        p2 = (
            f'{GRAY}Subs:{RESET} {WHITE}{r.get("SUBS") or "None"}{RESET}  '
            f'{GRAY}Lang:{RESET} {GRAY}{r.get("LANG") or "-"}{RESET}  '
            f'{DARK_GRAY}│{RESET}  {CYAN}[Enter: Inspect File · s: Sort · Esc: Back]{RESET}'
        )
    else:
        p1 = f'{CYAN}.. (Back to Overview){RESET}  {GRAY}Press Enter, Esc, b, or ← to return to the Library Overview.{RESET}'
        p2 = f'{GRAY}Folder NQI:{RESET} {GREEN}{st["optimal"]} optimal{RESET} · {YELLOW}{st["acceptable"]} acceptable{RESET} · {ORANGE}{st["sub"]} sub{RESET}'
    lines.append(render_full_span_row(p1, inner_w, DARK_GRAY, indent))
    lines.append(render_full_span_row(p2, inner_w, DARK_GRAY, indent))
    lines.append(render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, indent, sig=True, sig_animated=True))
    return lines, sel_line_idx, files


def _load_raw_streams(filepath: str) -> list:
    """
    Input:
      - Parameters:
          * filepath (str): Absolute path to the video file being inspected.
      - External Sources:
          * In-memory global_cache lookup (preferred, zero subprocess cost).
          * Read-only ffprobe subprocess (10s timeout) on cache miss.

    Objective:
      Retrieve the raw list of ffprobe stream dictionaries for the inline
      stream diagnostics view inside the Level 1 File Inspector.

    Output:
      - Return (list[dict]): List of ffprobe stream dicts, or [] on error.
      - Side Effects: Read-only stat() and optional ffprobe invocation.

    Example Output:
      [{'codec_type': 'video', 'codec_name': 'hevc', 'width': 3840, 'height': 2160}]
    """
    fp = Path(filepath)
    try:
        st = fp.stat()
        key = f'v{CACHE_VERSION}_{fp.absolute()}_{st.st_size}_{st.st_mtime}'
        raw = global_cache.get(key)
    except OSError:
        raw = None
    if raw is None:
        cmd = [
            'ffprobe', '-v', 'error', '-show_entries',
            'format=duration,bit_rate:stream=index,codec_type,codec_name,width,height,channels,r_frame_rate,pix_fmt:stream_tags=language,title',
            '-print_format', 'json', str(fp),
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            raw = json.loads(proc.stdout)
        except Exception:
            # Fail-open on stream diagnostic probe error: display empty track list without crashing the TUI.
            return []
    return raw.get('streams', [])


def render_focused_file_view(
    r: dict,
    layout: dict,
    sub_idx: int = 0,
    show_streams: bool = False,
    l2_act: Optional[str] = None,
    checkpoint_btn: int = 1,
    show_action_info: bool = True,
    status_msg: Optional[tuple] = None,
    indent: str = '  ',
) -> tuple:
    """
    Input:
      - Parameters:
          * r (dict): Parsed media telemetry dict for the focused video file.
          * layout (dict): Table geometry from compute_nnuva_layout().
          * sub_idx (int): Highlighted L1 action index (0..3).
          * show_streams (bool): Toggle inline raw ffprobe stream listing.
          * l2_act (str | None): Active L2 checkpoint action key ('reprobe'
            or None).
          * checkpoint_btn (int): Active L2 checkpoint button index.
          * show_action_info (bool): Toggle L2 checkpoint detail paragraph.
          * status_msg (tuple[bool, str] | None): Optional (ok, msg) banner.
          * indent (str): Leading margin spaces (default '  ').
      - External Sources:
          * Optional raw stream metadata via _load_raw_streams() when
            show_streams is True.

    Objective:
      Render the Level 1 Focused Video File Inspector (styled after dockver's
      service view and mdamn's disk view) displaying full container, video,
      audio, subtitle, and NQI telemetry plus either the L2 Re-probe
      Checkpoint or L1 diagnostic actions.

    Output:
      - Return (tuple[list[str], int]): (boxed_lines, sel_line_idx).
      - Side Effects: Read-only stream lookup when show_streams is True.

    Example Output:
      (['  ╭──────...──────╮', '  │ Movie.2160p.mkv │ 4K │ ✪✪⬡ Optimal+ │', ..., '  ╰──...⬡─╯'], 11)
    """
    # Step 1: Render file identity header and full technical stream telemetry
    inner_w = layout['inner_w']
    lines = []
    sel_line_idx = 0

    lines.append(render_junction_line([], [inner_w - 2], '╭', '╮', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(
        f'{BOLD}{WHITE}{r["file"]}{RESET}  {DARK_GRAY}│{RESET}  {res_badge(r.get("RES", ""))}  '
        f'{DARK_GRAY}│{RESET}  {nqi_badge(r.get("NQI", ""))}',
        inner_w, DARK_GRAY, indent
    ))
    lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))

    lines.append(render_full_span_row(f'{GRAY}Path:       {RESET}{WHITE}{r.get("abs_path", r["file"])}{RESET}', inner_w, DARK_GRAY, indent))
    lines.append(render_full_span_row(
        f'{GRAY}Container:  {RESET}{WHITE}{r["SIZE"]}{RESET}  {DARK_GRAY}·{RESET}  '
        f'{GRAY}Runtime:{RESET} {WHITE}{r.get("DUR", "-")}{RESET}  {DARK_GRAY}·{RESET}  '
        f'{GRAY}Bitrate:{RESET} {WHITE}{r.get("BITRATE", "-")}{RESET}',
        inner_w, DARK_GRAY, indent
    ))
    lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))

    lines.append(render_full_span_row(
        f'{BOLD}{CYAN}VIDEO   {RESET}  {WHITE}{r.get("VIDEO", "-")}{RESET}   '
        f'{GRAY}Res:{RESET} {res_badge(r.get("RES", ""))}   '
        f'{GRAY}FPS:{RESET} {WHITE}{r.get("FPS", "-")}{RESET}   '
        f'{GRAY}Depth:{RESET} {WHITE}{r.get("DEPTH", "-")}{RESET}   '
        f'{GRAY}Dynamic:{RESET} {hdr_short(r.get("HDR", "SDR"))}',
        inner_w, DARK_GRAY, indent
    ))
    lines.append(render_full_span_row(
        f'{BOLD}{GREEN}AUDIO   {RESET}  {WHITE}{r.get("AUDIO", "-")}{RESET}   '
        f'{GRAY}Subtitles:{RESET} {WHITE}{r.get("SUBS") or "None"}{RESET}   '
        f'{GRAY}Languages:{RESET} {WHITE}{r.get("LANG") or "-"}{RESET}',
        inner_w, DARK_GRAY, indent
    ))
    lines.append(render_full_span_row(
        f'{BOLD}{YELLOW}QUALITY {RESET}  {nqi_badge(r.get("NQI", ""))}   '
        f'{GRAY}(NQI {r.get("NQI", "-")}/6 — bitrate × codec efficiency × resolution × FPS × bit-depth){RESET}',
        inner_w, DARK_GRAY, indent
    ))

    # Step 2: Render optional status notice or L2 Re-probe Checkpoint modal
    if status_msg:
        ok, msg = status_msg
        lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
        lines.append(render_full_span_row(f'{GREEN if ok else RED}{BOLD}■ {msg}{RESET}', inner_w, DARK_GRAY, indent))

    if l2_act == 'reprobe':
        meta = {
            'title': 'Fresh ffprobe Re-Scan (Bypass Cache)',
            'risk': f'{GREEN}● SAFE / READ-ONLY{RESET} — Does not modify or touch the video file on disk.',
            'cmd_str': f'ffprobe -v error -show_entries format,stream -print_format json "{r["file"]}"',
            'info': 'Bypasses the cached entry in ~/.nnuva/ffprobe_cache.json and executes a live ffprobe inspection to refresh stream metadata and NQI score.',
            'impact': 'Takes ~0.2-1.5 seconds (read-only); refreshes cached telemetry when persistent caching is enabled.',
        }
        c_lines, c_off = render_checkpoint_block(meta, inner_w, checkpoint_btn, show_action_info, indent)
        sel_line_idx = len(lines) + c_off
        lines.extend(c_lines)
        return lines, sel_line_idx

    # Step 3: Render Level 1 file actions and optional inline ffprobe streams panel
    actions = [
        ('back',    '..  (Back)'),
        ('streams', f'{"Hide" if show_streams else "Inspect"} Raw ffprobe Streams'),
        ('reprobe', 'Re-probe File with Live ffprobe (L2 Checkpoint)'),
        ('path',    'Show Shell-Ready Absolute Path'),
    ]
    lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(
        f'{BOLD}{WHITE}File Actions & Diagnostics{RESET} {GRAY}(↑/↓: Select · Enter: Run/Toggle · Esc/←: Back){RESET}',
        inner_w, DARK_GRAY, indent
    ))
    for idx, (ak, albl) in enumerate(actions):
        is_sel = (idx == sub_idx)
        if is_sel:
            sel_line_idx = len(lines)
            hint = f'{CYAN}[Enter: Back]{RESET}' if ak == 'back' else f'{CYAN}[Enter: Select]{RESET}'
            lines.append(render_full_span_row(f'{CYAN}{BOLD}❯ {albl}{RESET}  {hint}', inner_w, DARK_GRAY, indent, bg=BG_SEL))
        else:
            lines.append(render_full_span_row(f'  {WHITE}{albl}{RESET}', inner_w, DARK_GRAY, indent))

    if show_streams:
        streams = _load_raw_streams(r.get('abs_path', ''))
        lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
        lines.append(render_full_span_row(f'{BOLD}{CYAN}Raw ffprobe Streams ({len(streams)} tracks):{RESET}', inner_w, DARK_GRAY, indent))
        for si, st in enumerate(streams[:14]):
            st_type = (st.get('codec_type') or '?').upper()[:5]
            st_cod = (st.get('codec_name') or '?').upper()
            st_lang = (st.get('tags') or {}).get('language', 'und')
            extra = ''
            if st_type == 'VIDEO':
                extra = f'{st.get("width", "?")}x{st.get("height", "?")} · {st.get("pix_fmt", "")} · {st.get("r_frame_rate", "")}'
            elif st_type == 'AUDIO':
                extra = f'{st.get("channels", "?")}ch'
            lines.append(render_full_span_row(
                f'  {GRAY}#{si:<2}{RESET} {CYAN}{st_type:<5}{RESET}  {WHITE}{st_cod:<10}{RESET}  {GRAY}lang={st_lang:<4}{RESET}  {GRAY}{extra}{RESET}',
                inner_w, DARK_GRAY, indent
            ))
        if len(streams) > 14:
            lines.append(render_full_span_row(f'  {GRAY}… +{len(streams) - 14} more streams{RESET}', inner_w, DARK_GRAY, indent))

    lines.append(render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, indent, sig=True, sig_animated=True))
    return lines, sel_line_idx


def render_summary_view(
    telemetry: dict,
    layout: dict,
    sub_idx: int = 0,
    interactive: bool = True,
    indent: str = '  ',
) -> tuple:
    """
    Input:
      - Parameters:
          * telemetry (dict): Full media telemetry dict from
            collect_media_telemetry().
          * layout (dict): Table geometry from compute_nnuva_layout().
          * sub_idx (int): Active Quick Filter row index in interactive mode.
          * interactive (bool): True inside TUI (quick-filter menu + animated
            signature); False for -s/--summary static output (compact footer
            + static ⬡ signature).
          * indent (str): Leading margin spaces (default '  ').
      - External Sources:
          * Module global_cache session stats and theme globals.

    Objective:
      Render the ncrush rounded-box Quality Summary & NQI 0-6 histogram card
      showing aggregate file count, total size, runtime, NQI distribution bars,
      Resolution/Codec/HDR breakdowns, and either interactive quick-filters
      or a clean static -s/--summary footer.

    Output:
      - Return (tuple[list[str], int, list[tuple]]): (lines, sel_line_idx,
        quick_filter_actions).
      - Side Effects: None (pure rendering function).

    Example Output:
      (['  ╭──────...──────╮', '  │ NNUVA QUALITY SUMMARY ... │', ..., '  ╰──...⬡─╯'], 14, [...])
    """
    # Step 1: Compute stats and render header + NQI 0-6 horizontal histogram
    inner_w = layout['inner_w']
    files = telemetry['files']
    st = compute_stats(files)
    lines = []
    sel_line_idx = 0

    find_tag = f'  {CYAN}[find: "{telemetry["find_query"]}"]{RESET}' if telemetry.get('find_query') else ''
    lines.append(render_junction_line([], [inner_w - 2], '╭', '╮', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(
        f'{BOLD}{YELLOW}NNUVA QUALITY SUMMARY{RESET}  {GRAY}— {telemetry["root_label"]} · '
        f'{st["count"]:,} files · {format_size(st["total_bytes"])} · ~{fmt_runtime_hm(st["total_dur"])}{RESET}{find_tag}',
        inner_w, DARK_GRAY, indent
    ))
    lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(f'{BOLD}{WHITE}Quality Distribution (NQI 0–6){RESET}', inner_w, DARK_GRAY, indent))

    max_cnt = max(st['nqi_counts'].values()) if st['nqi_counts'] else 1
    bar_w = max(16, min(36, inner_w - 42))
    bf, be = ('#', '-') if WIDE_AMBIGUOUS else ('█', '░')
    for i in range(7):
        cnt = st['nqi_counts'].get(i, 0)
        pct = (cnt / max(1, st['count'])) * 100.0
        blen = int(round((cnt / max_cnt) * bar_w)) if max_cnt else 0
        col = nqi_color(i)
        bar = f'{col}{bf * blen}{DARK_GRAY}{be * (bar_w - blen)}{RESET}'
        lbl = f'{NQI_LABELS[i]:<11}'
        lines.append(render_full_span_row(
            f'  {col}{NQI_INDICATORS[i]}{RESET}  {GRAY}{lbl}{RESET}  {bar}  {WHITE}{cnt:>5}{RESET}  {GRAY}({pct:4.1f}%){RESET}',
            inner_w, DARK_GRAY, indent
        ))

    # Step 2: Render Resolution, Codec, and HDR breakdowns
    lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
    res_s = '   '.join(f'{WHITE}{BOLD}{k}{RESET}={GRAY}{v}{RESET}' for k, v in sorted(st['res_counts'].items(), key=lambda x: -x[1]))
    cod_s = '   '.join(f'{WHITE}{BOLD}{k}{RESET}={GRAY}{v}{RESET}' for k, v in sorted(st['codec_counts'].items(), key=lambda x: -x[1]))
    hdr_s = '   '.join(f'{WHITE}{BOLD}{k}{RESET}={GRAY}{v}{RESET}' for k, v in sorted(st['hdr_counts'].items(), key=lambda x: -x[1]))
    lines.append(render_full_span_row(f'  {GRAY}Resolution:{RESET}  {res_s or "-"}', inner_w, DARK_GRAY, indent))
    lines.append(render_full_span_row(f'  {GRAY}Codec:     {RESET}  {cod_s or "-"}', inner_w, DARK_GRAY, indent))
    lines.append(render_full_span_row(f'  {GRAY}HDR Stack: {RESET}  {hdr_s or "-"}', inner_w, DARK_GRAY, indent))

    # Step 3: Render interactive Quick Filters OR static -s/--summary footer
    actions = [
        ('back',  '..  (Back to Overview)'),
        ('sub',   f'Filter Overview → Sub-optimal files (NQI 0–2)  [{st["sub"]} files]'),
        ('opt',   f'Filter Overview → Optimal / Optimal+ (NQI 4–5)  [{st["optimal"]} files]'),
        ('bloat', f'Filter Overview → Bloat / Overkill (NQI 6)  [{st["bloat"]} files]'),
        ('4k',    f'Filter Overview → 4K Resolution Only  [{st["res_counts"].get("4K", 0)} files]'),
        ('clear', 'Clear All Active Filters'),
    ]
    if interactive:
        lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
        lines.append(render_full_span_row(f'{BOLD}{WHITE}Quick Filters{RESET} {GRAY}(Enter: Apply & Return to Overview){RESET}', inner_w, DARK_GRAY, indent))
        for idx, (ak, albl) in enumerate(actions):
            is_sel = (idx == sub_idx)
            if is_sel:
                sel_line_idx = len(lines)
                lines.append(render_full_span_row(f'{CYAN}{BOLD}❯ {albl}{RESET}', inner_w, DARK_GRAY, indent, bg=BG_SEL))
            else:
                lines.append(render_full_span_row(f'  {WHITE}{albl}{RESET}', inner_w, DARK_GRAY, indent))
        lines.append(render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, indent, sig=True, sig_animated=True))
    else:
        added = global_cache.additions_this_session
        cache_note = f'+{added} newly cached' if (global_cache.enabled and added > 0) else ('persistent cache' if global_cache.enabled else 'in-memory mode')
        lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
        lines.append(render_full_span_row(
            f'{GRAY}{cache_note}  │  Run without -s for interactive TUI, or use -l / --list for the rounded table.{RESET}',
            inner_w, DARK_GRAY, indent
        ))
        lines.append(render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, indent, sig=True, sig_animated=False))
    return lines, sel_line_idx, actions


def render_cache_view(
    layout: dict,
    sub_idx: int = 0,
    l2_act: Optional[str] = None,
    checkpoint_btn: int = 1,
    show_action_info: bool = True,
    status_msg: Optional[tuple] = None,
    indent: str = '  ',
) -> tuple:
    """
    Input:
      - Parameters:
          * layout (dict): Table geometry from compute_nnuva_layout().
          * sub_idx (int): Active L1 maintenance action index (0..2).
          * l2_act (str | None): Active L2 checkpoint key ('prune', 'clear',
            or None).
          * checkpoint_btn (int): Focused L2 checkpoint button index.
          * show_action_info (bool): Toggle L2 detail paragraph.
          * status_msg (tuple[bool, str] | None): Optional (ok, msg) banner.
          * indent (str): Leading margin spaces (default '  ').
      - External Sources:
          * Module global_cache and global_homebase metadata, plus read-only
            stat() on ~/.nnuva/ffprobe_cache.json.

    Objective:
      Render the Level 1 Cache & Library Hygiene card displaying instance
      identity and cache footprint, with Prune Stale Entries and Clear Cache
      operations protected by Level 2 Safe Action Checkpoints.

    Output:
      - Return (tuple[list[str], int]): (boxed_lines, sel_line_idx).
      - Side Effects: Read-only stat() on ~/.nnuva/ffprobe_cache.json.

    Example Output:
      (['  ╭──────...──────╮', '  │ CACHE & LIBRARY HYGIENE ... │', ..., '  ╰──...⬡─╯'], 8)
    """
    inner_w = layout['inner_w']
    global_cache.ensure_loaded()
    c_path = global_cache.filepath
    c_sz = format_size(c_path.stat().st_size) if c_path.exists() else '0B'
    c_cnt = len(global_cache.data)
    hb = global_homebase.data
    lines = []
    sel_line_idx = 0

    lines.append(render_junction_line([], [inner_w - 2], '╭', '╮', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(
        f'{BOLD}{GREEN}CACHE & LIBRARY HYGIENE{RESET}  {GRAY}— ~/.nnuva/ffprobe_cache.json{RESET}',
        inner_w, DARK_GRAY, indent
    ))
    lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(f'  {GRAY}Instance ID:  {RESET}{WHITE}{hb.get("instance_id", "STANDALONE")}{RESET}', inner_w, DARK_GRAY, indent))
    lines.append(render_full_span_row(f'  {GRAY}Cache File:   {RESET}{WHITE}{c_path}{RESET}', inner_w, DARK_GRAY, indent))
    lines.append(render_full_span_row(
        f'  {GRAY}Cache Size:   {RESET}{WHITE}{c_sz}{RESET}   '
        f'{GRAY}Entries:{RESET} {WHITE}{c_cnt:,}{RESET}   '
        f'{GRAY}Session Adds:{RESET} {CYAN}{global_cache.additions_this_session}{RESET}',
        inner_w, DARK_GRAY, indent
    ))

    if status_msg:
        ok, msg = status_msg
        lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
        lines.append(render_full_span_row(f'{GREEN if ok else RED}{BOLD}■ {msg}{RESET}', inner_w, DARK_GRAY, indent))

    if l2_act == 'prune':
        meta = {
            'title': 'Prune Stale ffprobe Cache Entries',
            'risk': f'{YELLOW}■ LOW RISK{RESET} — Removes cache metadata only for deleted/moved video files.',
            'cmd_str': 'nnuva --prune  (checks os.path.exists() per cached path and compacts ffprobe_cache.json)',
            'info': 'Scans every entry in ~/.nnuva/ffprobe_cache.json and removes records whose underlying video file no longer exists on disk. Never touches any media file.',
            'impact': 'Reclaims cache JSON size; active library files remain 100% cached.',
        }
        c_lines, c_off = render_checkpoint_block(meta, inner_w, checkpoint_btn, show_action_info, indent)
        return lines + c_lines, len(lines) + c_off

    if l2_act == 'clear':
        meta = {
            'title': 'Clear Entire ffprobe Cache File',
            'risk': f'{RED}■ CAUTION{RESET} — Deletes ~/.nnuva/ffprobe_cache.json; next full scan will re-probe media.',
            'cmd_str': f'rm "{c_path}"  (nnuva --clear-cache)',
            'info': 'Removes the local ffprobe metadata cache completely. Media files are never modified, but the next scan across large libraries will need to invoke ffprobe again.',
            'impact': f'Frees {c_sz} immediately and resets cached entry count to 0.',
        }
        c_lines, c_off = render_checkpoint_block(meta, inner_w, checkpoint_btn, show_action_info, indent)
        return lines + c_lines, len(lines) + c_off

    actions = [
        ('back',  '..  (Back to Overview)'),
        ('prune', 'Prune Stale Cache Entries (L2 Safe Checkpoint)'),
        ('clear', 'Clear Entire ffprobe Cache (L2 Safe Checkpoint)'),
    ]
    lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(f'{BOLD}{WHITE}Cache Maintenance{RESET} {GRAY}(↑/↓: Select · Enter: Open Checkpoint · Esc: Back){RESET}', inner_w, DARK_GRAY, indent))
    for idx, (ak, albl) in enumerate(actions):
        is_sel = (idx == sub_idx)
        if is_sel:
            sel_line_idx = len(lines)
            lines.append(render_full_span_row(f'{CYAN}{BOLD}❯ {albl}{RESET}', inner_w, DARK_GRAY, indent, bg=BG_SEL))
        else:
            lines.append(render_full_span_row(f'  {WHITE}{albl}{RESET}', inner_w, DARK_GRAY, indent))

    lines.append(render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, indent, sig=True, sig_animated=True))
    return lines, sel_line_idx


def render_keymap_help_view(layout: dict, indent: str = '  ') -> tuple:
    """
    Input:
      - Parameters:
          * layout (dict): Table geometry from compute_nnuva_layout().
          * indent (str): Leading margin spaces (default '  ').
      - External Sources:
          * Module theme globals CYAN, WHITE, GRAY, DARK_GRAY, YELLOW, BOLD,
            RESET.

    Objective:
      Render a concise ncrush rounded-box Keybindings Reference overlay ('?')
      documenting all Unix/Emacs/less/Vim navigation shortcuts and NNUVA
      L0/L1/L2 controls.

    Output:
      - Return (tuple[list[str], int]): (boxed_lines, sel_line_idx).
      - Side Effects: None (pure rendering function).

    Example Output:
      (['  ╭──────...──────╮', '  │ KEYBOARD SHORTCUTS ... │', ..., '  ╰──...⬡─╯'], 0)
    """
    inner_w = layout['inner_w']
    rows = [
        ('↑ / ↓ · k / j · Ctrl+P / Ctrl+N', 'Move selection cursor one row'),
        ('v / Ctrl+V / Ctrl+F / PgDn',      'Page down (full visible viewport)'),
        ('V / Alt+V / Ctrl+B / PgUp',       'Page up (full visible viewport)'),
        ('d / Ctrl+D · u / Ctrl+U',         'Half-page down / half-page up'),
        ('g / Home / < · G / End / >',      'Jump to top / jump to bottom'),
        ('Ctrl+L',                          'Recenter (center → top → bottom) + clean redraw'),
        ('Enter · Space / ← / →',           'Drill down (L0→L1→L2) · Fold/expand folder'),
        ('b / Esc / Backspace / ←',         'Step back one level / clear active filter'),
        ('/ · s · e · a · c · r',           'Filter · Sort · Fold all · Summary · Cache · Rescan'),
        ('? · q / Ctrl+C',                  'Toggle this help overlay · Quit cleanly'),
    ]
    lines = [
        render_junction_line([], [inner_w - 2], '╭', '╮', '─', DARK_GRAY, indent),
        render_full_span_row(f'{CYAN}{BOLD}KEYBOARD SHORTCUTS{RESET}  {GRAY}— ncrush v1.4.0 Unix / Emacs / less / Vim Keymap{RESET}', inner_w, DARK_GRAY, indent),
        render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent),
    ]
    for keys_s, desc_s in rows:
        lines.append(render_full_span_row(f'  {YELLOW}{keys_s:<33}{RESET}  {WHITE}{desc_s}{RESET}', inner_w, DARK_GRAY, indent))
    lines.append(render_junction_line([inner_w - 2], [inner_w - 2], '├', '┤', '─', DARK_GRAY, indent))
    lines.append(render_full_span_row(f'{GRAY}Press ?, Esc, Enter, Space, or q to close help.{RESET}', inner_w, DARK_GRAY, indent))
    lines.append(render_junction_line([inner_w - 2], [], '╰', '╯', '─', DARK_GRAY, indent, sig=True, sig_animated=True))
    return lines, 0


def build_breadcrumb(focus: Optional[tuple], l2_act: Optional[str]) -> str:
    """
    Input:
      - Parameters:
          * focus (tuple[str, Any] | None): Active Level 1 focus state
            (None for Overview, or ('folder'|'file'|'summary'|'cache', obj)).
          * l2_act (str | None): Active Level 2 checkpoint action key, or None.
      - External Sources:
          * Module theme globals CYAN, GRAY, YELLOW, DARK_GRAY, BOLD, RESET.

    Objective:
      Format the top-bar navigation breadcrumb trail (e.g.,
      'Overview ❯ Planet.Earth/ ❯ Ep01.mkv ❯ reprobe') highlighting the
      active drill-down level.

    Output:
      - Return (str): ANSI-styled breadcrumb string joined by ' ❯ '.
      - Side Effects: None (pure function).

    Example Output:
      "\x1b[38;5;245mOverview\x1b[0m \x1b[38;5;238m❯\x1b[0m \x1b[38;5;117m\x1b[1mPlanet.Earth/\x1b[0m"
    """
    crumbs = [f'{CYAN if focus is None else GRAY}Overview{RESET}']
    if focus is not None:
        ftype, fobj = focus
        is_l1 = (l2_act is None)
        if ftype == 'folder':
            lbl = f'{fobj}/'
        elif ftype == 'file':
            lbl = fobj['file']
        elif ftype == 'summary':
            lbl = 'Quality Summary'
        elif ftype == 'cache':
            lbl = 'Cache & Hygiene'
        else:
            lbl = str(ftype)
        crumbs.append(f'{CYAN if is_l1 else GRAY}{BOLD if is_l1 else ""}{lbl}{RESET}')
    if l2_act is not None:
        crumbs.append(f'{YELLOW}{BOLD}{l2_act}{RESET}')
    return f' {DARK_GRAY}❯{RESET} '.join(crumbs)


def run_interactive(telemetry: dict, args) -> None:
    """
    Input:
      - Parameters:
          * telemetry (dict): Initial scan telemetry bundle from
            collect_media_telemetry().
          * args (argparse.Namespace): Parsed CLI options (paths, nqi_audio,
            find, all).
      - External Sources:
          * Interactive TTY stdin/stdout (raw mode + alternate screen buffer).
          * Signal handlers for SIGINT and SIGTERM.
          * Live rescans / re-probes / cache actions triggered by user keys.

    Objective:
      Run the zero-dependency ncrush interactive TUI event loop for NNUVA
      with progressive L0 -> L1 -> L2 navigation, live '/' filtering, sort
      cycling, folder fold/expand, surgical single-cell ⬡/⬢ pulse animation,
      and guaranteed terminal restoration on exit or signal.

    Output:
      - Return (None): Returns cleanly after restoring termios and exiting
        the alternate screen buffer.
      - Side Effects:
          * Enters raw stdin mode and ANSI alternate screen (\033[?1049h).
          * Installs temporary SIGINT/SIGTERM handlers, restoring originals in
            finally.
          * May re-run ffprobe or prune/clear cache only on explicit user
            keystroke confirmation.

    Example Output:
      None
    """
    # Step 1: Initialize L0/L1/L2 navigation, folder folding, filter, and sort state
    files_all = telemetry['files']
    all_groups = {r['group'] for r in files_all if r.get('group') and r['group'] != '(root)'}
    collapsed = set(all_groups) if len(files_all) > 25 else set()

    cursor_idx = 0
    focus = None
    parent_focus = None
    sub_idx = 0
    l2_act = None
    checkpoint_btn = 1
    show_action_info = True
    show_streams = False
    status_msg = None

    filter_query = ''
    filter_typing = False
    quick_filter = None
    sort_idx = 0
    scroll_top = 0
    show_help = False
    recenter_pending = False
    recenter_cycle = 0
    force_clear = False

    # Step 2: Save termios state and register clean exit + SIGINT/SIGTERM restoration
    fd = sys.stdin.fileno()
    old_term = termios.tcgetattr(fd)
    exited = False

    def _cleanup(*_a):
        """Input: optional signal args -> Objective: restore termios, show cursor, leave alt screen -> Output: None."""
        nonlocal exited
        if exited:
            return
        exited = True
        try:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_term)
        except Exception:
            # Fail-open during terminal teardown so cursor/alt-screen restore always runs.
            pass
        sys.stdout.write('\033[?25h\033[?1049l')
        sys.stdout.flush()

    prev_sigterm = signal.signal(signal.SIGTERM, lambda s, f: (_cleanup(), sys.exit(0)))
    prev_sigint = signal.signal(signal.SIGINT, lambda s, f: (_cleanup(), sys.exit(0)))

    # Step 3: Enter alternate screen and run single-flush render -> pulsed key poll -> dispatch loop
    try:
        tty.setraw(fd)
        sys.stdout.write('\033[?1049h\033[?25l')
        sys.stdout.flush()

        while True:
            tsize = shutil.get_terminal_size((108, 32))
            tcols, trows = tsize.columns, tsize.lines
            layout = compute_nnuva_layout(tcols, extended=bool(args.all))
            sort_key = SORT_MODES[sort_idx][0]
            filtered = apply_filter_and_sort(telemetry['files'], filter_query, quick_filter, sort_key)

            entries = []
            folder_files = []
            summary_actions = []

            if show_help:
                body, sel_line = render_keymap_help_view(layout)
            elif focus is None:
                entries = build_overview_entries(filtered, collapsed, interactive=True, sort_key=sort_key)
                cursor_idx = max(0, min(cursor_idx, max(0, len(entries) - 1)))
                body, sel_line, entries = render_overview_card(
                    telemetry, filtered, layout, collapsed, cursor_idx=cursor_idx,
                    interactive=True, filter_query=filter_query, quick_filter=quick_filter, sort_key=sort_key
                )
            elif focus[0] == 'folder':
                gname = focus[1]
                gfiles = [r for r in filtered if r.get('group') == gname]
                agg = build_folder_agg(gname, gfiles)
                sub_idx = max(0, min(sub_idx, len(gfiles)))
                body, sel_line, folder_files = render_focused_folder_view(agg, layout, cursor_idx=sub_idx, sort_key=sort_key)
            elif focus[0] == 'file':
                sub_idx = max(0, min(sub_idx, 3))
                body, sel_line = render_focused_file_view(
                    focus[1], layout, sub_idx=sub_idx, show_streams=show_streams,
                    l2_act=l2_act, checkpoint_btn=checkpoint_btn,
                    show_action_info=show_action_info, status_msg=status_msg
                )
            elif focus[0] == 'summary':
                sub_idx = max(0, min(sub_idx, 5))
                body, sel_line, summary_actions = render_summary_view(telemetry, layout, sub_idx=sub_idx, interactive=True)
            else:
                sub_idx = max(0, min(sub_idx, 2))
                body, sel_line = render_cache_view(
                    layout, sub_idx=sub_idx, l2_act=l2_act, checkpoint_btn=checkpoint_btn,
                    show_action_info=show_action_info, status_msg=status_msg
                )

            if show_help:
                hints = f'{GRAY}Press ? / Esc / Enter to close help{RESET}'
            elif filter_typing:
                hints = f'{CYAN}Filter: {WHITE}{filter_query}▌{RESET}  {GRAY}(Enter: Done · Esc: Clear){RESET}'
            elif l2_act is not None:
                hints = f'{GRAY}←/→: Button · Enter/y/n/i · Esc: Cancel{RESET}'
            elif focus is None:
                hints = f'{GRAY}↑/↓ · v/V: Pg · /: Filter · s: Sort · a: Summary · c: Cache · ?: Help · q: Quit{RESET}'
            else:
                hints = f'{GRAY}↑/↓ · v/V: Pg · Enter: Select · Esc/b/←: Back · ?: Help · q: Quit{RESET}'

            top_bar = (
                f'  {BOLD}{CYAN}nnuva{RESET} {GRAY}v{VERSION}{RESET}  {DARK_GRAY}│{RESET}  '
                f'{build_breadcrumb(focus, l2_act)}  {DARK_GRAY}│{RESET}  {hints}'
            )
            footer_bar = (
                f'  {CYAN}✪✪⬡{RESET}{GRAY} Opt+  {GREEN}✪⬡⬡{RESET}{GRAY} Opt  '
                f'{YELLOW}⬢⬢⬢{RESET}{GRAY} OK  {ORANGE}⬢⬡⬡{RESET}{GRAY} Sub  {WHITE}{BOLD}✪✪✪{RESET}{GRAY} Bloat  '
                f'{DARK_GRAY}│{RESET}  {GRAY}Scanned {telemetry["scanned_at"]} · {len(filtered)}/{len(telemetry["files"])} shown{RESET}'
            )

            avail_h = max(6, trows - 4)
            page_step = max(5, avail_h - 6)
            half_step = max(3, page_step // 2)
            if len(body) <= avail_h:
                scroll_top = 0
                visible_body = body
            else:
                if recenter_pending:
                    scroll_top = recenter_scroll(sel_line, len(body), avail_h, recenter_cycle - 1)
                else:
                    if sel_line < scroll_top + 2:
                        scroll_top = max(0, sel_line - 2)
                    elif sel_line >= scroll_top + avail_h - 3:
                        scroll_top = min(len(body) - avail_h, sel_line - avail_h + 4)
                    scroll_top = max(0, min(scroll_top, len(body) - avail_h))
                visible_body = body[scroll_top:scroll_top + avail_h]
            recenter_pending = False

            screen_lines = [truncate_ansi(top_bar, tcols - 1), ''] + visible_body + ['', truncate_ansi(footer_bar, tcols - 1)]
            frame_buf = ['\033[2J\033[H' if force_clear else '\033[H']
            force_clear = False
            for ln in screen_lines:
                frame_buf.append(ln + '\033[K\r\n')
            frame_buf.append('\033[J')
            sys.stdout.write(''.join(frame_buf))
            sys.stdout.flush()

            # Step 4: Poll keyboard input while pulsing ⬡/⬢ and dispatch key action
            marker_pos = find_ncrush_marker(screen_lines)
            braille_pos = find_ncrush_braille(screen_lines)
            key = read_key_pulsed(timeout=0.5, marker_pos=marker_pos, term_size=tsize, braille_pos=braille_pos)
            if key is None or key == 'RESIZE':
                continue
            if key == 'CTRL_C':
                break
            if key == 'CTRL_L':
                recenter_cycle = (recenter_cycle + 1) if recenter_cycle else 1
                recenter_pending = True
                force_clear = True
                continue
            recenter_cycle = 0

            if show_help:
                if key in ('?', 'ESC', 'ENTER', 'SPACE', 'q', 'b', 'BACKSPACE'):
                    show_help = False
                continue

            if filter_typing:
                if key == 'ENTER':
                    filter_typing = False
                    cursor_idx = 0
                elif key == 'ESC':
                    filter_query = ''
                    filter_typing = False
                    cursor_idx = 0
                elif key == 'BACKSPACE':
                    filter_query = filter_query[:-1]
                    cursor_idx = 0
                elif len(key) == 1 and key.isprintable():
                    filter_query += key
                    cursor_idx = 0
                continue

            if key == '?' and l2_act is None:
                show_help = True
                continue

            if key == 'q':
                break

            if l2_act is not None:
                if key in ('LEFT', 'h'):
                    checkpoint_btn = (checkpoint_btn - 1) % 3
                elif key in ('RIGHT', 'l', 'SPACE'):
                    checkpoint_btn = (checkpoint_btn + 1) % 3
                elif key == 'i':
                    show_action_info = not show_action_info
                elif key in ('n', 'ESC', 'b', 'BACKSPACE'):
                    l2_act = None
                elif key == 'y' or (key == 'ENTER' and checkpoint_btn == 0):
                    if l2_act == 'reprobe' and focus and focus[0] == 'file':
                        target_r = focus[1]
                        fp = Path(target_r['abs_path'])
                        try:
                            st_f = fp.stat()
                            ckey = f'v{CACHE_VERSION}_{fp.absolute()}_{st_f.st_size}_{st_f.st_mtime}'
                            global_cache.data.pop(ckey, None)
                        except OSError:
                            pass
                        fresh = run_with_spinner(
                            f'Re-probing {fp.name}',
                            analyze_file, fp, args.nqi_audio,
                            clear_screen=True, enabled=True
                        )
                        if not fresh.get('skip'):
                            target_r.update(fresh)
                            target_r['nqi_num'] = int(fresh['NQI']) if str(fresh.get('NQI', '')).isdigit() else -1
                            global_cache.save()
                            status_msg = (True, f'Live ffprobe completed: {target_r.get("VIDEO")} · {target_r.get("BITRATE")} · NQI {target_r.get("NQI")}')
                        else:
                            status_msg = (False, 'ffprobe returned no video stream.')
                    elif l2_act == 'prune':
                        pruned = run_with_spinner(
                            'Pruning stale cache entries',
                            global_cache.prune,
                            clear_screen=True, enabled=True
                        )
                        status_msg = (True, f'Pruned {pruned} stale cache entries.')
                    elif l2_act == 'clear':
                        if global_cache.filepath.exists():
                            try:
                                global_cache.filepath.unlink()
                                global_cache.data.clear()
                                global_cache.is_dirty = False
                                global_cache._loaded = True
                                status_msg = (True, 'Cleared ffprobe_cache.json.')
                            except Exception as exc:
                                # Fail-open on unlink failure: report OS error cleanly inside the Cache Hygiene card.
                                status_msg = (False, f'Failed to clear cache: {exc}')
                        else:
                            global_cache.data.clear()
                            global_cache._loaded = True
                            status_msg = (True, 'Cache was already empty.')
                    l2_act = None
                elif key == 'ENTER' and checkpoint_btn == 1:
                    l2_act = None
                elif key == 'ENTER' and checkpoint_btn == 2:
                    show_action_info = not show_action_info
                continue

            if focus is None:
                if key in ('UP', 'k', 'CTRL_P'):
                    cursor_idx = max(0, cursor_idx - 1)
                elif key in ('DOWN', 'j', 'CTRL_N'):
                    cursor_idx = min(max(0, len(entries) - 1), cursor_idx + 1)
                elif key in ('PGUP', 'V', 'ALT_V', 'CTRL_B'):
                    cursor_idx = max(0, cursor_idx - page_step)
                elif key in ('PGDN', 'v', 'CTRL_V', 'CTRL_F'):
                    cursor_idx = min(max(0, len(entries) - 1), cursor_idx + page_step)
                elif key in ('u', 'CTRL_U'):
                    cursor_idx = max(0, cursor_idx - half_step)
                elif key in ('d', 'CTRL_D'):
                    cursor_idx = min(max(0, len(entries) - 1), cursor_idx + half_step)
                elif key in ('HOME', 'g', '<'):
                    cursor_idx = 0
                elif key in ('END', 'G', '>'):
                    cursor_idx = max(0, len(entries) - 1)
                elif key == '/':
                    filter_typing = True
                elif key == 's':
                    sort_idx = (sort_idx + 1) % len(SORT_MODES)
                    cursor_idx = 0
                elif key == 'e':
                    cur_groups = {r['group'] for r in filtered if r.get('group') and r['group'] != '(root)'}
                    if collapsed:
                        collapsed.clear()
                    else:
                        collapsed.update(cur_groups)
                    cursor_idx = 0
                elif key == 'a':
                    focus = ('summary', None)
                    sub_idx = 0
                elif key == 'c':
                    focus = ('cache', None)
                    sub_idx = 0
                    status_msg = None
                elif key == 'r':
                    telemetry = run_with_spinner(
                        'Rescanning media library',
                        collect_media_telemetry, args.paths, args.nqi_audio, args.find,
                        clear_screen=True, progress=True, enabled=True
                    )
                    global_cache.save()
                    cursor_idx = 0
                elif key in ('ESC', 'BACKSPACE') and (filter_query or quick_filter):
                    filter_query = ''
                    quick_filter = None
                    cursor_idx = 0
                elif key in ('SPACE', 'RIGHT', 'LEFT') and entries:
                    et, eo, _ = entries[cursor_idx]
                    if et == 'folder':
                        if key == 'LEFT':
                            collapsed.add(eo['name'])
                        elif key == 'RIGHT':
                            collapsed.discard(eo['name'])
                        else:
                            if eo['name'] in collapsed:
                                collapsed.remove(eo['name'])
                            else:
                                collapsed.add(eo['name'])
                elif key == 'ENTER' and entries:
                    et, eo, _ = entries[cursor_idx]
                    status_msg = None
                    show_streams = False
                    if et == 'folder':
                        parent_focus = None
                        focus = ('folder', eo['name'])
                        sub_idx = 0
                    elif et == 'file':
                        parent_focus = None
                        focus = ('file', eo)
                        sub_idx = 0
                    elif et == 'summary_bar':
                        focus = ('summary', None)
                        sub_idx = 0
                    elif et == 'cache_bar':
                        focus = ('cache', None)
                        sub_idx = 0

            elif focus[0] == 'folder':
                if key in ('UP', 'k', 'CTRL_P'):
                    sub_idx = max(0, sub_idx - 1)
                elif key in ('DOWN', 'j', 'CTRL_N'):
                    sub_idx = min(len(folder_files), sub_idx + 1)
                elif key in ('PGUP', 'V', 'ALT_V', 'CTRL_B'):
                    sub_idx = max(0, sub_idx - page_step)
                elif key in ('PGDN', 'v', 'CTRL_V', 'CTRL_F'):
                    sub_idx = min(len(folder_files), sub_idx + page_step)
                elif key in ('u', 'CTRL_U'):
                    sub_idx = max(0, sub_idx - half_step)
                elif key in ('d', 'CTRL_D'):
                    sub_idx = min(len(folder_files), sub_idx + half_step)
                elif key in ('HOME', 'g', '<'):
                    sub_idx = 0
                elif key in ('END', 'G', '>'):
                    sub_idx = len(folder_files)
                elif key == 's':
                    sort_idx = (sort_idx + 1) % len(SORT_MODES)
                elif key in ('ESC', 'b', 'BACKSPACE', 'LEFT'):
                    focus = None
                elif key == 'ENTER':
                    if sub_idx == 0:
                        focus = None
                    elif 1 <= sub_idx <= len(folder_files):
                        parent_focus = focus
                        focus = ('file', folder_files[sub_idx - 1])
                        sub_idx = 0
                        show_streams = False
                        status_msg = None

            elif focus[0] == 'file':
                if key in ('UP', 'k', 'CTRL_P'):
                    sub_idx = max(0, sub_idx - 1)
                elif key in ('DOWN', 'j', 'CTRL_N'):
                    sub_idx = min(3, sub_idx + 1)
                elif key in ('HOME', 'g', '<'):
                    sub_idx = 0
                elif key in ('END', 'G', '>'):
                    sub_idx = 3
                elif key in ('ESC', 'b', 'BACKSPACE', 'LEFT'):
                    focus = parent_focus
                    parent_focus = None
                    sub_idx = 0
                elif key == 'ENTER':
                    if sub_idx == 0:
                        focus = parent_focus
                        parent_focus = None
                        sub_idx = 0
                    elif sub_idx == 1:
                        show_streams = not show_streams
                    elif sub_idx == 2:
                        l2_act = 'reprobe'
                        checkpoint_btn = 1
                        show_action_info = True
                    elif sub_idx == 3:
                        status_msg = (True, f'Path: {focus[1].get("abs_path")}')

            elif focus[0] == 'summary':
                if key in ('UP', 'k', 'CTRL_P'):
                    sub_idx = max(0, sub_idx - 1)
                elif key in ('DOWN', 'j', 'CTRL_N'):
                    sub_idx = min(len(summary_actions) - 1, sub_idx + 1)
                elif key in ('HOME', 'g', '<'):
                    sub_idx = 0
                elif key in ('END', 'G', '>'):
                    sub_idx = len(summary_actions) - 1
                elif key in ('ESC', 'b', 'BACKSPACE', 'LEFT'):
                    focus = None
                elif key == 'ENTER':
                    ak = summary_actions[sub_idx][0]
                    if ak == 'back':
                        focus = None
                    elif ak == 'clear':
                        quick_filter = None
                        filter_query = ''
                        focus = None
                        cursor_idx = 0
                    else:
                        quick_filter = ak
                        focus = None
                        cursor_idx = 0

            elif focus[0] == 'cache':
                if key in ('UP', 'k', 'CTRL_P'):
                    sub_idx = max(0, sub_idx - 1)
                elif key in ('DOWN', 'j', 'CTRL_N'):
                    sub_idx = min(2, sub_idx + 1)
                elif key in ('HOME', 'g', '<'):
                    sub_idx = 0
                elif key in ('END', 'G', '>'):
                    sub_idx = 2
                elif key in ('ESC', 'b', 'BACKSPACE', 'LEFT'):
                    focus = None
                elif key == 'ENTER':
                    if sub_idx == 0:
                        focus = None
                    elif sub_idx == 1:
                        l2_act = 'prune'
                        checkpoint_btn = 1
                        show_action_info = True
                    elif sub_idx == 2:
                        l2_act = 'clear'
                        checkpoint_btn = 1
                        show_action_info = True
    finally:
        signal.signal(signal.SIGTERM, prev_sigterm)
        signal.signal(signal.SIGINT, prev_sigint)
        _cleanup()


# ==============================================================================
# MAIN ENTRY
# ==============================================================================

def filter_zero_trust_paths(files: list, raw_roots: list) -> tuple:
    """
    Input:
      - Parameters:
          * files (list[Path]): Resolved candidate media file paths.
          * raw_roots (list[str]): User-supplied root directories/files (or [] for cwd).
      - External Sources: Path.cwd() when raw_roots is empty.

    Objective:
      Enforce Zero Trust filesystem boundary confinement: verify that every
      resolved media file resides strictly within one of the requested root
      directories (blocking symlink traversal escapes outside trusted roots).

    Output:
      - Return (tuple[list[Path], int]): (allowed_files, blocked_count).
      - Side Effects: Read-only Path.resolve() checks.

    Example Output:
      ([Path('/mnt/shin6/video/a.mkv')], 0)
    """
    bases = [Path(r).expanduser().resolve() for r in raw_roots] if raw_roots else [Path.cwd().resolve()]
    allowed = []
    blocked = 0
    for f in files:
        rf = f.resolve()
        in_scope = False
        for b in bases:
            if rf == b or b in rf.parents:
                in_scope = True
                break
        if in_scope:
            allowed.append(rf)
        else:
            blocked += 1
    return allowed, blocked


def main() -> None:
    """
    Input:
      - Parameters: None.
      - External Sources:
          * sys.argv CLI flags and positional paths (parsed via argparse).
          * Terminal background theme probe via apply_ncrush_theme().
          * PATH lookup for 'ffprobe' via shutil.which().
          * Filesystem traversal over positional paths or current directory.
          * Terminal dimensions via shutil.get_terminal_size() and TTY status
            via sys.stdout.isatty().
          * Local ~/.nnuva/homebase.json and ~/.nnuva/ffprobe_cache.json via
            global_homebase and global_cache.

    Objective:
      Orchestrate the NNUVA v6.2.0 ncrush CLI/TUI lifecycle: parse arguments,
      apply auto light/dark theme detection (skipping pure machine modes
      --json and -p), dispatch administrative actions (--uninstall,
      --clear-cache, --info, --install, standalone --prune), discover and
      probe video files with live Braille progress spinner on TTYs, persist
      or prune the ffprobe cache, and dispatch cleanly to --json, -s/--summary
      rounded-box histogram card, -l/--list (or piped) rounded-box table, or
      interactive L0 -> L1 -> L2 ncrush TUI.

    Output:
      - Return (None): Exits cleanly or terminates via sys.exit() with status
        code or diagnostic message.
      - Side Effects:
          * Spawns ffprobe worker threads (up to MAX_THREADS).
          * Reads/writes ~/.nnuva/ffprobe_cache.json when caching or pruning
            is active.
          * Renders interactive TUI, static rounded-box cards, JSON, or paths
            to stdout.

    Example Output:
      # Invoking `nnuva --version` prints:
      # NNUVA v6.2.0
    """
    # Step 1: Parse CLI flags and apply optional CJK/theme settings
    parser = argparse.ArgumentParser(description=f'NNUVA v{VERSION} — video file analyzer (ncrush v1.5.0 TUI/CLI)')
    parser.add_argument('paths', nargs='*', default=[], help='Video files, directories, or glob patterns')
    parser.add_argument('-R', '--recursive', action='store_true', help='Recurse directories (enabled by default)')
    parser.add_argument('-a', '--all', action='store_true', help='Show extended technical columns (Bitrate & Audio) on wide terminals')
    parser.add_argument('-v', '--version', action='version', version=f'NNUVA v{VERSION}')
    parser.add_argument('-l', '--list', action='store_true', help='Print non-interactive ncrush rounded-box list and exit (auto-enabled when piped)')
    parser.add_argument('--expand', '--full', dest='expand', action='store_true', help='Expand all folders in -l/--list output')
    parser.add_argument('-s', '--summary', action='store_true', help='Print non-interactive ncrush Quality Summary & NQI histogram card and exit')
    parser.add_argument('--json', action='store_true', help='Output structured JSON without ANSI escape codes')
    parser.add_argument('-f', '--find', metavar='QUERY', help='Filter to files whose path contains QUERY (exact + fuzzy fallback)')
    parser.add_argument('-p', '--paths', action='store_true', dest='emit_paths', help='Output matching absolute file paths, one per line (skips analysis)')
    parser.add_argument('--nqi-audio', action='store_true', help='Include lossless audio bonus in NQI')
    parser.add_argument('-i', '--info', action='store_true', help='Show system info and cache stats')
    parser.add_argument('--prune', action='store_true', help='Remove stale cache entries for deleted or moved files')
    parser.add_argument('--cache', action='store_true', help='Force persistent disk caching in standalone mode')
    parser.add_argument('--no-cache', action='store_true', help='Disable disk caching (in-memory run)')
    parser.add_argument('-z', '--zero-trust', dest='zero_trust', action='store_true', help='Zero Trust mode: read-only, no cache trust/writes, block symlink escapes outside root')
    parser.add_argument('--wide-ambiguous', action='store_true', help='CJK ambiguous double-width terminal compatibility')
    parser.add_argument('--theme', choices=('dark', 'light'), default=None, help='Override auto-detected terminal theme')
    parser.add_argument('--install', action='store_true', help='Install NNUVA globally')
    parser.add_argument('--clear-cache', action='store_true', help='Clear local database cache')
    parser.add_argument('--uninstall', action='store_true', help='Remove NNUVA entirely')
    args = parser.parse_args()

    if args.wide_ambiguous:
        set_wide_ambiguous(True)

    if not args.json and not args.emit_paths:
        apply_ncrush_theme(args.theme)

    # Step 2: Enforce Zero Trust read-only guard and dispatch administrative flags
    if args.zero_trust and any((args.uninstall, args.clear_cache, args.install, args.prune)):
        sys.exit('Error: mutating flags (--install/--uninstall/--clear-cache/--prune) are forbidden under -z/--zero-trust')
    if args.uninstall:
        sys.exit(0 if perform_uninstallation() else 1)
    if args.clear_cache:
        if (p := global_cache.filepath).exists():
            p.unlink()
            print(f'{GREEN}✓ Cache cleared.{RESET}')
        else:
            print(f'{GRAY}Cache already empty.{RESET}')
        sys.exit(0)
    if args.info:
        global_cache.ensure_loaded()
        global_homebase.display_info(global_cache.filepath, os.path.abspath(__file__), len(global_cache.data))
        sys.exit(0)
    if args.install:
        perform_installation(force=True)
        sys.exit(0)

    # Step 3: Configure persistent vs. in-memory cache mode and handle standalone --prune
    is_installed = is_installed_environment()
    global_cache.enabled = False if args.zero_trust else ((is_installed or args.cache) and not args.no_cache)

    if args.prune and not args.paths:
        count = global_cache.prune()
        if count > 0:
            print(f'{GREEN}✓ Pruned {count} stale entries from cache.{RESET}')
        else:
            print(f'{GRAY}Cache is completely clean (0 stale entries).{RESET}')
        sys.exit(0)

    if not args.zero_trust:
        smart_install_prompt()
    if not shutil.which('ffprobe'):
        sys.exit('Error: ffprobe missing')

    # Step 4: Fast-path -p/--paths emission without probing ffprobe
    if args.emit_paths:
        try:
            unique_files, _, _, fuzzy_used = discover_media_files(args.paths, args.find)
        except KeyboardInterrupt:
            sys.exit(f'{RED}Aborted during file discovery.{RESET}')
        if args.zero_trust:
            unique_files, _ = filter_zero_trust_paths(unique_files, args.paths)
        if not unique_files:
            sys.exit(f'{YELLOW}No files match: {args.find}{RESET}' if args.find else f'{YELLOW}No supported video files found.{RESET}')
        if fuzzy_used:
            print(f'{GRAY}(no exact matches; showing fuzzy results for "{args.find}"){RESET}', file=sys.stderr)
        for f in unique_files:
            print(f.absolute())
        sys.exit(0)

    # Step 5: Discover and probe media concurrently with live ncrush Braille spinner on TTYs
    use_spinner = (not args.json) and sys.stdout.isatty()
    try:
        telemetry = run_with_spinner(
            'Scanning media library (Zero Trust)' if args.zero_trust else 'Scanning media library',
            collect_media_telemetry, args.paths, args.nqi_audio, args.find,
            progress=True, enabled=use_spinner,
        )
    except KeyboardInterrupt:
        sys.exit(f'\n{RED}Aborted.{RESET}')

    zt_blocked = 0
    if args.zero_trust and telemetry.get('files'):
        allowed_set, zt_blocked = filter_zero_trust_paths(
            [Path(r['path']) for r in telemetry['files'] if r.get('path')],
            args.paths,
        )
        allowed_strs = {str(p) for p in allowed_set}
        telemetry['files'] = [r for r in telemetry['files'] if str(Path(r['path']).resolve()) in allowed_strs]
        telemetry['root_label'] = f'{telemetry["root_label"]} [ZERO-TRUST · no-cache · {zt_blocked} blocked]'

    if args.prune:
        pruned = global_cache.prune()
        if pruned > 0 and not args.json:
            print(f'{GREEN}✓ Pruned {pruned} stale cache entries.{RESET}', file=sys.stderr if not sys.stdout.isatty() else sys.stdout)
    elif global_cache.is_dirty and not args.zero_trust:
        global_cache.save()

    if telemetry.get('fuzzy_used') and not args.json:
        print(f'{GRAY}(no exact matches; showing fuzzy results for "{args.find}"){RESET}', file=sys.stderr)

    # Step 6: Handle --json, empty results, -s/--summary, -l/--list (or piped), and interactive TUI
    if args.json:
        payload = {
            'version': VERSION,
            'root': telemetry['root_label'],
            'stats': compute_stats(telemetry['files']),
            'files': telemetry['files'],
        }
        if args.zero_trust:
            payload['zero_trust'] = {
                'enabled': True,
                'read_only': True,
                'cache_disabled': True,
                'symlink_escapes_blocked': zt_blocked,
            }
        print(json.dumps(payload, indent=2))
        return

    if not telemetry['files']:
        sys.exit(f'{YELLOW}No files match: {args.find}{RESET}' if args.find else f'{YELLOW}No supported video files found.{RESET}')

    if args.summary:
        tcols = shutil.get_terminal_size((108, 32)).columns
        layout = compute_nnuva_layout(tcols, extended=bool(args.all))
        lines, _, _ = render_summary_view(telemetry, layout, interactive=False, indent='  ')
        print('\n' + '\n'.join(lines) + '\n')
        return

    if args.list or not sys.stdout.isatty():
        tcols = shutil.get_terminal_size((108, 32)).columns
        layout = compute_nnuva_layout(tcols, extended=bool(args.all))
        all_groups = {r['group'] for r in telemetry['files'] if r.get('group') and r['group'] != '(root)'}
        collapsed = set() if (args.expand or len(telemetry['files']) <= 20) else all_groups
        lines, _, _ = render_overview_card(
            telemetry, telemetry['files'], layout, collapsed, interactive=False, indent='  '
        )
        print('\n' + '\n'.join(lines) + '\n')
        return

    run_interactive(telemetry, args)


if __name__ == '__main__':
    main()

