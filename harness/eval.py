"""Frozen-slice loading, grading and aggregation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

GRADER_KEYS = ("id", "prompt", "answer")


@dataclass(frozen=True)
class Case:
    id: str
    prompt: str
    answer: str


def load_slice(path: str | Path, limit: int | None = None) -> list[Case]:
    cases: list[Case] = []
    for line_number, raw in enumerate(Path(path).read_text().splitlines(), 1):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"line {line_number}: invalid JSON") from exc
        if not isinstance(row, dict) or not all(
            isinstance(row.get(key), str) for key in GRADER_KEYS
        ):
            raise ValueError(f"line {line_number}: needs string id, prompt, answer")
        cases.append(Case(row["id"], row["prompt"], row["answer"]))
        if limit is not None and len(cases) >= limit:
            break
    if not cases:
        raise ValueError("slice is empty")
    return cases


def normalize(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text).strip().lower()).rstrip(".,;:!?")


_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def last_number(text: Any) -> str | None:
    matches = _NUMBER.findall(str(text))
    return matches[-1] if matches else None


def grade(text: Any, expected: Any, mode: str = "exact") -> bool:
    if mode == "last_number":
        found = last_number(text)
        return found is not None and normalize(found) == normalize(expected)
    return normalize(text) == normalize(expected)


def summarize(rows: list[tuple[bool, float]]) -> dict[str, Any]:
    total = len(rows)
    correct = sum(1 for passed, _ in rows if passed)
    return {
        "n": total,
        "correct": correct,
        "accuracy": correct / total if total else 0.0,
        "mean_seconds": sum(seconds for _, seconds in rows) / total if total else 0.0,
    }
