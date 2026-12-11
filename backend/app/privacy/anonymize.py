"""Простая замена прямых идентификаторов перед отправкой текста в LLM."""

import re

EMAIL_PATTERN = re.compile(
    r"\b[\w.+-]+@[\w.-]+\.[A-Za-zА-Яа-яЁё]{2,}\b",
    re.IGNORECASE,
)
PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+7|8)[\s(.-]*\d{3}[\s).-]*\d{3}[\s.-]*\d{2}[\s.-]*\d{2}(?!\d)"
)
SOCIAL_LINK_PATTERN = re.compile(
    r"\b(?:https?://)?(?:www\.)?"
    r"(?:vk\.com|t\.me|telegram\.me|instagram\.com|facebook\.com|ok\.ru|tiktok\.com)"
    r"/[^\s]+",
    re.IGNORECASE,
)
URL_PATTERN = re.compile(r"\b(?:https?://|www\.)[^\s]+", re.IGNORECASE)
GROUP_PATTERN = re.compile(
    r"(?<!\w)(?:групп\w*|гр\.?)\s*(?:№\s*)?\d{2,5}[A-ZА-Я]?(?!\w)",
    re.IGNORECASE,
)


def anonymize_text(text: str) -> str:
    text = EMAIL_PATTERN.sub("[EMAIL]", text)
    text = PHONE_PATTERN.sub("[ТЕЛЕФОН]", text)
    text = SOCIAL_LINK_PATTERN.sub("[ССЫЛКА]", text)
    text = URL_PATTERN.sub("[ССЫЛКА]", text)
    return GROUP_PATTERN.sub("[ГРУППА]", text)
