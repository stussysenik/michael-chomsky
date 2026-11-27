# Qwen Loop Harness — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Everything ready tonight so tomorrow the owner can connect to a Colab remote and run the agent-driven Qwen inference loop, with progress kept in markdown artifacts and git history.

**Architecture:** Thin `harness/` adapter over the prior-art loop engine; repo docs own process state; Colab is a runtime backend selected later.

**Tech Stack:** Markdown artifacts, git, Python stdlib adapter.

**Spec:** Owner-approved structure for the colab-loop harness build, captured 2026-11-27.

## Global Constraints

- Leave `IDEA.md`, `NOTES.md`, `README.md` untouched.
- One concern per change; minimal diff.
- Commits: `type(scope): three lowercase words`.
- No push without owner yes.
- Binary truth: verify before done claims.

## Review Focus

- Adapter delegates, never reimplements loop logic.
- Every task ends with a verifiable deliverable.

## Tasks

### Task 1: Create `JOURNAL.md`

**Files:**

- Create: `JOURNAL.md`

- [ ] **Step 1: Write first dated entry**

2026-11-27 entry. Owner asked to build everything so tomorrow the colab remote is ready to run.

Structure approved. Leave the three owner notes untouched. Add the five artifacts.

- [ ] **Step 2: Verify**

`test -f JOURNAL.md` exits 0.

- [ ] **Step 3: Commit**

`git add JOURNAL.md && git commit -m "docs(journal): add first entry"`

### Task 2: Create `docs/PLAN.md`

**Files:**

- Create: `docs/PLAN.md`

- [ ] **Step 1: Write plan**

Goal, architecture, tech stack, spec, constraints, review focus, tasks.

- [ ] **Step 2: Verify**

`test -f docs/PLAN.md` exits 0.

- [ ] **Step 3: Commit**

`git add docs/PLAN.md && git commit -m "docs(plan): add harness implementation plan"`

### Task 3: Create `docs/DOCS.md`

**Files:**

- Create: `docs/DOCS.md`

- [ ] **Step 1: Write board**

`## Active` plus `## Tasks`.

- [ ] **Step 2: Verify**

`test -f docs/DOCS.md` exits 0.

- [ ] **Step 3: Commit**

`git add docs/DOCS.md && git commit -m "docs(docs): add task board"`

### Task 4: Create `AGENTS.md`

**Files:**

- Create: `AGENTS.md`

- [ ] **Step 1: Write agent instructions**

Owner, mandate path, layout, commands, colab target state.

- [ ] **Step 2: Verify**

`test -f AGENTS.md` exits 0.

- [ ] **Step 3: Commit**

`git add AGENTS.md && git commit -m "docs(agents): add agent instructions"`

### Task 5: Create `harness/` adapter

**Files:**

- Create: `harness/backend.py`
- Create: `harness/hyperloom.py`
- Create: `harness/__init__.py`

- [ ] **Step 1: Write adapter**

`LoopEngine` protocol, `HyperloomEngine` thin adapter, exports.

- [ ] **Step 2: Verify**

`python3 -c "import harness"` exits 0.

- [ ] **Step 3: Commit**

`git add harness && git commit -m "feat(harness): add thin loop adapter"`
