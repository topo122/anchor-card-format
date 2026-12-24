# Anchor Card Format

Markdown flashcards: one card is one Markdown file in a Git repository you own. AI agents and people
write the cards; the Anchor apps (iOS, Android, macOS) only read them and append a review log next to
them. Nothing is locked inside an app, so there is nothing to export.

```markdown
---
id: stat-sd-reading
deck: Statistics/Basics
---

# What standard deviation tells you

Two datasets have the same mean. Which single number says which one is more spread out?

<!-- back -->

**Definition** [[stat-sd-def]]

It has the same unit as the data.
```

## Start studying

You need a GitHub account, a coding agent such as Claude Code or Codex (or your own editor), and one
of the apps: [iPhone / iPad / Mac](https://apps.apple.com/app/id6836814239) or
[Android](https://play.google.com/store/apps/details?id=com.zenarticle.anchor).

**The short way.** Paste this to your agent. It asks what you want to learn, then does the rest:

```
Read https://www.ura-logi.com/anchor/start.txt and walk me through getting started with Anchor, step by step.
```

**By hand.** You need Git, Node.js 20+ and the [GitHub CLI](https://cli.github.com) (run `gh auth login`
once). This starts from the ready-made statistics cards in [`decks/`](decks/) (in Japanese); put your own
cards there instead if you have some.

```bash
git clone https://github.com/topo122/anchor-card-format
mkdir anchor-cards && cd anchor-cards && git init -b main
cp ../anchor-card-format/templates/{AGENTS.md,CLAUDE.md,.gitignore} .
sed -i.bak 's|<path-to>|..|' CLAUDE.md && rm CLAUDE.md.bak
cp -R ../anchor-card-format/decks/statistics .
node ../anchor-card-format/lint/anchor-lint.mjs .
git add -A && git commit -m "First cards"
gh repo create anchor-cards --private --source . --push
```

The lint line should report 77 files (`77 ファイル`) and `error 0`. The `sed` line writes the linter's path
into `CLAUDE.md`, so your agent can run it later.

Then, in the app: connect GitHub, enter the code in the browser, let Anchor see this one repository,
pick it, and sync. The decks appear and you can start.

**When a card is wrong**, copy its ID in the app and give it to your agent (or let a waiting session
[fix it as you review](#plugin-for-claude-code-optional)). The agent edits that file and
opens a pull request; you read the fixed card in the app's **Changes** tab, then merge.

The apps are free to use, with 5 new cards a day; reviews are never limited. Anchor Pro (a one-time
purchase) removes that limit, adds the **Request a fix** button used by the plugin below, and, on iPhone,
iPad and Mac, adds tools that hand your weak cards to your agent. Details: [documentation](https://www.ura-logi.com/en/works/anchor/docs/)
([日本語](https://www.ura-logi.com/works/anchor/docs/)).

## The rules live in one place

**[`SPEC.md`](SPEC.md) is the only document that states the format.** Everything else in this
repository — this README, `llms.txt`, the templates, the plugin — points to it and adds no rules.
If you find a rule written anywhere else, that copy is a bug.

## Lint

Node.js 20 or newer, no install:

```console
$ node lint/anchor-lint.mjs path/to/your/vault
```

Exit `1` if any card has an error. `lint/anchor-lint.mjs` is **generated** from the apps' own parser
and lint (so the linter can never read a card differently from the apps); do not edit it by hand.
Messages are currently in Japanese.

## Statutes (Japanese law, optional)

A law vault can carry statute text in `data/statutes/`; the apps then show the article behind a number
like `95条1項` when you hover or tap it (SPEC §14). Build the files from e-Gov with Python 3, no install:

```console
$ python3 tools/fetch_statutes.py --out path/to/your/vault/data/statutes 民法 刑法 憲法
```

`tools/fetch_statutes.py` is copied from the apps' repository; do not edit it here.

## Plugin for Claude Code (optional)

```
/plugin marketplace add topo122/anchor-card-format
/plugin install anchor@anchor-format
```

Adds the `anchor-cards` skill (the writing procedure), `/anchor:new-card`, `/anchor:fix-card`, and a
hook that lints a card right after it is written.

**Fix cards while you review.** Open Claude Code in your card repository and run `/anchor:fix`. When you
tap **Request a fix** (直してほしい) on a card in the app, that session gets the request within seconds,
edits the card, and opens a pull request; the app tells you when it is done. Nothing is merged for you.

- Needs Python 3, the [GitHub CLI](https://cli.github.com) signed in (`gh auth login`), and app version
  1.14.0 (iPhone / iPad), 0.10.0 (Android) or 1.3.0 (Mac) or later. The button is part of Anchor Pro.
- Requests travel through a separate branch, `anchor-requests`, of your own repository; the cards' branch
  is not touched. If the repository is public, the notes you type are public too.
- One session per repository: a session started later on the same computer takes over.

`/anchor:now` (Mac) follows the card on screen and writes a one-page summary of it. Turn on the agent
link in the app's settings first.

Without the plugin, copy [`templates/`](templates/) into your vault root: `AGENTS.md` tells any agent
to read `SPEC.md` before writing.

## Repository

| Path | What |
|---|---|
| [`SPEC.md`](SPEC.md) | The specification. Single source of truth. |
| [`llms.txt`](llms.txt) | Index for AI readers (links only). |
| [`lint/`](lint/) | Reference linter (generated). |
| [`tools/`](tools/) | `fetch_statutes.py`: builds statute files from e-Gov (copied). |
| [`templates/`](templates/) | `AGENTS.md`, `CLAUDE.md`, `.gitignore` for a vault root. |
| [`examples/`](examples/) | Lint-clean cards in four subjects, and a statute file for the law cards. They show the format. |
| [`decks/`](decks/) | Ready-made cards to study, in Japanese: 245 English words and 77 statistics cards. Copy a folder into your vault. |
| [`skills/`](skills/), [`commands/`](commands/), [`hooks/`](hooks/), [`scripts/`](scripts/) | The Claude Code plugin. |

## License

`SPEC.md` and `llms.txt`: CC BY 4.0 ([`LICENSE-SPEC`](LICENSE-SPEC)). Everything else: MIT ([`LICENSE`](LICENSE)).
