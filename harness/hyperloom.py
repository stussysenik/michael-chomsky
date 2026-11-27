from typing import Any

from .backend import LoopEngine


class HyperloomEngine:
    """Thin adapter over the prior-art Hyperloom loop engine."""

    def __init__(self, inner: LoopEngine) -> None:
        self._inner = inner

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._inner.run(payload)

    def snapshot(self) -> dict[str, Any]:
        return self._inner.snapshot()

    def restore(self, state: dict[str, Any]) -> None:
        self._inner.restore(state)
