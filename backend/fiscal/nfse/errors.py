from __future__ import annotations


class FiscalIntegrationError(Exception):
    def __init__(
        self,
        message: str,
        *,
        code: str = "FISCAL_ERROR",
        provider: str | None = None,
        retryable: bool = False,
        details: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.provider = provider
        self.retryable = retryable
        self.details = details or {}

    def to_dict(self) -> dict:
        return {
            "message": str(self),
            "code": self.code,
            "provider": self.provider,
            "retryable": self.retryable,
            "details": self.details,
        }
