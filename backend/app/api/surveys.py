"""Создание опросов и выдача данных для респондента."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from app.api.dependencies import DatabaseDependency
from app.models import Survey

router = APIRouter()


class SurveyCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    goal: str = Field(min_length=1, max_length=2000)
    questions: list[str] = Field(min_length=3, max_length=5)

    @field_validator("title", "goal")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Поле не может быть пустым")
        return normalized

    @field_validator("questions")
    @classmethod
    def strip_questions(cls, questions: list[str]) -> list[str]:
        normalized = [question.strip() for question in questions]
        if any(not question for question in normalized):
            raise ValueError("Вопрос не может быть пустым")
        return normalized


class SurveyInfo(BaseModel):
    id: int
    title: str
    goal: str
    questions: list[str]


@router.post(
    "/surveys",
    response_model=SurveyInfo,
    status_code=status.HTTP_201_CREATED,
)
def create_survey(survey_data: SurveyCreate, database: DatabaseDependency) -> Survey:
    survey = Survey(
        title=survey_data.title,
        goal=survey_data.goal,
        questions=survey_data.questions,
    )
    database.add(survey)
    database.commit()
    database.refresh(survey)
    return survey


@router.get("/surveys/{survey_id}", response_model=SurveyInfo)
def get_survey(survey_id: int, database: DatabaseDependency) -> Survey:
    survey = database.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Опрос не найден")
    return survey
