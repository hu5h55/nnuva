# SPDX-License-Identifier: GPL-3.0-only
# src/nnuva_report/cli.py
"""
NNUVA Report Command-Line Interface Entry Point.

Purpose:
  Parse CLI flags for nnuva-report, display local cache and SQLite database
  diagnostics when requested (-i/--info), or run the end-to-end SQLite ETL
  pipeline and static HTML/JSON dashboard compiler.

Architecture & Data Flow:
  CLI args (sys.argv) -> SystemManager() -> gather_metrics() -> generate_html().

External Dependencies & Touchpoints:
  - CLI arguments via sys.argv (parsed with argparse).
  - Local ~/.nnuva/ffprobe_cache.json and ~/.nnuva/nnuva.db via SystemManager
    and engine.gather_metrics.
  - Output HTML dashboard and nnuva.json API snapshot written via
    generator.generate_html.

Security & Trust Boundaries:
  - Read-only against media paths; writes only to ~/.nnuva/nnuva.db and the
    user-selected report output directory.
  - No outbound network connections or external subprocess execution.

Exit Codes:
  - 0: Clean completion (report generated, --info displayed, or --version).
  - 2: Invalid CLI arguments rejected by argparse.
"""
import argparse
import sys
from .system import SystemManager, Color
from .engine import gather_metrics
from .generator import generate_html
from . import VERSION

def main():
    """
    Input:
      - Parameters: None.
      - External Sources:
          * sys.argv CLI flags: -i/--info, -o/--output PATH, -v/--version.
          * Local ~/.nnuva/ffprobe_cache.json and ~/.nnuva/nnuva.db read via
            SystemManager and gather_metrics().

    Objective:
      Initialize SystemManager, parse CLI flags, and dispatch either the
      local environment diagnostics view (--info) or the full SQLite ETL and
      HTML/JSON dashboard generation pipeline. If gather_metrics() returns
      None (missing nnuva core engine or missing/unreadable cache), abort
      HTML compilation cleanly without raising an unhandled traceback.

    Output:
      - Return (None): Returns None after report generation, or terminates
        early via sys.exit(0) when --info or --version is supplied.
      - Side Effects:
          * Prints system diagnostics or ETL/generation progress to stdout.
          * Updates ~/.nnuva/nnuva.db via gather_metrics().
          * Writes HTML report and sibling nnuva.json via generate_html().

    Example Output:
      # Invoking `nnuva-report -o /var/www/html/nnuva/` prints:
      # ⬢-nnuva-report Syncing cache to SQLite database...
      # ✓ Success! Report generated at: /var/www/html/nnuva/index.html
      # ✓ Success! API Data generated at: /var/www/html/nnuva/nnuva.json
    """
    sys_mgr = SystemManager()

    parser = argparse.ArgumentParser(description=f'{sys_mgr.brand} {Color.CYAN}v{VERSION}{Color.RESET}')
    parser.add_argument('-i', '--info', action='store_true', help="Show system and database info")
    parser.add_argument('-o', '--output', type=str, help='Specify custom output path (directory or file)')
    parser.add_argument('-v', '--version', action='version', version=f'{sys_mgr.brand} v{VERSION}')
    
    args = parser.parse_args()

    if args.info:
        sys_mgr.info()
        sys.exit(0)

    # 1. Run the SQLite ETL Pipeline
    metrics = gather_metrics(sys_mgr)
    
    # 2. Compile the HTML Artifact
    if metrics:
        generate_html(sys_mgr, args, metrics)

if __name__ == '__main__':
    main()
