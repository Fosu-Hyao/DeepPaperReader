import { useEffect, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import { GlobalWorkerOptions, getDocument, type PDFDocumentProxy } from "pdfjs-dist";
import workerSrc from "pdfjs-dist/build/pdf.worker.mjs?url";
import { API_BASE, type Paper } from "../api";

GlobalWorkerOptions.workerSrc = workerSrc;

export function PdfReader({
  paper,
  page,
  zoom,
  onPageChange,
  onSelection,
}: {
  paper: Paper;
  page: number;
  zoom: number;
  onPageChange: (page: number) => void;
  onSelection: (text: string) => void;
}) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [doc, setDoc] = useState<PDFDocumentProxy | null>(null);
  const [loading, setLoading] = useState(false);
  const [renderError, setRenderError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setRenderError(null);
    getDocument(`${API_BASE}/papers/${paper.id}/file/source`).promise
      .then((loaded) => {
        if (cancelled) return;
        setDoc(loaded);
        if (page > loaded.numPages) onPageChange(loaded.numPages);
      })
      .catch((err) => {
        if (!cancelled) setRenderError(err instanceof Error ? err.message : String(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [paper.id]);

  useEffect(() => {
    let cancelled = false;
    async function renderPage() {
      if (!doc || !canvasRef.current) return;
      setLoading(true);
      const pdfPage = await doc.getPage(Math.max(1, Math.min(page, doc.numPages)));
      if (cancelled) return;
      const viewport = pdfPage.getViewport({ scale: zoom * 1.25 });
      const canvas = canvasRef.current;
      const context = canvas.getContext("2d");
      if (!context) return;
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      await pdfPage.render({ canvasContext: context, viewport }).promise;
      if (!cancelled) setLoading(false);
    }
    renderPage().catch((err) => {
      if (!cancelled) {
        setRenderError(err instanceof Error ? err.message : String(err));
        setLoading(false);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [doc, page, zoom]);

  function captureSelection() {
    const text = window.getSelection()?.toString().trim();
    if (text) onSelection(text);
  }

  return (
    <div className="pdf-frame" onMouseUp={captureSelection}>
      <div className="pdf-header">
        <span>{paper.original_filename}</span>
        <span>{doc ? `${page} / ${doc.numPages}` : paper.page_count ? `${page} / ${paper.page_count}` : page}</span>
      </div>
      <div className="canvas-scroll">
        {loading ? <div className="loading"><Loader2 size={18} /> 加载</div> : null}
        {renderError ? <div className="error-inline">{renderError}</div> : null}
        <canvas ref={canvasRef} className="pdf-canvas" />
      </div>
    </div>
  );
}
