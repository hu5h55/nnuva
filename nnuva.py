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
NNUVA (Nic's Nearly Universal Video Analyzer) Core CLI and Scoring Engine.

Purpose:
  Discover local video files across target paths, extract stream/container
  metadata via ffprobe (with optional persistent JSON caching), compute the
  0-6 NNUVA Quality Index (NQI), and render either a distribution summary,
  an ANSI N-tier directory tree table, a flat sorted table, or newline-
  delimited paths for shell piping.

Architecture & Data Flow:
  CLI args (main) -> path discovery (os.walk/glob + sample filtering) ->
  optional exact/fuzzy --find filter -> ThreadPoolExecutor(analyze_file) ->
  CacheManager lookup or ffprobe subprocess -> parse_ffprobe_data() +
  NQI.calculate() -> render_summary() or build_and_yield_tree() table output.

External Dependencies & Touchpoints:
  - Python 3 standard library only (zero third-party packages).
  - External binary: ffprobe (from FFmpeg) invoked read-only with a 15s
    per-file timeout; optional adjacent install.sh via bash for --install /
    --uninstall.
  - Persistent state (only when installed or --cache is passed):
    ~/.nnuva/homebase.json and ~/.nnuva/ffprobe_cache.json.

Security & Trust Boundaries:
  - Read-only against media libraries; never modifies or deletes media files.
  - Passes media file paths as argv list elements to subprocess.run (no shell
    interpolation) to prevent command injection from arbitrary filenames.
  - Standalone mode defaults to in-memory caching (zero disk writes unless
    installed, --cache, --prune, --clear-cache, --install, or --uninstall).

Exit Codes:
  - 0: Scan, path emission, info, prune, cache clear, install, or uninstall
    completed cleanly.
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
import threading
import uuid
import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
from typing import Optional, Dict, Any, Generator

# ==============================================================================
# CONFIGURATION
# ==============================================================================
VERSION = "6.1.0"
CACHE_VERSION = 4

SUPPORTED_EXTS = {'.mkv', '.mp4', '.avi', '.ts', '.mov', '.webm', '.flv', '.m4v'}
MAX_THREADS = min(16, (os.cpu_count() or 4) * 2)

class Color:
    """ANSI SGR terminal escape sequence palette for NNUVA CLI tables and status lines."""

    RESET   = '\033[0m'
    BOLD    = '\033[1m'
    BLACK   = '\033[30m'
    RED     = '\033[91m'
    ORANGE  = '\033[38;5;208m'
    GREEN   = '\033[92m'
    YELLOW  = '\033[93m'
    BLUE    = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN    = '\033[96m'
    GRAY    = '\033[90m'
    WHITE   = '\033[97m'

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
        print(f"\n{Color.CYAN}{Color.BOLD}⬢ NNUVA SYSTEM INFO ⬢{Color.RESET}")
        print(f"{Color.GRAY}----------------------------------------{Color.RESET}")
        print(f" {Color.BOLD}Version:{Color.RESET}       v{VERSION}")
        print(f" {Color.BOLD}Binary:{Color.RESET}        {exe_path}")
        print(f" {Color.BOLD}Instance ID:{Color.RESET}   {self.data.get('instance_id', 'STANDALONE')}")
        print(f" {Color.BOLD}Installed:{Color.RESET}     {self.data.get('installed_at', 'STANDALONE')[:10]}")
        print(f" {Color.BOLD}Database Path:{Color.RESET} {self.dir.absolute()}")
        cache_size = format_size(cache_filepath.stat().st_size) if cache_filepath.exists() else "0B"
        print(f" {Color.BOLD}Cache Size:{Color.RESET}    {cache_size}")
        print(f" {Color.BOLD}Cached Files:{Color.RESET}  {cached_files_count}")
        print(f"{Color.GRAY}----------------------------------------{Color.RESET}\n")
        
    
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
              * Optional ~/.nnuva/ffprobe_cache.json loaded via load().

        Objective:
          Initialize the thread lock, dirty/session counters, cache file
          location, and load any existing version-matching cache entries into
          memory.

        Output:
          - Return (None): Initializes CacheManager state in place.
          - Side Effects: Invokes self.load() (read-only cache load, plus
            cleanup of deprecated ffprobe_cache.enc if found).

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
          - Return (None): Populates self.data and self.is_dirty in place.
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

    def get(self, key):
        """
        Input:
          - Parameters:
              * self: CacheManager instance.
              * key (str): Composite cache key formatted as
                v{CACHE_VERSION}_{abs_path}_{size_bytes}_{mtime}.
          - External Sources: None (reads in-memory self.data dict).

        Objective:
          Look up a previously cached raw ffprobe JSON payload by its
          composite key, returning None on a cache miss.

        Output:
          - Return (dict | None): Cached raw ffprobe dictionary, or None if
            key is not present.
          - Side Effects: None (read-only dictionary lookup).

        Example Output:
          {"format": {"duration": "7200.5", "bit_rate": "12500000"}, "streams": [...]}
        """
        return self.data.get(key)

    def set(self, key, val):
        """
        Input:
          - Parameters:
              * self: CacheManager instance.
              * key (str): Composite cache key for the probed media file.
              * val (dict): Raw JSON dictionary returned by ffprobe.
          - External Sources: None (updates in-memory self.data under lock).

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
              * Local filesystem path ~/.nnuva/ffprobe_cache.json.

        Objective:
          Persist self.data to ~/.nnuva/ffprobe_cache.json when caching is
          enabled (or forced) and self.is_dirty is True, resetting is_dirty
          on success or printing a non-fatal warning on write failure.

        Output:
          - Return (None): Writes JSON to disk or prints warning to stdout.
          - Side Effects:
              * Creates ~/.nnuva directory if absent.
              * Overwrites ~/.nnuva/ffprobe_cache.json when dirty.

        Example Output:
          # Writes pretty-printed JSON to /home/hu5h/.nnuva/ffprobe_cache.json
        """
        if not self.enabled and not force:
            return
        if self.is_dirty:
            try:
                self.dir.mkdir(parents=True, exist_ok=True)
                with open(self.filepath, 'w', encoding='utf-8') as f:
                    json.dump(self.data, f, indent=2)
                self.is_dirty = False
            except Exception as e:
                # Fail-open on cache write error: warn user without discarding already-computed scan output.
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
              * Mutates self.data and forces a write to ffprobe_cache.json
                when at least one stale entry is removed.

        Example Output:
          14
        """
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
        res = subprocess.run(['bash', str(adjacent_installer)])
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
        subprocess.run(['bash', str(adjacent_installer), '--uninstall'])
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
    if not filepath.is_file() or filepath.suffix.lower() not in SUPPORTED_EXTS: return False
    path_lower = str(filepath).lower()
    return not ('sample' in path_lower and re.search(r'(^|[\W_])sample([\W_]|$)', path_lower))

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
# MAIN ENTRY
# ==============================================================================

def main() -> None:
    """
    Input:
      - Parameters: None.
      - External Sources:
          * sys.argv CLI flags and positional paths (parsed via argparse).
          * PATH lookup for 'ffprobe' via shutil.which().
          * Filesystem traversal over positional paths or current directory.
          * Environment variable COLUMNS and terminal width via
            os.get_terminal_size().
          * Interactive TTY prompt via sys.stdin when auto-summary offers
            the full table.
          * Local ~/.nnuva/homebase.json and ~/.nnuva/ffprobe_cache.json via
            global_homebase and global_cache.

    Objective:
      Orchestrate the NNUVA CLI lifecycle: parse arguments, dispatch
      administrative flags (--uninstall, --clear-cache, --info, --install,
      --prune), configure standalone vs. persistent caching, verify ffprobe,
      discover supported video files, apply optional exact/fuzzy --find
      filtering or --paths emission, probe files concurrently via
      ThreadPoolExecutor, flush or prune the cache, and render either the
      compact summary or the ANSI tree/flat table.

    Output:
      - Return (None): Exits cleanly or terminates via sys.exit() with status
        code or diagnostic message.
      - Side Effects:
          * Spawns ffprobe worker threads (up to MAX_THREADS).
          * Reads/writes ~/.nnuva/ffprobe_cache.json when caching or pruning
            is active.
          * Writes progress, summary, table, or absolute paths to stdout.

    Example Output:
      # Invoking `nnuva --version` prints:
      # NNUVA v6.1.0
    """
    # Step 1: Parse CLI flags and dispatch immediate management actions
    parser = argparse.ArgumentParser(description=f'NNUVA v{VERSION} — video file analyzer')
    parser.add_argument('paths', nargs='*', default=[])
    parser.add_argument('-R', '--recursive', action='store_true')
    parser.add_argument('-a', '--all', action='store_true')
    parser.add_argument('-v', '--version', action='version', version=f'NNUVA v{VERSION}')
    parser.add_argument('-l', '--list', action='store_true', help='Output a flat, sorted table without tree rendering')
    parser.add_argument('--full', action='store_true', help='Force full table output instead of summary (auto-shown for >50 results)')
    parser.add_argument('-s', '--summary', action='store_true', help='Force summary view regardless of result count')
    parser.add_argument('-f', '--find', metavar='QUERY', help='Filter to files whose path contains QUERY (case-insensitive)')
    parser.add_argument('-p', '--paths', action='store_true', dest='emit_paths', help='Output matching absolute file paths, one per line (skips analysis)')
    parser.add_argument('--nqi-audio', action='store_true', help='Include lossless audio bonus in NQI')
    parser.add_argument('-i', '--info', action='store_true', help='Show cache stats and install details')
    parser.add_argument('--prune', action='store_true', help='Remove stale cache entries for deleted or moved files')
    parser.add_argument('--cache', action='store_true', help='Force persistent disk caching in standalone mode')
    parser.add_argument('--no-cache', action='store_true', help='Disable disk caching (in-memory run)')
    parser.add_argument('--install', action='store_true', help='Install NNUVA globally')
    parser.add_argument('--clear-cache', action='store_true', help='Clear local database cache')
    parser.add_argument('--uninstall', action='store_true', help='Remove NNUVA entirely')
    args = parser.parse_args()

    if args.uninstall: sys.exit(0 if perform_uninstallation() else 1)
    if args.clear_cache:
        if (p := global_cache.filepath).exists(): p.unlink(); print(f'{Color.GREEN}✓ Cache cleared.{Color.RESET}')
        else: print(f'{Color.GRAY}Cache already empty.{Color.RESET}')
        sys.exit(0)
    if args.info: 
        global_homebase.display_info(global_cache.filepath, os.path.abspath(__file__), len(global_cache.data))
        sys.exit(0)
    if args.install: perform_installation(force=True); sys.exit(0)

    # Step 2: Configure persistent vs. in-memory cache mode and handle standalone --prune
    is_installed = is_installed_environment()
    global_cache.enabled = (is_installed or args.cache) and not args.no_cache

    if args.prune and not args.paths:
        count = global_cache.prune()
        if count > 0:
            print(f"{Color.GREEN}✓ Pruned {count} stale entries from cache.{Color.RESET}")
        else:
            print(f"{Color.GRAY}Cache is completely clean (0 stale entries).{Color.RESET}")
        sys.exit(0)

    smart_install_prompt()
    if not shutil.which('ffprobe'): sys.exit("Error: ffprobe missing")

    # Step 3: Discover candidate video files across target paths or current directory
    if not args.paths:
        try:
            args.paths = [f.name for f in Path('.').iterdir() if not f.name.startswith('.')]
        except Exception:
            # Fail-open on unreadable current directory: leave args.paths empty so the normal empty-results exit message fires.
            pass

    files = []
    
    try:
        if not args.emit_paths:
            sys.stdout.write(f'{Color.CYAN}Discovering files...{Color.RESET}')
            sys.stdout.flush()
        
        for p_str in args.paths:
            p = Path(p_str)
            if '*' in p_str or '?' in p_str or not p.exists():
                for f in Path('.').glob(p_str):
                    if is_valid_media(f): files.append(f)
                    elif f.is_dir() and is_valid_dir(f):
                        for sub in f.iterdir():
                            if is_valid_media(sub): files.append(sub)
                continue
                
            if p.is_file() and is_valid_media(p): files.append(p)
            elif p.is_dir() and is_valid_dir(p):
                for root, dirs, files_in_root in os.walk(p):
                    dirs[:] = [d for d in dirs if is_valid_dir(Path(root) / d)]
                    files.extend(Path(root) / fname for fname in files_in_root if is_valid_media(Path(root) / fname))
                    
        if not args.emit_paths:
            sys.stdout.write('\r\033[K')
            sys.stdout.flush()
        
    except KeyboardInterrupt:
        sys.stdout.write('\r\033[K\n')
        sys.exit(f'{Color.RED}Aborted during file discovery.{Color.RESET}')

    unique_files = list(set(files))
    if not unique_files: sys.exit(f'{Color.YELLOW}No supported video files found.{Color.RESET}')

    # Step 4: Apply optional --find exact/fuzzy filter and handle --paths short-circuit
    if args.find:
        tokens = args.find.lower().split()
        exact = [f for f in unique_files if all(t in str(f).lower() for t in tokens)]
        
        if exact:
            unique_files = exact
        else:
            # Fuzzy fallback: each token must be substring OR within 1 edit of some windowed substring of a path word
            fuzzy = []
            for f in unique_files:
                path_lower = str(f).lower()
                words = [w for w in re.split(r'[\s/_.\-\[\]\(\)]+', path_lower) if w]
                if all(t in path_lower or _fuzzy_token_match(t, words) for t in tokens):
                    fuzzy.append(f)
            if fuzzy:
                print(f'{Color.GRAY}(no exact matches; showing fuzzy results for "{args.find}"){Color.RESET}', file=sys.stderr)
            unique_files = fuzzy
        
        if not unique_files: sys.exit(f'{Color.YELLOW}No files match: {args.find}{Color.RESET}')

    if args.emit_paths:
        for f in sorted(unique_files, key=lambda p: str(p).lower()):
            print(f.absolute())
        sys.exit(0)

    # Step 5: Probe discovered video files concurrently and persist/prune cache
    results = []
    executor = ThreadPoolExecutor(max_workers=MAX_THREADS)
    try:
        for i, fut in enumerate(as_completed([executor.submit(analyze_file, f, args.nqi_audio) for f in unique_files]), 1):
            if not (res := fut.result()).get('skip'): results.append(res)
            pct = i / len(unique_files)
            sys.stdout.write(f'\r{Color.CYAN}{Color.BOLD}⬢ NNUVA{Color.RESET} Scanning {i}/{len(unique_files)} ... {Color.BOLD}{int(pct * 100)}%{Color.RESET} ')
            sys.stdout.flush()
    except KeyboardInterrupt:
        sys.stdout.write('\r\033[K\n')
        executor.shutdown(wait=False, cancel_futures=True)
        sys.exit(f'{Color.RED}Aborted.{Color.RESET}')
    finally:
        sys.stdout.write('\r\033[K')
        sys.stdout.flush()
        executor.shutdown(wait=False)
        if args.prune:
            pruned = global_cache.prune()
            if pruned > 0:
                print(f"{Color.GREEN}✓ Pruned {pruned} stale cache entries.{Color.RESET}")
        else:
            global_cache.save()

    # Step 6: Group results by top-level directory and render summary when threshold/flag applies
    grouped = defaultdict(list)
    top_sizes = defaultdict(int)
    
    for r in results:
        parts = Path(r['dir']).parts if r['dir'] != 'CURRENT DIRECTORY' else []
        td = parts[0] if parts else 'CURRENT DIRECTORY'
        sp = str(Path(*parts[1:])) if len(parts) > 1 else ''
        r['top_dir'], r['sub_path'] = td, sp
        grouped[td].append(r)
        top_sizes[td] += r['size_bytes']

    top_dirs = sorted(grouped.keys(), key=lambda x: (0 if x == 'CURRENT DIRECTORY' else 1, x.lower()))
    
    # --- AUTO-SUMMARY: >50 results triggers summary view; --full forces full, -s/--summary forces summary ---
    SUMMARY_THRESHOLD = 50
    show_summary = args.summary or (len(results) > SUMMARY_THRESHOLD and not args.full)
    if show_summary:
        render_summary(results, top_sizes, find_query=args.find)
        if sys.stdin.isatty() and sys.stdout.isatty() and not args.summary:
            try:
                resp = input(f'\n {Color.BOLD}Show full table now? [Y/n]:{Color.RESET} ').strip().lower()
                if resp in ('n', 'no'):
                    return
                print()
            except (KeyboardInterrupt, EOFError):
                print()
                return
        else:
            return
    
    # Step 7: Compute dynamic column widths and render flat or N-tier tree table with footer
    cols = ['SIZE', 'DUR', 'RES', 'NQI', 'VIDEO', 'BITRATE', 'FPS', 'DEPTH', 'AUDIO', 'LANG', 'SUBS', 'HDR'] if args.all else ['SIZE', 'DUR', 'RES', 'NQI', 'VIDEO', 'AUDIO', 'SUBS', 'HDR']

    try:
        tw = os.get_terminal_size().columns - 1
    except OSError:
        tw = int(os.environ.get('COLUMNS', 120)) - 1

    cw = {c: max([get_display_width(c), get_display_width(EXPLANATIONS[c])] + [get_display_width(str(r.get(c, ''))) for r in results] + ([get_display_width(format_size(sz)) for sz in top_sizes.values()] if c == 'SIZE' else [0])) for c in cols}
    fw  = max(20, tw - sum(cw.values()) - (len(cols) * 3))
    sep, div = f'{Color.GRAY}{"-" * tw}{Color.RESET}', f' {Color.GRAY}|{Color.RESET} '

    print(f'{sep}\n{Color.BOLD}{align_string("FILE", fw)}{Color.RESET}' + ''.join(f'{div}{Color.BOLD}{align_string(c, cw[c], "right" if c in ("SIZE", "DUR") else "center")}{Color.RESET}' for c in cols) + f'\n{sep}')

    if args.list:
        flat_results = sorted(results, key=lambda x: x['file'].lower())
        for r in flat_results:
            flat_name = f"{r['dir']}/{r['file']}" if r['dir'] != 'CURRENT DIRECTORY' else r['file']
            if get_display_width(flat_name) > fw:
                truncated_name = truncate(flat_name, fw)
                name_styled = align_string(f'{Color.WHITE}{Color.BOLD}{truncated_name}{Color.RESET}', fw)
            else:
                if r['dir'] != 'CURRENT DIRECTORY':
                    name_styled = align_string(f'{Color.GRAY}{r["dir"]}/{Color.RESET}{Color.WHITE}{Color.BOLD}{r["file"]}{Color.RESET}', fw)
                else:
                    name_styled = align_string(f'{Color.WHITE}{Color.BOLD}{r["file"]}{Color.RESET}', fw)
            
            print(name_styled + render_columns(r, cw, cols, div))
    else:
        for idx, item in enumerate(build_and_yield_tree(grouped, top_dirs)):
            if item['type'] == 'top_dir':
                if idx > 0: print((' ' * fw) + ''.join(f'{div}{" " * cw[c]}' for c in cols))
                print(style_folder_line(item['name'], fw, '') + render_columns({'is_dir_size': format_size(item['size'])}, cw, cols, div))
            
            elif item['type'] == 'sub_dir':
                print(style_folder_line(item['name'], fw, prefix=item['prefix']) + render_columns({'is_dir_size': format_size(item['size'])}, cw, cols, div))
            
            elif item['type'] == 'file':
                pref = item['prefix']
                display_str = f"{pref}{item['name']}"
                if get_display_width(display_str) > fw:
                    truncated_name = truncate(display_str, fw)[len(pref):]
                    name_styled = align_string(f'{Color.GRAY}{pref}{Color.RESET}{truncated_name}', fw)
                else:
                    name_styled = align_string(f'{Color.GRAY}{pref}{Color.RESET}{item["name"]}', fw)
                
                print(name_styled + render_columns(item['data'], cw, cols, div))

    # Bottom recap: blank FILE slot is repurposed for session cache-add notification (truncated if too long)
    added = global_cache.additions_this_session
    if global_cache.enabled and added > 0:
        notice_text = f'⬢ {added} new entr{"y" if added == 1 else "ies"} cached'
    elif not global_cache.enabled:
        notice_text = '⬢ In-memory run'
    else:
        notice_text = ''

    if notice_text:
        if get_display_width(notice_text) > fw:
            notice_text = truncate(notice_text, fw)
        notice_slot = align_string(f'{Color.GRAY}{notice_text}{Color.RESET}', fw)
    else:
        notice_slot = align_string(" ", fw)
    
    print(f'{sep}\n{notice_slot}' + ''.join(f'{div}{Color.GRAY}{align_string(EXPLANATIONS[c], cw[c], "right" if c in ("SIZE", "DUR") else "center")}{Color.RESET}' for c in cols) + f'\n{sep}')

    if not global_cache.enabled and sys.stdout.isatty():
        print(f"\n{Color.GRAY}💡 Tip: Enable persistent caching & reports via: {Color.CYAN}curl -fsSL https://raw.githubusercontent.com/hu5h55/nnuva/main/install.sh | bash{Color.RESET}")

if __name__ == '__main__':
    main()

