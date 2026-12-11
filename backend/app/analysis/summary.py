"""Подготовка обезличенных интервью и проверка результата LLM."""

import json
from pathlib import Path

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.llm.provider import ChatMessage, LLMProvider
from app.models import InterviewSession, Survey
from app.privacy.anonymize import anonymize_text

SUMMARY_PROMPT = Path(__file__).parents[1] / "llm" / "prompts" / "summary.md"


class QuoteCandidate(BaseModel):
    session_id: int
    text: str = Field(min_length=1)


class TopicDraft(BaseModel):
    name: str = Field(min_length=1)
    respondent_session_ids: list[int] = Field(min_length=1)
    strengths: list[str] = Field(default_factory=list)
    problems: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    quotes: list[QuoteCandidate] = Field(default_factory=list, max_length=3)


class SummaryDraft(BaseModel):
    topics: list[TopicDraft] = Field(default_factory=list)


class TopicSummary(BaseModel):
    name: str
    respondent_count: int
    strengths: list[str]
    problems: list[str]
    suggestions: list[str]
    quotes: list[str]


class SurveySummary(BaseModel):
    survey_id: int
    title: str
    completed_interviews: int
    topics: list[TopicSummary]


class NoCompletedInterviewsError(ValueError):
    """По опросу пока нет завершённых интервью для анализа."""


async def analyze_survey(
    database: Session,
    provider: LLMProvider,
    survey: Survey,
) -> SurveySummary:
    sessions = database.scalars(
        select(InterviewSession)
        .where(InterviewSession.survey_id == survey.id)
        .order_by(InterviewSession.id)
    ).all()

    interviews: list[dict[str, object]] = []
    respondent_texts: dict[int, list[str]] = {}
    for interview in sessions:
        if interview.is_crisis or interview.current_question_index < len(survey.questions):
            continue

        messages = sorted(interview.messages, key=lambda message: message.id)
        anonymized_messages: list[dict[str, str]] = []
        user_texts: list[str] = []
        for message in messages:
            content = anonymize_text(message.content)
            anonymized_messages.append({"role": message.role, "content": content})
            if message.role == "user":
                user_texts.append(content)
        if not user_texts:
            continue

        respondent_texts[interview.id] = user_texts
        interviews.append({"session_id": interview.id, "messages": anonymized_messages})

    if not interviews:
        raise NoCompletedInterviewsError("Нет завершённых интервью для анализа")

    system_prompt = SUMMARY_PROMPT.read_text(encoding="utf-8")
    prompt_data = {
        "interviews": interviews,
        "response_schema": SummaryDraft.model_json_schema(),
    }
    llm_messages: list[ChatMessage] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": json.dumps(prompt_data, ensure_ascii=False)},
    ]
    draft = await provider.get_json_response(llm_messages, SummaryDraft)

    valid_session_ids = set(respondent_texts)
    topics: list[TopicSummary] = []
    for topic in draft.topics:
        respondent_ids = set(topic.respondent_session_ids) & valid_session_ids
        if not respondent_ids:
            continue

        verified_quotes: list[str] = []
        for candidate in topic.quotes:
            if candidate.session_id not in respondent_ids:
                continue
            if (
                any(candidate.text in text for text in respondent_texts[candidate.session_id])
                and candidate.text not in verified_quotes
            ):
                verified_quotes.append(candidate.text)
            if len(verified_quotes) == 3:
                break

        topics.append(
            TopicSummary(
                name=topic.name,
                respondent_count=len(respondent_ids),
                strengths=topic.strengths,
                problems=topic.problems,
                suggestions=topic.suggestions,
                quotes=verified_quotes,
            )
        )

    return SurveySummary(
        survey_id=survey.id,
        title=survey.title,
        completed_interviews=len(interviews),
        topics=topics,
    )
