"""The inference loop: repeated passes over one case, backend-agnostic."""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from typing import Any

from .backend import LoopEngine
from .config import RunConfig

Case = tuple[str, str, str]


@dataclass(frozen=True)
class Pass:
    index: int
    prompt: str
    text: str
    seconds: float
    usage: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_prompt(task: str, config: RunConfig, index: int, previous: str) -> str:
    if index == 0:
        return task
    return f"{previous.strip()}\n\n{config.loop.revise}\n\nOriginal task:\n{task}"


def run_case(engine: LoopEngine, case: Case, config: RunConfig) -> list[Pass]:
    case_id, task, _expected = case
    passes: list[Pass] = []
    previous = ""
    for index in range(config.loop.passes):
        prompt = build_prompt(task, config, index, previous)
        payload = {
            "prompt": prompt,
            "seed": config.seed,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "case_id": case_id,
        }
        started = time.perf_counter()
        result = engine.run(payload)
        seconds = time.perf_counter() - started
        text = str(result.get("text", ""))
        passes.append(
            Pass(index, prompt, text, seconds, dict(result.get("usage", {})))
        )
        if config.loop.stop_when_unchanged and text.strip() == previous.strip():
            break
        previous = text
    return passes
