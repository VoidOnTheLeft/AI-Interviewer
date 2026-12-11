"""Эндпоинт создания сводки опроса."""

from fastapi import APIRouter, HTTPException, status

from app.analysis.summary import NoCompletedInterviewsError, SurveySummary, analyze_survey
from app.api.dependencies import DatabaseDependency, LLMProviderDependency
from app.llm.provider import LLMResponseError
from app.models import Survey

router = APIRouter()


@router.post("/surveys/{survey_id}/analysis", response_model=SurveySummary)
async def analyze_survey_endpoint(
    survey_id: int,
    database: DatabaseDependency,
    provider: LLMProviderDependency,
) -> SurveySummary:
    survey = database.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Опрос не найден")
    try:
        return await analyze_survey(database, provider, survey)
    except NoCompletedInterviewsError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    except LLMResponseError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error
