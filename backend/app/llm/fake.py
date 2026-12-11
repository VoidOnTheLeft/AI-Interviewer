"""Фиктивный провайдер для тестирования и локального демо."""

from collections import deque
from collections.abc import Sequence

from app.llm.provider import ChatMessage, LLMProvider

DEFAULT_RESPONSES = (
    "Расскажите, что вам больше всего запомнилось на занятиях?",
    "Можете привести конкретный пример?",
    '{"themes": [], "strengths": [], "problems": [], "suggestions": [], "quotes": []}',
)


class FakeProvider(LLMProvider):
    def __init__(self, responses: Sequence[str] | None = None) -> None:
        self._responses = deque(DEFAULT_RESPONSES if responses is None else responses)

    async def get_response(self, messages: Sequence[ChatMessage]) -> str:
        del messages
        if not self._responses:
            raise RuntimeError("У FakeProvider закончились заготовленные ответы")
        return self._responses.popleft()
