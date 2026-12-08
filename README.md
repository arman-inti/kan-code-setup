# kan-code-setup

A Hermes Agent skill that scaffolds **card-tier memory** in any project: three
markdown files, a kanban board, and a codegraph index — one writer, one board,
per project.

Built to replace an Agora swarm (8 agent profiles, heartbeat leader, debate
motions) with something smaller that actually keeps context consistent.

## What it does

Run it inside a project root:

```bash
python3 ~/.hermes/skills/software-development/card-tier-setup/scripts/scaffold.py
```

| Step | Effect |
|---|---|
| files | creates `docs/STATE.md` (what is true now), `docs/CONTEXT.md` (stack, commands, paths), `AGENTS.md` (rules) |
| gitignore | adds `/.codegraph/`, `/.worktrees/`, `/data/shared/` |
| codegraph | `codegraph init -y --local-only`, or `sync` when an index exists |
| kanban | board named after the directory, `--default-workdir <repo>` |
| mnemosyne | opt-in: absolute shared-surface path + shared read |

It never overwrites a file, and exits non-zero when a check fails, so it is safe
to re-run.

## Flags

| Flag | Effect |
|---|---|
| `--dry-run` | print actions, write nothing |
| `--rewrite-agents` | strip Agora-generated sections from `AGENTS.md`, keep `.agora.bak` |
| `--board <slug>` | board slug (default: directory name) |
| `--switch` | also make it the global active board |
| `--no-codegraph`, `--no-kanban` | skip those steps |
| `--mnemosyne` | enable the shared memory surface (global config) |

## Install

Copy:

```bash
mkdir -p ~/.hermes/skills/software-development
cp -r skills/card-tier-setup ~/.hermes/skills/software-development/
```

Or through Hermes:

```bash
hermes skills install arman-inti/kan-code-setup/skills/card-tier-setup
```

Verify: `hermes skills list | grep card-tier-setup`, then `skill_view(name='card-tier-setup')`.

## The model it enforces

- **Pilot** (the session you talk to) is the only writer of `docs/STATE.md`.
- **Hands** (cards, subagents) start cold: the card body carries paths, the
  acceptance test, and the gate — they return a comment, never memory.
- Nothing derivable (`git log`, `search_files`, codegraph) is stored in memory files.
- `STATE.md` is overwritten, never appended; 80-line cap.
- Parallel hands use `hermes -w`; one agent per checkout.
- Several projects = one board each, pinned with `export HERMES_KANBAN_BOARD=<slug>`.

Full contract and traps: [`skills/card-tier-setup/SKILL.md`](skills/card-tier-setup/SKILL.md)
and [`references/memory-layers.md`](skills/card-tier-setup/references/memory-layers.md).

## Requirements

- Hermes Agent with the `kanban` toolset
- `python3` 3.9+
- optional: `codegraph` CLI (skipped cleanly when absent)

## License

MIT © 2026 arman-inti
