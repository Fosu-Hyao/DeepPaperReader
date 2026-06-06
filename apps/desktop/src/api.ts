export const API_BASE = "http://127.0.0.1:8765";

export type Paper = {
  id: string;
  sha256: string;
  original_filename: string;
  original_path: string | null;
  title: string | null;
  authors: string | null;
  page_count: number | null;
  has_text_layer: number;
  unsupported_reason: string | null;
  source_path: string;
  created_at: string;
  updated_at: string;
  last_opened_at: string | null;
  last_page: number;
};

export type TranslationJob = {
  id: string;
  paper_id: string;
  status: "queued" | "running" | "succeeded" | "failed" | "cancelled";
  progress: number;
  engine: string;
  provider: string;
  model: string | null;
  lang_from: string | null;
  lang_to: string | null;
  thread_count: number | null;
  api_concurrency: number | null;
  context_chars: number | null;
  error_message: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
};

export type QaMessage = {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  citations_json: string | null;
  selection_json: string | null;
  model: string | null;
  created_at: string;
};

export type QaSession = {
  id: string;
  paper_id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
};

export type ApiProviderSection = {
  provider: string;
  base_url: string;
  model: string;
  has_api_key?: boolean;
  api_key_masked?: string;
  api_key?: string;
};

export type ApiProviders = {
  translation_api: ApiProviderSection;
  qa_api: ApiProviderSection;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "content-type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `${response.status} ${response.statusText}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export const api = {
  health: () => request<{ status: string; version: string }>("/health"),
  listPapers: () => request<Paper[]>("/papers"),
  importPaper: (sourcePath: string) =>
    request<Paper>("/papers/import", {
      method: "POST",
      body: JSON.stringify({ source_path: sourcePath }),
    }),
  updatePaper: (paperId: string, values: Partial<Pick<Paper, "last_page" | "title" | "authors">>) =>
    request<Paper>(`/papers/${paperId}`, {
      method: "PATCH",
      body: JSON.stringify(values),
    }),
  listTranslations: (paperId: string) => request<TranslationJob[]>(`/papers/${paperId}/translations`),
  createTranslation: (paperId: string, mockOutcome: "success" | "fail" = "success") =>
    request<TranslationJob>(`/papers/${paperId}/translations`, {
      method: "POST",
      body: JSON.stringify({ engine: "mock", provider: "mock", model: "mock-v0", mock_outcome: mockOutcome }),
    }),
  getTranslation: (jobId: string) => request<TranslationJob>(`/translation-jobs/${jobId}`),
  cancelTranslation: (jobId: string) =>
    request<TranslationJob>(`/translation-jobs/${jobId}/cancel`, { method: "POST" }),
  translationLog: (jobId: string) =>
    fetch(`${API_BASE}/translation-jobs/${jobId}/log`).then((response) => response.text()),
  ask: (paperId: string, question: string, sessionId: string | null, selection: SelectionPayload | null) =>
    request<{ session: QaSession; messages: QaMessage[] }>(`/papers/${paperId}/qa/ask`, {
      method: "POST",
      body: JSON.stringify({ question, session_id: sessionId, selection }),
    }),
  listQaSessions: (paperId: string) => request<QaSession[]>(`/papers/${paperId}/qa/sessions`),
  listQaMessages: (sessionId: string) => request<QaMessage[]>(`/qa-sessions/${sessionId}/messages`),
  getApiProviders: () => request<ApiProviders>("/settings/api-providers"),
  saveApiProviders: (config: ApiProviders) =>
    request<ApiProviders>("/settings/api-providers", { method: "PUT", body: JSON.stringify(config) }),
};

export type SelectionPayload = {
  page: number;
  text: string;
  rects: unknown[];
};
