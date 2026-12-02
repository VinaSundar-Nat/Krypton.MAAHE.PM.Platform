"""Settings stub: safe defaults and fail-closed validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from portfolio_platform.settings import Settings

ENV_VARS = (
    "OPERATOR_ID",
    "TRADING_MODE",
    "ENABLE_BROKER_WRITES",
    "MAX_CRITIC_REVISIONS",
    "VECTOR_STORE_BACKEND",
    "AWS_REGION",
    "S3_VECTORS_BUCKET",
    "S3_VECTORS_INDEX",
)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)


def make(**kwargs: object) -> Settings:
    return Settings(_env_file=None, **kwargs)  # type: ignore[call-arg]


def test_safe_defaults() -> None:
    s = make()
    assert s.operator_id == "local-operator"
    assert s.trading_mode == "paper"
    assert s.enable_broker_writes is False
    assert s.max_critic_revisions == 2
    assert s.vector_store_backend == "faiss"


def test_broker_writes_rejected() -> None:
    with pytest.raises(ValidationError, match="ENABLE_BROKER_WRITES"):
        make(enable_broker_writes=True)


def test_broker_writes_rejected_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENABLE_BROKER_WRITES", "true")
    with pytest.raises(ValidationError):
        make()


def test_live_trading_mode_rejected() -> None:
    with pytest.raises(ValidationError):
        make(trading_mode="live")


@pytest.mark.parametrize("operator_id", ["", " ", "has space", "-leading-dash"])
def test_invalid_operator_id_rejected(operator_id: str) -> None:
    with pytest.raises(ValidationError):
        make(operator_id=operator_id)


def test_negative_critic_revisions_rejected() -> None:
    with pytest.raises(ValidationError):
        make(max_critic_revisions=-1)


def test_s3vectors_requires_full_config() -> None:
    with pytest.raises(ValidationError, match="S3_VECTORS_BUCKET"):
        make(vector_store_backend="s3vectors", aws_region="ap-southeast-2")


def test_s3vectors_with_full_config() -> None:
    s = make(
        vector_store_backend="s3vectors",
        aws_region="ap-southeast-2",
        s3_vectors_bucket="dev-bucket",
        s3_vectors_index="dev-index",
    )
    assert s.vector_store_backend == "s3vectors"


def test_settings_are_immutable() -> None:
    s = make()
    with pytest.raises(ValidationError):
        s.enable_broker_writes = True  # type: ignore[misc]
