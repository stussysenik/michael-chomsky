"""Run the pinned config and write honest, reproducible artifacts."""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .backend import LoopEngine, make_engine
from .config import RunConfig
from .eval import grade, load_slice, summarize
from .loop import run_case


def _git_commit() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
        )
    except OSError:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def _blockers(config: RunConfig, engine: LoopEngine, score: dict[str, Any]) -> list[str]:
    found: list[str] = []
    if engine.kind == "smoke":
        found.append("smoke backend: scores are plumbing checks, not model results")
    if not config.slice.decontamination.strip():
        found.append("slice.decontamination is empty")
    if config.slice.kind == "train":
        found.append("training slice used as eval")
    if score["n"] < 1:
        found.append("slice has no cases")
    return found


def _method(report: dict[str, Any]) -> str:
    config = report["config"]
    score = report["score"]
    loop = config["loop"]
    slice_info = config["slice"]
    blockers = report["blockers"] or ["none"]
    passes = loop["passes"]
    passes_label = f"{passes} pass" + ("" if passes == 1 else "es")
    return "\n".join(
        [
            f"# Method note — {config['run_id']}",
            "",
            "## Claim",
            "Fill before publishing: one narrow slice and one measured number.",
            "",
            "## Result",
            f"- Accuracy: {score['accuracy']:.3f} ({score['correct']}/{score['n']})",
            f"- Mean seconds per case: {score['mean_seconds']:.3f}",
            f"- Grade mode: {config['grade']}",
            "",
            "## Baseline and variant",
            "- Baseline: one pass, same slice, same config",
            f"- Variant: {passes_label}, revise prompt: {loop['revise']}",
            "- Run both with only `loop.passes` changed; report both numbers",
            "",
            "## Slice and decontamination",
            f"- Slice: {slice_info['name']} ({slice_info['path']})",
            f"- Decontamination: {slice_info['decontamination'] or 'MISSING'}",
            "",
            "## Provenance",
            f"- Fingerprint: {report['fingerprint']}",
            f"- Backend: {report['backend_kind']}, model: {config['model']}",
            f"- Seed: {config['seed']}, dtype: {config['dtype']}",
            f"- Git commit: {report['git_commit'] or 'uncommitted'}",
            f"- Python: {report['python']}, platform: {report['platform']}",
            f"- Created: {report['created_at']}",
            "",
            "## Publication blockers",
            *[f"- {item}" for item in blockers],
            "",
            "## Limitations",
            "- Inference-time scaffold gains are not weight-level gains",
            "- Fill before publishing: what this slice does not measure",
        ]
    ) + "\n"


def run(
    config: RunConfig, out_dir: str | Path, engine: LoopEngine | None = None
) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    engine = engine if engine is not None else make_engine(config)
    cases = load_slice(config.slice.path, config.slice.limit)

    graded: list[tuple[bool, float]] = []
    samples: list[dict[str, Any]] = []
    for case in cases:
        passes = run_case(engine, (case.id, case.prompt, case.answer), config)
        prediction = passes[-1].text
        passed = grade(prediction, case.answer, config.grade)
        graded.append((passed, sum(item.seconds for item in passes)))
        samples.append(
            {
                "id": case.id,
                "prompt": case.prompt,
                "expected": case.answer,
                "prediction": prediction,
                "correct": passed,
                "passes": [item.to_dict() for item in passes],
            }
        )

    score = summarize(graded)
    blockers = _blockers(config, engine, score)
    report: dict[str, Any] = {
        "config": config.to_dict(),
        "fingerprint": config.fingerprint(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_commit": _git_commit(),
        "backend_kind": engine.kind,
        "score": score,
        "publishable": not blockers,
        "blockers": blockers,
    }
    (out / "run.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    (out / "samples.jsonl").write_text(
        "\n".join(json.dumps(item, sort_keys=True) for item in samples) + "\n"
    )
    (out / "METHOD.md").write_text(_method(report))
    return report
