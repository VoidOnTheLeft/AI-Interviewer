"""Эндпоинты для респондентского интервью."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.api.dependencies import (
    CrisisContactsDependency,
    DatabaseDependency,
    LLMProviderDependency,
)
from app.interview.engine import (
    InterviewResponseError,
    formulate_question,
    get_next_interviewer_message,
)
from app.models import InterviewSession, Message, Survey
from app.privacy.crisis import CRISIS_MESSAGE, contains_crisis_phrase

router = APIRouter()


class InterviewStarted(BaseModel):
    session_id: int
    message: str
    is_complete: bool = False


class RespondentMessage(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


class InterviewReply(BaseModel):
    message: str
    is_complete: bool
    is_crisis: bool = False
    crisis_contacts: str | None = None


@router.post(
    "/surveys/{survey_id}/sessions",
    response_model=InterviewStarted,
    status_code=status.HTTP_201_CREATED,
)
async def start_interview(
    survey_id: int,
    database: DatabaseDependency,
    provider: LLMProviderDependency,
) -> InterviewStarted:
    survey = database.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Опрос не найден")
    if not survey.questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="В опросе пока нет вопросов",
        )

    interview = InterviewSession(survey_id=survey.id)
    database.add(interview)
    database.commit()
    database.refresh(interview)

    try:
        message_text = await formulate_question(provider, survey.questions[0])
    except InterviewResponseError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error

    database.add(Message(session_id=interview.id, role="assistant", content=message_text))
    database.commit()
    return InterviewStarted(session_id=interview.id, message=message_text)


@router.post("/sessions/{session_id}/messages", response_model=InterviewReply)
async def send_message(
    session_id: int,
    respondent_message: RespondentMessage,
    database: DatabaseDependency,
    provider: LLMProviderDependency,
    crisis_contacts: CrisisContactsDependency,
) -> InterviewReply:
    interview = database.get(InterviewSession, session_id)
    if interview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Интервью не найдено")
    survey = database.get(Survey, interview.survey_id)
    if survey is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Опрос не найден")
    if interview.is_crisis or interview.current_question_index >= len(survey.questions):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Интервью уже завершено",
        )

    database.add(Message(session_id=interview.id, role="user", content=respondent_message.content))
    database.commit()

    if contains_crisis_phrase(respondent_message.content):
        interview.is_crisis = True
        interview.current_question_index = len(survey.questions)
        interview.clarification_count = 0
        support_text = f"{CRISIS_MESSAGE}\nКонтакты психологической службы: {crisis_contacts}"
        database.add(Message(session_id=interview.id, role="assistant", content=support_text))
        database.commit()
        return InterviewReply(
            message=CRISIS_MESSAGE,
            is_complete=True,
            is_crisis=True,
            crisis_contacts=crisis_contacts,
        )

    try:
        (
            message_text,
            question_index,
            clarification_count,
            is_complete,
        ) = await get_next_interviewer_message(
            provider,
            survey.questions,
            interview.current_question_index,
            interview.clarification_count,
            respondent_message.content,
        )
    except InterviewResponseError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error

    interview.current_question_index = question_index
    interview.clarification_count = clarification_count
    database.add(Message(session_id=interview.id, role="assistant", content=message_text))
    database.commit()
    return InterviewReply(message=message_text, is_complete=is_complete)
