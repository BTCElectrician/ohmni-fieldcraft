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

See the [field skills](../../skills/README.md). The entries in `.claude/skills/`
point to those shared instructions.

## Check the setup

1. Ask for a sheet number from the title block on one of the
   [practice prints](../../examples/print-review/Prints/). Compare it with the PDF.
2. Separately, ask the agent to [run the practice load](../../START-HERE.md#check-the-math)
   and open the saved worksheet. Look for 208.33 A and check the inputs.
   The tools need Python 3.12+ and [uv](https://docs.astral.sh/uv/) in the
   checkout. The first run may need internet access.

## From your phone or iPad

Use the app's file picker if it can read the selected drawing. When
relaying a question to your computer, keep it awake and check that the
agent can open the same file there. A file on one device may be unavailable
on the other. See [help getting the prints](connections.md#help-me-get-the-prints).

Check Anthropic's current documentation if these steps change.
