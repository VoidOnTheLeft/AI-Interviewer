"""Обработка вопросов и ответов в интервью."""

from collections.abc import Sequence
from pathlib import Path

from app.llm.provider import ChatMessage, LLMProvider
from app.privacy.anonymize import anonymize_text

PROMPTS_DIR = Path(__file__).parents[1] / "llm" / "prompts"
VAGUE_ANSWERS = {
    "не знаю",
    "не уверен",
    "не уверена",
    "нормально",
    "всё нормально",
    "все нормально",
    "хорошо",
    "плохо",
    "без изменений",
}
MIN_ANSWER_WORDS = 4
THANK_YOU_MESSAGE = "Спасибо за ответы! Интервью завершено."


class InterviewResponseError(RuntimeError):
    """LLM не смогла сформулировать вопрос для интервью."""


def is_unclear_answer(answer: str) -> bool:
    normalized = answer.strip().lower().rstrip(".!?")
    return normalized in VAGUE_ANSWERS or len(answer.split()) < MIN_ANSWER_WORDS


async def formulate_question(
    provider: LLMProvider,
    question: str,
    *,
    clarification: bool = False,
) -> str:
    prompt_name = "clarification.md" if clarification else "interviewer_question.md"
    system_prompt = (PROMPTS_DIR / prompt_name).read_text(encoding="utf-8")
    messages: list[ChatMessage] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Текущий вопрос: {anonymize_text(question)}"},
    ]
    response = (await provider.get_response(messages)).strip()
    first_question_end = response.find("?")
    if first_question_end < 0:
        raise InterviewResponseError("LLM не сформулировала вопрос со знаком вопроса")
    return response[: first_question_end + 1].strip()


async def get_next_interviewer_message(
    provider: LLMProvider,
    questions: Sequence[str],
    current_question_index: int,
    clarification_count: int,
    answer: str,
) -> tuple[str, int, int, bool]:
    current_question = questions[current_question_index]
    if is_unclear_answer(answer) and clarification_count == 0:
        message = await formulate_question(
            provider,
            current_question,
            clarification=True,
        )
        return message, current_question_index, 1, False

    next_question_index = current_question_index + 1
    if next_question_index >= len(questions):
        return THANK_YOU_MESSAGE, next_question_index, 0, True

    message = await formulate_question(provider, questions[next_question_index])
    return message, next_question_index, 0, False
