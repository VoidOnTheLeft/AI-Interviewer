"""Заглушка реального адаптера GigaChat."""

import asyncio
from collections.abc import Sequence

from app.llm.provider import ChatMessage, LLMProvider

REAL_PROVIDER_SEMAPHORE = asyncio.Semaphore(1)
RATE_LIMIT_RETRY_DELAY_SECONDS = 1


class GigaChatRateLimitError(RuntimeError):
    """GigaChat отклонил запрос из-за ограничения частоты."""


class GigaChatProvider(LLMProvider):
    async def get_response(self, messages: Sequence[ChatMessage]) -> str:
        async with REAL_PROVIDER_SEMAPHORE:
            try:
                return await self._request(messages)
            except GigaChatRateLimitError:
                await asyncio.sleep(RATE_LIMIT_RETRY_DELAY_SECONDS)
                return await self._request(messages)

    async def _request(self, messages: Sequence[ChatMessage]) -> str:
        del messages
        # TODO: подключить официальный клиент GigaChat и авторизацию из .env.
        raise NotImplementedError("Провайдер GigaChat пока не подключён")
