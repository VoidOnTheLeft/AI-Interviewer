import { FormEvent, useEffect, useState } from "react";

type Survey = {
  id: number;
  title: string;
  goal: string;
  questions: string[];
};

type ChatMessage = {
  role: "assistant" | "user";
  content: string;
};

type InterviewStarted = {
  session_id: number;
  message: string;
  is_complete: boolean;
};

type InterviewReply = {
  message: string;
  is_complete: boolean;
  is_crisis: boolean;
  crisis_contacts: string | null;
};

type CreatedSurvey = Pick<Survey, "id" | "title">;

type SurveySummary = {
  survey_id: number;
  title: string;
  completed_interviews: number;
  topics: {
    name: string;
    respondent_count: number;
    strengths: string[];
    problems: string[];
    suggestions: string[];
    quotes: string[];
  }[];
};

async function readJson<T>(response: Response): Promise<T> {
  const body = await response.text();
  let data: unknown;
  if (body.trim()) {
    try {
      data = JSON.parse(body);
    } catch {
      throw new Error(
        `Сервер вернул не JSON (HTTP ${response.status}). Проверьте, что backend запущен.`,
      );
    }
  }
  if (!response.ok) {
    const detail =
      typeof data === "object" && data !== null && "detail" in data ? data.detail : null;
    throw new Error(
      typeof detail === "string"
        ? detail
        : `Ошибка сервера HTTP ${response.status}. Проверьте терминал backend.`,
    );
  }
  if (data === undefined) {
    throw new Error(`Сервер вернул пустой ответ (HTTP ${response.status}).`);
  }
  return data as T;
}

export default function App() {
  const surveyId = /^\/s\/(\d+)\/?$/.exec(window.location.pathname)?.[1];
  const resultsSurveyId = /^\/results\/(\d+)\/?$/.exec(window.location.pathname)?.[1];
  const [survey, setSurvey] = useState<Survey | null>(null);
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [status, setStatus] = useState("проверяем…");
  const [title, setTitle] = useState("");
  const [goal, setGoal] = useState("");
  const [questions, setQuestions] = useState(["", "", ""]);
  const [createdSurvey, setCreatedSurvey] = useState<CreatedSurvey | null>(null);
  const [summary, setSummary] = useState<SurveySummary | null>(null);
  const [crisisContacts, setCrisisContacts] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [complete, setComplete] = useState(false);

  useEffect(() => {
    if (!surveyId && !resultsSurveyId) {
      fetch("/api/health")
        .then((response) => readJson<{ version: string }>(response))
        .then((data) => setStatus(`работает, версия ${data.version}`))
        .catch(() => setStatus("не отвечает"));
      return;
    }

    const requestedSurveyId = surveyId ?? resultsSurveyId;
    fetch(`/api/surveys/${requestedSurveyId}`)
      .then((response) => readJson<Survey>(response))
      .then(setSurvey)
      .catch((reason: Error) => setError(reason.message));
  }, [surveyId, resultsSurveyId]);

  async function startInterview() {
    if (!surveyId) return;
    setLoading(true);
    setError("");
    try {
      const started = await readJson<InterviewStarted>(
        await fetch(`/api/surveys/${surveyId}/sessions`, { method: "POST" }),
      );
      setSessionId(started.session_id);
      setMessages([{ role: "assistant", content: started.message }]);
      setComplete(started.is_complete);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Не удалось начать интервью.");
    } finally {
      setLoading(false);
    }
  }

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!sessionId || !content || loading || complete) return;

    setDraft("");
    setError("");
    setMessages((current) => [...current, { role: "user", content }]);
    setLoading(true);
    try {
      const reply = await readJson<InterviewReply>(
        await fetch(`/api/sessions/${sessionId}/messages`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ content }),
        }),
      );
      setMessages((current) => [...current, { role: "assistant", content: reply.message }]);
      setComplete(reply.is_complete);
      setCrisisContacts(reply.is_crisis ? reply.crisis_contacts : null);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Не удалось отправить ответ.");
    } finally {
      setLoading(false);
    }
  }

  async function createSurvey(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setCreatedSurvey(null);
    setLoading(true);
    try {
      const created = await readJson<CreatedSurvey>(
        await fetch("/api/surveys", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title, goal, questions }),
        }),
      );
      setCreatedSurvey(created);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Не удалось создать опрос.");
    } finally {
      setLoading(false);
    }
  }

  async function analyzeSurvey() {
    if (!resultsSurveyId) return;
    setError("");
    setSummary(null);
    setLoading(true);
    try {
      const result = await readJson<SurveySummary>(
        await fetch(`/api/surveys/${resultsSurveyId}/analysis`, { method: "POST" }),
      );
      setSummary(result);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Не удалось подготовить сводку.");
    } finally {
      setLoading(false);
    }
  }

  if (!surveyId && !resultsSurveyId) {
    return (
      <main className="main organizer">
        <header className="organizer-header">
          <p className="eyebrow">AI-интервьюер</p>
          <h1>Создать опрос</h1>
          <p className="muted">Сервер: {status}</p>
        </header>
        <form className="survey-form" onSubmit={createSurvey}>
          <label>
            Название
            <input
              maxLength={200}
              onChange={(event) => setTitle(event.target.value)}
              required
              value={title}
            />
          </label>
          <label>
            Цель опроса
            <textarea
              maxLength={2000}
              onChange={(event) => setGoal(event.target.value)}
              required
              rows={3}
              value={goal}
            />
          </label>
          <fieldset className="question-list">
            <legend>Основные вопросы (3–5)</legend>
            {questions.map((question, index) => (
              <div className="question-row" key={index}>
                <label>
                  Вопрос {index + 1}
                  <input
                    onChange={(event) =>
                      setQuestions((current) =>
                        current.map((item, itemIndex) =>
                          itemIndex === index ? event.target.value : item,
                        ),
                      )
                    }
                    required
                    value={question}
                  />
                </label>
                {questions.length > 3 && (
                  <button
                    className="secondary-button"
                    onClick={() =>
                      setQuestions((current) => current.filter((_, itemIndex) => itemIndex !== index))
                    }
                    type="button"
                  >
                    Удалить
                  </button>
                )}
              </div>
            ))}
            {questions.length < 5 && (
              <button
                className="secondary-button"
                onClick={() => setQuestions((current) => [...current, ""])}
                type="button"
              >
                Добавить вопрос
              </button>
            )}
          </fieldset>
          <button type="submit" disabled={loading}>
            {loading ? "Сохраняем…" : "Сохранить опрос"}
          </button>
        </form>
        {error && <p className="error" role="alert">{error}</p>}
        {createdSurvey && (
          <section className="published-survey" aria-live="polite">
            <h2>Опрос «{createdSurvey.title}» создан</h2>
            <p>Ссылка для респондентов:</p>
            <a href={`/s/${createdSurvey.id}`}>
              {`${window.location.origin}/s/${createdSurvey.id}`}
            </a>
            <p>
              <a href={`/results/${createdSurvey.id}`}>Открыть страницу результатов</a>
            </p>
          </section>
        )}
      </main>
    );
  }

  if (resultsSurveyId) {
    if (!survey) {
      return (
        <main className="main">
          <h1>Результаты опроса</h1>
          <p className={error ? "error" : "muted"}>{error || "Загружаем опрос…"}</p>
        </main>
      );
    }

    return (
      <main className="main results">
        <a href="/">← К созданию опроса</a>
        <p className="eyebrow">Результаты</p>
        <h1>{survey.title}</h1>
        <p className="muted">{survey.goal}</p>
        <button type="button" onClick={analyzeSurvey} disabled={loading}>
          {loading ? "Анализируем…" : "Проанализировать"}
        </button>
        {error && <p className="error" role="alert">{error}</p>}
        {summary && (
          <section className="summary" aria-live="polite">
            <p>Завершено интервью: {summary.completed_interviews}</p>
            {summary.topics.length === 0 ? (
              <p>В интервью пока не выделены темы.</p>
            ) : (
              summary.topics.map((topic, index) => (
                <article className="topic-card" key={`${topic.name}-${index}`}>
                  <h2>{topic.name}</h2>
                  <p>Респондентов: {topic.respondent_count}</p>
                  {topic.strengths.length > 0 && (
                    <>
                      <h3>Сильные стороны</h3>
                      <ul>{topic.strengths.map((item, itemIndex) => <li key={itemIndex}>{item}</li>)}</ul>
                    </>
                  )}
                  {topic.problems.length > 0 && (
                    <>
                      <h3>Проблемы</h3>
                      <ul>{topic.problems.map((item, itemIndex) => <li key={itemIndex}>{item}</li>)}</ul>
                    </>
                  )}
                  {topic.suggestions.length > 0 && (
                    <>
                      <h3>Предложения</h3>
                      <ul>{topic.suggestions.map((item, itemIndex) => <li key={itemIndex}>{item}</li>)}</ul>
                    </>
                  )}
                  {topic.quotes.length > 0 && (
                    <>
                      <h3>Цитаты</h3>
                      {topic.quotes.map((quote, quoteIndex) => (
                        <blockquote key={quoteIndex}>{quote}</blockquote>
                      ))}
                    </>
                  )}
                </article>
              ))
            )}
          </section>
        )}
      </main>
    );
  }

  if (!survey) {
    return (
      <main className="main">
        <h1>AI-интервьюер</h1>
        <p className={error ? "error" : "muted"}>{error || "Загружаем опрос…"}</p>
      </main>
    );
  }

  return (
    <main className="main interview">
      <header className="interview-header">
        <p className="eyebrow">Интервью</p>
        <h1>{survey.title}</h1>
        <p className="muted">{survey.goal}</p>
      </header>

      {!sessionId ? (
        <section className="consent" aria-labelledby="consent-heading">
          <h2 id="consent-heading">Перед началом</h2>
          <p>
            Участие добровольное. Ответы сохраняются для подготовки сводки по опросу.
            Не указывайте в сообщениях личные данные.
          </p>
          <button type="button" onClick={startInterview} disabled={loading}>
            {loading ? "Начинаем…" : "Согласен(на), начать"}
          </button>
        </section>
      ) : (
        <section className="chat" aria-label="Чат интервью">
          <div className="messages" aria-live="polite">
            {messages.map((message, index) => (
              <p className={`message ${message.role}`} key={`${index}-${message.role}`}>
                {message.content}
              </p>
            ))}
            {loading && <p className="muted">Интервьюер готовит ответ…</p>}
          </div>
          {complete ? (
            !crisisContacts && (
              <p className="completion">Спасибо, что поделились своим мнением.</p>
            )
          ) : (
            <form className="reply-form" onSubmit={sendMessage}>
              <label className="visually-hidden" htmlFor="reply">
                Ваш ответ
              </label>
              <textarea
                id="reply"
                maxLength={2000}
                onChange={(event) => setDraft(event.target.value)}
                placeholder="Напишите ответ…"
                required
                rows={3}
                value={draft}
              />
              <button type="submit" disabled={loading || !draft.trim()}>
                Отправить
              </button>
            </form>
          )}
        </section>
      )}
      {crisisContacts && (
        <aside className="crisis-notice" role="alert">
          <h2>Пожалуйста, обратитесь за поддержкой</h2>
          <p>Психологическая служба ГУАП:</p>
          <p>{crisisContacts}</p>
        </aside>
      )}
      {error && <p className="error" role="alert">{error}</p>}
    </main>
  );
}
