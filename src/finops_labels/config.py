"""Small, explicit runtime configuration."""

import os
import re
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Config:
    label_keys: tuple[str, ...] = ("nome_servidor", "area_negocio", "centro_custo", "equipe")
    max_attempts: int = 3
    retry_delay_seconds: float = 1
    operation_timeout_seconds: float = 30

    def __post_init__(self):
        if not self.label_keys or any(
            not re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", key) for key in self.label_keys
        ):
            raise ValueError("Use nonempty ASCII label keys with at most 63 characters")
        if self.max_attempts < 1 or not isfinite(self.retry_delay_seconds):
            raise ValueError("Invalid retry configuration")
        if self.retry_delay_seconds < 0:
            raise ValueError("Retry delay must not be negative")
        if not isfinite(self.operation_timeout_seconds) or self.operation_timeout_seconds <= 0:
            raise ValueError("Operation timeout must be positive")

    @classmethod
    def from_env(cls):
        return cls(
            label_keys=tuple(
                key.strip()
                for key in os.getenv(
                    "FINOPS_LABEL_KEYS", "nome_servidor,area_negocio,centro_custo,equipe"
                ).split(",")
            ),
            max_attempts=int(os.getenv("FINOPS_MAX_ATTEMPTS", "3")),
            retry_delay_seconds=float(os.getenv("FINOPS_RETRY_DELAY_SECONDS", "1")),
            operation_timeout_seconds=float(os.getenv("FINOPS_OPERATION_TIMEOUT_SECONDS", "30")),
        )
