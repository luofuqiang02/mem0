import os
import sys

import pytest

_SERVER_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "server")
if _SERVER_DIR not in sys.path:
    sys.path.insert(0, _SERVER_DIR)

from config_builder import (  # noqa: E402
    build_default_config,
    build_embedder_config,
    build_llm_config,
    normalize_config_updates,
)


@pytest.fixture(autouse=True)
def clear_provider_env(monkeypatch):
    keys = [
        "OPENAI_API_KEY",
        "LLM_PROVIDER",
        "LLM_MODEL",
        "LLM_API_KEY",
        "LLM_BASE_URL",
        "EMBEDDER_PROVIDER",
        "EMBEDDER_MODEL",
        "EMBEDDER_API_KEY",
        "EMBEDDER_BASE_URL",
        "EMBEDDER_EMBEDDING_DIMS",
        "MEM0_DEFAULT_LLM_MODEL",
        "MEM0_DEFAULT_EMBEDDER_MODEL",
    ]
    for key in keys:
        monkeypatch.delenv(key, raising=False)


def test_build_llm_config_openai_compatible_deepseek():
    config = build_llm_config(
        provider="openai",
        model="deepseek-v4-flash",
        api_key="llm-key",
        base_url="https://api.deepseek.com",
    )
    assert config["model"] == "deepseek-v4-flash"
    assert config["api_key"] == "llm-key"
    assert config["openai_base_url"] == "https://api.deepseek.com"


def test_build_embedder_config_openai_compatible():
    config = build_embedder_config(
        provider="openai",
        model="text-embedding-v4",
        api_key="embed-key",
        base_url="https://cn-beijing.maas.aliyuncs.com/compatible-mode/v1",
        embedding_dims=1024,
    )
    assert config["openai_base_url"] == "https://cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
    assert config["embedding_dims"] == 1024


def test_separate_api_keys_from_env(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "deepseek-v4-flash")
    monkeypatch.setenv("LLM_API_KEY", "deepseek-key")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setenv("EMBEDDER_PROVIDER", "openai")
    monkeypatch.setenv("EMBEDDER_MODEL", "text-embedding-v4")
    monkeypatch.setenv("EMBEDDER_API_KEY", "bailian-key")
    monkeypatch.setenv("EMBEDDER_BASE_URL", "https://cn-beijing.maas.aliyuncs.com/compatible-mode/v1")
    monkeypatch.setenv("EMBEDDER_EMBEDDING_DIMS", "1024")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret")

    config = build_default_config()

    assert config["llm"]["provider"] == "openai"
    assert config["llm"]["config"]["api_key"] == "deepseek-key"
    assert config["llm"]["config"]["openai_base_url"] == "https://api.deepseek.com"
    assert config["embedder"]["config"]["api_key"] == "bailian-key"
    assert config["embedder"]["config"]["embedding_dims"] == 1024
    assert config["vector_store"]["config"]["embedding_model_dims"] == 1024


def test_openai_api_key_fallback(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "shared-key")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret")

    config = build_default_config()

    assert config["llm"]["config"]["api_key"] == "shared-key"
    assert config["embedder"]["config"]["api_key"] == "shared-key"


def test_normalize_config_updates_maps_base_url_and_dims():
    updates = {
        "llm": {
            "provider": "openai",
            "config": {
                "model": "deepseek-v4-flash",
                "base_url": "https://api.deepseek.com",
            },
        },
        "embedder": {
            "provider": "openai",
            "config": {
                "model": "text-embedding-v4",
                "base_url": "https://cn-beijing.maas.aliyuncs.com/compatible-mode/v1",
                "embedding_dims": 1024,
            },
        },
    }

    normalized = normalize_config_updates(updates)

    assert normalized["llm"]["config"]["openai_base_url"] == "https://api.deepseek.com"
    assert "base_url" not in normalized["llm"]["config"]
    assert normalized["embedder"]["config"]["openai_base_url"].endswith("/compatible-mode/v1")
    assert normalized["vector_store"]["config"]["embedding_model_dims"] == 1024
