"""Backend contract and implementations. Every engine returns {"text", "usage"}."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Protocol

from .config import RunConfig

PROFILE_ENV = {
    "mts": "MTS_BASE_URL",
    "hf": "HF_QWEN_BASE_URL",
    "longcat": "LONGCAT_OPENAI_BASE_URL",
    "custom": "OPENAI_BASE_URL",
}


class LoopEngine(Protocol):
    kind: str

    def run(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def snapshot(self) -> dict[str, Any]: ...

    def restore(self, state: dict[str, Any]) -> None: ...


class BackendError(RuntimeError):
    """A backend is misconfigured or unreachable."""


def resolve_endpoint(profile: str) -> tuple[str, str]:
    """Resolve an OpenAI-compatible base URL and key from the environment."""
    try:
        var = PROFILE_ENV[profile]
    except KeyError as exc:
        raise BackendError(f"unknown profile: {profile}") from exc
    url = os.environ.get(var, "").strip().rstrip("/")
    if not url:
        raise BackendError(f"{var} is not set")
    return url, os.environ.get("OPENAI_API_KEY", "")


class SmokeEngine:
    """Deterministic echo for plumbing tests only.

    Scores from this backend are not model results and must not be published.
    """

    kind = "smoke"

    def __init__(self, model: str = "smoke-model") -> None:
        self.model = model

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        words = str(payload.get("prompt", "")).split()
        return {"text": words[-1] if words else "", "usage": {}}

    def snapshot(self) -> dict[str, Any]:
        return {"model": self.model}

    def restore(self, state: dict[str, Any]) -> None:
        self.model = state.get("model", self.model)


class RemoteEngine:
    """OpenAI-compatible HTTP backend. Uses stdlib only."""

    kind = "remote"

    def __init__(
        self, base_url: str, api_key: str, model: str, timeout: float = 60.0
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "user", "content": str(payload.get("prompt", ""))}],
            "temperature": float(payload.get("temperature", 0.0)),
            "max_tokens": int(payload.get("max_tokens", 256)),
        }
        if "seed" in payload:
            body["seed"] = int(payload["seed"])
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body).encode(),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:200]
            raise BackendError(f"HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise BackendError(f"unreachable: {exc.reason}") from exc
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise BackendError(f"unexpected response: {str(data)[:200]}") from exc
        return {"text": str(text), "usage": data.get("usage", {})}

    def snapshot(self) -> dict[str, Any]:
        return {"base_url": self.base_url, "model": self.model}

    def restore(self, state: dict[str, Any]) -> None:
        self.base_url = state.get("base_url", self.base_url)
        self.model = state.get("model", self.model)


class MlxEngine:
    """Local Apple-silicon backend. Imports mlx-lm lazily."""

    kind = "mlx"

    def __init__(
        self, model: str, max_tokens: int = 256, temperature: float = 0.0
    ) -> None:
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self._loaded: Any = None

    def _session(self) -> Any:
        if self._loaded is None:
            try:
                from mlx_lm import load
            except ImportError as exc:
                raise BackendError(
                    "mlx-lm is not installed here; install it on the Apple-silicon box"
                ) from exc
            self._loaded = load(self.model)
        return self._loaded

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        model, tokenizer = self._session()
        from mlx_lm import generate

        kwargs: dict[str, Any] = {
            "prompt": str(payload.get("prompt", "")),
            "verbose": False,
            "max_tokens": int(payload.get("max_tokens", self.max_tokens)),
            "temp": float(payload.get("temperature", self.temperature)),
        }
        try:
            text = generate(model, tokenizer, **kwargs)
        except TypeError:
            kwargs["temperature"] = kwargs.pop("temp")
            text = generate(model, tokenizer, **kwargs)
        return {"text": str(text), "usage": {}}

    def snapshot(self) -> dict[str, Any]:
        return {"model": self.model}

    def restore(self, state: dict[str, Any]) -> None:
        self.model = state.get("model", self.model)


def make_engine(config: RunConfig) -> LoopEngine:
    if config.backend == "smoke":
        return SmokeEngine(config.model)
    if config.backend == "remote":
        url, key = resolve_endpoint(config.profile)
        return RemoteEngine(url, key, config.model)
    if config.backend == "mlx":
        return MlxEngine(config.model, config.max_tokens, config.temperature)
    raise BackendError(f"unknown backend: {config.backend}")
