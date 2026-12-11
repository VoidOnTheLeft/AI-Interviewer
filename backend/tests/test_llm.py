import asyncio
from collections.abc import Sequence

import pytest
from pydantic import BaseModel

from app.llm.factory import create_llm_provider
from app.llm.fake import FakeProvider
from app.llm.gigachat import GigaChatProvider, GigaChatRateLimitError
from app.llm.provider import ChatMessage, LLMResponseError


class SampleResponse(BaseModel):
    message: str


class CountingFakeProvider(FakeProvider):
    def __init__(self, responses: list[str]) -> None:
        super().__init__(responses)
        self.calls = 0

    async def get_response(self, messages: Sequence[ChatMessage]) -> str:
        self.calls += 1
        return await super().get_response(messages)


def test_fake_provider_returns_prepared_response() -> None:
    provider = FakeProvider(["заготовленный ответ"])
    messages: list[ChatMessage] = [{"role": "user", "content": "вопрос"}]

    response = asyncio.run(provider.get_response(messages))

    assert response == "заготовленный ответ"


def test_provider_retries_invalid_json_and_validates_schema() -> None:
    provider = CountingFakeProvider(["не JSON", '{"other": "значение"}', '{"message": "готово"}'])
    messages: list[ChatMessage] = [{"role": "user", "content": "ответь JSON"}]

    response = asyncio.run(provider.get_json_response(messages, SampleResponse))

    assert response.message == "готово"
    assert provider.calls == 3


def test_provider_stops_after_two_json_retries() -> None:
    provider = CountingFakeProvider(["не JSON"] * 4)
    messages: list[ChatMessage] = [{"role": "user", "content": "ответь JSON"}]

    with pytest.raises(LLMResponseError):
        asyncio.run(provider.get_json_response(messages, SampleResponse))

    assert provider.calls == 3


def test_provider_factory_uses_fake_by_default() -> None:
    assert isinstance(create_llm_provider("fake"), FakeProvider)


def test_gigachat_retries_once_after_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    class RateLimitedProvider(GigaChatProvider):
        def __init__(self) -> None:
            self.calls = 0

        async def _request(self, messages: Sequence[ChatMessage]) -> str:
            del messages
            self.calls += 1
            if self.calls == 1:
                raise GigaChatRateLimitError("rate limited")
            return "ответ"

    monkeypatch.setattr("app.llm.gigachat.RATE_LIMIT_RETRY_DELAY_SECONDS", 0)
    provider = RateLimitedProvider()
    messages: list[ChatMessage] = [{"role": "user", "content": "вопрос"}]

    response = asyncio.run(provider.get_response(messages))

    assert response == "ответ"
    assert provider.calls == 2
