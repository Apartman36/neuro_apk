"use client";

import { CheckCircle2, ClipboardList, Loader2, RefreshCw, Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { apiFetch } from "@/lib/api";
import { CATEGORY_LABELS, CATEGORY_OPTIONS, STATUS_LABELS, STATUS_OPTIONS } from "@/lib/labels";
import type { SupportRequest, SupportRequestDetail } from "@/lib/types";

const adminPassword = process.env.NEXT_PUBLIC_ADMIN_DEMO_PASSWORD || "admin";

function formatDate(value: string) {
  return new Intl.DateTimeFormat("ru-RU", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(value));
}

export default function AdminPage() {
  const [authorized, setAuthorized] = useState(false);
  const [password, setPassword] = useState("");
  const [requests, setRequests] = useState<SupportRequest[]>([]);
  const [selected, setSelected] = useState<SupportRequestDetail | null>(null);
  const [statusFilter, setStatusFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [comment, setComment] = useState("");

  const query = useMemo(() => {
    const params = new URLSearchParams();
    if (statusFilter !== "all") params.set("status", statusFilter);
    if (categoryFilter !== "all") params.set("category", categoryFilter);
    const suffix = params.toString();
    return suffix ? `?${suffix}` : "";
  }, [statusFilter, categoryFilter]);

  async function loadRequests() {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<SupportRequest[]>(`/api/admin/requests${query}`);
      setRequests(data);
    } catch (fetchError) {
      setError(fetchError instanceof Error ? fetchError.message : "Ошибка загрузки");
    } finally {
      setLoading(false);
    }
  }

  async function loadDetail(id: string) {
    const data = await apiFetch<SupportRequestDetail>(`/api/admin/requests/${id}`);
    setSelected(data);
    setComment(data.operator_comment || "");
  }

  async function updateRequest(status?: string) {
    if (!selected) return;
    const data = await apiFetch<SupportRequest>(`/api/admin/requests/${selected.id}`, {
      method: "PATCH",
      body: JSON.stringify({
        status,
        operator_comment: comment
      })
    });
    setRequests((current) => current.map((item) => (item.id === data.id ? data : item)));
    await loadDetail(data.id);
  }

  useEffect(() => {
    if (authorized) {
      void loadRequests();
    }
  }, [authorized, query]);

  const totals = useMemo(() => {
    return {
      total: requests.length,
      callback: requests.filter((item) => item.status === "callback_required").length,
      operator: requests.filter((item) => item.status === "operator_required").length,
      completed: requests.filter((item) => item.status === "consultation_completed").length
    };
  }, [requests]);

  if (!authorized) {
    return (
      <main className="admin-login">
        <section className="login-panel">
          <ClipboardList size={34} />
          <h1>Панель оператора</h1>
          <p>Демонстрационный доступ для просмотра сохраненных обращений.</p>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              if (password === adminPassword) setAuthorized(true);
            }}
          >
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Пароль"
            />
            <button className="primary-button" type="submit">
              Войти
            </button>
          </form>
        </section>
      </main>
    );
  }

  return (
    <main className="admin-shell">
      <header className="page-header">
        <div>
          <span className="eyebrow">Нейросотрудник АПК</span>
          <h1>Панель оператора</h1>
        </div>
        <button className="icon-text-button" onClick={loadRequests}>
          <RefreshCw size={18} />
          Обновить
        </button>
      </header>

      <section className="dashboard-grid">
        <div className="dashboard-card">
          <span>Всего обращений</span>
          <strong>{totals.total}</strong>
        </div>
        <div className="dashboard-card">
          <span>Нужен созвон</span>
          <strong>{totals.callback}</strong>
        </div>
        <div className="dashboard-card">
          <span>Передать оператору</span>
          <strong>{totals.operator}</strong>
        </div>
        <div className="dashboard-card">
          <span>Завершено</span>
          <strong>{totals.completed}</strong>
        </div>
      </section>

      <section className="filters-row">
        <label>
          Статус
          <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
            <option value="all">Все</option>
            {STATUS_OPTIONS.map(([value, label]) => (
              <option value={value} key={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Категория
          <select value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)}>
            <option value="all">Все</option>
            {CATEGORY_OPTIONS.map(([value, label]) => (
              <option value={value} key={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <span className="table-status">
          {loading ? <Loader2 className="spin" size={16} /> : <Search size={16} />}
          {error || `Найдено: ${requests.length}`}
        </span>
      </section>

      <div className="admin-layout">
        <section className="table-panel">
          <table>
            <thead>
              <tr>
                <th>Дата</th>
                <th>Категория</th>
                <th>Статус</th>
                <th>Контакты</th>
                <th>Кратко</th>
              </tr>
            </thead>
            <tbody>
              {requests.map((request) => (
                <tr
                  key={request.id}
                  onClick={() => void loadDetail(request.id)}
                  className={selected?.id === request.id ? "selected" : ""}
                >
                  <td>{formatDate(request.created_at)}</td>
                  <td>{CATEGORY_LABELS[request.category] || request.category}</td>
                  <td>
                    <span className={`status-pill ${request.status}`}>{STATUS_LABELS[request.status]}</span>
                  </td>
                  <td>{request.client_phone || request.client_email || request.client_name || "нет"}</td>
                  <td>{request.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <aside className="detail-panel">
          {selected ? (
            <>
              <div className="detail-head">
                <span className={`status-pill ${selected.status}`}>{STATUS_LABELS[selected.status]}</span>
                <strong>#{selected.id.slice(0, 8)}</strong>
              </div>
              <h2>{CATEGORY_LABELS[selected.category]}</h2>
              <p>{selected.summary}</p>

              <div className="contact-grid">
                <span>Имя: {selected.client_name || "не указано"}</span>
                <span>Email: {selected.client_email || "не указан"}</span>
                <span>Телефон: {selected.client_phone || "не указан"}</span>
              </div>

              <div className="status-buttons">
                {STATUS_OPTIONS.map(([value, label]) => (
                  <button key={value} onClick={() => void updateRequest(value)} disabled={value === selected.status}>
                    {label}
                  </button>
                ))}
              </div>

              <label className="comment-box">
                Комментарий оператора
                <textarea value={comment} onChange={(event) => setComment(event.target.value)} rows={4} />
              </label>
              <button className="primary-button" onClick={() => void updateRequest()}>
                <CheckCircle2 size={18} />
                Сохранить комментарий
              </button>

              <div className="detail-block">
                <h3>История диалога</h3>
                {selected.messages.map((message) => (
                  <p key={message.id} className={`history-line ${message.role}`}>
                    <strong>{message.role === "user" ? "Пользователь" : "Ассистент"}:</strong> {message.content}
                  </p>
                ))}
              </div>

              <div className="detail-block">
                <h3>Источники</h3>
                {selected.sources.length ? (
                  selected.sources.map((source) => (
                    <p key={`${source.url}-${source.score}`}>
                      {source.url.startsWith("demo://") ? (
                        <span>{source.title}</span>
                      ) : (
                        <a href={source.url} target="_blank" rel="noreferrer">
                          {source.title}
                        </a>
                      )}
                    </p>
                  ))
                ) : (
                  <p>Источники не сохранены.</p>
                )}
              </div>
            </>
          ) : (
            <div className="empty-detail">Выберите обращение в таблице.</div>
          )}
        </aside>
      </div>
    </main>
  );
}

