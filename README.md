# NNUVA Suite (v6.3.0)

**NNUVA** (`Nic's Nearly Universal Video Analyzer`) is a high-performance, multithreaded media analyzer and interactive dashboard generator powered by the zero-dependency [`ncrush`](https://github.com/hu5h55/ncrush) Terminal UI/UX design system.

It brings together:
1. **`nnuva`**: Lightning-fast zero-dependency `ncrush` TUI/CLI analyzer featuring progressive `L0 → L1 → L2` drill-down, collapsible media folders, inline `ffprobe` stream inspection, safe L2 maintenance checkpoints, live Braille progress spinners, automatic light/dark terminal adaptation, and `-l` / `-s` / `--json` / `-p` non-interactive output modes.
2. **`nnuva-report`**: Automated SQLite analytics engine and interactive HTML5 web dashboard with multi-mode themes (OLED / Dark / Light), Chart.js visualizations, and media health metrics.

---

## Installation

### 1. The 1-Line Installer (Recommended)
Installs `nnuva` CLI and optional `nnuva-report` dashboard with interactive configuration for automated cron jobs:
```bash
curl -fsSL https://raw.githubusercontent.com/hu5h55/nnuva/main/install.sh | bash
```

### 2. Standalone / Zero-Install Mode
No installation or root required. Runs entirely in-memory without polluting your filesystem:
```bash
curl -O https://raw.githubusercontent.com/hu5h55/nnuva/main/nnuva.py
chmod +x nnuva.py
./nnuva.py /path/to/media
```

### 3. Git Clone & Local Install
```bash
git clone https://github.com/hu5h55/nnuva.git
cd nnuva
./install.sh
```

To cleanly uninstall at any time:
```bash
nnuva --uninstall
# or: ./install.sh --uninstall
```

## Usage
Run NNUVA against a specific file, directory, or wildcard pattern. If no path is provided, it scans the current directory.

nnuva
# Scan current directory
nnuva

# Scan a specific folder
nnuva /path/to/movies

# Scan using wildcards (wrap in quotes to prevent shell expansion)
nnuva "*.mkv"

### Output Modes & Options
* `nnuva [paths]` : Launch interactive `ncrush` TUI (`L0 → L1 → L2` drill-down, `Space` fold/expand, `/` live filter, `s` sort, `a` Quality Summary, `c` Cache Hygiene, `r` rescan). Auto-falls back to `-l` when piped.
* `nnuva -l` / `--list` : Print non-interactive rounded-box library table and exit (add `--expand` or `--full` to expand all folders; add `-a` for extended Bitrate & Audio columns on wide terminals).
* `nnuva -s` / `--summary` : Print non-interactive rounded-box Quality Summary & NQI 0–6 histogram card and exit.
* `nnuva --json` : Output structured JSON without ANSI escape codes.
* `nnuva -f QUERY` : Filter media paths with exact match + Levenshtein fuzzy fallback.
* `nnuva -p` / `--paths` : Emit matching absolute file paths, one per line (skips analysis).
* `nnuva --wide-ambiguous` / `--theme {dark,light}` : Optional CJK double-width terminal compatibility and manual theme override (auto-detected via OSC 11 / `NCRUSH_THEME` / `COLORFGBG` by default).



### Maintenance & Cache Management
* `nnuva --prune` : Automatically removes stale cache entries for files that have been deleted, moved, or renamed.
* `nnuva --clear-cache` : Resets the entire local cache database.
* `nnuva -i` / `nnuva --info` : Inspect system installation paths, cache sizes, and instance IDs.

## License
This project is licensed under the GNU General Public License v3.0 (GPLv3). See the `LICENSE` file for details.
