# Install

## Requirements

- Hermes Agent with the `kanban` toolset (any modern version).
- `python3` (3.9+) for the scaffold script.
- Optional: `codegraph` CLI — the script skips it cleanly when missing.

## Copy install (works offline)

```bash
mkdir -p ~/.hermes/skills/software-development
cp -r card-tier-setup ~/.hermes/skills/software-development/
```

Per-profile install: replace `~/.hermes` with `~/.hermes/profiles/<name>`.

## Git install

```bash
hermes skills install arman-inti/kan-code-setup/skills/card-tier-setup
```

Copy installs from the repo's `skills/` subtree, never the repo root.

## Verify

```bash
hermes skills list | grep card-tier-setup     # source: local, enabled
```

Then in a new session: `skill_view(name='card-tier-setup')`.

## Use

```bash
cd /path/to/project
python3 ~/.hermes/skills/software-development/card-tier-setup/scripts/scaffold.py --dry-run
python3 ~/.hermes/skills/software-development/card-tier-setup/scripts/scaffold.py
```

Existing Agora project: add `--rewrite-agents` (keeps `AGENTS.md.agora.bak`).
New project: `git init` first; the script warns when there is no repo.
Multiple projects: one board per repo, then `export HERMES_KANBAN_BOARD=<slug>`.

## Uninstall

```bash
rm -rf ~/.hermes/skills/software-development/card-tier-setup
```
