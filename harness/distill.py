"""Teacher traces to student SFT data, with a correctness filter."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .backend import LoopEngine, make_engine
from .config import RunConfig
from .eval import grade, load_slice
from .loop import run_case

TEACHER_TEMPLATE = (
    "Solve the task. Show concise reasoning, then end with a line 'FINAL: <answer>'.\n\n"
    "Task: {task}"
)
MARKER = "FINAL:"


def teacher_prompt(task: str) -> str:
    return TEACHER_TEMPLATE.format(task=task)


def split_trace(text: str) -> tuple[str, str]:
    if MARKER in text:
        reasoning, final = text.rsplit(MARKER, 1)
        return reasoning.strip(), final.strip()
    return "", text.strip()


def distill(
    config: RunConfig, out_dir: str | Path, engine: LoopEngine | None = None
) -> dict[str, Any]:
    if config.slice.kind != "train":
        raise ValueError("distill requires a train slice; eval slices stay frozen")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    engine = engine if engine is not None else make_engine(config)
    cases = load_slice(config.slice.path, config.slice.limit)

    traces: list[dict[str, Any]] = []
    sft: list[dict[str, str]] = []
    kept = 0
    for case in cases:
        prompt = teacher_prompt(case.prompt)
        passes = run_case(engine, (case.id, prompt, case.answer), config)
        reasoning, final = split_trace(passes[-1].text)
        correct = grade(final, case.answer, config.grade)
        traces.append(
            {
                "id": case.id,
                "prompt": case.prompt,
                "teacher_prompt": prompt,
                "reasoning": reasoning,
                "final": final,
                "expected": case.answer,
                "correct": correct,
                "passes": [item.to_dict() for item in passes],
            }
        )
        if correct:
            kept += 1
            completion = f"{reasoning}\n{MARKER} {final}" if reasoning else final
            sft.append({"prompt": case.prompt, "completion": completion})

    report: dict[str, Any] = {
        "fingerprint": config.fingerprint(),
        "teacher_model": config.model,
        "backend": engine.kind,
        "n": len(cases),
        "kept": kept,
        "dropped": len(cases) - kept,
    }
    (out / "traces.jsonl").write_text(
        "\n".join(json.dumps(item, sort_keys=True) for item in traces) + "\n"
    )
    (out / "sft.jsonl").write_text(
        "\n".join(json.dumps(item, sort_keys=True) for item in sft) + "\n"
    )
    (out / "distill.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )
    return report
