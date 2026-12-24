# Changelog

All notable changes to the **NNUVA Suite** (`nnuva` & `nnuva-report`) will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [6.3.1] - 2026-12-25

### Changed
- **Dynamic Full-Width Layout**: Removed hardcoded `114`/`148` outer width caps in `compute_nnuva_layout()` (`max_outer=None`) so `nnuva` scales dynamically across full terminal width.

---

## [6.3.0] - 2026-12-25

### Added & Hardened
- **Zero Trust Mode (`-z` / `--zero-trust`)**: Added `filter_zero_trust_paths()` and `-z` execution posture that disables persistent disk cache reads/writes, refuses mutating flags (`--install`, `--uninstall`, `--clear-cache`, `--prune`), skips interactive install prompts, blocks symlink escapes outside requested root directories, and includes `zero_trust` telemetry in `--json` output.
- **Bounded Subprocess Timeouts**: Added explicit `timeout=120` on `install.sh` subprocess calls to satisfy `nclear-check -z`.

---

## [6.2.4] - 2026-12-21

### Fixed & Improved
- **Fast `os.scandir()` Media Discovery & Live Progress**: Replaced recursive `os.walk()` + `Path.is_file()` traversal (which issued `stat()` syscalls on every non-video file and stalled at `2% · Discovering video files...` in deep trees like `~/docker`) with an iterative `os.scandir()` walker that checks extensions on `entry.name` first, skips hidden/VCS/`node_modules`/`__pycache__` directories, never follows symlink loops, and streams live folder/dir counts into the spinner (`Scanning <dir> · N dirs · M videos`).
- **Extension-First `is_valid_media()`**: Checks `SUPPORTED_EXTS` and sample-clip regex before `filepath.is_file()`.
- **Lazy Cache Loading & Atomic Compact-JSON Save**: Deferred loading `~/.nnuva/ffprobe_cache.json` out of module import time into the active spinner, switched `CacheManager.save()` to compact JSON written to a sibling temp file + atomic `os.replace()` (preventing `Ctrl+C` truncation/corruption and blank-screen post-spinner freezes), and added immediate `cancel_event` propagation on `KeyboardInterrupt`.

---

## [6.2.3] - 2026-12-20

### Added
- **Root Symmetric Bottom Border (`ncrush` v1.5.0 — `╰─⠋───⬡─╯`)**: Permanently anchored a border-toned Braille heartbeat (`⠋..⠏`, static dim `⠋` in `-l`/`-s` modes) at bottom-left `chars[1]` (`+1` from `╰`) mirrored with the bottom-right `⬡`/`⬢` signature at `chars[-2]` (`-1` from `╯`), pulsing both cells atomically in `read_key_pulsed()`.

---

## [6.2.2] - 2026-12-20

### Added
- **`ncrush` v1.4.0 Unix / Emacs / `less` / Vim Navigation**:
  - Viewport-aware full-page (`v`, `Ctrl+V`, `Ctrl+F`, `PgDn` and `V`, `Alt+V`, `Ctrl+B`, `PgUp`) and half-page (`d`/`Ctrl+D`, `u`/`Ctrl+U`) scrolling.
  - Top/bottom jump (`g`/`Home`/`<`, `G`/`End`/`>`), Emacs line stepping (`Ctrl+N`/`Ctrl+P`), and `Ctrl+L` Emacs-style recenter-top-bottom (`center → top → bottom`) with full clean screen redraw (`\033[2J\033[H`).
  - Boxed `?` Keybindings Reference overlay card.

---

## [6.2.1] - 2026-12-20

### Fixed
- **Footer Legend Pulse Collision (`find_ncrush_marker`)**: Constrained `find_ncrush_marker()` to match strictly the trailing box border signature (`─⬡─╯` / `─⬢─╯` / `-⬡-+` / `-⬢-+`) instead of any `⬡`/`⬢` character on screen. Prevents the border breathing animation from targeting the `⬢⬡⬡ Sub` NQI legend glyph in the footer bar or NQI table cells when scrolled.

---

## [6.2.0] - 2026-12-20

### Added
- **Full `ncrush` v1.3.0 Terminal UI/UX Integration (`nnuva.py`)**: Upgraded the `nnuva` CLI to the fleet-wide `ncrush` zero-dependency interactive TUI/CLI standard matching `dockver`, `mdamn`, and `nbom`:
  - **Progressive `L0 → L1 → L2` Drill-Down**:
    - **L0 Overview**: Adaptive rounded-box grid with collapsible media folders (`▸`/`▾`) + `├─`/`└─` tree children, `❯ ` 2-cell selection gutter, live `/` substring filter, `s` sort cycle (`Name` / `Size ↓` / `NQI ↑` / `NQI ↓`), `e` fold/expand all, anchored `[a] Quality Summary & NQI Breakdown` and `[c] Cache & Library Hygiene` action bars, and a 2-row hover context preview strip.
    - **L1 Focus Views**: Focused Folder View (with `..` back row at index 0), Focused File Inspector (full video/audio/subtitle/NQI telemetry + inline raw `ffprobe` streams toggle + shell-ready path preview), Quality Summary card (NQI 0–6 histogram + 1-key quick filters), and Cache & Library Hygiene card.
    - **L2 Safe Action Checkpoints**: Focused confirmation cards (`[ Yes, Execute (y) ]  [ No, Cancel (n) ]  [ Toggle Info (i) ]`) guarding live `ffprobe` re-probe, stale cache pruning, and cache clearing.
  - **Automatic Light & Dark Terminal Adaptation**: 3-layer background probe (`NCRUSH_THEME` → `tmux`/`screen`-safe OSC 11 → `COLORFGBG`) with native `\033[39m` foreground and adaptive dark/light NQI palette.
  - **Live Braille Progress Spinners**: 10-frame Braille spinner (`⠋..⠏`) with 10-cell percentage bar and active folder phase on TTYs; zero spinner ANSI noise when piped or in `--json` / `-p` modes.
  - **Border-Toned Breathing `⬡`/`⬢` Signature**: Embedded in `╰──...─⬡─╯`, pulsing subtly at border luminance via surgical 1-cell cursor updates with automatic 256-color fallback (`Terminal.app` safe) and `NCRUSH_WIDE_AMBIGUOUS` / `--wide-ambiguous` CJK support.
  - **Clean Non-Interactive Modes**: `-l`/`--list` (and auto-piped stdout) prints the rounded-box table (`--expand`/`--full` expands all folders), `-s`/`--summary` prints the rounded-box Quality Summary & NQI histogram card (preserving full cron compatibility), `-i`/`--info` renders a boxed System Info card, and `--json` emits structured JSON.
- **100% `nclear` VISIBILITY Compliance**: All new `ncrush` functions and updated handlers carry full 7-tag plain-text IPO contracts, `# Step N:` walkthrough headers, and justified exception comments.

---

## [6.1.0] - 2026-12-19

### Changed
- **Audit-Grade `nclear` (VISIBILITY) Documentation**: Upgraded all 6 active Python modules (`nnuva.py` and `src/nnuva_report/{__init__,cli,system,generator,engine}.py`) to full `nclear` plain-text contracts:
  - Added explicit Module Header Contracts (Purpose, Architecture & Data Flow, External Dependencies & Touchpoints, Security & Trust Boundaries, Exit Codes) and pinned `# SPDX-License-Identifier: GPL-3.0-only` headers.
  - Added strict `Input` (`Parameters` + `External Sources`) → `Objective` → `Output` (`Return` + `Side Effects`) → `Example Output` docstrings across all top-level functions and public class methods, plus docstrings on all classes and inner helpers, with zero Sphinx/RST/Markdown noise.
  - Added numbered `# Step 1:` .. `# Step N:` walkthrough headers inside all long functions (`gather_metrics`, `generate_html`, `NQI.calculate`, `perform_installation`, `perform_uninstallation`, `parse_ffprobe_data`, `build_and_yield_tree`, `render_summary`, `main`).
  - Documented fail-open / fail-closed rationale inline on all 20 broad `except Exception` handlers across the suite.
- **Zero Behavioral Changes**: Verified 100% AST logic equivalence against `v6.0.4` (`HEAD`) across all 6 active modules; `_archive/` remains strictly untouched.

---

## [6.0.4] - 2026-10-23

### Changed
- **Footer Kebab Menu Integration**: Replaced floating action button with a sleek circular kebab menu button (`#footerKebabBtn`, `⋮`) positioned cleanly in the bottom footer row directly next to the theme toggle pill.
- **Dynamic Popup Anchoring**: Positioned the quick actions menu (`#meatballMenu`) to anchor smoothly right above the circular footer kebab button based on real-time viewport coordinates.
- **Cleaned Footer Geometry**: Restored standard footer padding and body bottom spacing, removing unnecessary empty space and margin offsets formerly required by the floating button.

---

## [6.0.3] - 2026-10-23

### Added
- **Modern Floating Hex Button with Halo Glow**: Replaced bottom-right squircle FAB with a standalone geometric hexagon icon that rotates 30° on hover and triggers an expanding circular white/cyan halo glow (`.hex-halo`).
- **Dedicated System & Database Health Modal**: Transformed the awkward collapsible accordion at the page footer into a modal (`#sysHealthModal`) accessible directly from the single-line footer and quick actions menu.

### Changed
- **Unified Header & Sticky Search Alignment**: Aligned the static top hero search bar (`#heroSearch`) and sticky scrolling search bar (`#globalSearch`) to identical right-centered pixel coordinates across all screen widths.
- **Single-Line Streamlined Footer**: Cleaned up the dashboard footer into a clean single line with pill theme toggles (`Light` / `Dark` / `OLED`) and removed the duplicate floating theme dock.
- **Unified Suite Documentation**: Cleaned up project modal links and repository references to point to the unified `nnuva` monorepo.

### Fixed
- **Hero Header Width Constraint**: Resolved `display: flex` on `.header-section` which previously caused `.hero-bar` to shrink-wrap rather than spanning the full 1400px container width.
- **Reset to Baseline Exception**: Removed broken legacy `resetToBaseline` reference and implemented smooth reset/top scroll handler.

---

## [6.0.2] - 2026-10-23

### Fixed
- **Dashboard Web Template Missing**: Added whitelist exception `!src/**/templates/*.html` to `.gitignore` and bundled `src/nnuva_report/templates/index.html` into repository tracking to prevent runtime file missing errors upon clean installation.
- **Installer Auto-Sync & Fallback**: Updated `install.sh` remote 1-liner mode to cleanly reset against upstream `origin/main` on existing installations (`git fetch && git reset --hard`), avoiding diverged branch hangs.
- **Zero-Git Fallback**: Added automated GitHub tarball archive extraction fallback in `install.sh` for systems without `git` installed.

---

## [6.0.1] - 2026-10-23

### Fixed
- **Path Sanitization**: Removed all local machine paths, user folders, and network mount specifics from defaults in `install.sh` and codebase.
- **Dynamic Mount Discovery**: Enhanced disk / volume path inference in dashboard analytics to dynamically inspect `/mnt` and `/media` rather than static volume paths.

---

## [6.0.0] - 2026-10-23

### Added
- **Monorepo Suite Architecture**: Unified `nnuva` CLI and `nnuva-report` into a single coordinated repository.
- **Universal 1-Line Installer**: Introduced interactive one-liner (`curl -fsSL ... | bash`) supporting modular installation (all, nnuva CLI only, or report dashboard only), uninstall, and cron scheduling.
- **Dynamic Terminal Matrix Output**: Upgraded CLI engine with dynamic terminal width wrapping, column profiles (`--tech`, `--lang`), and custom column filters.
- **SQLite Analytics Engine**: Backed dashboard generation with high-performance SQLite caching alongside JSON cache compatibility.
