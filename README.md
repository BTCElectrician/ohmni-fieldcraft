![Ohmni Fieldcraft — By the trade. For the trade. Three electricians review drawings beside a laptop and an owl assistant.](docs/assets/ohmni-fieldcraft-hero.png)

# Ohmni Fieldcraft

[![check](https://github.com/BTCElectrician/ohmni-fieldcraft/actions/workflows/check.yml/badge.svg)](https://github.com/BTCElectrician/ohmni-fieldcraft/actions/workflows/check.yml)
[![Code: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-blue.svg)](LICENSE)
[![Content: CC BY 4.0](https://img.shields.io/badge/content-CC%20BY%204.0-lightgrey.svg)](licenses/CC-BY-4.0.txt)

**A second foreman for commercial electricians, built from field work and
running inside the AI app you already use.**

Open this folder in Claude Code, Codex or Google Antigravity and talk through
the job. Your agent becomes **Ohmni**, an owl who knows the work
([meet Ohmni](SOUL.md)). It keeps the punch list while you walk, sorts the
drawings, drafts the daily report and runs the electrical math with the code
tables built in.

```text
Download:  GitHub → Code → Download ZIP, then unzip it
Open:      the Fieldcraft folder in Claude Code, Codex or Antigravity
Say:       "Help me get ready for tomorrow's coordination meeting."
```

## The problem

A foreman's day is half paperwork: punch lists, daily reports, drawing logs,
delivery tickets, a feeder to size before the 7 a.m. meeting. General-purpose
AI can help, but it doesn't know how a job runs, it guesses at code values,
and it won't tell you which numbers it made up.

## What Fieldcraft adds

| You get | What that means on the job |
| --- | --- |
| Job workflows | Punch walks, daily reports, job takeovers, drawing revisions and delivery checks, each with a set way of working |
| A calculator with its own code tables | 2023 NEC tables (2017 where the job's city is still on 2017), the City of Chicago's changes and DuPage County towns' codes. It asks you only for job facts. |
| Results that say what they rest on | Every result names the code edition, the tables used and anything still unchecked, at the top |
| Your shop's way of doing things | Your forms, folder names and the work you usually install, saved once in [my-shop.md](templates/my-shop.md) |

## What you can say

| Say this | You get back |
| --- | --- |
| "I'm walking the second floor. Keep a punch list while I talk." | A list by location, with missing details flagged |
| "Let's do my daily report. Here's what happened today." | A report drafted from your account |
| "New drawings came in. What changed?" | An updated drawing log, old sheets set aside, the changes in plain words |
| "Here's the delivery ticket. Compare it with what we requested." | What arrived, what's short and what's unclear |
| "I'm taking over this job. Help me figure out where we stand." | A handoff brief from the notes and documents you give it |
| "The feeder route is 140 feet longer. How does voltage drop change?" | A side-by-side study once you confirm load, route and conductor |
| "What does the spec say about MC cable in the offices?" | The answer, with the section, page and revision it came from |

[Start Here](START-HERE.md) has the full list and a sample conversation.

## Look around first

Everything below is a made-up job, so click freely.

- [A punch list from a walk](examples/warehouse/punch-list.csv) (GitHub shows it as a table)
- [A daily report](examples/warehouse/daily-report.md)
- [A transformer study sheet](modules/transformers/EXN75T3H.svg)
- [The shop setup form](templates/my-shop.md) your agent fills in with you
- [The whole fictional job](examples/warehouse/)

## The calculators

You talk; the agent collects the job facts, confirms them with you, runs the
calculator and explains the answer. You never type a command.

| Area | Calculators |
| --- | --- |
| Services and feeders | commercial service study, existing load plus new load (from a printed load study), load study (from meter data), one-line study, panel schedule loads, continuous load |
| Wire and raceway | voltage drop, wire derating, conduit fill, box fill, pull box, pulling tension, parallel racks, trapeze weight |
| Equipment | transformer, motor circuit, motor feeder, air conditioning and refrigeration (HVAC) equipment, fault current, grounding, power, power factor and harmonics |
| Layout and bending | lighting layout, offset bends |
| Arc flash | gathers the data an engineer needs for a study; it does not calculate incident energy or PPE |

Try one: *"Walk me through Fieldcraft's sample transformer calculation. Ask
me the questions like we're on a job, run the calculator, and explain the
result."*

## How it works

```text
 You (voice or typing)
        │
        ▼
 Your AI app ── reads ──▶ Fieldcraft: instructions, workflows, templates
        │
        ├── runs ──▶ calculator (code tables built in, runs on your computer)
        │
        ▼
 Your job folder (stays on your computer, or your own Drive)
```

Fieldcraft is files and a small local calculator. It has no server and no
account, and it sends nothing anywhere. Voice, photos, file access and
connections to Drive or email come from your AI app.

## Before you use it on a job

- **Code:** the calculators run the 2023 NEC tables by default, and the 2017
  tables only where the job's city is still on 2017 (the City of Chicago;
  Naperville for plans submitted before April 1, 2026; Glen Ellyn and Itasca).
  They also carry Chicago's and the DuPage County towns' local changes. Every
  NEC table was compared value by value with the printed 2017 code and again
  with the printed 2023 code (2026-12-10). Every worksheet says which edition
  it used and why. A job under another edition, such as a town on 2020, or a
  job whose edition is not settled yet, is worked on both the 2017 and the
  2023 tables; the stricter result is shown, and the code check holds until
  you confirm the edition.
- **Check it like any tool:** every result shows its work and the code
  section it used. Check the numbers against your own code book before they
  go on the job. A result isn't an approval or an inspection.
- **Your files stay yours:** keep job records in your own folder or Drive.
  Fieldcraft sends nothing anywhere.
- **What it needs:** Claude Code, Codex or Google Antigravity, plus Python
  3.12+ and [uv](https://docs.astral.sh/uv/) for the calculators. Ohmni will
  walk you through it. See [Start Here](START-HERE.md).

## Why I built this

I started using AI on a job in 2023, running a crew, not writing software. I
photographed something unfamiliar, talked it through before a meeting, and
walked in better prepared. Later I used voice notes to build punch lists while
walking the job, and organized specs and reference material so I could find
them faster. That sequence (photo, question, dictated notes, organized
records) is where these workflows came from. — Collin

## Questions

**Do I need to know how to code?** No. If a setup step doesn't work, tell your
agent what you see and ask for the next step in plain words.

**Does it work on my phone?** The work happens on a computer. Your phone is
the remote: share photos and files to your Drive inbox, then say "Sort my
inbox."

**Which AI app should I use?** Whichever you already pay for: Claude Code,
Codex or Google Antigravity.

**Is my job information sent anywhere?** Fieldcraft sends nothing. Your AI app
sees what you show it, under that app's own terms.

## Help improve it

A field lesson, a clearer explanation or a corrected example makes the kit
better for the next electrician, and you don't need to program. Ask your
agent to help using the [contribution guide](CONTRIBUTING.md). Keep real job
information private and say where any technical correction comes from.

## License

Created by Collin Velarde. Code is [Apache-2.0](LICENSE). Workflows,
templates, examples, guidance and documentation are
[CC BY 4.0](licenses/CC-BY-4.0.txt); your filled-in job records need no
credit. The Ohmni names and the hero artwork are not licensed. See
[LICENSING.md](LICENSING.md) for the exact split.
