"""Адаптер официального SDK GigaChat."""

import asyncio
from collections.abc import Sequence

from gigachat import GigaChat
from gigachat.exceptions import RateLimitError

from app.config import Settings, get_settings
from app.llm.provider import ChatMessage, LLMProvider

REAL_PROVIDER_SEMAPHORE = asyncio.Semaphore(1)
RATE_LIMIT_RETRY_DELAY_SECONDS = 1


class GigaChatRateLimitError(RuntimeError):
    """GigaChat отклонил запрос из-за ограничения частоты."""


class GigaChatResponseError(RuntimeError):
    """GigaChat вернул ответ без текстового сообщения."""


class GigaChatProvider(LLMProvider):
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._credentials = self._settings.gigachat_credentials.get_secret_value().strip()
        if not self._credentials:
            raise ValueError("Для GigaChat задайте GIGACHAT_CREDENTIALS в .env")

    async def get_response(self, messages: Sequence[ChatMessage]) -> str:
        async with REAL_PROVIDER_SEMAPHORE:
            try:
                return await self._request(messages)
            except GigaChatRateLimitError:
                await asyncio.sleep(RATE_LIMIT_RETRY_DELAY_SECONDS)
                return await self._request(messages)

    async def _request(self, messages: Sequence[ChatMessage]) -> str:
        try:
            async with GigaChat(
                credentials=self._credentials,
                scope=self._settings.gigachat_scope,
                model=self._settings.gigachat_model,
                base_url=self._settings.gigachat_base_url,
                auth_url=self._settings.gigachat_auth_url,
                verify_ssl_certs=True,
                ca_bundle_file=self._settings.gigachat_ca_bundle_file,
                max_retries=0,
            ) as client:
                response = await client.achat.create(
                    {"model": self._settings.gigachat_model, "messages": list(messages)}
                )
        except RateLimitError as error:
            raise GigaChatRateLimitError("GigaChat ограничил частоту запросов") from error

        if not response.messages:
            raise GigaChatResponseError("GigaChat вернул ответ без сообщений")

        assistant_message = next(
            (message for message in response.messages if message.role == "assistant"),
            None,
        )
        if assistant_message is None:
            raise GigaChatResponseError("GigaChat не вернул сообщение ассистента")

        content = assistant_message.content
        if isinstance(content, str):
            answer = content
        elif content:
            answer = "".join(part.text or "" for part in content)
        else:
            answer = ""

        if not answer.strip():
            raise GigaChatResponseError("GigaChat вернул пустой текстовый ответ")
        return answer
