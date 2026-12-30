# Workflow: check local rules for EV, solar and battery work

## Purpose

Find out which rules apply to an EV charger, solar or battery job at a real
address. That means the permit office's NEC edition and local changes, the
fire code for batteries, and the utility's rules for connecting solar and
batteries or adding service for chargers. Record what you found once, with
links and dates, so the next job in that area starts from it.

**For the electrician:** say something like "I've got a solar and battery
job in Aurora, Colorado. What rules apply?" or "Check the local rules for
an EV charger at this address." Your agent looks up the official sources,
tells you what it found and what's still open, and tells you who to call
for the rest.

**Agent instructions below.** Use the host's own web search and page
reading. Fieldcraft has no lookup tool for this, and none is needed. If the
host can't browse, give the electrician the short list of official pages to
open and the questions to answer, and record what they read back.

## Rules for every step

- **Official sources only.** The state's code adoption page, the city's
  or county's published code, the permit office's pages and bulletins, the
  fire marshal's office and the utility's own documents. A national map,
  trade article, forum post, installer blog or another AI's answer can point
  you somewhere. It is never the source.
- **Never guess.** Don't fill a gap from memory, a neighboring town, a
  different utility or the newest edition. Mark it `unconfirmed` and say who
  can answer it.
- **Say what you actually read.** Cite the page, the section or document
  version, and the date you read it. If a page wouldn't open, say so.
- **Own words only.** Summarize code and fire code sections in plain words
  with their section numbers. Don't paste code text.
- **No legal or approval language.** You can say what a source says. You
  can't say the work is approved or allowed. The inspector, fire marshal and
  utility decide that.

## Do it

### 1. Find who issues the permit

Ask for the job address if you don't have it. If the job has a permit or
application receipt, read it first. It names the issuing office and the
date. Follow [the job code profile](../calculators/sources/job-code-profile.md).

Without a permit yet, work out the likely authority and mark it
`unconfirmed`:

- A mailing city or ZIP code is not proof. Unincorporated land goes to the
  county. Some states run electrical permits and inspections themselves,
  statewide or for certain areas.
- Use the city's or county's own address or parcel lookup, or the permit
  portal, when they have one.
- Ask the electrician to confirm with the permit office before relying on
  it.

### 2. Find the adopted NEC edition, its date and local changes

Use [which edition your area uses](../calculators/sources/code-changes-by-edition.md#which-edition-your-area-uses).
Record the edition, the date it took effect, what that date applies to
(application, plan submittal or permit issue) and the source and section.
Then look for local changes to Articles 625, 690, 705, 706 and 480, and
for EV-ready parking or solar-ready rules in the local building or energy
code. Many places have none. Record "none found in" plus the source you
searched, not just "none."

Fieldcraft already has checked records for Chicago and the DuPage County,
Illinois area in [local code sources](../calculators/sources/local-sources.md). Use them
there and still confirm the permit's date and issuer.

When you know the edition, use [what changed by edition](../calculators/sources/code-changes-by-edition.md)
to point the electrician to the right sections. Every row there is
unverified. Tell them to check their book.

### 3. Batteries: find the fire code

For any battery or energy storage job, find:

- the fire code and edition the authority enforces, often a state fire
  code or an edition of the International Fire Code with local changes;
- for homes, the residential code edition and its battery section;
- whether NFPA 855 is adopted or referenced, and which edition;
- the sections on where a battery may go, size limits, separation,
  smoke or heat detection and protection from vehicles in garages; and
- the fire marshal or fire prevention office page, and whether a separate
  fire permit or plan review is required.

The fire code and the NEC are separate. A battery location that works
electrically can still be refused by the fire marshal.

### 4. Solar and batteries: find the utility's interconnection rules

1. Confirm which utility serves the address: the utility's service area
   lookup, a current bill or the utility itself. City and utility
   boundaries don't line up. Co-ops and city-owned utilities have their own
   rules.
2. Find the utility's current interconnection document for small
   generators, solar or storage. Record its title, version or date, and
   link.
3. From that document, record:
   - the size tiers and what each one needs (application, fees named but not
     priced, studies, engineering);
   - net metering, net billing, non-export or export limits, and whether
     battery energy may be sent to the grid;
   - whether the utility accepts a listed power control system to limit
     export or current;
   - the outside disconnect rule: required or not, where, visible blade,
     lockable, labels;
   - meter changes and who does them; and
   - what the utility requires before the system may operate. Record
     exactly what it says, and never tell the electrician a system may
     run before that approval is in hand.
4. If the document is older than the current tariff or the page says it is
   under revision, mark it `conflicting` and ask the utility.

### 5. EV chargers: find the utility's service rules

For a charger that may need more service capacity, find the utility's
process for new or upgraded service: the request page, what they ask for
(load letter, one-line, charger specs), typical steps, and whether they'll
accept load management instead of an upgrade. Note any make-ready program
page. Record it as a pointer only: link and date, no amounts or
eligibility promises.

Then run the load side with [the engine](../calculators/steps/engine-calculations.md). Use the
edition from step 2.

### 6. Incentives: pointers only

If the electrician asks, give links to the state energy office, the
utility's program page and any federal program page you found, each with
the date read. Don't quote amounts or say a customer qualifies. Programs
change and have their own rules.

### 7. Show what you found

Lead with the headline: the authority, the edition and date, the fire code
and the utility, plus what's still open. Put the details on screen in the
field order of [the job code profile](../calculators/sources/job-code-profile.md#utility-and-fire-code-for-ev-solar-and-battery-work),
each with its link, date read and status. Keep confirmed, unconfirmed and
conflicting items visibly apart.

### 8. Save it once, with their OK

Ask where the shop keeps reference material. A reference folder outside any
single job is usual, as in [the reference binder](use-your-reference-binder.md).
Preview the record, then save it only with the electrician's OK. Use one
record per permit authority and serving utility. Name it so it's easy to
find, such as the authority and utility names and the date checked. Keep
job-specific items (application numbers, approval and load letters) in the
job folder, as in [start a job](start-a-job.md).

Next time, open the saved record first. Reuse what's still current. Recheck
anything past its reviewed-through date, older than about a year, or
affected by an announced new edition or utility document. Don't overwrite
earlier findings. Add the new check with its date.

### 9. Tell them who to call

For every `unconfirmed` or `conflicting` item, give the electrician the
office and one short question to ask. For example:

- **Permit office:** "For a permit I apply for this month, which NEC edition
  and local amendments apply? Any local changes for EV, solar or batteries?"
- **Inspector:** "Where do you want the rapid shutdown switch, battery
  disconnect and labels? Do you accept a power control system to limit
  current on this panel?"
- **Fire marshal:** "Which fire code edition do you enforce for home or
  commercial batteries? Is a separate fire permit or plan review needed?"
- **Utility interconnection desk:** "Which version of the interconnection
  rules applies to an application filed now? Is an outside disconnect
  required, and where?"
- **Utility new service desk:** "What do you need for a service upgrade for
  EV chargers, and will you accept load management instead?"

Write the answer into the record when they get it, with who said it and
when. A phone answer stays `unconfirmed` until it's in writing or in an
official document.

## Output

A short answer naming the authority, edition and effective date, fire code
and utility rules found, with links and dates read. A list of open items
with who to call. With the electrician's OK, one saved reference record
the next job can reuse.

**No-claim:** this check collects public sources for the electrician's
review. It is not a permit decision, an approval or legal advice. The
permit office, inspector, fire marshal and utility decide what applies.
