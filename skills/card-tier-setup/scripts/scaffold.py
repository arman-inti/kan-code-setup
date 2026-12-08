#!/usr/bin/env python3
"""Scaffold pilot+hands project memory. Idempotent; never overwrites files."""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

AGENTS_PROTOCOL = """
## Memory protocol (pilot + hands)

Read `docs/STATE.md` before any task. Memory lives in files, not in a swarm:

- `docs/STATE.md` — what is true now. The pilot (the session the user talks to)
  is its only writer. Hands never edit it; they return a card comment and exit.
- `docs/CONTEXT.md` — the stable map: stack, commands, paths, invariants.
- Kanban card — facts about one task. Body carries paths, the exact acceptance
  test, and the gate it closes. A hand starts cold; the body must stand alone.

Rules:

- Overwrite `docs/STATE.md`, never append. Cap it at 80 lines. Delete stale lines.
- Never store what `git log`, `search_files`, or codegraph already answers.
- One agent per checkout. Parallel hands use `hermes -w` (isolated worktree).
- Code structure: `codegraph node <symbol>` (CLI) or `codegraph_explore` (pilot).
- Durable decisions and corrections: `mnemosyne_shared_remember` from the pilot
  only, with `metadata={"project": "<slug>"}`.

## Verify before done

Run the exact test command from `docs/CONTEXT.md` and paste its output into the
card comment. No card closes on a claim without output.
"""

STATE_TEMPLATE = """# State

Overwrite this file. Do not append. Cap: 80 lines.

## Works

## In flight

| card | owner | files |
|---|---|---|

## Next 3

1.
2.
3.

## Broken / known

## Decisions

| date | decision | why |
|---|---|---|
"""

CONTEXT_TEMPLATE = """# Context

Stable facts. Read on demand, not every turn. Fill every TODO from the repo.

## Stack

TODO

## Commands

```bash
# setup
TODO
# test
TODO
# lint
dev-verify: TODO
```

## Paths

| what | where |
|---|---|
| app | TODO |
| tests | TODO |
| migrations | TODO |
| docs | docs/ |

## Invariants

- TODO: the rules a diff must not break (auth boundary, migration policy, ports).

## Docs

- `docs/STATE.md` — current state, pilot-owned
- `README.md`, `CONTRIBUTING.md` — setup and conventions
"""

GITIGNORE_LINES = ["/.codegraph/", "/.worktrees/", "/data/shared/"]
AGORA_MARKERS = ("Last heartbeat", "Active Discussions", "Motion")
AGORA_SECTIONS = {"team members", "active discussions", "kanban summary", "workflow", "stop condition"}


def strip_agora(text: str) -> tuple[str, list[str]]:
    """Drop whole level-2 sections that only Agora generates. Returns (text, removed)."""
    out: list[str] = []
    removed: list[str] = []
    skipping = False
    for line in text.splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            skipping = title.lower() in AGORA_SECTIONS
            if skipping:
                removed.append(title)
                continue
        if skipping:
            continue
        if line.strip().startswith(("**Heartbeat Member:**", "**Last heartbeat:**")):
            continue
        out.append(line)
    return "\n".join(out).rstrip() + "\n", removed

checks: list[tuple[str, bool, str]] = []


def run(cmd: list[str], dry: bool, cwd: Path) -> tuple[int, str]:
    if dry:
        print("  [dry] " + " ".join(cmd))
        return 0, ""
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    return p.returncode, out


def write_if_missing(path: Path, body: str, dry: bool) -> bool:
    if path.exists():
        return False
    print(f"  + {path}")
    if not dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
    return True


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "project"


def repo_root(cwd: Path) -> Path:
    p = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True, text=True
    )
    return Path(p.stdout.strip()) if p.returncode == 0 else cwd


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--board", help="kanban board slug (default: directory name)")
    ap.add_argument(
        "--rewrite-agents",
        action="store_true",
        help="strip Agora-generated sections from AGENTS.md (keeps a .bak copy)",
    )
    ap.add_argument("--switch", action="store_true", help="make this board the global active one")
    ap.add_argument("--dry-run", action="store_true", help="print actions only")
    ap.add_argument("--no-codegraph", action="store_true")
    ap.add_argument("--no-kanban", action="store_true")
    ap.add_argument(
        "--mnemosyne",
        action="store_true",
        help="set global shared-surface config (affects every profile)",
    )
    a = ap.parse_args()

    root = repo_root(Path.cwd())
    if root == Path.cwd() and not (root / ".git").exists():
        print("! not a git repo — worktree isolation unavailable, continuing")
    slug = a.board or slugify(root.name)
    print(f"project: {root}\nboard:   {slug}")

    print("files")
    write_if_missing(root / "docs" / "STATE.md", STATE_TEMPLATE, a.dry_run)
    write_if_missing(root / "docs" / "CONTEXT.md", CONTEXT_TEMPLATE, a.dry_run)
    agents = root / "AGENTS.md"
    if agents.exists():
        text = agents.read_text()
        if a.rewrite_agents and any(m in text for m in AGORA_MARKERS):
            cleaned, removed = strip_agora(text)
            backup = agents.with_name(agents.name + ".agora.bak")
            if not a.dry_run:
                backup.write_text(text)
                agents.write_text(cleaned)
            text = cleaned
            print(f"  ~ {agents}: stripped Agora sections: {', '.join(removed) or 'lines only'}")
            print(f"    backup: {backup}")
        if "Memory protocol (pilot + hands)" not in text:
            print(f"  ~ {agents}: appending memory protocol")
            if not a.dry_run:
                agents.write_text(text.rstrip() + "\n" + AGENTS_PROTOCOL)
        else:
            print(f"  = {agents}: protocol present")
        if "Last heartbeat" in text or "Active Discussions" in text:
            print("  ! AGENTS.md looks Agora-generated — rewrite by hand, see post-run steps")
    else:
        name = root.name
        write_if_missing(
            agents,
            f"# {name}\n\nProject instructions for every agent working in this repo.\n"
            + AGENTS_PROTOCOL,
            a.dry_run,
        )

    print("gitignore")
    gi = root / ".gitignore"
    existing = gi.read_text() if gi.exists() else ""
    missing = [line for line in GITIGNORE_LINES if line not in existing]
    if missing:
        print("  + " + ", ".join(missing))
        if not a.dry_run:
            gi.write_text(existing.rstrip("\n") + "\n" + "\n".join(missing) + "\n" if existing else "\n".join(missing) + "\n")
    else:
        print("  = present")

    if a.no_codegraph:
        checks.append(("codegraph", True, "skipped"))
    elif not shutil.which("codegraph"):
        checks.append(("codegraph", False, "binary not found"))
    else:
        indexed = (root / ".codegraph" / "codegraph.db").exists()
        cmd = ["codegraph", "sync" if indexed else "init", "-y", "--local-only"] + ([] if indexed else [str(root)])
        rc, out = run(cmd, a.dry_run, root)
        checks.append(("codegraph", rc == 0, out.splitlines()[-1] if out else "ok"))

    if a.no_kanban:
        checks.append(("kanban", True, "skipped"))
    elif not shutil.which("hermes"):
        checks.append(("kanban", False, "hermes binary not found"))
    else:
        run(["hermes", "kanban", "init"], a.dry_run, root)
        create = ["hermes", "kanban", "boards", "create", slug,
                  "--default-workdir", str(root)]
        if a.switch:
            create.append("--switch")
        rc, out = run(create, a.dry_run, root)
        existed = "exist" in out.lower()
        checks.append(("kanban", rc == 0 or existed,
                       "exists" if existed else (out.splitlines()[-1] if out else "created")))
        if not a.switch:
            print(f"  hint: export HERMES_KANBAN_BOARD={slug}   # pin this project's board")

    if a.mnemosyne:
        db = Path.home() / ".hermes" / "data" / "shared" / "mnemosyne.db"
        print("mnemosyne (global config)")
        for key, val in (
            ("memory.mnemosyne.shared_surface_path", str(db)),
            ("memory.mnemosyne.shared_surface_read", "true"),
        ):
            rc, out = run(["hermes", "config", "set", key, val], a.dry_run, root)
            checks.append((f"mnemosyne {key.rsplit('.', 1)[-1]}", rc == 0, out.splitlines()[-1] if out else val))
    else:
        print("mnemosyne: skipped (pass --mnemosyne to enable shared surface)")

    print("verify")
    for path in ("AGENTS.md", "docs/STATE.md", "docs/CONTEXT.md"):
        ok = (root / path).exists() or a.dry_run
        checks.append((path, ok, "present" if ok else "missing"))
    if agents.exists():
        stale = any(m in agents.read_text() for m in AGORA_MARKERS)
        preview = a.dry_run and a.rewrite_agents
        checks.append(
            ("AGENTS.md agora-clean", not stale or preview,
             "would strip with --rewrite-agents" if stale and preview
             else "rewrite it: Agora leftovers present" if stale else "clean")
        )

    failed = [n for n, ok, _ in checks if not ok]
    for name, ok, detail in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print("\n" + ("FAIL: " + ", ".join(failed) if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
