# REMOTE — connection runbook

Date: 2026-11-30

## State observed today

- `tailscale status` reports `Tailscale is stopped` (client 1.98.3, server 1.102.3 warning)
- `python3 -m harness probe`: mts and custom `unreachable (URLError)`, hf `HTTP 400` (paused endpoint), longcat `HTTP 401` (invalid key)
- `OPENAI_API_KEY` is set; `MTS_BASE_URL=https://mts-orchestrator-thunder.tail746f06.ts.net/v1`
- `python3 -c "import mlx"` fails with `ModuleNotFoundError`; no local accelerator is available
- `python3 -m harness selftest`: 30 tests pass on Python 3.12.1, stdlib only

## Tomorrow — MTS gateway path

1. Owner connects the tailnet: `tailscale up` (authentication is owner-side)
2. Verify: `tailscale status`, then `python3 -m harness probe --profile mts` must print `reachable`
3. Discover the served model:
   `curl -sS -H "Authorization: Bearer $OPENAI_API_KEY" "$MTS_BASE_URL/models"`
4. Freeze a held-out slice as JSONL, one object per line with string `id`, `prompt`, `answer`; write its decontamination statement before running
5. Write matched configs (only `loop.passes` differs):
   `python3 -m harness recipe harness/runs/<date> --name <slice> --model <id from step 3> --slice <slice.jsonl> --decontamination "<statement>" --backend remote --profile mts --passes 4`
6. Run baseline, then variant:
   `python3 -m harness run --config harness/runs/<date>/baseline.json`
   `python3 -m harness run --config harness/runs/<date>/variant.json`
7. Read each result:
   `python3 -m harness report --run harness/runs/<date>/runs/<slice>-baseline`
   `python3 -m harness report --run harness/runs/<date>/runs/<slice>-variant`
8. Publish only when `publishable: True`; attach `METHOD.md` and raw `samples.jsonl`

## Student SFT path (separate slice)

- Use a train slice for teacher traces and a different frozen eval slice for scoring
- `recipe` writes a train config with `--kind train`; `distill` refuses an eval slice with `ValueError`, and `run` marks a train slice `publishable: False`
- Generate teacher traces:
  `python3 -m harness distill --config harness/runs/<date>/train/baseline.json --out harness/runs/<date>/distill`
- `sft.jsonl` keeps only traces whose `FINAL:` answer grades correct against the train slice; `traces.jsonl` keeps every raw trace, including dropped ones
- Train the student with `mlx_lm.lora` on `sft.jsonl`; read the installed version's `LORA.md` for its exact flags before running
- Evaluate the student adapter on the frozen eval slice with `run --config`, holding seed and grade mode fixed against the baseline

## SSH path (box instead of gateway)

- No SSH host, user, or key is configured in this repo; the owner supplies the destination
- On the remote box, use the same commands: `python3 -m harness probe --offline` to confirm env, then steps 4 to 8
- The harness has no third-party runtime dependencies, so a plain Python 3.12 environment is enough for the loop and grader

## Local sandbox path

- Install `mlx-lm` on this Apple-silicon Mac, then run with `--backend mlx --model <local-id>`
- `MlxEngine` imports `mlx-lm` lazily and fails loudly with `BackendError` when it is missing
- Disk on this Mac was ~12 GB free at project start; check `df -h /` before downloading weights

## Honesty gates

- `publishable: False` until the backend is not `smoke` and `slice.decontamination` is non-empty
- Smoke scores are plumbing checks only and are never model results
- Run baseline and variant on the same frozen slice with only `loop.passes` changed
- `run.json` records the config fingerprint, seed, dtype, git commit, Python and platform
- Inference-time scaffold gains are reported separately from weight-level gains

## SOTA source of truth

- The distilled prior-art and SOTA analysis lives in `docs/research/2026-11-27-mistral-tml-expertise.md`
- That document is the single home for sourced claims; this runbook holds only commands and current connection state
