# JOURNAL — why log

## 2026-11-27

Owner asked to build everything so tomorrow the colab remote is ready to run.

Structure approved on 2026-11-27.

Leave `IDEA.md`, `NOTES.md`, `README.md` untouched.

Add: `AGENTS.md`, `docs/PLAN.md`, `docs/DOCS.md`, `JOURNAL.md`, `harness/`.

First change creates this file before any closing verdict.

## 2026-11-27 — later entry

Harness build shipped.

Created `JOURNAL.md`, `docs/PLAN.md`, `docs/DOCS.md`, `AGENTS.md`, `harness/`.

Tasks 1 through 5 complete.

Adapter verified with `python3 -c "import harness"`.
2026-11-27 — desktop sync: local work pushed to remote; tip verified against remote ref

## 2026-11-27 — expertise research

Created `docs/research/2026-11-27-mistral-tml-expertise.md`
Question was which of looped MLX architecture or eval harness earns a credible Mistral/TML proof of work
Primary sources only: official lab pages, arXiv, official repos and docs
Recommendation recorded there: harness first, looped model as one controlled case study

## 2026-11-30

Owner asked for all code written tonight so tomorrow is connect-only.

Built the loop harness as stdlib-only Python: pinned `RunConfig` with fingerprint, backend contract with smoke, remote OpenAI-compatible and lazy MLX engines, a backend-agnostic pass loop, a JSONL slice loader with exact and last-number graders, and artifact writes (`run.json`, `samples.jsonl`, `METHOD.md`).

`publishable` stays false on the smoke backend or an empty decontamination statement, so a plumbing check can never be read as a model result.

Added the distilled method as an executable recipe: matched baseline (1 pass) and variant (4 passes) configs that differ only in `loop.passes`, plus a `docs/REMOTE.md` runbook.

TDD found and fixed one real defect: relative slice paths resolved against the shell CWD instead of the config directory. Regression test: `harness/test_harness.py::CliTests::test_run_resolves_slice_path_relative_to_config`.

Verified with `python3 -m harness selftest` (30 tests pass), a full init → run → report CLI chain, and a baseline/variant diff that showed 1 vs 4 recorded passes.

Connection state recorded in `docs/REMOTE.md`: tailnet stopped, HF paused, Longcat key rejected. Owner-side inputs remain before a real score exists.

## 2026-11-30 — distillation path

Added `harness/distill.py` and the `distill` command: teacher traces from a train slice, a `FINAL:` marker split, and an `sft.jsonl` that keeps only traces grading correct against that train slice.

Encoded the contamination rule in the config: `slice.kind` is `train` or `eval`, default `eval`. `distill` refuses an eval slice; `run` marks a train slice `publishable: False`. A teacher trace can no longer silently leak into the frozen eval score.

`recipe --kind train` writes the teacher config. Verified with `python3 -m harness selftest` (37 tests pass) and a CLI chain that produced two SFT rows from a smoke teacher slice.

## 2026-11-30 — remote push

Owner authorized `git push` this turn. Pushed `feat/qwen-loop-harness` to `origin`: `fd6f234..94f77cd`, four commits.

Read back with `git ls-remote origin refs/heads/feat/qwen-loop-harness` — remote tip `94f77cd39d55b542f54bf0b118ca97f797945cb5` matches local HEAD, `git rev-list --left-right --count` reports `0 0`. No PR opened; that stays a separate owner gate.
