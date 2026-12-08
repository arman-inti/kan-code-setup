# Memory layers

The three stores this scaffold wires up, and the traps found by inspection.

## Mnemosyne (cross-agent memory)

Provider config keys (`~/.hermes/config.yaml`, section `memory.mnemosyne`):

| Key | Note |
|---|---|
| `provider: mnemosyne` | `memory.provider` selects it |
| `profile_isolation: true` | private bank per profile — NOT shared |
| `shared_surface_path` | SQLite path for the shared bank |
| `shared_surface_read` | when true, `mnemosyne_recall` merges shared results, tagged `bank: surface` |
| `default_scope: session` | plain `remember` dies at session end |
| `sync_roles: ['user']` | auto-capture is user-turn only |
| `skip_contexts` | `subagent`, `cron`, `background`, `skill_loop` never init |

Cross-agent tools (all are explicit, none automatic):

```
mnemosyne_shared_remember(content, kind, importance, metadata)
  kind ∈ meta | preference | correction | identity
  raw conversation ("[USER]…") is rejected
mnemosyne_shared_recall(query)
mnemosyne_shared_stats()
mnemosyne_shared_forget(memory_id)
```

Traps:

- `shared_surface_path` is only `expanduser`'d, never made absolute. A relative
  value resolves against the process cwd, so the pilot at the repo root and a
  worker in `.worktrees/x` open two different DBs. Always set an absolute path.
- `shared_surface_read: false` (default) makes shared entries invisible to
  recall. Turning it on merges them into every profile's recall — cross-project
  noise included.
- Recall offers no metadata filter. The `project` tag is provenance for a human
  reader, not isolation. Prefix the query with the project name.
- Subagents and cron never init mnemosyne, so hands cannot write memory even if
  asked. That is desirable: memory has one writer, the pilot.

## CodeGraph (structure, derived)

| Item | Value |
|---|---|
| index | `.codegraph/codegraph.db`, gitignored by `--local-only` |
| pilot query | `codegraph_explore` MCP tool, or CLI `codegraph context "<task>"` |
| single symbol | `codegraph node <symbol>` — source + caller/callee trail |
| refresh | `codegraph sync` after merges; `codegraph index` for a rebuild |
| status | `codegraph status` — files, nodes, edges, DB size |

Traps:

- `.codegraph/` sits outside git, so a `hermes -w` worktree starts without an
  index. Do not index per worktree (tens of MB each). The pilot queries, and the
  card body carries `file:line` anchors; hands read files directly.
- Stale index sends hands to dead lines. `sync` belongs in the post-merge step.
- Symbol facts are derived: never copy them into `STATE.md` or mnemosyne.

## Ownership

| Store | Writer | Lifetime |
|---|---|---|
| `docs/STATE.md` | pilot only | overwritten per card, 80-line cap |
| mnemosyne shared | pilot only, after a gate closes | until forgotten |
| `.codegraph/` | `codegraph sync` | rebuildable anytime |
| kanban card | pilot creates, hand closes | archived on done |
