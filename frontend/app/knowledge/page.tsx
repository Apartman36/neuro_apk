"use client";

import { Database, Loader2, Play, RefreshCw } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { apiFetch } from "@/lib/api";
import type { CrawlStats, KnowledgeDocument } from "@/lib/types";

function formatDate(value?: string | null) {
  if (!value) return "не индексировалось";
  return new Intl.DateTimeFormat("ru-RU", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(value));
}

export default function KnowledgePage() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [lastStats, setLastStats] = useState<CrawlStats | null>(null);
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function loadDocuments() {
    setLoading(true);
    setError(null);
    try {
      setDocuments(await apiFetch<KnowledgeDocument[]>("/api/knowledge/documents"));
    } catch (fetchError) {
      setError(fetchError instanceof Error ? fetchError.message : "Ошибка загрузки");
    } finally {
      setLoading(false);
    }
  }

  async function runAction(path: "/api/knowledge/crawl" | "/api/knowledge/reindex") {
    setActionLoading(path);
    setError(null);
    try {
      const stats = await apiFetch<CrawlStats>(path, { method: "POST" });
      setLastStats(stats);
      await loadDocuments();
    } catch (fetchError) {
      setError(fetchError instanceof Error ? fetchError.message : "Ошибка выполнения");
    } finally {
      setActionLoading(null);
    }
  }

  useEffect(() => {
    void loadDocuments();
  }, []);

  const totalChunks = useMemo(() => documents.reduce((sum, item) => sum + item.chunk_count, 0), [documents]);
  const indexedDocuments = useMemo(() => documents.filter((item) => item.indexed_at).length, [documents]);

  return (
    <main className="knowledge-shell">
      <header className="page-header">
        <div>
          <span className="eyebrow">Нейросотрудник АПК</span>
          <h1>База знаний</h1>
        </div>
        <button className="icon-text-button" onClick={loadDocuments}>
          {loading ? <Loader2 className="spin" size={18} /> : <RefreshCw size={18} />}
          Обновить
        </button>
      </header>

      <section className="dashboard-grid">
        <div className="dashboard-card">
          <span>Документы</span>
          <strong>{documents.length}</strong>
        </div>
        <div className="dashboard-card">
          <span>Чанки</span>
          <strong>{totalChunks}</strong>
        </div>
        <div className="dashboard-card">
          <span>Индексировано</span>
          <strong>{indexedDocuments}</strong>
        </div>
        <div className="dashboard-card">
          <span>Источник</span>
          <strong>cctmcx.ru</strong>
        </div>
      </section>

      <section className="knowledge-actions">
        <div>
          <h2>Индексация публичных страниц</h2>
          <p>
            Crawler обходит только allowlist-разделы сайта cctmcx.ru. Если сайт недоступен из Docker,
            backend подключит демонстрационные seed-данные.
          </p>
        </div>
        <div className="action-buttons">
          <button className="primary-button" onClick={() => void runAction("/api/knowledge/crawl")} disabled={!!actionLoading}>
            {actionLoading === "/api/knowledge/crawl" ? <Loader2 className="spin" size={18} /> : <Play size={18} />}
            Запустить crawl/reindex
          </button>
          <button className="secondary-button" onClick={() => void runAction("/api/knowledge/reindex")} disabled={!!actionLoading}>
            <Database size={18} />
            Переиндексировать Qdrant
          </button>
        </div>
      </section>

      {lastStats && (
        <section className="stats-strip">
          <span>Страниц: {lastStats.pages_crawled}</span>
          <span>Чанков: {lastStats.chunks_created}</span>
          <span>Векторов: {lastStats.indexed_count}</span>
          <span>{lastStats.used_seed_data ? "Использованы demo seed-данные" : "Crawl завершен"}</span>
        </section>
      )}
      {error && <section className="error-strip">{error}</section>}

      <section className="table-panel">
        <table>
          <thead>
            <tr>
              <th>Документ</th>
              <th>Раздел</th>
              <th>URL</th>
              <th>Чанки</th>
              <th>Индексирован</th>
            </tr>
          </thead>
          <tbody>
            {documents.map((document) => (
              <tr key={document.id}>
                <td>{document.title}</td>
                <td>{document.section || "не указан"}</td>
                <td>
                  {document.url.startsWith("demo://") ? (
                    <span>{document.url}</span>
                  ) : (
                    <a href={document.url} target="_blank" rel="noreferrer">
                      {document.url}
                    </a>
                  )}
                </td>
                <td>{document.chunk_count}</td>
                <td>{formatDate(document.indexed_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </main>
  );
}

