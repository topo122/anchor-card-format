# Vault templates

Copy `AGENTS.md`, `CLAUDE.md` and `.gitignore` into the root of your card vault (the Git repo holding
your `.md` cards), then commit them.

`AGENTS.md` points agents at `SPEC.md` and holds your vault-specific conventions. Cursor, Codex and
most agent tools read it on their own. Claude Code only auto-loads `CLAUDE.md`, whose first line is `@AGENTS.md`, so it picks
up the same page plus a few Claude-specific notes. Neither file repeats the format rules, so
nothing here goes stale when `SPEC.md` changes.

`SPEC.md` at the root of this repository is the only normative source.

**Before committing `CLAUDE.md`, put your vault's real lint command in it.** It ships with a
placeholder path (`<path-to>`); `CLAUDE.md` is the only file that names the command, and `AGENTS.md`, the plugin
skill and the plugin commands all point there for it — so changing it in one place is enough. This
`README.md` is for you, not for the vault: leave it here.

The agent tools named above are other companies' products, named only to say which file each of them
reads. Anchor is an independent format and is not affiliated with, sponsored by, or endorsed by any
of them.
