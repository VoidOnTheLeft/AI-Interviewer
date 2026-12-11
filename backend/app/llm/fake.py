"""Фиктивный провайдер для тестирования и локального демо."""

import json
from collections import deque
from collections.abc import Sequence

from app.llm.provider import ChatMessage, LLMProvider

DEFAULT_RESPONSES = (
    "Расскажите, что вам больше всего запомнилось на занятиях?",
    "Какой конкретный пример вы можете привести?",
)


class FakeProvider(LLMProvider):
    def __init__(self, responses: Sequence[str] | None = None) -> None:
        self._repeat_responses = responses is None
        self._responses = deque(DEFAULT_RESPONSES if responses is None else responses)

    async def get_response(self, messages: Sequence[ChatMessage]) -> str:
        if self._repeat_responses and self._is_summary_request(messages):
            return '{"topics": []}'
        if not self._responses:
            if not self._repeat_responses:
                raise RuntimeError("У FakeProvider закончились заготовленные ответы")
            self._responses.extend(DEFAULT_RESPONSES)
        return self._responses.popleft()

    @staticmethod
    def _is_summary_request(messages: Sequence[ChatMessage]) -> bool:
        for message in messages:
            if message["role"] != "user":
                continue
            try:
                payload = json.loads(message["content"])
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict) and {"interviews", "response_schema"} <= payload.keys():
                return True
        return False
