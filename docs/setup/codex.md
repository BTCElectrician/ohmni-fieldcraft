# Codex setup

This page is for whoever sets up Fieldcraft on a computer. Electricians start
with [How to use Fieldcraft](../../START-HERE.md).

## What this app reads

Codex reads [AGENTS.md](../../AGENTS.md) when you open the
Fieldcraft folder. It points to the [agent guide](../../AGENT_GUIDE.md).

Ohmni's personality comes from [SOUL.md](../../SOUL.md), which `AGENTS.md`
tells Codex to read. Keep your usual settings.
If you opened a parent folder by mistake, open the folder containing
these instructions and ask the agent to read them.

The print review, second opinion, commercial service, transformer and visual skills are in `.agents/skills/`.
The calculators run with Python 3.12+ and [uv](https://docs.astral.sh/uv/).
Ask your agent to check that it can run a calculator. The first run may
need internet access to download supporting software. You can test the
setup with the [four fictional prints](../../examples/print-review/Prints/).

## From your phone or iPad

Use the app's file picker if it can read the selected drawing. When
relaying a question to your computer, keep it awake and check that the
agent can open the same file there. A file on one device may be unavailable
on the other. See [help getting the prints](connections.md#help-me-get-the-prints).

Check OpenAI's current Codex documentation if these steps change.
