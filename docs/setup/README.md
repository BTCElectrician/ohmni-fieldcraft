# Optional setup — capability-first

This is a reference for the agent or person helping with setup. Electricians
start with [How to use Fieldcraft](../../START-HERE.md). Handle available file
and tool setup on their behalf within existing authorization, explain any
required permission or installation, and give one concrete next step when
blocked. Do not make users learn this terminology before their first task.

Every plain-file workflow in [START-HERE](../../START-HERE.md) works with no
account setup, no API key, and no installed CLI. This page covers only the
*optional* capabilities a workflow can use when you want them, and what each
one actually needs.

## The setup in one paragraph

The agent (Claude Code, Codex, or Google Antigravity) runs on a computer
with this folder open. Job files live in their own folder, usually in Google Drive or
the company's file storage, connected to the agent. The phone is for quick
questions, dropping photos into the job's Drive folder, and continuing a
computer session remotely while the computer is on. The electrician's
`my-shop.md` sits at the top of their headquarters folder, next to one
`Inbox/` for everything they drop and a `Jobs/` folder with one folder per job.

## Recommend one way per capability

| Capability | Default recommendation | Honest fallback |
| --- | --- | --- |
| Local files / photo understanding | Your AI host's built-in file and image tools | Supply the file directly in chat; Fieldcraft never claims a file was read when it was not. |
| Documents / spreadsheets | Your host's built-in document tools; for Claude Code, the optional official `document-skills` install (see Anthropic's [skills repository](https://github.com/anthropics/skills)) | Markdown/CSV, as delivered in this release, |
| Email / project files | Gmail + Google Drive for a Google-based user; the equivalent Microsoft connectors for an Outlook/SharePoint user | Paste or supply the relevant content directly; Fieldcraft drafts locally |
| Calendar | Only add it for an actual meeting-preparation workflow | Keep an action list instead of inventing a schedule |
| Image generation | Optional, for clearly labeled illustrations only | Use real source excerpts and structured diagrams instead |

Selection order when more than one option could work: your host's built-in
capability, then an already-approved connector, then the installed local
`fieldcraft` CLI, then — only for a demonstrated gap — a small new adapter.
Never install a second filesystem connector when your host already has
authorized local file access.

## CLI, MCP, connector, and plugin — one table

| Term | What it is | What it is not |
| --- | --- | --- |
| **Skill** | A small entry point to the canonical workflow files in `workflows/`; transformer and visual discovery entries are provided | Not a copy of the logic or proof of native-host acceptance; broader starter-kit bindings remain deferred |
| **CLI** (`fieldcraft`) | Runs Fieldcraft's checked calculators (units, concrete, transformer and power, conduit/box fill, rolling offsets) | Not required for any plain-file workflow |
| **Connector** | Approved external access (Gmail, Drive, and equivalents) your host manages | Not a Fieldcraft-hosted service; Fieldcraft never stores your credentials |
| **MCP** | An interface a host uses to expose tools/data | Not automatically a cloud requirement or an extra subscription |
| **Plugin** | A packaging format for bundling capabilities | Not a second copy of workflow content — see each host's page for its actual packaging rules |

## Host pages

- [Claude Code](claude-code.md)
- [Codex](codex.md)
- [Google Antigravity setup](../../START-HERE.md#setup-help-by-app)
- [Connections (Gmail/Drive and equivalents)](connections.md) — see also
  [prepare-from-email.md](../../workflows/prepare-from-email.md)

## Truthful capability status

Any capability this project reports uses one of four labels, for the
observed session only: `ready`, `available_but_unverified`,
`needs_connection`, or `unsupported_here`. These are not a persistent
discovery service, and producing this checklist never reads credentials.
Installing, authenticating, or changing settings always needs your approval
first.

## Visual pilot readiness

The conduit, box, and rolling-offset lessons generate SVG and printable
Markdown with the existing Fieldcraft Python installation. The rolling-offset
packet can also include a self-contained HTML file that rotates among eight
precomputed views in a browser. That file has no external packages, network
requests, telemetry, media download, or separate calculation engine. If a
browser cannot open local files, show the static SVG plan/elevation instead.
No graphics runtime or machine scan is needed, and this pilot does not install
Manim or Three.js.

If a later personalized video or graphics capability is requested, first
ask permission for a *scoped* readiness check. Explain the exact proposed
package set and destination, then inspect only OS/runtime compatibility,
available memory, free space at that destination, and relevant browser or
graphics support. Do not scan personal files. State download, installed,
temporary and cache footprints from the chosen pinned build; mark any
unknown size as unknown. Use an isolated optional environment only after
installation authorization, then try a small bounded render and offer the
static sheet if it fails. These later steps are not executed by the pilot.

## Transformer skill pilot

The canonical [skill](../../skills/fieldcraft-transformer/SKILL.md) routes to
one shared workflow and Python implementation. This repository includes thin
`.agents/skills/fieldcraft-transformer/SKILL.md` and
`.claude/skills/fieldcraft-transformer/SKILL.md` discovery entries. Their
locations follow the official [Codex](https://learn.chatgpt.com/docs/build-skills)
and [Claude Code](https://code.claude.com/docs/en/skills) documentation checked
2026-09-22. Claude Code discovered the transformer and visual skills in a
cloud session on 2026-10-13. The local Codex app server listed all three
repository skills on 2026-11-30. Running the first job workflow through a
fresh session remains a separate check.

Start the host in this checkout to evaluate repository discovery. For a private
job elsewhere, explicitly ask the agent to read the canonical skill by its
absolute path and grant access to that checkout as needed. Do not copy a thin
entry alone into another location: its relative links need this repository.
Other file-capable hosts can follow the canonical workflow directly when they
can execute Python.
