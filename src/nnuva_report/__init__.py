# SPDX-License-Identifier: GPL-3.0-only
# src/nnuva_report/__init__.py
"""
NNUVA Report Package Metadata and Release Changelog Registry.

Purpose:
  Expose the canonical application name (APP_NAME), synchronized semantic
  version string (VERSION), and append-only UI changelog entries
  (CHANGELOG_LINES) embedded into the generated nnuva-report HTML dashboard.

Architecture & Data Flow:
  Imported by cli.py, system.py, and generator.py as the single source of
  package identity and release history within the nnuva-report subpackage.

External Dependencies & Touchpoints:
  - None (pure static constants module; zero external dependencies).

Security & Trust Boundaries:
  - Static metadata only; performs no filesystem, network, or subprocess I/O.
  - CHANGELOG_LINES is append-only (prepend newest entry) so prior release
    history remains immutable.
"""

APP_NAME = "nnuva-report"
VERSION = "6.3.1"

CHANGELOG_LINES = [
    "v6.3.1 (2026-12-25) - UI/UX: Removed hardcoded 114/148 outer width caps in compute_nnuva_layout() (max_outer=None) so nnuva adapts dynamically across full terminal width.",
    "v6.3.0 (2026-12-25) - SECURITY: Added -z/--zero-trust read-only no-cache verification mode blocking mutating flags and symlink escapes outside requested roots, plus explicit installer subprocess timeouts (nclear-check -z PASS).",
    "v6.2.4 (2026-12-21) - PERF/FIX: Fast iterative os.scandir() discovery with live directory progress & instant Ctrl+C cancellation; lazy ffprobe cache loading inside spinner; atomic compact-JSON CacheManager.save() via temp file + os.replace().",
    "v6.2.3 (2026-12-20) - UI/UX: Adopted ncrush v1.5.0 root symmetric bottom border (╰─⠋───⬡─╯) pairing persistent border-toned bottom-left Braille heartbeat with bottom-right ⬡/⬢ signature.",
    "v6.2.2 (2026-12-20) - UX: Adopted ncrush v1.4.0 Unix/Emacs/less/Vim navigation (viewport-aware v/Ctrl+V/Ctrl+F/PgDn & V/Alt+V/Ctrl+B/PgUp paging, d/Ctrl+D & u/Ctrl+U half-page, g/Home/< & G/End/> top/bottom, Ctrl+N/Ctrl+P line stepping, Ctrl+L Emacs recenter-top-bottom + full redraw, and ? boxed keymap overlay).",
    "v6.2.1 (2026-12-20) - FIX: Constrained find_ncrush_marker() strictly to the bottom-right box border signature ('─⬡─╯'/'─⬢─╯'/'-⬡-+'/'-⬢-+') so NQI hexagon glyphs in the footer legend or scrolled table rows never pulse.",
    "v6.2.0 (2026-12-20) - UI/UX: Integrated full ncrush v1.3.0 Terminal UI/UX design system into nnuva CLI (interactive L0->L1->L2 progressive drill-down, collapsible folders, 2-row hover preview, L1 file stream inspector, L1 quality summary & cache hygiene views, L2 safe action checkpoints, live Braille progress spinner, auto light/dark OSC 11 adaptation, -l/--list & -s/--summary static rounded-box modes, --json output, and subtle border-toned breathing ⬡/⬢ signature).",
    "v6.1.0 (2026-12-19) - DOCS/AUDIT: Upgraded nnuva CLI and nnuva-report package to nclear VISIBILITY audit-grade documentation contracts (Input/Objective/Output/Example Output, numbered walkthrough steps, justified exception handlers, pinned GPL-3.0-only SPDX headers) with zero behavioral changes.",
    "v6.0.4 (2026-10-23) - UI/UX: Replaced floating action button with an integrated circular kebab menu button in the footer next to the theme toggle pill.",
    "v6.0.3 (2026-10-23) - UI/UX: Standalone floating hex button with modern circular halo glow, dedicated system health modal, unified header & sticky search bar alignment, and streamlined single-line footer.",
    "v6.0.2 (2026-10-23) - FIX: Bundled web dashboard template into repository, robust 1-liner auto-update with branch reset, and fallback full-archive tarball downloads.",
    "v6.0.1 (2026-10-23) - FIX: Sanitized dynamic library path enrichment and installer path defaults.",
    "v6.0.0 (2026-10-23) - MAJOR: Unified under NNUVA Suite monorepo with simultaneous CLI and dashboard release synchronization.",
    "v5.8.1 (2026-10-23) - UI/UX: Added floating theme dock & quick baseline reset button, updated AI-Generated badges with GitHub links, and restored standard CLI help & version flags.",
    "v5.8.0 (2026-10-18) - FEAT: Added 'Storage Footprint & Folder Hogs' 3-tile row (Storage by Category, Top Series & Collection Hogs, Storage Efficiency GB/Hour), a sortable 'Folder Hogs: Top Largest Series & Collections' leaderboard table, total playback runtime telemetry, and Category / Bit Depth / Container filters.",
    "v5.7.0 (2026-10-18) - FEAT: Added 3-mode Theme Engine (Light / Dark / OLED, defaulting to OLED pitch-black #000000) with 1-click header cycle toggle, segmented menu controls, rim-bordered cards, and live Chart.js canvas re-theming.",
    "v5.6.9 (2026-05-13) - UX: Duration radar axis now uses the 75th-percentile of library durations instead of the absolute max. Outlier multi-hour recordings (concerts, batched TV files) no longer crush typical movie scores — a 90-minute film now scores 100% in a TV-heavy library, where it previously scored ~20%.",
    "v5.6.8 (2026-05-13) - UX: Media Footprint radar axes refined. Replaced weak axes (FPS, Audio Channels) with Duration and Bit Depth. Replaced FPS spec card with Size in the Quantifiable Media Specs grid.",
    "v5.6.7 (2026-05-13) - UX: Media Footprint chart rebuilt as 6-axis hexagonal radar. Normalization now uses real library maxes scanned from rawFiles instead of hardcoded thresholds.",
    "v5.6.6 (2026-05-09) - UX: KPI grid restructured. Left column stacks Total Files / Total Storage vertically. Right block is a 2x2 grid: Optimal + Upgrade on top, Transcode + Reclaimable on bottom.",
    "v5.6.5 (2026-05-09) - FIX: Re-applied v5.6.3 expand-button onclick fix that was inadvertently regressed in v5.6.4 modal restyle work.",
    "v5.6.4 (2026-05-09) - UX: Chart fullscreen modal restyled to match file modal — fixed header bar, separate scrollable body wrapper.",
    "v5.6.3 (2026-05-09) - FIX: Chart/trend card expand button (⛶) — onclick attr had a broken multi-line string literal.",
    "v5.6.2 (2026-04-19) - SYS: Finalized modular Python backend with SQLite ETL pipeline.",
    "v5.6.1 (2026-04-19) - FIX: Safe template injection to prevent MemoryError crashes.",
    "v5.6.0 (2026-04-18) - FEAT: Bitrate Analysis row with real data; History panel shows library change deltas."
]
