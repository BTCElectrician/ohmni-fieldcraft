# Claude setup

This page is for whoever sets up Fieldcraft on a computer. Electricians start
with [How to use Fieldcraft](../../START-HERE.md).

## What this app reads

In Claude Code, [CLAUDE.md](../../CLAUDE.md) loads
[AGENTS.md](../../AGENTS.md) and points to the
[agent guide](../../AGENT_GUIDE.md). In another Claude host, point the agent
to the guide if the host has not loaded it.

Ohmni's personality comes from [SOUL.md](../../SOUL.md), which `AGENTS.md`
tells Claude to read. No output style or other setting is needed.

The print review, second opinion, commercial service, transformer and visual skills are in `.claude/skills/`.
The calculators run with Python 3.12+ and [uv](https://docs.astral.sh/uv/).
Ask your agent to check that it can run a calculator. The first run may
need internet access to download supporting software. You can test the
setup with the [four fictional prints](../../examples/print-review/Prints/).

## From your phone or iPad

Use the app's file picker if it can read the selected drawing. When
relaying a question to your computer, keep it awake and check that the
agent can open the same file there. A file on one device may be unavailable
on the other. See [help getting the prints](connections.md#help-me-get-the-prints).

Check Anthropic's current documentation if these steps change.
