from __future__ import annotations

import re

_QUERY_SECRET_RE = re.compile(
    r"(?i)(?P<key>(?:access_token|api_?key|apikey|auth|authorization|key|password|secret|sign|signature|token))"
    r"(?P<separator>\s*=\s*)(?P<value>[^&\s\"'<>]+)"
)
_JSON_SECRET_RE = re.compile(
    r'(?i)(?P<prefix>["\'](?:access_token|api_?key|apikey|auth|authorization|password|secret|token)["\']\s*:\s*)'
    r'(?P<quote>["\'])(?P<value>.*?)(?P=quote)'
)
_BEARER_RE = re.compile(r"(?i)(?P<prefix>\bBearer\s+)[A-Za-z0-9._~+/=-]+")
_URL_CREDENTIAL_RE = re.compile(r"(?i)(?P<prefix>[a-z][a-z0-9+.-]*://[^:/@\s]+:)(?P<password>[^@\s/]+)(?P<suffix>@)")


def redact_sensitive_text(value: object) -> str:
    text = str(value)
    text = _QUERY_SECRET_RE.sub(r"\g<key>\g<separator>***", text)
    text = _JSON_SECRET_RE.sub(r"\g<prefix>\g<quote>***\g<quote>", text)
    text = _BEARER_RE.sub(r"\g<prefix>***", text)
    return _URL_CREDENTIAL_RE.sub(r"\g<prefix>***\g<suffix>", text)
