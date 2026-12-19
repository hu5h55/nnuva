# SPDX-License-Identifier: GPL-3.0-only
# src/nnuva_report/system.py
"""
NNUVA Report Terminal Styling and Host Path Discovery.

Purpose:
  Provide ANSI terminal color constants (Color) and cross-platform host path
  resolution plus cache/database diagnostic reporting (SystemManager) for the
  nnuva-report CLI.

Architecture & Data Flow:
  Instantiated once by cli.main() and passed into engine.gather_metrics() and
  generator.generate_html() as a shared context object carrying brand label,
  database directory (~/.nnuva), and binary install directory paths.

External Dependencies & Touchpoints:
  - Python standard library only (sys, os, pathlib).
  - Read-only filesystem metadata probes via Path.home(), Path.exists(), and
    Path.stat() on ~/.nnuva/ffprobe_cache.json and ~/.nnuva/nnuva.db.

Security & Trust Boundaries:
  - Strictly read-only filesystem checks; creates no files or directories.
  - Makes no network calls or subprocess invocations.
"""
import sys
import os
from pathlib import Path
from . import APP_NAME, VERSION

class Color:
    """ANSI SGR terminal escape sequence constants used by nnuva-report CLI output."""

    RESET   = '\033[0m'
    BOLD    = '\033[1m'
    RED     = '\033[91m'
    GREEN   = '\033[92m'
    YELLOW  = '\033[93m'
    CYAN    = '\033[96m'
    GRAY    = '\033[90m'
    WHITE   = '\033[97m'

class SystemManager:
    """Resolves user home, ~/.nnuva data paths, and executable directories for nnuva-report."""

    def __init__(self):
        """
        Input:
          - Parameters:
              * self: Uninitialized SystemManager instance.
          - External Sources:
              * Package constants APP_NAME and VERSION from nnuva_report.
              * OS user home directory via Path.home() and platform string
                via sys.platform.
              * Filesystem existence checks on ~/.local/bin and ~/bin.

        Objective:
          Populate application identity attributes (app_name, version, brand)
          and resolve the canonical ~/.nnuva database directory plus the
          platform-appropriate user binary directory (preferring ~/.local/bin,
          falling back to ~/bin on iOS/iSH or when only ~/bin exists).

        Output:
          - Return (None): Initializes instance attributes in place.
          - Side Effects: Read-only filesystem existence checks via Path.exists().

        Example Output:
          # SystemManager().db_dir -> PosixPath('/home/hu5h/.nnuva')
          # SystemManager().target_path -> PosixPath('/home/hu5h/.local/bin/nnuva-report')
        """
        self.app_name = APP_NAME
        self.version = VERSION
        self.brand = f"{Color.WHITE}{Color.BOLD}⬢-{self.app_name}{Color.RESET}"
        self.home_dir = Path.home()
        self.db_dir = self.home_dir / '.nnuva'
        
        self.target_dir = self.home_dir / '.local' / 'bin'
        if 'ios' in sys.platform.lower() or '/var/mobile' in str(self.home_dir): 
            self.target_dir = self.home_dir / 'bin'
        elif not self.target_dir.exists() and (self.home_dir / 'bin').exists(): 
            self.target_dir = self.home_dir / 'bin'
            
        self.target_path = self.target_dir / self.app_name

    def info(self):
        """
        Input:
          - Parameters:
              * self: Configured SystemManager instance.
          - External Sources:
              * Filesystem stat() metadata for ~/.nnuva/ffprobe_cache.json and
                ~/.nnuva/nnuva.db (if present).

        Objective:
          Inspect the local ~/.nnuva data directory and print a formatted
          diagnostic block showing the running nnuva-report version, absolute
          database path, JSON cache file size in MB, and SQLite database file
          size in MB (reporting '0 MB' for any absent file).

        Output:
          - Return (None): Prints diagnostic block directly to stdout.
          - Side Effects:
              * Read-only stat() calls on ffprobe_cache.json and nnuva.db.
              * Writes formatted ANSI text lines to stdout.

        Example Output:
          # ⬢-nnuva-report System Info
          # ----------------------------------------
          #  Running Version: v6.1.0
          #  Database Path:   /home/hu5h/.nnuva
          #  JSON Cache:      14.25 MB
          #  SQLite DB:       3.81 MB
          # ----------------------------------------
        """
        cache_filepath = self.db_dir / 'ffprobe_cache.json'
        db_filepath = self.db_dir / 'nnuva.db'
        
        print(f"\n{self.brand} {Color.CYAN}System Info{Color.RESET}")
        print(f"{Color.GRAY}----------------------------------------{Color.RESET}")
        print(f" {Color.BOLD}Running Version:{Color.RESET} v{self.version}")
        print(f" {Color.BOLD}Database Path:{Color.RESET}   {self.db_dir.absolute()}")
        
        c_size = f"{round(cache_filepath.stat().st_size / (1024*1024), 2)} MB" if cache_filepath.exists() else "0 MB"
        db_size = f"{round(db_filepath.stat().st_size / (1024*1024), 2)} MB" if db_filepath.exists() else "0 MB"
        
        print(f" {Color.BOLD}JSON Cache:{Color.RESET}      {c_size}")
        print(f" {Color.BOLD}SQLite DB:{Color.RESET}       {db_size}")
        print(f"{Color.GRAY}----------------------------------------{Color.RESET}\n")
