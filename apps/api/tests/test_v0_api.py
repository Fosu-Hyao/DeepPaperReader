from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfWriter


def write_minimal_pdf(path: Path) -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    with path.open("wb") as handle:
        writer.write(handle)


def test_v0_import_translation_qa_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEP_PAPER_READER_HOME", str(tmp_path / "home"))

    from app.main import app

    with TestClient(app) as client:
        pdf = tmp_path / "sample.pdf"
        write_minimal_pdf(pdf)

        assert client.get("/health").json()["status"] == "ok"

        imported = client.post("/papers/import", json={"source_path": str(pdf)}).json()
        assert imported["original_filename"] == "sample.pdf"
        assert Path(imported["source_path"]).exists()
        assert imported["unsupported_reason"]

        duplicate = client.post("/papers/import", json={"source_path": str(pdf)}).json()
        assert duplicate["id"] == imported["id"]

        job = client.post(f"/papers/{imported['id']}/translations", json={"mock_outcome": "success"}).json()
        assert job["status"] in {"queued", "running"}

        qa = client.post(
            f"/papers/{imported['id']}/qa/ask",
            json={"question": "What is this paper about?", "selection": {"page": 1, "text": "abstract"}},
        ).json()
        assert qa["session"]["paper_id"] == imported["id"]
        assert qa["messages"][-1]["role"] == "assistant"

        providers = client.put(
            "/settings/api-providers",
            json={
                "translation_api": {
                    "provider": "deepseek",
                    "base_url": "https://api.deepseek.com",
                    "model": "deepseek-v4-flash",
                    "api_key": "secret",
                },
                "qa_api": {
                    "provider": "deepseek",
                    "base_url": "https://api.deepseek.com",
                    "model": "deepseek-chat",
                    "api_key": "",
                },
            },
        ).json()
        assert providers["translation_api"]["has_api_key"] is True
        assert "api_key" not in providers["translation_api"]

        assert client.get("/papers").json()[0]["id"] == imported["id"]
