import {
  ArrowRight,
  Building2,
  Database,
  FileText,
  Globe2,
  GraduationCap,
  Headphones,
  Leaf,
  ListChecks,
  ShieldCheck
} from "lucide-react";

import { ChatWidget } from "@/components/ChatWidget";

const services = [
  {
    icon: <Leaf size={24} />,
    title: "ФГИС «Семеноводство»",
    text: "Консультации по работе с цифровыми сервисами и типовым пользовательским вопросам."
  },
  {
    icon: <Headphones size={24} />,
    title: "Колл-центр",
    text: "Маршрутизация обращений, уточнение данных и подготовка заявки для специалиста."
  },
  {
    icon: <FileText size={24} />,
    title: "Документы",
    text: "Поиск справочных материалов, FAQ и инструкций в базе знаний демонстрационного стенда."
  },
  {
    icon: <GraduationCap size={24} />,
    title: "Обучение",
    text: "Поддержка вопросов по обучающим материалам и пользовательским сценариям."
  }
];

const docsHighlights = [
  {
    icon: <Database size={22} />,
    title: "База знаний",
    text: "Раздел хранит документы и фрагменты, по которым нейросотрудник подбирает ответы."
  },
  {
    icon: <Globe2 size={22} />,
    title: "Публичные документы и страницы cctmcx.ru",
    text: "Источники демонстрационного стенда связаны с открытыми материалами организации."
  },
  {
    icon: <ListChecks size={22} />,
    title: "Индексация и источники ответов",
    text: "После индексации оператор видит документы, использованные при подготовке ответа."
  }
];

export default function HomePage() {
  return (
    <main className="site-shell">
      <header className="site-header">
        <a className="brand" href="#">
          <Building2 size={26} />
          <span>ФГБУ «Центр цифровой трансформации в сфере АПК»</span>
        </a>
        <nav className="main-nav" aria-label="Основная навигация">
          <a href="#about">О Центре</a>
          <a href="#fgis">ФГИС Семеноводство</a>
          <a href="#support">Колл-центр</a>
          <a href="#docs">Документы</a>
          <a href="#contacts">Контакты</a>
        </nav>
      </header>

      <section className="hero-section" id="about">
        <div className="hero-copy">
          <span className="eyebrow">Демонстрационный стенд</span>
          <h1>Цифровая поддержка пользователей в сфере АПК</h1>
          <p>
            Пилотная версия сайта показывает, как AI-сотрудник может отвечать на обращения,
            использовать базу знаний и передавать структурированные заявки оператору.
          </p>
          <div className="hero-links">
            <a className="primary-link" href="/admin">
              Панель оператора <ArrowRight size={18} />
            </a>
            <a className="plain-link" href="/knowledge">
              База знаний
            </a>
          </div>
        </div>
        <div className="hero-visual" aria-label="Визуализация цифрового стенда">
          <div className="visual-topline">
            <span>AI Employee for AIC</span>
            <ShieldCheck size={18} />
          </div>
          <div className="signal-grid">
            <span />
            <span />
            <span />
            <span />
            <span />
            <span />
            <span />
            <span />
            <span />
          </div>
          <div className="metric-row">
            <div>
              <strong>RAG</strong>
              <span>поиск источников</span>
            </div>
            <div>
              <strong>API</strong>
              <span>FastAPI + PostgreSQL</span>
            </div>
            <div>
              <strong>LLM</strong>
              <span>LM Studio локально</span>
            </div>
          </div>
        </div>
      </section>

      <section className="content-band" id="fgis">
        <div className="section-heading">
          <span>Направления поддержки</span>
          <h2>Единое окно для типовых вопросов и заявок</h2>
        </div>
        <div className="service-grid">
          {services.map((service) => (
            <article className="service-card" key={service.title}>
              <div className="service-icon">{service.icon}</div>
              <h3>{service.title}</h3>
              <p>{service.text}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="content-band docs-band" id="docs">
        <div className="section-heading">
          <span>Документы</span>
          <h2>Источники для ответов нейросотрудника</h2>
        </div>
        <div className="docs-grid">
          {docsHighlights.map((item) => (
            <article className="service-card" key={item.title}>
              <div className="service-icon">{item.icon}</div>
              <h3>{item.title}</h3>
              <p>{item.text}</p>
            </article>
          ))}
        </div>
        <a className="primary-link docs-link" href="/knowledge">
          Открыть базу знаний <ArrowRight size={18} />
        </a>
      </section>

      <section className="support-band" id="support">
        <div>
          <span className="eyebrow">Нейросотрудник АПК</span>
          <h2>Виджет на сайте организации</h2>
          <p>
            Чат в правом нижнем углу создает сессию, ищет релевантные фрагменты базы знаний,
            возвращает источники и сохраняет обращение для оператора.
          </p>
        </div>
        <a className="primary-link dark" href="http://localhost:8000/api/docs">
          Swagger API <ArrowRight size={18} />
        </a>
      </section>

      <footer className="site-footer" id="contacts">
        <span>Прототип для дипломного проекта. Интеграция с реальным сайтом не выполняется.</span>
        <span>Архитектура предусматривает будущую интеграцию с HelpDesk/Service Desk.</span>
      </footer>

      <ChatWidget />
    </main>
  );
}
