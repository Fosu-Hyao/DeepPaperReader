from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .config import db_path, ensure_app_dirs


SCHEMA_VERSION = 1


def connect(path: Path | None = None) -> sqlite3.Connection:
    ensure_app_dirs()
    conn = sqlite3.connect(path or db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def migrate() -> None:
    with transaction() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
              version INTEGER PRIMARY KEY,
              applied_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS papers (
              id TEXT PRIMARY KEY,
              sha256 TEXT NOT NULL UNIQUE,
              original_filename TEXT NOT NULL,
              original_path TEXT,
              title TEXT,
              authors TEXT,
              page_count INTEGER,
              has_text_layer INTEGER DEFAULT 1,
              unsupported_reason TEXT,
              source_path TEXT NOT NULL,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              last_opened_at TEXT,
              last_page INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS translation_jobs (
              id TEXT PRIMARY KEY,
              paper_id TEXT NOT NULL,
              status TEXT NOT NULL,
              progress INTEGER DEFAULT 0,
              engine TEXT NOT NULL,
              provider TEXT NOT NULL,
              model TEXT,
              lang_from TEXT,
              lang_to TEXT,
              pages TEXT,
              thread_count INTEGER,
              api_concurrency INTEGER,
              context_chars INTEGER,
              prompt_hash TEXT,
              output_dir TEXT NOT NULL,
              mono_pdf_path TEXT,
              dual_pdf_path TEXT,
              log_path TEXT,
              error_message TEXT,
              created_at TEXT NOT NULL,
              started_at TEXT,
              finished_at TEXT,
              FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS qa_sessions (
              id TEXT PRIMARY KEY,
              paper_id TEXT NOT NULL,
              title TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS qa_messages (
              id TEXT PRIMARY KEY,
              session_id TEXT NOT NULL,
              role TEXT NOT NULL,
              content TEXT NOT NULL,
              citations_json TEXT,
              model TEXT,
              selection_json TEXT,
              created_at TEXT NOT NULL,
              FOREIGN KEY (session_id) REFERENCES qa_sessions(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS settings (
              key TEXT PRIMARY KEY,
              value_json TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS paper_chunks (
              id TEXT PRIMARY KEY,
              paper_id TEXT NOT NULL,
              page INTEGER,
              chunk_index INTEGER NOT NULL,
              text TEXT NOT NULL,
              section_title TEXT,
              char_count INTEGER,
              token_estimate INTEGER,
              source_variant TEXT DEFAULT 'source',
              created_at TEXT NOT NULL,
              FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS paper_chunks_fts USING fts5(
              text,
              section_title,
              content='paper_chunks',
              content_rowid='rowid'
            );

            CREATE TABLE IF NOT EXISTS glossaries (
              id TEXT PRIMARY KEY,
              scope TEXT NOT NULL,
              paper_id TEXT,
              term TEXT NOT NULL,
              translation TEXT NOT NULL,
              note TEXT,
              case_sensitive INTEGER DEFAULT 0,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_translation_jobs_paper
              ON translation_jobs(paper_id, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_qa_sessions_paper
              ON qa_sessions(paper_id, updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_qa_messages_session
              ON qa_messages(session_id, created_at);
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO schema_migrations(version, applied_at)
            VALUES (?, datetime('now'))
            """,
            (SCHEMA_VERSION,),
        )


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}
