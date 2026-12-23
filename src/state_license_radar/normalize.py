"""Name, city, ZIP, phone, email, and domain normalization helpers."""

from __future__ import annotations

import re
from datetime import date, datetime
from urllib.parse import urlparse

LEGAL_SUFFIXES = {
    "llc",
    "l l c",
    "inc",
    "incorporated",
    "corp",
    "corporation",
    "co",
    "company",
    "ltd",
    "pllc",
    "pc",
    "pa",
    "lp",
    "llp",
    "plc",
}

FREE_EMAIL_DOMAINS = {
    "gmail.com",
    "googlemail.com",
    "yahoo.com",
    "yahoo.co.uk",
    "ymail.com",
    "hotmail.com",
    "outlook.com",
    "live.com",
    "msn.com",
    "icloud.com",
    "me.com",
    "aol.com",
    "proton.me",
    "protonmail.com",
}

INFO_LOCAL_PARTS = {"info"}

_NON_ALNUM = re.compile(r"[^a-z0-9\s]+")
_SPACES = re.compile(r"\s+")
_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}\b", re.I)
_PHONE_RE = re.compile(
    r"(?:\+?1[\s.\-]?)?(?:\(?\d{3}\)?[\s.\-]?)\d{3}[\s.\-]?\d{4}"
)
_ZIP_RE = re.compile(r"\b(\d{5})(?:-\d{4})?\b")


def collapse_ws(value: str) -> str:
    return _SPACES.sub(" ", (value or "").strip())


def normalize_name(value: str) -> str:
    text = collapse_ws(value).lower()
    text = text.replace("&", " and ")
    text = _NON_ALNUM.sub(" ", text)
    tokens = [tok for tok in text.split() if tok and tok not in LEGAL_SUFFIXES]
    if tokens and tokens[0] == "the":
        tokens = tokens[1:]
    return " ".join(tokens)


def normalize_city(value: str) -> str:
    text = collapse_ws(value).lower()
    text = _NON_ALNUM.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def normalize_zip(value: str) -> str:
    match = _ZIP_RE.search(value or "")
    return match.group(1) if match else ""


def normalize_phone(value: str) -> str:
    digits = re.sub(r"\D+", "", value or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    return collapse_ws(value)


def phone_digits(value: str) -> str:
    digits = re.sub(r"\D+", "", value or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    return digits


def normalize_email(value: str) -> str:
    return collapse_ws(value).lower()


def extract_emails(text: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for match in _EMAIL_RE.findall(text or ""):
        email = normalize_email(match)
        if email not in seen and not email.endswith((".png", ".jpg", ".gif", ".webp")):
            seen.add(email)
            found.append(email)
    return found


def extract_phones(text: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for match in _PHONE_RE.findall(text or ""):
        digits = phone_digits(match)
        if len(digits) == 10 and digits not in seen:
            seen.add(digits)
            found.append(normalize_phone(match))
    return found


def domain_from_url(url: str) -> str:
    if not url:
        return ""
    raw = url.strip()
    if not raw:
        return ""
    if "://" not in raw:
        raw = "https://" + raw
    parsed = urlparse(raw)
    host = (parsed.netloc or parsed.path).lower()
    if host.startswith("www."):
        host = host[4:]
    return host.split("/")[0]


def domain_from_email(email: str) -> str:
    email = normalize_email(email)
    if "@" not in email:
        return ""
    return email.split("@", 1)[1]


def is_free_email(email: str) -> bool:
    return domain_from_email(email) in FREE_EMAIL_DOMAINS


def is_info_email(email: str) -> bool:
    email = normalize_email(email)
    if "@" not in email:
        return False
    local = email.split("@", 1)[0]
    return local in INFO_LOCAL_PARTS or local.startswith("info+") or local.startswith("info.")


def parse_date(value: str) -> date | None:
    text = collapse_ws(value)
    if not text:
        return None
    digits = re.sub(r"\D+", "", text)
    candidates = [text, text[:10]]
    formats = (
        "%Y-%m-%d",
        "%m/%d/%Y",
        "%m/%d/%y",
        "%m-%d-%Y",
        "%Y/%m/%d",
        "%d-%b-%Y",
        "%b %d, %Y",
        "%m%d%Y",
        "%Y%m%d",
    )
    if len(digits) == 8:
        candidates.append(digits)
    for candidate in candidates:
        for fmt in formats:
            try:
                return datetime.strptime(candidate, fmt).date()
            except ValueError:
                continue
    return None


def iso_date(value: str) -> str:
    parsed = parse_date(value)
    return parsed.isoformat() if parsed else collapse_ws(value)


def parse_city_state_zip(value: str) -> tuple[str, str, str]:
    """Parse 'MIAMI, FL 33101' or 'Austin TX 78701' style fields."""
    text = collapse_ws(value)
    if not text:
        return "", "", ""
    zip_code = normalize_zip(text)
    remainder = text
    if zip_code:
        remainder = _ZIP_RE.sub("", remainder).strip(" ,")
    state = ""
    city = remainder
    match = re.search(r",?\s*([A-Z]{2})\s*$", remainder)
    if match:
        state = match.group(1)
        city = remainder[: match.start()].strip(" ,")
    elif "," in remainder:
        city, maybe_state = [part.strip() for part in remainder.split(",", 1)]
        if len(maybe_state) == 2:
            state = maybe_state.upper()
        else:
            city = remainder
    return city, state, zip_code


def first_last_name(full_name: str) -> tuple[str, str]:
    text = collapse_ws(full_name)
    if not text:
        return "", ""
    if "," in text:
        last, first = [part.strip() for part in text.split(",", 1)]
        first_token = first.split()[0] if first else ""
        return first_token, last
    parts = text.split()
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[-1]


def looks_like_establishment(license_type: str, occupation_code: str = "") -> bool:
    blob = f"{license_type} {occupation_code}".lower()
    establishment_tokens = (
        "salon",
        "establishment",
        "shop",
        "spa",
        "clinic",
        "facility",
        "cosmo salon",
        "beauty salon",
        "facial salon",
        "ce",
    )
    individual_tokens = (
        "cosmetologist",
        "operator",
        "esthetician",
        "manicurist",
        "barber",
        "instructor",
        "apprentice",
        "facial specialist",
        "nail specialist",
    )
    if any(tok in blob for tok in establishment_tokens):
        if any(tok == blob.strip() for tok in ("ce",)):
            return True
        if "booth" in blob:
            return False
        return True
    if occupation_code.strip().upper() in {"CE", "C3"}:
        return True
    if any(tok in blob for tok in individual_tokens):
        return False
    return False
