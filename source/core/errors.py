"""Typed validation errors for language-independent error reporting."""

from __future__ import annotations


class ValidationError(ValueError):
    """Domain or input validation error carrying a translation key and parameters."""

    def __init__(self, error_key: str, default_message: str, **params: object) -> None:
        super().__init__(default_message)
        self.error_key = error_key
        self.params = params
