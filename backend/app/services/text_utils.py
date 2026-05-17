import re


EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.IGNORECASE)
PHONE_RE = re.compile(r"(?:\+7|8)?[\s(-]*\d{3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}")
NAME_RE = re.compile(r"(?:меня зовут|мо[её] имя|я\s+)([А-ЯЁA-Z][а-яёa-z-]{1,40}(?:\s+[А-ЯЁA-Z][а-яёa-z-]{1,40})?)")


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def extract_email(text: str) -> str | None:
    match = EMAIL_RE.search(text)
    return match.group(0) if match else None


def extract_phone(text: str) -> str | None:
    match = PHONE_RE.search(text)
    if not match:
        return None
    return normalize_whitespace(match.group(0))


def extract_name(text: str) -> str | None:
    match = NAME_RE.search(text)
    if not match:
        return None
    return normalize_whitespace(match.group(1))


def detect_needs_contact(text: str) -> bool:
    lowered = text.lower()
    keywords = [
        "перезвон",
        "созвон",
        "позвон",
        "свяжитесь",
        "оператор",
        "специалист",
        "не работает",
        "ошибка",
        "проблема",
        "не могу",
        "жалоба",
        "заявк",
    ]
    return any(keyword in lowered for keyword in keywords)


def short_summary_from_messages(messages: list[tuple[str, str]], limit: int = 500) -> str:
    user_parts = [content for role, content in messages if role == "user"]
    text = " ".join(user_parts).strip() or "Пользователь обратился за консультацией."
    return normalize_whitespace(text)[:limit]

