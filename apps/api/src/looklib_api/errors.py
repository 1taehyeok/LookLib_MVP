from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AppError(Exception):
    status_code: int
    code: str
    message: str
    details: dict = field(default_factory=dict)
