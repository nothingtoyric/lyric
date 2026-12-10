from __future__ import annotations


class AppError(Exception):
    def __init__(self, status_code: int, detail: str, error_code: str = "INTERNAL_ERROR"):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.error_code = error_code
