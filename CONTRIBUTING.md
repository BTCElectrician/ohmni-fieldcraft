# Contributing to Ohmni Fieldcraft

Code is licensed under Apache-2.0 and content under CC BY 4.0; contributions
are accepted under the same terms and contributors keep their copyright. See
[LICENSING.md](LICENSING.md). Do not submit private job records or copyrighted
codebook/manufacturer content without permission.

You do not need to program to contribute. Copy
[templates/field-lesson-or-correction.md](templates/field-lesson-or-correction.md)
for a field lesson, correction, form, or worked example. Keep job material
fictionalized or permission-confirmed, cite any technical claim, and state any
unknown applicability. A maintainer will review it before it becomes guidance.

## Where a change belongs

- [Skills](skills/README.md) hold shared instructions. The entries under
  `.agents/skills` and `.claude/skills` point back to them.
- [The agent guide](AGENT_GUIDE.md) routes requests to workflows. Include a
  [practice example](examples/calculations/README.md) when it makes a change easier to verify.
- Register a calculator once in [the tool registry](https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/src/ohmni_fieldcraft/services/tools.py)
  and add its task to the [directory](tools/README.md). Keep the math in Python.

For code changes, read [AGENTS.md](AGENTS.md). Before adding anything, name the
electrician-facing workflow, one natural thing they would say, one result they
get back, and why the existing files, calculators, or the host's own tools
cannot already handle it.
