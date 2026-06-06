from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field

from .config import APP_VERSION, ensure_app_dirs
from .db import migrate
from .services import (
    ask_mock_question,
    cancel_translation_job,
    create_translation_job,
    delete_paper,
    get_paper,
    get_translation_job,
    get_ui_settings,
    import_paper,
    list_papers,
    list_qa_messages,
    list_qa_sessions,
    list_translation_jobs,
    read_api_providers,
    read_job_log,
    save_ui_settings,
    update_paper,
    write_api_providers,
)


class ImportPaperRequest(BaseModel):
    source_path: str = Field(min_length=1)


class UpdatePaperRequest(BaseModel):
    title: str | None = None
    authors: str | None = None
    last_page: int | None = Field(default=None, ge=1)


class CreateTranslationRequest(BaseModel):
    engine: str = "mock"
    provider: str = "mock"
    model: str = "mock-v0"
    lang_from: str = "en"
    lang_to: str = "zh"
    pages: str | None = None
    thread_count: int = Field(default=2, ge=1, le=16)
    api_concurrency: int = Field(default=2, ge=1, le=16)
    context_chars: int = Field(default=800, ge=0, le=4000)
    ignore_cache: bool = False
    mock_outcome: str = Field(default="success", pattern="^(success|fail)$")


class AskQuestionRequest(BaseModel):
    session_id: str | None = None
    question: str = Field(min_length=1)
    selection: dict[str, Any] | None = None


class ApiProviderConfig(BaseModel):
    translation_api: dict[str, Any]
    qa_api: dict[str, Any]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    ensure_app_dirs()
    migrate()
    yield


app = FastAPI(title="DeepPaperReader API", version=APP_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "tauri://localhost"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": APP_VERSION}


@app.post("/papers/import")
def import_paper_endpoint(request: ImportPaperRequest) -> dict[str, Any]:
    return import_paper(request.source_path)


@app.get("/papers")
def list_papers_endpoint() -> list[dict[str, Any]]:
    return list_papers()


@app.get("/papers/{paper_id}")
def get_paper_endpoint(paper_id: str) -> dict[str, Any]:
    return get_paper(paper_id)


@app.patch("/papers/{paper_id}")
def update_paper_endpoint(paper_id: str, request: UpdatePaperRequest) -> dict[str, Any]:
    return update_paper(paper_id, request.model_dump(exclude_unset=True))


@app.delete("/papers/{paper_id}", status_code=204)
def delete_paper_endpoint(paper_id: str) -> None:
    delete_paper(paper_id)


@app.get("/papers/{paper_id}/file/source")
def get_source_file(paper_id: str) -> FileResponse:
    paper = get_paper(paper_id)
    path = Path(paper["source_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Source PDF is missing from app library.")
    return FileResponse(path, media_type="application/pdf", filename=paper["original_filename"])


@app.post("/papers/{paper_id}/translations")
async def create_translation_endpoint(paper_id: str, request: CreateTranslationRequest) -> dict[str, Any]:
    return create_translation_job(paper_id, request.model_dump())


@app.get("/papers/{paper_id}/translations")
def list_translations_endpoint(paper_id: str) -> list[dict[str, Any]]:
    return list_translation_jobs(paper_id)


@app.get("/translation-jobs/{job_id}")
def get_translation_job_endpoint(job_id: str) -> dict[str, Any]:
    return get_translation_job(job_id)


@app.get("/translation-jobs/{job_id}/log", response_class=PlainTextResponse)
def get_translation_log_endpoint(job_id: str) -> str:
    return read_job_log(job_id)


@app.post("/translation-jobs/{job_id}/cancel")
def cancel_translation_endpoint(job_id: str) -> dict[str, Any]:
    return cancel_translation_job(job_id)


@app.get("/translations/{job_id}/file/mono")
def get_mono_translation_file(job_id: str) -> FileResponse:
    job = get_translation_job(job_id)
    path_value = job.get("mono_pdf_path")
    if not path_value or not Path(path_value).exists():
        raise HTTPException(status_code=404, detail="Mono translation PDF is not ready.")
    return FileResponse(path_value, media_type="application/pdf", filename="mono.pdf")


@app.get("/translations/{job_id}/file/dual")
def get_dual_translation_file(job_id: str) -> FileResponse:
    job = get_translation_job(job_id)
    path_value = job.get("dual_pdf_path")
    if not path_value or not Path(path_value).exists():
        raise HTTPException(status_code=404, detail="Dual translation PDF is not ready.")
    return FileResponse(path_value, media_type="application/pdf", filename="dual.pdf")


@app.get("/papers/{paper_id}/qa/sessions")
def list_qa_sessions_endpoint(paper_id: str) -> list[dict[str, Any]]:
    return list_qa_sessions(paper_id)


@app.get("/qa-sessions/{session_id}/messages")
def list_qa_messages_endpoint(session_id: str) -> list[dict[str, Any]]:
    return list_qa_messages(session_id)


@app.post("/papers/{paper_id}/qa/ask")
def ask_question_endpoint(paper_id: str, request: AskQuestionRequest) -> dict[str, Any]:
    return ask_mock_question(paper_id, request.model_dump())


@app.get("/settings/ui")
def get_ui_settings_endpoint() -> dict[str, Any]:
    return get_ui_settings()


@app.put("/settings/ui")
def put_ui_settings_endpoint(settings: dict[str, Any]) -> dict[str, Any]:
    return save_ui_settings(settings)


@app.get("/settings/api-providers")
def get_api_providers_endpoint() -> dict[str, Any]:
    return read_api_providers(mask=True)


@app.put("/settings/api-providers")
def put_api_providers_endpoint(config: ApiProviderConfig) -> dict[str, Any]:
    return write_api_providers(config.model_dump())
