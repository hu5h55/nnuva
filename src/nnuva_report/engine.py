# SPDX-License-Identifier: GPL-3.0-only
# src/nnuva_report/engine.py
"""
NNUVA Report SQLite ETL Pipeline and Metrics Aggregator.

Purpose:
  Dynamically load the sibling nnuva core module, incrementally synchronize
  ~/.nnuva/ffprobe_cache.json into ~/.nnuva/nnuva.db, prune deleted media
  files, record daily historical library snapshots, and emit the structured
  metrics dictionary consumed by generator.generate_html().

Architecture & Data Flow:
  ~/.nnuva/ffprobe_cache.json -> load_nnuva_module() (for CACHE_VERSION and
  parse_ffprobe_data) -> init_db() -> incremental UPSERT/DELETE in SQLite
  files table -> daily snapshot UPSERT in SQLite history table -> return
  metrics dict (metadata + 90-day history_log + minified_files + snapshot).

External Dependencies & Touchpoints:
  - Python standard library only (sys, json, copy, sqlite3, pathlib, datetime,
    importlib).
  - Dynamically loads nnuva.py (or installed nnuva binary) from repo root,
    sys_mgr.target_dir, or current working directory.
  - Reads ~/.nnuva/ffprobe_cache.json and verifies media path existence on disk.
  - Creates and updates ~/.nnuva/nnuva.db (tables: files, history).

Security & Trust Boundaries:
  - Executes local nnuva source via SourceFileLoader from trusted monorepo,
    user bin, or working directory candidate paths.
  - Uses parameterized SQLite queries throughout to prevent SQL injection
    from arbitrary media filenames.
  - Performs zero network access and spawns no subprocesses.
"""
import sys
import json
import copy
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from importlib.machinery import SourceFileLoader
import importlib.util
from .system import Color

def load_nnuva_module(sys_mgr):
    """
    Input:
      - Parameters:
          * sys_mgr (SystemManager): Host context providing target_dir for
            locating an installed nnuva executable.
      - External Sources:
          * Filesystem probe across 5 candidate paths in priority order:
            repo_root/nnuva.py, repo_root/nnuva, sys_mgr.target_dir/nnuva,
            cwd/nnuva, cwd/nnuva.py.
          * Global sys.modules registry (registers loaded module as 'nnuva').

    Objective:
      Locate and dynamically import the nnuva core module so gather_metrics()
      can reuse the exact CACHE_VERSION prefix and parse_ffprobe_data() NQI
      scoring logic without duplicating parser rules. Skip unreadable or
      broken candidates and return None if no candidate loads cleanly.

    Output:
      - Return (types.ModuleType | None): Loaded nnuva module object on
        success, or None if no valid candidate could be imported.
      - Side Effects:
          * Executes top-level module code of the matched nnuva script.
          * Inserts the loaded module into sys.modules['nnuva'].

    Example Output:
      <module 'nnuva' from '/mnt/shin6/git/nnuva/nnuva.py'>
    """
    repo_root = Path(__file__).resolve().parent.parent.parent
    candidates = [
        repo_root / 'nnuva.py',
        repo_root / 'nnuva',
        sys_mgr.target_dir / 'nnuva',
        Path.cwd() / 'nnuva',
        Path.cwd() / 'nnuva.py'
    ]
    for target_path in candidates:
        if target_path.exists():
            try:
                loader = SourceFileLoader("nnuva", str(target_path))
                spec = importlib.util.spec_from_loader(loader.name, loader)
                nnuva = importlib.util.module_from_spec(spec)
                sys.modules["nnuva"] = nnuva
                loader.exec_module(nnuva)
                return nnuva
            except Exception:
                # Fail-open across candidate list: if one nnuva copy fails to import, continue probing remaining fallback paths.
                continue
    return None

def init_db(db_path):
    """
    Input:
      - Parameters:
          * db_path (Path | str): Filesystem path to the SQLite database file
            (typically ~/.nnuva/nnuva.db).
      - External Sources:
          * Local SQLite database file at db_path (created if absent).

    Objective:
      Open a SQLite connection configured with sqlite3.Row dict-like access
      and idempotently create the files (per-media parsed telemetry) and
      history (daily JSON snapshot log) tables if they do not already exist.

    Output:
      - Return (sqlite3.Connection): Open, schema-initialized SQLite
        connection with row_factory set to sqlite3.Row.
      - Side Effects:
          * Creates db_path on disk if missing and commits DDL schema tables.

    Example Output:
      <sqlite3.Connection object at 0x7f0000000000>
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS files (
        file_path TEXT PRIMARY KEY, dir_name TEXT, file_name TEXT,
        size_bytes INTEGER, size_str TEXT, mtime TEXT, res TEXT,
        nqi TEXT, video TEXT, audio TEXT, audio_base TEXT,
        hdr TEXT, dur TEXT, bitrate TEXT, fps TEXT, depth TEXT,
        lang TEXT, subs TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS history (
        date TEXT PRIMARY KEY, snapshot_json TEXT
    )''')
    conn.commit()
    return conn

def gather_metrics(sys_mgr):
    """
    Input:
      - Parameters:
          * sys_mgr (SystemManager): Host context providing db_dir (~/.nnuva),
            target_dir, and formatted CLI brand prefix.
      - External Sources:
          * Loaded nnuva core module via load_nnuva_module(sys_mgr).
          * JSON cache file at ~/.nnuva/ffprobe_cache.json and its stat().
          * SQLite database at ~/.nnuva/nnuva.db and its stat().
          * Live filesystem Path.exists() and stat() checks on cached media
            file paths to detect deletions and compute added_gb deltas.
          * System wall-clock date via datetime.now().

    Objective:
      Run the incremental SQLite ETL pipeline from ffprobe_cache.json into
      nnuva.db and compile all dashboard metrics. Re-parse only new or
      size/mtime-modified media entries whose files still exist on disk,
      delete stale rows for files missing on disk, compute NQI quality tier
      aggregates (optimal=4+5, transcode=6+7, upgrade=1+2) and library
      add/remove deltas, persist today's snapshot into the history table,
      retrieve the trailing 90 days (synthesizing a prior-day baseline point
      when only 1 day exists so trend charts render), and export all minified
      file records. Return None if the nnuva engine or cache file is missing
      or unreadable.

    Output:
      - Return (dict | None): Metrics bundle with keys 'nnuva_cache_version',
        'cache_size_mb', 'cache_mtime', 'hist_entries', 'hist_size_kb',
        'hist_mtime', 'history_log', 'minified_files', and 'current_snapshot',
        or None on fatal precondition failure.
      - Side Effects:
          * Writes live progress percentage updates to stdout.
          * Inserts/updates/deletes rows in ~/.nnuva/nnuva.db (files and
            history tables).

    Example Output:
      {
          "nnuva_cache_version": 2,
          "cache_size_mb": 14.25,
          "cache_mtime": "2026-12-19 03:30",
          "hist_entries": 12,
          "hist_size_kb": 3890.5,
          "hist_mtime": "2026-12-19 03:45:00",
          "history_log": [{"date": "2026-12-19", "total_files": 420, "total_gb": 3180, ...}],
          "minified_files": [{"dir": "/mnt/media", "file": "Movie.mkv", "NQI": "5", ...}],
          "current_snapshot": {"date": "2026-12-19", "total_files": 420, "total_gb": 3180, ...}
      }
    """
    # Step 1: Load nnuva core parser and verify local cache precondition
    nnuva = load_nnuva_module(sys_mgr)
    if not nnuva:
        print(f"{sys_mgr.brand} {Color.RED}Error: 'nnuva' core engine missing.{Color.RESET}")
        return None

    cache_file = sys_mgr.db_dir / 'ffprobe_cache.json'
    db_path = sys_mgr.db_dir / 'nnuva.db'
    
    if not cache_file.exists():
        print(f"{sys_mgr.brand} {Color.RED}Error: Cache not found. Run a scan first.{Color.RESET}")
        return None

    # Step 2: Read ffprobe JSON cache and capture file size/mtime metadata
    # 1. Read JSON Cache
    try:
        cache_stat = cache_file.stat()
        cache_size_mb = round(cache_stat.st_size / (1024 * 1024), 2)
        cache_mtime = datetime.fromtimestamp(cache_stat.st_mtime).strftime('%Y-%m-%d %H:%M')
        with open(cache_file, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
    except Exception as e:
        # Fail-closed on corrupt/unreadable JSON cache: abort ETL cleanly instead of writing empty metrics to SQLite.
        print(f"{sys_mgr.brand} Error reading cache: {e}")
        return None

    # Step 3: Incrementally parse new/changed cache entries and sync to SQLite
    # 2. Sync to SQLite
    conn = init_db(db_path)
    c = conn.cursor()
    c.execute("SELECT file_path, size_bytes, mtime FROM files")
    existing_files = {row['file_path']: {'size': row['size_bytes'], 'mtime': row['mtime']} for row in c.fetchall()}
    
    current_paths = set()
    added_paths = []
    to_insert = []

    prefix = f"v{nnuva.CACHE_VERSION}_"
    cache_items = list(cache_data.items())
    total_items = len(cache_items)

    sys.stdout.write(f"{sys_mgr.brand} {Color.CYAN}Syncing cache to SQLite database...{Color.RESET}\n")

    for i, (key, raw_ffprobe) in enumerate(cache_items, 1):
        if i % 100 == 0 or i == total_items:
            pct = i / total_items
            sys.stdout.write(f'\r{sys_mgr.brand} {Color.CYAN}Processing {i}/{total_items} ... {Color.BOLD}{int(pct * 100)}%{Color.RESET} ')
            sys.stdout.flush()

        if not key.startswith(prefix):
            continue 
            
        try:
            parts = key[len(prefix):].split('_')
            mtime_str = parts.pop()
            size_bytes = int(parts.pop())
            file_path = Path('_'.join(parts))
            full_path_str = str(file_path)
            
            if not file_path.exists():
                continue
                
            current_paths.add(full_path_str)

            is_new = full_path_str not in existing_files
            is_updated = not is_new and (existing_files[full_path_str]['size'] != size_bytes or existing_files[full_path_str]['mtime'] != mtime_str)

            if is_new or is_updated:
                parsed_data = nnuva.parse_ffprobe_data(
                    data=raw_ffprobe, filepath=file_path, size_bytes=size_bytes, 
                    dir_name=str(file_path.parent), nqi_audio=False
                )
                if parsed_data.get('error') or parsed_data.get('skip'): continue

                raw_audio = parsed_data.get('AUDIO', 'Unknown')
                base_audio = raw_audio.split(' ')[0] if raw_audio != 'N/A' else 'Unknown'

                to_insert.append((
                    full_path_str, parsed_data.get('dir', 'Unknown'), parsed_data.get('file', 'Unknown'),
                    size_bytes, parsed_data.get('SIZE', '0B'), mtime_str, parsed_data.get('RES', 'Unknown'), 
                    str(parsed_data.get('NQI', 'Unknown')), parsed_data.get('VIDEO', 'Unknown'), 
                    parsed_data.get('AUDIO', 'Unknown'), base_audio, parsed_data.get('HDR', 'Unknown'), 
                    parsed_data.get('DUR', 'N/A'), parsed_data.get('BITRATE', 'N/A'), parsed_data.get('FPS', 'N/A'), 
                    parsed_data.get('DEPTH', 'N/A'), parsed_data.get('LANG', 'N/A'), parsed_data.get('SUBS', 'N/A')
                ))
                if is_new: added_paths.append(full_path_str)
        except Exception:
            # Fail-open per cache entry: skip malformed keys or unreadable paths so one bad record does not stall the full library sync.
            continue

    sys.stdout.write('\n')

    # Step 4: Commit batched UPSERTs and prune deleted files from SQLite
    # Commit Inserts & Deletions
    if to_insert:
        c.executemany('''REPLACE INTO files VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', to_insert)
    
    removed_paths = {p for p in (set(existing_files.keys()) - current_paths) if not Path(p).exists()}
    if removed_paths:
        c.executemany("DELETE FROM files WHERE file_path = ?", [(p,) for p in removed_paths])
    conn.commit()

    # Step 5: Compute SQLite NQI summary aggregates, deltas, and 90-day history log
    # 3. Fast SQL Queries for the Dashboard
    c.execute("SELECT COUNT(*), SUM(size_bytes) FROM files")
    total_files, total_bytes = c.fetchone()
    total_bytes = total_bytes or 0
    total_gb = int(total_bytes / (1024**3))

    c.execute("SELECT nqi, COUNT(*), SUM(size_bytes) FROM files GROUP BY nqi")
    nqi_rows = c.fetchall()
    nqi_counts = {row['nqi']: row[1] for row in nqi_rows}
    nqi_size_bytes = {row['nqi']: row[2] for row in nqi_rows}

    optimal_count = nqi_counts.get('4', 0) + nqi_counts.get('5', 0)
    transcode_count = nqi_counts.get('6', 0) + nqi_counts.get('7', 0)
    upgrade_count = nqi_counts.get('1', 0) + nqi_counts.get('2', 0)

    added_gb = sum(st.stat().st_size for p in added_paths if (st:=Path(p)).exists()) / (1024**3)
    removed_gb = sum(existing_files[p]['size'] for p in removed_paths) / (1024**3)

    delta = None
    if existing_files:
        delta = {
            "added": len(added_paths), "removed": len(removed_paths),
            "added_gb": round(added_gb, 2), "removed_gb": round(removed_gb, 2),
            "sample_added": [Path(p).name for p in sorted(added_paths)[:10]],
            "sample_removed": [Path(p).name for p in sorted(removed_paths)[:10]],
        }

    current_snapshot = {
        "date": datetime.now().strftime('%Y-%m-%d'), "total_files": total_files, "total_gb": total_gb,
        "optimal": optimal_count, "transcode": transcode_count, "upgrade": upgrade_count,
        "nqi": {"counts": nqi_counts, "sizes_gb": {k: round(v / (1024**3), 2) for k, v in nqi_size_bytes.items()}}
    }
    if delta is not None: current_snapshot["delta"] = delta

    # Log History
    c.execute("REPLACE INTO history VALUES (?, ?)", (current_snapshot['date'], json.dumps(current_snapshot)))
    conn.commit()

    c.execute("SELECT snapshot_json FROM (SELECT date, snapshot_json FROM history ORDER BY date DESC LIMIT 90) ORDER BY date ASC")
    history_log = [json.loads(row[0]) for row in c.fetchall()]

    if len(history_log) == 1:
        fake_entry = copy.deepcopy(history_log[0])
        curr_date = datetime.strptime(fake_entry['date'], '%Y-%m-%d')
        fake_entry['date'] = (curr_date - timedelta(days=1)).strftime('%Y-%m-%d')
        history_log.insert(0, fake_entry)

    # Step 6: Export minified file rows, close SQLite, and return metrics payload
    db_stat = db_path.stat()
    db_size_kb = round(db_stat.st_size / 1024, 2)
    db_mtime = datetime.fromtimestamp(db_stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')

    c.execute("""
        SELECT dir_name as dir, file_name as file, res as RES, nqi as NQI, 
               video as VIDEO, audio as AUDIO, audio_base as AUDIO_BASE, 
               hdr as HDR, size_bytes, size_str as SIZE, dur as DUR, 
               bitrate as BITRATE, fps as FPS, depth as DEPTH, 
               lang as LANG, subs as SUBS FROM files
    """)
    minified_files = [dict(row) for row in c.fetchall()]
    conn.close()

    return {
        "nnuva_cache_version": nnuva.CACHE_VERSION, "cache_size_mb": cache_size_mb, "cache_mtime": cache_mtime,
        "hist_entries": len(history_log), "hist_size_kb": db_size_kb, "hist_mtime": db_mtime,
        "history_log": history_log, "minified_files": minified_files, "current_snapshot": current_snapshot
    }
