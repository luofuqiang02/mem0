"""Build Mem0 MemoryConfig from environment variables.

Supports separate LLM and embedder API keys, custom base URLs, and
embedding dimension sync with pgvector.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

# Provider -> config key for custom API base URL (LLM)
_LLM_BASE_URL_KEYS: Dict[str, str] = {
    "openai": "openai_base_url",
    "anthropic": "anthropic_base_url",
    "gemini": "gemini_base_url",
}

# Provider -> config key for custom API base URL (embedder)
_EMBEDDER_BASE_URL_KEYS: Dict[str, str] = {
    "openai": "openai_base_url",
    "gemini": "gemini_base_url",
}

_DEFAULT_LLM_MODELS: Dict[str, str] = {
    "openai": "gpt-4.1-nano-2025-04-14",
    "anthropic": "claude-3-5-sonnet-20241022",
    "gemini": "gemini-2.0-flash",
}

_DEFAULT_EMBEDDER_MODELS: Dict[str, str] = {
    "openai": "text-embedding-3-small",
    "gemini": "models/text-embedding-004",
}


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value


def _resolve_api_key(primary: Optional[str], fallback: Optional[str]) -> Optional[str]:
    return primary or fallback


def _apply_base_url(provider: str, config: Dict[str, Any], base_url: Optional[str], mapping: Dict[str, str]) -> None:
    if not base_url:
        return
    key = mapping.get(provider)
    if key:
        config[key] = base_url
    else:
        config["base_url"] = base_url


def build_llm_config(
    *,
    provider: str,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    temperature: float = 0.2,
) -> Dict[str, Any]:
    config: Dict[str, Any] = {
        "model": model or _DEFAULT_LLM_MODELS.get(provider, "gpt-4.1-nano-2025-04-14"),
        "temperature": temperature,
    }
    if api_key:
        config["api_key"] = api_key
    _apply_base_url(provider, config, base_url, _LLM_BASE_URL_KEYS)
    return config


def build_embedder_config(
    *,
    provider: str,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    embedding_dims: Optional[int] = None,
) -> Dict[str, Any]:
    config: Dict[str, Any] = {
        "model": model or _DEFAULT_EMBEDDER_MODELS.get(provider, "text-embedding-3-small"),
    }
    if api_key:
        config["api_key"] = api_key
    if embedding_dims is not None:
        config["embedding_dims"] = embedding_dims
    _apply_base_url(provider, config, base_url, _EMBEDDER_BASE_URL_KEYS)
    return config


def normalize_provider_config(provider_section: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Normalize dashboard/API config: map generic base_url to provider-specific keys."""
    if not isinstance(provider_section, dict):
        return provider_section

    provider = provider_section.get("provider")
    config = provider_section.get("config")
    if not provider or not isinstance(config, dict):
        return provider_section

    normalized = dict(provider_section)
    inner = dict(config)
    base_url = inner.pop("base_url", None)
    mapping = _LLM_BASE_URL_KEYS if provider in _LLM_BASE_URL_KEYS else _EMBEDDER_BASE_URL_KEYS
    _apply_base_url(provider, inner, base_url, mapping)
    normalized["config"] = inner
    return normalized


def normalize_config_updates(updates: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(updates)
    if "llm" in result:
        result["llm"] = normalize_provider_config(result["llm"])
    if "embedder" in result:
        result["embedder"] = normalize_provider_config(result["embedder"])

    embedder = result.get("embedder")
    if isinstance(embedder, dict):
        embed_cfg = embedder.get("config") or {}
        dims = embed_cfg.get("embedding_dims")
        if dims is not None:
            vector_store = dict(result.get("vector_store") or {})
            vs_config = dict(vector_store.get("config") or {})
            vs_config["embedding_model_dims"] = int(dims)
            vector_store["config"] = vs_config
            if "provider" not in vector_store:
                vector_store["provider"] = "pgvector"
            result["vector_store"] = vector_store

    return result


def build_default_config() -> Dict[str, Any]:
    openai_fallback = _env("OPENAI_API_KEY")

    llm_provider = (_env("LLM_PROVIDER", "openai") or "openai").lower()
    embedder_provider = (_env("EMBEDDER_PROVIDER", "openai") or "openai").lower()

    default_llm_model = _env("MEM0_DEFAULT_LLM_MODEL")
    default_embedder_model = _env("MEM0_DEFAULT_EMBEDDER_MODEL")

    llm_api_key = _resolve_api_key(_env("LLM_API_KEY"), openai_fallback)
    embedder_api_key = _resolve_api_key(_env("EMBEDDER_API_KEY"), openai_fallback)

    embedding_dims_raw = _env("EMBEDDER_EMBEDDING_DIMS")
    embedding_dims = int(embedding_dims_raw) if embedding_dims_raw else None

    postgres_host = _env("POSTGRES_HOST", "postgres")
    postgres_port = int(_env("POSTGRES_PORT", "5432") or "5432")
    postgres_db = _env("POSTGRES_DB", "postgres")
    postgres_user = _env("POSTGRES_USER", "postgres")
    postgres_password = _env("POSTGRES_PASSWORD", "postgres")
    collection_name = _env("POSTGRES_COLLECTION_NAME", "memories")
    history_db_path = _env("HISTORY_DB_PATH", "/app/history/history.db")

    vector_store_config: Dict[str, Any] = {
        "host": postgres_host,
        "port": postgres_port,
        "dbname": postgres_db,
        "user": postgres_user,
        "password": postgres_password,
        "collection_name": collection_name,
    }
    if embedding_dims is not None:
        vector_store_config["embedding_model_dims"] = embedding_dims

    return {
        "version": "v1.1",
        "vector_store": {
            "provider": "pgvector",
            "config": vector_store_config,
        },
        "llm": {
            "provider": llm_provider,
            "config": build_llm_config(
                provider=llm_provider,
                model=default_llm_model or _env("LLM_MODEL"),
                api_key=llm_api_key,
                base_url=_env("LLM_BASE_URL"),
            ),
        },
        "embedder": {
            "provider": embedder_provider,
            "config": build_embedder_config(
                provider=embedder_provider,
                model=default_embedder_model or _env("EMBEDDER_MODEL"),
                api_key=embedder_api_key,
                base_url=_env("EMBEDDER_BASE_URL"),
                embedding_dims=embedding_dims,
            ),
        },
        "history_db_path": history_db_path,
    }
