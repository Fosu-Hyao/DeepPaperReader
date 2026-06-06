from __future__ import annotations

import asyncio
import hashlib
import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pypdf import PdfReader

from .config import api_providers_path, ensure_app_dirs
from .db import connect, row_to_dict, transaction


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_pdf_path(source_path: str) -> Path:
    path = Path(source_path).expanduser()
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="PDF file does not exist.")
    if path.suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Only .pdf files are supported.")
    with path.open("rb") as handle:
        if handle.read(5) != b"%PDF-":
            raise HTTPException(status_code=400, detail="File is not a valid PDF.")
    return path.resolve()


def inspect_pdf(path: Path) -> tuple[int | None, bool, str | None]:
    try:
        reader = PdfReader(str(path))
        page_count = len(reader.pages)
        has_text = False
        for page in reader.pages[: min(page_count, 3)]:
            text = page.extract_text() or ""
            if text.strip():
                has_text = True
                break
        unsupported_reason = None
        if not has_text:
            unsupported_reason = "扫描版 PDF 暂不支持，需要 OCR，当前版本未内置 OCR。"
        return page_count, has_text, unsupported_reason
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Cannot read PDF: {exc}") from exc


def import_paper(source_path: str) -> dict[str, Any]:
    source = validate_pdf_path(source_path)
    digest = sha256_file(source)
    page_count, has_text, unsupported_reason = inspect_pdf(source)

    result_id: str
    with transaction() as conn:
        existing = row_to_dict(conn.execute("SELECT * FROM papers WHERE sha256 = ?", (digest,)).fetchone())
        if existing:
            conn.execute(
                "UPDATE papers SET last_opened_at = ?, updated_at = ? WHERE id = ?",
                (now_iso(), now_iso(), existing["id"]),
            )
            result_id = existing["id"]
        else:
            paper_id = new_id("paper")
            paper_dir = ensure_app_dirs()["library"] / "papers" / paper_id
            paper_dir.mkdir(parents=True, exist_ok=False)
            internal_source = paper_dir / "source.pdf"
            shutil.copy2(source, internal_source)
            created = now_iso()
            conn.execute(
                """
                INSERT INTO papers (
                  id, sha256, original_filename, original_path, title, authors,
                  page_count, has_text_layer, unsupported_reason, source_path,
                  created_at, updated_at, last_opened_at, last_page
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    paper_id,
                    digest,
                    source.name,
                    str(source),
                    source.stem,
                    None,
                    page_count,
                    1 if has_text else 0,
                    unsupported_reason,
                    str(internal_source),
                    created,
                    created,
                    created,
                    1,
                ),
            )
            result_id = paper_id

    return get_paper(result_id)


def get_paper(paper_id: str) -> dict[str, Any]:
    with connect() as conn:
        row = row_to_dict(conn.execute("SELECT * FROM papers WHERE id = ?", (paper_id,)).fetchone())
    if not row:
        raise HTTPException(status_code=404, detail="Paper not found.")
    return row


def list_papers() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM papers ORDER BY COALESCE(last_opened_at, created_at) DESC"
        ).fetchall()
        return [row_to_dict(row) for row in rows]


def update_paper(paper_id: str, values: dict[str, Any]) -> dict[str, Any]:
    allowed = {"title", "authors", "last_page"}
    updates = {key: value for key, value in values.items() if key in allowed and value is not None}
    if not updates:
        return get_paper(paper_id)
    updates["updated_at"] = now_iso()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    params = [*updates.values(), paper_id]
    with transaction() as conn:
        cursor = conn.execute(f"UPDATE papers SET {assignments} WHERE id = ?", params)
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Paper not found.")
    return get_paper(paper_id)


def delete_paper(paper_id: str) -> None:
    paper = get_paper(paper_id)
    paper_dir = Path(paper["source_path"]).parent
    with transaction() as conn:
        conn.execute("DELETE FROM papers WHERE id = ?", (paper_id,))
    if paper_dir.exists():
        shutil.rmtree(paper_dir)


def create_translation_job(paper_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    paper = get_paper(paper_id)
    job_id = new_id("tr")
    output_dir = ensure_app_dirs()["library"] / "papers" / paper_id / "translations" / job_id
    output_dir.mkdir(parents=True, exist_ok=True)
    created = now_iso()
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO translation_jobs (
              id, paper_id, status, progress, engine, provider, model,
              lang_from, lang_to, pages, thread_count, api_concurrency,
              context_chars, prompt_hash, output_dir, log_path, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job_id,
                paper["id"],
                "queued",
                0,
                payload.get("engine") or "mock",
                payload.get("provider") or "mock",
                payload.get("model") or "mock-v0",
                payload.get("lang_from") or "en",
                payload.get("lang_to") or "zh",
                payload.get("pages"),
                payload.get("thread_count") or 2,
                payload.get("api_concurrency") or 2,
                payload.get("context_chars") or 800,
                payload.get("prompt_hash"),
                str(output_dir),
                str(output_dir / "log.txt"),
                created,
            ),
        )

    outcome = payload.get("mock_outcome") or "success"
    asyncio.create_task(run_mock_translation_job(job_id, paper["source_path"], outcome))
    return get_translation_job(job_id)


def get_translation_job(job_id: str) -> dict[str, Any]:
    with connect() as conn:
        row = row_to_dict(conn.execute("SELECT * FROM translation_jobs WHERE id = ?", (job_id,)).fetchone())
    if not row:
        raise HTTPException(status_code=404, detail="Translation job not found.")
    return row


def list_translation_jobs(paper_id: str) -> list[dict[str, Any]]:
    get_paper(paper_id)
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM translation_jobs WHERE paper_id = ? ORDER BY created_at DESC",
            (paper_id,),
        ).fetchall()
        return [row_to_dict(row) for row in rows]


def append_job_log(job: dict[str, Any], line: str) -> None:
    log_path = Path(job["log_path"])
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(line.rstrip() + "\n")


async def run_mock_translation_job(job_id: str, source_pdf: str, outcome: str) -> None:
    job = get_translation_job(job_id)
    started = now_iso()
    with transaction() as conn:
        conn.execute(
            "UPDATE translation_jobs SET status = ?, started_at = ?, progress = ? WHERE id = ?",
            ("running", started, 5, job_id),
        )
    append_job_log(job, "Mock translation started.")

    for progress in (20, 40, 60, 80):
        await asyncio.sleep(0.35)
        current = get_translation_job(job_id)
        if current["status"] == "cancelled":
            append_job_log(current, "Mock translation cancelled.")
            return
        with transaction() as conn:
            conn.execute("UPDATE translation_jobs SET progress = ? WHERE id = ?", (progress, job_id))
        append_job_log(current, f"Mock progress {progress}%.")

    current = get_translation_job(job_id)
    if outcome == "fail":
        with transaction() as conn:
            conn.execute(
                """
                UPDATE translation_jobs
                SET status = ?, progress = ?, error_message = ?, finished_at = ?
                WHERE id = ?
                """,
                ("failed", 100, "Simulated V0 mock translation failure.", now_iso(), job_id),
            )
        append_job_log(current, "Mock translation failed.")
        return

    output_dir = Path(current["output_dir"])
    mono_path = output_dir / "mono.pdf"
    dual_path = output_dir / "dual.pdf"
    shutil.copy2(source_pdf, mono_path)
    shutil.copy2(source_pdf, dual_path)
    with transaction() as conn:
        conn.execute(
            """
            UPDATE translation_jobs
            SET status = ?, progress = ?, mono_pdf_path = ?, dual_pdf_path = ?, finished_at = ?
            WHERE id = ?
            """,
            ("succeeded", 100, str(mono_path), str(dual_path), now_iso(), job_id),
        )
    append_job_log(current, "Mock translation succeeded.")


def cancel_translation_job(job_id: str) -> dict[str, Any]:
    job = get_translation_job(job_id)
    if job["status"] in {"succeeded", "failed", "cancelled"}:
        return job
    with transaction() as conn:
        conn.execute(
            """
            UPDATE translation_jobs
            SET status = ?, error_message = ?, finished_at = ?
            WHERE id = ?
            """,
            ("cancelled", "Cancelled by user.", now_iso(), job_id),
        )
    return get_translation_job(job_id)


def read_job_log(job_id: str) -> str:
    job = get_translation_job(job_id)
    path = Path(job["log_path"])
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def create_or_get_qa_session(paper_id: str, session_id: str | None, question: str) -> dict[str, Any]:
    get_paper(paper_id)
    with transaction() as conn:
        if session_id:
            row = row_to_dict(conn.execute("SELECT * FROM qa_sessions WHERE id = ?", (session_id,)).fetchone())
            if row:
                return row
        new_session_id = new_id("qa")
        created = now_iso()
        title = question.strip()[:60] or "New question"
        conn.execute(
            """
            INSERT INTO qa_sessions(id, paper_id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (new_session_id, paper_id, title, created, created),
        )
    return get_qa_session(new_session_id)


def get_qa_session(session_id: str) -> dict[str, Any]:
    with connect() as conn:
        row = row_to_dict(conn.execute("SELECT * FROM qa_sessions WHERE id = ?", (session_id,)).fetchone())
    if not row:
        raise HTTPException(status_code=404, detail="QA session not found.")
    return row


def list_qa_sessions(paper_id: str) -> list[dict[str, Any]]:
    get_paper(paper_id)
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM qa_sessions WHERE paper_id = ? ORDER BY updated_at DESC",
            (paper_id,),
        ).fetchall()
        return [row_to_dict(row) for row in rows]


def list_qa_messages(session_id: str) -> list[dict[str, Any]]:
    get_qa_session(session_id)
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM qa_messages WHERE session_id = ? ORDER BY created_at",
            (session_id,),
        ).fetchall()
        return [row_to_dict(row) for row in rows]


def ask_mock_question(paper_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    question = str(payload.get("question") or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question is required.")
    paper = get_paper(paper_id)
    session = create_or_get_qa_session(paper_id, payload.get("session_id"), question)
    selection = payload.get("selection")
    selection_json = json.dumps(selection, ensure_ascii=False) if selection else None
    created = now_iso()
    user_message_id = new_id("msg")
    assistant_message_id = new_id("msg")
    citation_page = int(selection.get("page") if isinstance(selection, dict) and selection.get("page") else paper.get("last_page") or 1)
    citation_quote = "V0 mock citation: real FTS retrieval is implemented in V1."
    answer = (
        "V0 mock answer: I saved your question and returned a page citation. "
        "Real whole-paper retrieval and LLM calls are scheduled for V1."
    )
    citations = [{"page": citation_page, "quote": citation_quote}]

    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO qa_messages(id, session_id, role, content, citations_json, model, selection_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_message_id, session["id"], "user", question, None, None, selection_json, created),
        )
        conn.execute(
            """
            INSERT INTO qa_messages(id, session_id, role, content, citations_json, model, selection_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                assistant_message_id,
                session["id"],
                "assistant",
                answer,
                json.dumps(citations, ensure_ascii=False),
                "mock-v0",
                None,
                now_iso(),
            ),
        )
        conn.execute("UPDATE qa_sessions SET updated_at = ? WHERE id = ?", (now_iso(), session["id"]))

    return {
        "session": get_qa_session(session["id"]),
        "messages": list_qa_messages(session["id"]),
    }


DEFAULT_API_PROVIDERS = {
    "translation_api": {
        "provider": "deepseek",
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-v4-flash",
        "api_key": "",
    },
    "qa_api": {
        "provider": "deepseek",
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-v4-flash",
        "api_key": "",
    },
}


def mask_provider_config(config: dict[str, Any]) -> dict[str, Any]:
    masked = json.loads(json.dumps(config))
    for section in ("translation_api", "qa_api"):
        api_key = masked.get(section, {}).pop("api_key", "")
        masked.setdefault(section, {})["has_api_key"] = bool(api_key)
        masked[section]["api_key_masked"] = "********" if api_key else ""
    return masked


def read_api_providers(mask: bool = True) -> dict[str, Any]:
    path = api_providers_path()
    if not path.exists():
        write_api_providers(DEFAULT_API_PROVIDERS)
    data = json.loads(path.read_text(encoding="utf-8"))
    return mask_provider_config(data) if mask else data


def write_api_providers(config: dict[str, Any]) -> dict[str, Any]:
    merged = json.loads(json.dumps(DEFAULT_API_PROVIDERS))
    for section in ("translation_api", "qa_api"):
        incoming = config.get(section) or {}
        for key in ("provider", "base_url", "model", "api_key"):
            if key in incoming:
                merged[section][key] = incoming[key]
    path = api_providers_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    return mask_provider_config(merged)


def get_ui_settings() -> dict[str, Any]:
    with connect() as conn:
        row = row_to_dict(conn.execute("SELECT value_json FROM settings WHERE key = 'ui'").fetchone())
    if not row:
        return {
            "left_panel_open": True,
            "right_panel_open": True,
            "left_panel_width": 280,
            "right_panel_width": 360,
            "zoom": 1.0,
        }
    return json.loads(row["value_json"])


def save_ui_settings(settings: dict[str, Any]) -> dict[str, Any]:
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO settings(key, value_json, updated_at)
            VALUES ('ui', ?, ?)
            ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at
            """,
            (json.dumps(settings, ensure_ascii=False), now_iso()),
        )
    return get_ui_settings()
