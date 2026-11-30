"""Command line: init, probe, run, report, selftest."""

from __future__ import annotations

import argparse
import json
import os
import sys
import unittest
import urllib.error
from dataclasses import replace
import urllib.request
from pathlib import Path
from typing import Any

from .backend import PROFILE_ENV
from .config import BACKENDS, GRADES, PROFILES, SLICE_KINDS, Loop, RunConfig, Slice
from .distill import distill
from .run import run as run_experiment

SMOKE_ROWS = (
    {"id": "1", "prompt": "Return token alpha", "answer": "alpha"},
    {"id": "2", "prompt": "Return token beta", "answer": "beta"},
)


def cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.dir)
    target.mkdir(parents=True, exist_ok=True)
    config = RunConfig(
        run_id="starter",
        slice=Slice(
            path="slice.jsonl",
            name="smoke",
            decontamination="synthetic smoke slice, not a benchmark",
        ),
    )
    config.save(target / "config.json")
    (target / "slice.jsonl").write_text(
        "\n".join(json.dumps(row, sort_keys=True) for row in SMOKE_ROWS) + "\n"
    )
    print(target / "config.json")
    return 0


def cmd_recipe(args: argparse.Namespace) -> int:
    target = Path(args.dir)
    target.mkdir(parents=True, exist_ok=True)
    baseline = RunConfig(
        run_id=f"{args.name}-baseline",
        backend=args.backend,
        profile=args.profile,
        model=args.model,
        dtype=args.dtype,
        seed=args.seed,
        grade=args.grade,
        slice=Slice(
            path=args.slice,
            name=args.name,
            decontamination=args.decontamination,
            kind=args.kind,
        ),
        loop=Loop(passes=1, stop_when_unchanged=False),
    )
    variant = replace(
        baseline,
        run_id=f"{args.name}-variant",
        loop=Loop(
            passes=args.passes,
            revise=baseline.loop.revise,
            stop_when_unchanged=False,
        ),
    )
    baseline.save(target / "baseline.json")
    variant.save(target / "variant.json")
    print(target / "baseline.json")
    print(target / "variant.json")
    return 0


def cmd_probe(args: argparse.Namespace) -> int:
    profiles = [args.profile] if args.profile else list(PROFILES)
    for profile in profiles:
        variable = PROFILE_ENV[profile]
        url = os.environ.get(variable, "").strip().rstrip("/")
        key = bool(os.environ.get("OPENAI_API_KEY", "").strip())
        label = f"{profile}: {variable}={url or 'unset'} key={'set' if key else 'unset'}"
        if args.offline:
            print(label)
            continue
        if not url:
            print(f"{label} -> no endpoint")
            continue
        headers = {}
        if key:
            headers["Authorization"] = f"Bearer {os.environ['OPENAI_API_KEY']}"
        request = urllib.request.Request(f"{url}/models", headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                data = json.loads(response.read().decode())
            count = len(data.get("data", [])) if isinstance(data, dict) else 0
            print(f"{label} -> reachable, {count} models")
        except urllib.error.HTTPError as exc:
            print(f"{label} -> HTTP {exc.code}")
        except Exception as exc:  # noqa: BLE001 - probe must never crash
            print(f"{label} -> unreachable ({type(exc).__name__})")
    return 0


def cmd_distill(args: argparse.Namespace) -> int:
    try:
        config = RunConfig.load(args.config)
    except (ValueError, OSError) as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    out = args.out or Path(args.config).parent / "distill"
    try:
        report = distill(config, out)
    except Exception as exc:  # noqa: BLE001 - CLI reports backend failure
        print(f"distill failed: {exc}", file=sys.stderr)
        return 1
    print(f"teacher: {config.model} ({report['backend']})")
    print(f"kept: {report['kept']}/{report['n']}")
    print(f"traces: {out / 'traces.jsonl'}")
    print(f"sft: {out / 'sft.jsonl'}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    try:
        config = RunConfig.load(args.config)
    except (ValueError, OSError) as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    out = args.out or Path(args.config).parent / "runs" / config.run_id
    try:
        report = run_experiment(config, out)
    except Exception as exc:  # noqa: BLE001 - CLI reports backend failure
        print(f"run failed: {exc}", file=sys.stderr)
        return 1
    score = report["score"]
    print(f"run: {config.run_id}")
    print(f"fingerprint: {report['fingerprint']}")
    print(f"accuracy: {score['accuracy']:.3f} ({score['correct']}/{score['n']})")
    print(f"publishable: {report['publishable']}")
    for blocker in report["blockers"]:
        print(f"blocker: {blocker}")
    print(f"artifacts: {out}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    path = Path(args.run) / "run.json"
    try:
        report: dict[str, Any] = json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        print(f"report error: {exc}", file=sys.stderr)
        return 2
    score = report["score"]
    print(f"run: {report['config']['run_id']}")
    print(f"fingerprint: {report['fingerprint']}")
    print(f"accuracy: {score['accuracy']:.3f} ({score['correct']}/{score['n']})")
    print(f"mean_seconds: {score['mean_seconds']:.3f}")
    print(f"publishable: {report['publishable']}")
    for blocker in report["blockers"]:
        print(f"blocker: {blocker}")
    print(f"method: {Path(args.run) / 'METHOD.md'}")
    return 0


def cmd_selftest(args: argparse.Namespace) -> int:
    suite = unittest.defaultTestLoader.discover(
        str(Path(__file__).parent), pattern="test_*.py"
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m harness")
    commands = parser.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="write a starter config and smoke slice")
    init.add_argument("dir")
    init.set_defaults(func=cmd_init)

    recipe = commands.add_parser(
        "recipe", help="write matched baseline and variant configs"
    )
    recipe.add_argument("dir")
    recipe.add_argument("--name", default="sota")
    recipe.add_argument("--model", required=True)
    recipe.add_argument("--slice", required=True)
    recipe.add_argument("--decontamination", required=True)
    recipe.add_argument("--kind", choices=SLICE_KINDS, default="eval")
    recipe.add_argument("--backend", choices=BACKENDS, default="remote")
    recipe.add_argument("--profile", choices=PROFILES, default="mts")
    recipe.add_argument("--dtype", default="bf16")
    recipe.add_argument("--seed", type=int, default=1234)
    recipe.add_argument("--grade", choices=GRADES, default="exact")
    recipe.add_argument("--passes", type=int, default=4)
    recipe.set_defaults(func=cmd_recipe)

    probe = commands.add_parser("probe", help="check model endpoints")
    probe.add_argument("--profile", choices=PROFILES)
    probe.add_argument("--offline", action="store_true", help="print env state only")
    probe.set_defaults(func=cmd_probe)

    run_cmd = commands.add_parser("run", help="run the pinned config")
    run_cmd.add_argument("--config", required=True)
    run_cmd.add_argument("--out")
    run_cmd.set_defaults(func=cmd_run)

    distill_cmd = commands.add_parser(
        "distill", help="generate teacher traces and student SFT data"
    )
    distill_cmd.add_argument("--config", required=True)
    distill_cmd.add_argument("--out")
    distill_cmd.set_defaults(func=cmd_distill)

    report = commands.add_parser("report", help="print a saved run")
    report.add_argument("--run", required=True)
    report.set_defaults(func=cmd_report)

    selftest = commands.add_parser("selftest", help="run the unit tests")
    selftest.set_defaults(func=cmd_selftest)

    args = parser.parse_args(argv)
    return int(args.func(args))
