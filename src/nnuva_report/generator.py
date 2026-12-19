# SPDX-License-Identifier: GPL-3.0-only
# src/nnuva_report/generator.py
"""
NNUVA Report Static HTML Dashboard and JSON Snapshot Compiler.

Purpose:
  Assemble the self-contained single-file HTML dashboard (index.html or
  nnuva_report.html) and sibling nnuva.json API snapshot from the metrics
  dictionary produced by engine.gather_metrics().

Architecture & Data Flow:
  metrics dict -> compress_to_b64() (gzip + Base64 for history & file rows)
  -> read bundled templates (index.html, style.css, app.js) -> safe_inject()
  token substitution -> write output HTML file and sibling nnuva.json.

External Dependencies & Touchpoints:
  - Python standard library only (json, base64, gzip, pathlib).
  - Read-only bundled templates under src/nnuva_report/templates/:
    index.html, style.css, app.js.
  - Writes output HTML report and sibling nnuva.json to user-selected path or
    current working directory.

Security & Trust Boundaries:
  - Uses literal string split/join (safe_inject) rather than regex or
    str.format to avoid backreference expansion or MemoryError on multi-MB
    Base64 payloads.
  - Performs no network calls and executes no external commands.
"""
import json
import base64
import gzip
from pathlib import Path
from .system import Color
from . import VERSION, CHANGELOG_LINES

def safe_inject(template_str, tag, replacement_data):
    """
    Input:
      - Parameters:
          * template_str (str): Source template text containing placeholder
            tokens.
          * tag (str): Exact literal placeholder token to replace (for
            example '__NNUVA_CSS__').
          * replacement_data (Any): Value converted via str() and spliced
            wherever tag occurs.
      - External Sources: None.

    Objective:
      Replace every occurrence of tag in template_str with replacement_data
      using split/join rather than regex substitution so large Base64 payloads
      cannot trigger regex escape errors or excessive buffer copying. Return
      template_str unchanged when tag is empty or absent.

    Output:
      - Return (str): Resulting template string with all occurrences of tag
        substituted.
      - Side Effects: None (pure function).

    Example Output:
      "<span>v6.1.0</span>"
    """
    if not tag or tag not in template_str:
        return template_str
    parts = template_str.split(tag)
    return str(replacement_data).join(parts)

def compress_to_b64(data_object):
    """
    Input:
      - Parameters:
          * data_object (Any): JSON-serializable Python structure (typically a
            list of history snapshots or minified media file dicts).
      - External Sources: None.

    Objective:
      Serialize data_object to compact UTF-8 JSON, gzip-compress the byte
      stream, and Base64-encode the result into an ASCII string suitable for
      embedding directly inside the generated HTML template for client-side
      decompression.

    Output:
      - Return (str): UTF-8 Base64 string encoding the gzipped JSON payload.
      - Side Effects: None (pure function).

    Example Output:
      "H4sIAAAAAAAC/4uOBQApu0wNAgAAAA=="
    """
    json_str = json.dumps(data_object)
    compressed_bytes = gzip.compress(json_str.encode('utf-8'))
    return base64.b64encode(compressed_bytes).decode('utf-8')

def generate_html(sys_mgr, args, metrics):
    """
    Input:
      - Parameters:
          * sys_mgr (SystemManager): Host context providing formatted CLI brand
            prefix for error messages.
          * args (argparse.Namespace): Parsed CLI arguments; inspects
            args.output (str or None) to resolve destination path.
          * metrics (dict): Payload returned by engine.gather_metrics()
            containing history_log, minified_files, current_snapshot, and
            cache/database metadata keys.
      - External Sources:
          * Bundled template files in src/nnuva_report/templates/: index.html,
            style.css, and app.js.
          * Package constants VERSION and CHANGELOG_LINES.
          * Current working directory (Path.cwd()) when args.output is omitted.

    Objective:
      Compile the standalone NNUVA HTML report and companion nnuva.json file.
      Compress history and media file arrays into gzip+Base64 payloads, load
      the bundled HTML/CSS/JS templates, inject all metadata and compressed
      placeholders, resolve the output file target (defaulting to
      ./nnuva_report.html or <dir>/index.html when a directory is passed),
      and write both artifacts to disk. Report missing templates or I/O
      errors cleanly to stdout without crashing the caller.

    Output:
      - Return (None): Writes files to disk and prints confirmation or error
        messages to stdout.
      - Side Effects:
          * Creates parent directories for the output path if absent.
          * Overwrites the resolved HTML file and sibling nnuva.json file.
          * Prints success paths or red error diagnostics to stdout.

    Example Output:
      # stdout:
      # ✓ Success! Report generated at: /home/hu5h/nnuva_report.html
      # ✓ Success! API Data generated at: /home/hu5h/nnuva.json
    """
    # Step 1: Build HTML changelog list and gzip+Base64 data payloads
    ui_changelog = "".join([f"<li>{line}</li>" for line in CHANGELOG_LINES])

    json_history_b64 = compress_to_b64(metrics.get("history_log", []))
    json_files_b64 = compress_to_b64(metrics.get("minified_files", []))

    # Step 2: Load bundled HTML, CSS, and JavaScript template sources
    tpl_dir = Path(__file__).parent / 'templates'
    
    try:
        with open(tpl_dir / 'index.html', 'r', encoding='utf-8') as f:
            html = f.read()
        with open(tpl_dir / 'style.css', 'r', encoding='utf-8') as f:
            css = f.read()
        with open(tpl_dir / 'app.js', 'r', encoding='utf-8') as f:
            js = f.read()
    except FileNotFoundError as e:
        print(f"{sys_mgr.brand} {Color.RED}Error: Template file missing: {e}{Color.RESET}")
        return

    # Step 3: Inject CSS, JavaScript, scalar metadata, and compressed payloads
    # 1. Inject CSS/JS into the skeleton
    html = safe_inject(html, "__NNUVA_CSS__", f"<style>\n{css}\n</style>")
    html = safe_inject(html, "__NNUVA_JS__", f"<script>\n{js}\n</script>")
    
    # 2. Inject Variables (MUST USE THESE EXACT STRINGS)
    html = safe_inject(html, "__VERSION__", VERSION)
    html = safe_inject(html, "__CACHE_MTIME__", metrics.get("cache_mtime", "Unknown"))
    html = safe_inject(html, "__NNUVA_CACHE_VERSION__", str(metrics.get("nnuva_cache_version", "1")))
    html = safe_inject(html, "__CACHE_SIZE_MB__", str(metrics.get("cache_size_mb", "0")))
    html = safe_inject(html, "__HIST_ENTRIES__", str(metrics.get("hist_entries", "0")))
    html = safe_inject(html, "__HIST_SIZE_KB__", str(metrics.get("hist_size_kb", "0")))
    html = safe_inject(html, "__HIST_MTIME__", str(metrics.get("hist_mtime", "Unknown")))
    html = safe_inject(html, "__UI_CHANGELOG__", ui_changelog)
    
    # 3. Inject the Heavy Payloads
    html = safe_inject(html, "__JSON_HISTORY_B64__", json_history_b64)
    html = safe_inject(html, "__JSON_FILES_B64__", json_files_b64)

    # Step 4: Resolve destination HTML and sibling nnuva.json paths
    if args.output:
        out_path = Path(args.output)
        if out_path.is_dir() or args.output.endswith('/'):
            output_file = out_path / 'index.html'
        else:
            output_file = out_path
    else:
        output_file = Path.cwd() / 'nnuva_report.html'

    json_output_file = output_file.with_name('nnuva.json')

    # Step 5: Persist compiled HTML report and JSON API snapshot to disk
    try:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)
        
        with open(json_output_file, 'w', encoding='utf-8') as f:
            json.dump(metrics.get("current_snapshot", {}), f, indent=4)
            f.write('\n')
            
        print(f"\n{Color.GREEN}✓ Success! Report generated at:{Color.RESET} {output_file}")
        print(f"{Color.GREEN}✓ Success! API Data generated at:{Color.RESET} {json_output_file}")
    except Exception as e:
        # Fail-closed on disk/permission write failure: report exact error and return cleanly without partial success output.
        print(f"{sys_mgr.brand} {Color.RED}Error saving report: {e}{Color.RESET}")
