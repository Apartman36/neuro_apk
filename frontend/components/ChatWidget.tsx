"use client";

import { Bot, CheckCircle2, Loader2, MessageCircle, Send, X } from "lucide-react";
import { FormEvent, useEffect, useMemo, useRef, useState } from "react";

import { apiFetch } from "@/lib/api";
import { STATUS_LABELS } from "@/lib/labels";
import type { ChatResponse, FinalizeResponse, Source } from "@/lib/types";

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
};

const initialMessage: ChatMessage = {
  id: "welcome",
  role: "assistant",
  content:
    "Здравствуйте. Я Нейросотрудник АПК. Помогу найти информацию по цифровым сервисам, ФГИС «Семеноводство», документам и обращениям в поддержку."
};

function formatChatText(content: string) {
  return content
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/^\s*[-*]\s+/gm, "• ");
}

function SourceList({ sources }: { sources?: Source[] }) {
  if (!sources?.length) return null;
  return (
    <div className="chat-sources">
      {sources.map((source) =>
        source.url.startsWith("demo://") ? (
          <span key={source.url}>{source.title}</span>
        ) : (
          <a href={source.url} target="_blank" rel="noreferrer" key={source.url}>
            {source.title}
          </a>
        )
      )}
    </div>
  );
}

export function ChatWidget() {
  const [isOpen, setOpen] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([initialMessage]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [finalizing, setFinalizing] = useState(false);
  const [finalized, setFinalized] = useState<FinalizeResponse | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const saved = window.localStorage.getItem("neuro-apk-session-id");
    if (saved) setSessionId(saved);
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isOpen]);

  const canSend = useMemo(() => input.trim().length > 0 && !loading, [input, loading]);
  const canFinalize = useMemo(
    () => Boolean(sessionId) && !finalizing && !finalized,
    [sessionId, finalizing, finalized]
  );

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!canSend) return;

    const text = input.trim();
    setInput("");
    setLoading(true);
    const userMessage: ChatMessage = { id: crypto.randomUUID(), role: "user", content: text };
    setMessages((current) => [...current, userMessage]);

    try {
      const response = await apiFetch<ChatResponse>("/api/chat/message", {
        method: "POST",
        body: JSON.stringify({ session_id: sessionId, message: text })
      });
      setSessionId(response.session_id);
      window.localStorage.setItem("neuro-apk-session-id", response.session_id);
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: response.answer,
          sources: response.sources
        }
      ]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content:
            "Не удалось отправить сообщение в backend. Проверьте, что FastAPI доступен на http://localhost:8000."
        }
      ]);
    } finally {
      setLoading(false);
    }
  }

  async function finalize() {
    if (!canFinalize || !sessionId) return;
    setFinalizing(true);
    try {
      const response = await apiFetch<FinalizeResponse>("/api/chat/finalize", {
        method: "POST",
        body: JSON.stringify({ session_id: sessionId })
      });
      setFinalized(response);
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: `Обращение сохранено. Статус: ${STATUS_LABELS[response.status] || response.status}.`
        }
      ]);
    } catch {
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: "Не удалось сохранить обращение. Попробуйте еще раз или проверьте backend."
        }
      ]);
    } finally {
      setFinalizing(false);
    }
  }

  return (
    <div className={`chat-widget ${isOpen ? "open" : ""}`}>
      {isOpen && (
        <section className="chat-window" aria-label="Чат Нейросотрудник АПК">
          <header className="chat-header">
            <div className="chat-title">
              <span className="chat-avatar">
                <Bot size={20} />
              </span>
              <div>
                <strong>Нейросотрудник АПК</strong>
                <span>демонстрационный помощник</span>
              </div>
            </div>
            <button className="icon-button" onClick={() => setOpen(false)} aria-label="Закрыть чат" title="Закрыть">
              <X size={18} />
            </button>
          </header>

          <div className="chat-body">
            {messages.map((message) => (
              <div className={`chat-message ${message.role}`} key={message.id}>
                <p>{formatChatText(message.content)}</p>
                <SourceList sources={message.sources} />
              </div>
            ))}
            {loading && (
              <div className="chat-message assistant compact">
                <Loader2 className="spin" size={16} />
                <span>Формирую ответ</span>
              </div>
            )}
            {finalized && (
              <div className="chat-finalized">
                <CheckCircle2 size={16} />
                <span>Номер обращения: {finalized.request_id.slice(0, 8)}</span>
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form className="chat-form" onSubmit={handleSubmit}>
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Введите вопрос..."
              rows={2}
            />
            <div className="chat-actions">
              <button className="secondary-button" type="button" onClick={finalize} disabled={!canFinalize}>
                {finalizing ? "Сохранение..." : finalized ? "Обращение завершено" : "Завершить обращение"}
              </button>
              <button className="send-button" type="submit" disabled={!canSend} aria-label="Отправить" title="Отправить">
                {loading ? <Loader2 className="spin" size={18} /> : <Send size={18} />}
              </button>
            </div>
          </form>
        </section>
      )}

      {!isOpen && (
        <button className="chat-toggle" onClick={() => setOpen(true)} aria-label="Открыть чат">
          <MessageCircle size={24} />
          <span>Нейросотрудник АПК</span>
        </button>
      )}
    </div>
  );
}
