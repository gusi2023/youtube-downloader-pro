"""Esquema SQLite y migraciones."""

SCHEMA_VERSION = 1

DDL = """
CREATE TABLE IF NOT EXISTS schema_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS queue_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    title TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'waiting',
    priority INTEGER NOT NULL DEFAULT 0,
    progress REAL NOT NULL DEFAULT 0,
    mode TEXT NOT NULL DEFAULT 'audio_mp3',
    quality TEXT DEFAULT 'Mejor audio',
    output_dir TEXT NOT NULL,
    single_video INTEGER NOT NULL DEFAULT 0,
    embed_thumbnail INTEGER NOT NULL DEFAULT 1,
    retry_count INTEGER NOT NULL DEFAULT 0,
    error_message TEXT DEFAULT '',
    extractor TEXT DEFAULT 'youtube',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS download_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    title TEXT DEFAULT '',
    output_dir TEXT NOT NULL,
    mode TEXT NOT NULL,
    items_count INTEGER DEFAULT 0,
    success INTEGER NOT NULL DEFAULT 1,
    bytes_downloaded INTEGER DEFAULT 0,
    duration_ms INTEGER DEFAULT 0,
    extractor TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL UNIQUE,
    title TEXT DEFAULT '',
    extractor TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    payload TEXT DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS download_stats (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    total_downloads INTEGER DEFAULT 0,
    total_bytes INTEGER DEFAULT 0,
    total_seconds_saved INTEGER DEFAULT 0,
    mp3_count INTEGER DEFAULT 0,
    mp4_count INTEGER DEFAULT 0,
    last_download_at TEXT
);

INSERT OR IGNORE INTO download_stats (id) VALUES (1);

CREATE INDEX IF NOT EXISTS idx_queue_status ON queue_items(status, priority DESC);
CREATE INDEX IF NOT EXISTS idx_history_created ON download_history(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_favorites_url ON favorites(url);
"""
