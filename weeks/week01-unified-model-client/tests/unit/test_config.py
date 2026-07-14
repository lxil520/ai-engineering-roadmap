from __future__ import annotations

from ai_lab.config import Settings


def test_secret_is_not_exposed_by_repr() -> None:
    secret = "this-must-not-leak"
    settings = Settings(DASHSCOPE_API_KEY=secret, _env_file=None)

    assert settings.api_key_value() == secret
    assert secret not in repr(settings)
    assert secret not in str(settings)
