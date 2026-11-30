"""Pinned run configuration. One file owns every value that changes a score."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, fields, field, replace
from pathlib import Path
from typing import Any

BACKENDS = ("smoke", "mlx", "remote")
PROFILES = ("mts", "hf", "longcat", "custom")
GRADES = ("exact", "last_number")
SLICE_KINDS = ("train", "eval")


def _checked(cls: type, payload: dict[str, Any]) -> dict[str, Any]:
    allowed = {item.name for item in fields(cls)}
    unknown = sorted(set(payload) - allowed)
    if unknown:
        raise ValueError(f"unknown config keys: {unknown}")
    return dict(payload)


@dataclass(frozen=True)
class Slice:
    path: str
    name: str
    limit: int | None = None
    decontamination: str = ""
    kind: str = "eval"

    def __post_init__(self) -> None:
        if self.kind not in SLICE_KINDS:
            raise ValueError(f"slice.kind must be one of {SLICE_KINDS}")
        if not self.path:
            raise ValueError("slice.path is required")
        if not self.name:
            raise ValueError("slice.name is required")
        if self.limit is not None and self.limit < 1:
            raise ValueError("slice.limit must be at least 1")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> Slice:
        return cls(**_checked(cls, payload))


@dataclass(frozen=True)
class Loop:
    passes: int = 1
    revise: str = "Check the answer against the task. Return only the final answer."
    stop_when_unchanged: bool = True

    def __post_init__(self) -> None:
        if self.passes < 1:
            raise ValueError("loop.passes must be at least 1")
        if self.passes > 1 and not self.revise.strip():
            raise ValueError("loop.revise is required when passes > 1")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> Loop:
        return cls(**_checked(cls, payload))


@dataclass(frozen=True)
class RunConfig:
    run_id: str
    backend: str = "smoke"
    profile: str = "custom"
    model: str = "smoke-model"
    dtype: str = "bf16"
    seed: int = 1234
    temperature: float = 0.0
    max_tokens: int = 256
    grade: str = "exact"
    slice: Slice = field(default_factory=lambda: Slice(path="", name=""))
    loop: Loop = field(default_factory=Loop)
    notes: str = ""

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", self.run_id):
            raise ValueError("run_id must be lowercase letters, digits, '-' or '_'")
        if self.backend not in BACKENDS:
            raise ValueError(f"backend must be one of {BACKENDS}")
        if self.profile not in PROFILES:
            raise ValueError(f"profile must be one of {PROFILES}")
        if self.grade not in GRADES:
            raise ValueError(f"grade must be one of {GRADES}")
        if self.seed < 0:
            raise ValueError("seed must be non-negative")
        if self.temperature < 0:
            raise ValueError("temperature must be non-negative")
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be at least 1")
        if not self.dtype:
            raise ValueError("dtype is required")
        if self.backend == "remote" and not self.model:
            raise ValueError("remote backend requires an explicit model")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> RunConfig:
        data = _checked(cls, payload)
        nested = data.get("slice")
        if isinstance(nested, dict):
            data["slice"] = Slice.from_dict(nested)
        nested = data.get("loop")
        if isinstance(nested, dict):
            data["loop"] = Loop.from_dict(nested)
        try:
            return cls(**data)
        except TypeError as exc:
            raise ValueError(f"invalid config: {exc}") from exc

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n"

    @classmethod
    def load(cls, path: str | Path) -> RunConfig:
        location = Path(path)
        config = cls.from_dict(json.loads(location.read_text()))
        slice_path = Path(config.slice.path)
        if not slice_path.is_absolute():
            resolved = (location.parent / slice_path).resolve()
            config = replace(config, slice=replace(config.slice, path=str(resolved)))
        return config

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.to_json())

    def fingerprint(self) -> str:
        return hashlib.sha256(self.to_json().encode()).hexdigest()
