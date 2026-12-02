"""Scaffold check: every package in the target layout exists and imports."""

from __future__ import annotations

import importlib
import pkgutil

import portfolio_platform


def _all_modules() -> list[str]:
    return [
        m.name
        for m in pkgutil.walk_packages(portfolio_platform.__path__, prefix="portfolio_platform.")
    ]


def test_all_packages_import() -> None:
    names = _all_modules()
    assert names, "no packages discovered"
    for name in names:
        importlib.import_module(name)


def test_expected_top_level_packages_present() -> None:
    expected = {
        "agents",
        "orchestrator",
        "contracts",
        "mcp",
        "rag",
        "cache",
        "guardrails",
        "freshness",
        "execution",
        "evals",
        "observability",
        "persistence",
        "auth",
        "settings",
    }
    found = {name.split(".")[1] for name in _all_modules()}
    assert expected <= found, f"missing: {sorted(expected - found)}"
