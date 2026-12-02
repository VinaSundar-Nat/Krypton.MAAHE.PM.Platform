"""Typed application settings (M0 stub).

Safe defaults are enforced, not merely suggested (CLAUDE.md §2.8 fail closed, §7):

- ``TRADING_MODE`` accepts only ``paper``; there is no approved milestone for live trading.
- ``ENABLE_BROKER_WRITES`` must be ``false``; a ``true`` value fails at load time.
- ``OPERATOR_ID`` is attribution, not authentication (D1).
- ``VECTOR_STORE_BACKEND=s3vectors`` requires region, bucket and index; there is no silent
  fallback to FAISS.

Values come from environment variables (unprefixed, case-insensitive) or a local ``.env`` file.
Secrets never belong here as defaults.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

VectorStoreBackend = Literal["faiss", "s3vectors"]
TradingMode = Literal["paper"]


class Settings(BaseSettings):
    """Process-wide configuration. Construct via :func:`get_settings`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    # D1: single configured operator; attribution only.
    operator_id: str = Field(
        default="local-operator",
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    )

    # Execution safety (§7). Only paper mode exists; broker writes stay disabled.
    trading_mode: TradingMode = "paper"
    enable_broker_writes: bool = False

    # D5: bounded critic loop.
    max_critic_revisions: int = Field(default=2, ge=0)

    # RAG backend (02-rag.md). FAISS is local-only and in-memory.
    vector_store_backend: VectorStoreBackend = "faiss"
    aws_region: str | None = None
    s3_vectors_bucket: str | None = None
    s3_vectors_index: str | None = None

    @model_validator(mode="after")
    def _fail_closed(self) -> Self:
        if self.enable_broker_writes:
            raise ValueError(
                "ENABLE_BROKER_WRITES=true is not permitted: broker writes stay disabled "
                "until a separately approved milestone (CLAUDE.md §7)."
            )
        if self.vector_store_backend == "s3vectors":
            missing = [
                name
                for name, value in (
                    ("AWS_REGION", self.aws_region),
                    ("S3_VECTORS_BUCKET", self.s3_vectors_bucket),
                    ("S3_VECTORS_INDEX", self.s3_vectors_index),
                )
                if not value
            ]
            if missing:
                raise ValueError(
                    "VECTOR_STORE_BACKEND=s3vectors requires "
                    + ", ".join(missing)
                    + " (no silent fallback to FAISS)."
                )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached process settings."""
    return Settings()
