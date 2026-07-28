from mdcx.models.log_buffer import LogBuffer
from mdcx.utils.privacy import redact_sensitive_text


def test_redacts_url_tokens_and_signatures():
    value = redact_sensitive_text("https://example.test/play.mp4?token=secret-token&sign=secret-sign&quality=high")
    assert "secret-token" not in value
    assert "secret-sign" not in value
    assert "quality=high" in value


def test_redacts_bearer_json_and_proxy_passwords():
    text = 'Authorization: Bearer top-secret {"api_key": "json-secret"} http://username:proxy-secret@example.test:8080'
    value = redact_sensitive_text(text)
    assert all(secret not in value for secret in ("top-secret", "json-secret", "proxy-secret"))


def test_log_buffer_applies_redaction_to_every_message():
    buffer = LogBuffer()
    buffer.write("request token=do-not-log")
    assert "do-not-log" not in buffer.get()
    assert "token=***" in buffer.get()
