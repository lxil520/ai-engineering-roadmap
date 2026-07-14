from __future__ import annotations


class AiLabError(Exception):
    """Base exception safe to expose at the application boundary."""

    code = "ai_lab_error"
    retryable = False

    def __init__(self, message: str = "Model provider request failed") -> None:
        super().__init__(message)


class AuthenticationError(AiLabError):
    code = "authentication_error"


class RateLimitError(AiLabError):
    code = "rate_limit_error"
    retryable = True


class ProviderTimeoutError(AiLabError):
    code = "provider_timeout"
    retryable = True


class ProviderUnavailableError(AiLabError):
    code = "provider_unavailable"
    retryable = True


class InvalidRequestError(AiLabError):
    code = "invalid_request"


class MalformedResponseError(AiLabError):
    code = "malformed_response"
