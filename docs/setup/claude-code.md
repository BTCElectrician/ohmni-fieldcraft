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

The commercial service, transformer and visual skills are in `.claude/skills/`.
The calculators run with Python 3.12+ and [uv](https://docs.astral.sh/uv/).
Ask your agent to check whether it can run the calculator.

## From your phone

Heavy work happens on the computer. From the phone, use the Claude app to ask
quick questions or to continue a session that runs on the computer: start
`claude remote-control` in the Fieldcraft folder (or use the Claude Desktop
app) and the session shows up in the Claude app. The computer has to stay on
and awake for that. A cloud session starts from a fresh copy each time, so job
files belong in Drive, not in the session.

Check Anthropic's current documentation if these steps change.
