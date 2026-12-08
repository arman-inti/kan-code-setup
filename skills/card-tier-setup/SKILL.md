---
name: card-tier-setup
description: "Set up card-tier memory: STATE.md, codegraph, kanban board."
category: software-development
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [memory, kanban, codegraph, multi-agent, scaffolding]
    related_skills: [hermes-agent, codegraph-mcp-hermes]
---

# Card-Tier Setup

## When to Use

Use when the user wants the pilot + hands memory setup in a project, or wants to
replace an Agora swarm with files + a kanban board. Run inside the project root.
Idempotent — safe to re-run.

## Run

```bash
python3 <skill_dir>/scripts/scaffold.py        # add --mnemosyne for shared memory
```

It prints `PASS`/`FAIL` and exits non-zero on failure. It never overwrites an
existing file: missing files are created, existing ones left alone (AGENTS.md
gets one appended section if absent).

New project: run `git init` first — without a repo the script continues but
warns that worktree isolation is unavailable.
Existing project: the last check is `AGENTS.md agora-clean`. It FAILs while the
file still holds Agora leftovers, because the run is not finished until its
rules are the only rules.

## What it does

| Step | Effect |
|---|---|
| files | creates `docs/STATE.md`, `docs/CONTEXT.md`, `AGENTS.md` if absent; appends the memory protocol to an existing `AGENTS.md` |
| gitignore | adds `/.codegraph/`, `/.worktrees/`, `/data/shared/` |
| codegraph | `codegraph init -y --local-only`, or `codegraph sync` when indexed |
| kanban | `hermes kanban init`, then a board named after the directory with `--default-workdir <root>`; `--switch` also makes it the global active board |
| mnemosyne | only with `--mnemosyne`: absolute `shared_surface_path` + `shared_surface_read true` (global config — say so to the user) |

Flags: `--dry-run` (print only), `--no-codegraph`, `--no-kanban`, `--board <slug>`, `--switch`,
`--rewrite-agents` (strip Agora sections, keep `AGENTS.md.agora.bak`).
By default the board is created but NOT switched: the global active board is a
single pointer, so parallel projects must pin theirs with
`export HERMES_KANBAN_BOARD=<slug>` (the script prints the line).

## After it runs — do these, in order

1. Fill every `TODO` in `docs/CONTEXT.md` from the repo itself (README,
   `composer.json`/`package.json`, compose file). Real commands only — if you
   did not read it, do not write it.
2. Fill `docs/STATE.md` from `git log --oneline -15` and the open work. Cap it
   at 80 lines.
3. If `AGENTS.md` existed, the `AGENTS.md agora-clean` check FAILs until its
   Agora sections are gone. Re-run with `--rewrite-agents` to strip
   `Stop Condition`, `Team Members`, `Active Discussions`, `Kanban Summary`,
   `Workflow` and the heartbeat lines; review the `.agora.bak` copy. Then add
   the missing blocks (`Commands`, `Invariants`, `Boundaries`) from the repo —
   the stripped file keeps only the header, the description and the protocol.
4. Create the first 3 cards:

```bash
hermes kanban create "<title>" --body-file - <<'EOF'
files: <paths>
test: <exact command>
closes: <gate or goal>
EOF
```

5. Report: files written, board slug, codegraph node/edge count, cards created.

## Memory contract the scaffold enforces

- Pilot is the only writer of `docs/STATE.md`. Hands return a card comment.
- A card body carries paths, the acceptance test, and the gate — hands start cold.
- Nothing derivable (`git log`, `search_files`, codegraph) is stored in memory files.
- `STATE.md` is overwritten, never appended; 80-line cap.
- Parallel hands need `hermes -w`; one agent per checkout.

## Multiple projects, one board each

Boards are the isolation unit: each has its own DB
(`~/.hermes/kanban/boards/<slug>/kanban.db`) and workspaces dir, and the gateway
dispatcher ticks **every** live board each pass. One board per repo is the
supported way to run several projects at once.

- Pin the board per shell, never rely on the `current` pointer:
  `export HERMES_KANBAN_BOARD=<slug>`. `boards switch` writes one global value,
  so a later CLI call without `--board` silently acts on another project.
- `boards create <slug> --default-workdir <repo>` is what routes cards into the
  right checkout. The scaffold deliberately does not switch by default.
- `kanban.max_in_progress` and `max_in_progress_per_profile` are global config
  enforced per board per tick — effective parallelism is cap x board count. Set
  the cap deliberately before running many projects.
- `kanban.default_assignee` and `orchestrator_profile` are global too; pass
  `--assignee` per card when projects use different workers.
- Task ids are per board — always pass `--board` in scripts.

## Profile budget

Card tier needs the pilot profile plus **one** worker profile, nothing more: a
second process on the same `HERMES_HOME` compounds memory writes, so the worker
must be its own profile, and every extra profile duplicates `lsp/` (~250 MB),
`skills/` (~77 MB), `plugins/` (~22 MB) and `cache/`. Prune unused role profiles
before scaling out, and reassign their cards first
(`hermes kanban assign <id> <profile>`).

## Troubleshooting

- `FAIL codegraph` on a huge repo: it indexes in the background; check
  `codegraph status` again before treating it as broken.
- `FAIL kanban`: board slug must be kebab-case; pass `--board` explicitly.
  Re-running on an archived board resurrects it as an **empty** board (the old
  tasks stay under `~/.hermes/kanban/boards/_archived/`).
- `AGENTS.md` warns about `Last heartbeat`: the file is Agora-generated. Rewrite
  it by hand from README + CONTRIBUTING; the appended protocol section is only
  a wrapper.
- Mnemosyne entries are cross-project by design — every
  `mnemosyne_shared_remember` must carry `metadata={"project":"<slug>"}`.

## References

- `references/memory-layers.md` — mnemosyne shared surface and codegraph: exact
  config keys, the relative-path and session-scope traps, what belongs in each
  layer.
