"""Checks that keep config/litellm.yaml from repeating the 2026-05-17 incident.

A URL written with shell syntax broke every local call, an automatic fallback
sent them all to a paid model, and retries tripled the traffic.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml

CONFIG = Path(__file__).resolve().parent.parent / "config" / "litellm.yaml"
FALLBACK_KEYS = (
    "fallbacks",
    "default_fallbacks",
    "context_window_fallbacks",
    "content_policy_fallbacks",
)


@pytest.fixture(scope="module")
def config() -> dict[str, Any]:
    return yaml.safe_load(CONFIG.read_text())


def _strings(node: Any, path: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _strings(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from _strings(value, f"{path}[{i}]")
    elif isinstance(node, str):
        yield path, node


@pytest.mark.parametrize("section", ["router_settings", "litellm_settings"])
@pytest.mark.parametrize("key", FALLBACK_KEYS)
def test_no_automatic_fallbacks(config: dict[str, Any], section: str, key: str) -> None:
    assert not config[section].get(key), f"{section}.{key} would send traffic to another model"


def test_no_shell_style_variables(config: dict[str, Any]) -> None:
    """LiteLLM reads os.environ/NAME. It passes ${NAME} through as literal text."""
    assert [path for path, value in _strings(config) if "${" in value] == []


def test_local_models_use_the_ollama_url(config: dict[str, Any]) -> None:
    local = [m for m in config["model_list"] if m["litellm_params"]["model"].startswith("ollama")]
    assert local
    for model in local:
        assert model["litellm_params"]["api_base"] == "os.environ/OLLAMA_BASE_URL"


def test_rate_limits_are_never_retried(config: dict[str, Any]) -> None:
    router = config["router_settings"]
    assert router["retry_policy"]["RateLimitErrorRetries"] == 0
    assert router["num_retries"] <= 1
