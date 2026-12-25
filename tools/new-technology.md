# New technology: EV charging, solar and batteries

[Back to the spell book](README.md) · [What changed by edition](../knowledge/new-technology/code-changes-by-edition.md) · [Check the rules where you work](../workflows/check-local-rules-new-tech.md) · [Formulas and source checks](../docs/calculator-sources.md)

EV chargers, solar and batteries are showing up on more jobs every
year. Most of us learned the trade on services, feeders and branch
circuits. These systems came later, and the rules for them keep changing.
Plenty of good electricians haven't had a chance to learn them yet. This
chapter is here to help close that gap.

## Why the rules depend on where you are

The NEC comes out every three years. Your area doesn't switch on the day it
comes out. Each state, county or city adopts an edition when it chooses,
picks the date it starts, and often adds its own changes. One town can be
on the 2017 book while the next county is on 2023. Chicago keeps its own
amended 2017 code. Unincorporated DuPage County, a few miles west, moves
from 2020 to 2023 on January 1, 2027, and the towns inside it each pick
their own.

For this work there are two more rulebooks on top of the NEC:

- **The fire code** decides where a battery can go, how big it can be and
  what protection it needs. The fire marshal enforces it, and it can say no
  even when the wiring is fine.
- **The utility** decides how solar and batteries connect to its lines,
  whether you need an outside disconnect, how much you can send back, and
  what it takes to get more service for a charger.

Those rules changed fast between 2017, 2020 and 2023. Section numbers moved.
New articles showed up. A note on an old drawing can point to a section
that now means something else. The [what changed by edition](../knowledge/new-technology/code-changes-by-edition.md)
page gives you the map. Every row there is marked "check your book,"
because it is. Read the section in the edition your job is under.

## Have your agent check your area

Give your agent the job address and say what you're installing:

> "I've got a 48-amp charger going in a garage in Naperville. What rules apply?"
>
> "Solar and a battery on a house outside Denver. Check the local rules and the utility."

Your agent [checks the official sources](../workflows/check-local-rules-new-tech.md):
the permit office's code edition and local changes, the fire code for
batteries, and the utility's rules. It tells you what it found, with links
and dates, and what it couldn't confirm. For anything still open, it tells
you who to call and what to ask.

With your OK, it saves what it found in your shop's reference folder. Next
job in the same area, it starts from that record and only rechecks what's
old or changed.

It never guesses a code edition or a utility rule. If something isn't in
an official source, it says so. The permit office, the inspector, the fire
marshal and the utility have the final say.

## How these cards work

Each card works two ways, like the rest of the spell book. **Ask your agent**
and it runs the calculator and shows its work. Or **learn it yourself**: the
method, a worked example, practice problems, and a "Which code applies to
you" box with the 2017, 2020 and 2023 differences. All numbers on the cards
are practice values. Check your own job, and get qualified review before you
order or build.

**The code values in this chapter have not been checked against the printed
book yet.** They are believed to match the National Electrical Code, and
every worksheet lists the ones it used under what to confirm. A run that
names an older edition holds its code conclusions until you check them.
Check your book.

## EV charging

Parking garages, workplace lots, apartment buildings and fleet depots are
asking for chargers. The work looks simple: a breaker, some wire, a box on a
pedestal. The hard part is the question the owner asks first: how many can we
put in? That answer comes from the service you already have, the code edition
your job is on, and whether the owner will pay for an energy management
system that shares the power between chargers.

Three cards cover it. Start with the first one on any existing building.

### EV 1 · Chargers on the service you have

[<img src="../docs/assets/spellbook/ev-service-capacity.svg" width="100%" alt="Bar chart against a 760 A limit: existing load 575.1 A, with 30 chargers and no management 950.3 A, with 30 chargers managed at 16 A each 725.2 A. 13 of the 30 fit without management; all 30 fit managed. Setpoint 147.9 A.">](../knowledge/calculations/ev-service-capacity.md)

Measure the building the load study way, then count each charger in full at
1.25. Without management, every charger counts. With it, the setpoint does.

**Ask your agent:** “Here's 30 days of recorder data on our 800 amp service. How many 40 amp Level 2 chargers fit, with and without load management at 16 amps each?”<br>
[Learn it yourself](../knowledge/calculations/ev-service-capacity.md) · [Worked example](../knowledge/calculations/ev-service-capacity.md#worked-example) · `ev-service-capacity`

### EV 2 · One charger's circuit

[<img src="../docs/assets/spellbook/ev-branch-circuit.svg" width="100%" alt="A panel with a 60 A breaker feeds #6 copper with a #10 copper ground to a 48 A Level 2 charger at 208 V. 48 A × 1.25 = 60 A.">](../knowledge/calculations/ev-branch-circuit.md)

Input amps off the plate, times 1.25, next standard breaker, wire to match.
GFCI on a receptacle, a disconnect over 60 A or over 150 V to ground.

**Ask your agent:** “What breaker and wire for a 48 amp Level 2 on 208, hardwired, copper?”<br>
[Learn it yourself](../knowledge/calculations/ev-branch-circuit.md) · [Worked example](../knowledge/calculations/ev-branch-circuit.md#worked-example) · `ev-branch-circuit`

### EV 3 · A fleet depot's feeder

[<img src="../docs/assets/spellbook/ev-fleet-demand.svg" width="100%" alt="Two bars: with no management the feeder minimum is 1,330.0 A on a 1600 A device and 884.6 kVA on a 1,000 kVA transformer; with an energy management system at 600 A it is 787.5 A on an 800 A device and 523.8 kVA on a 750 kVA transformer.">](../knowledge/calculations/ev-fleet-demand.md)

Every truck plugs in at once. No demand factor without an energy management
system. The setpoint is what earns the smaller feeder and transformer, and the
energy check makes sure the fleet still charges by morning.

**Ask your agent:** “Bus depot at 480 three-phase, four 150 kW fast chargers and 24 Level 2. What feeder and transformer, with and without a 600 amp setpoint?”<br>
[Learn it yourself](../knowledge/calculations/ev-fleet-demand.md) · [Worked example](../knowledge/calculations/ev-fleet-demand.md#worked-example) · `ev-fleet-demand`

### Read the plate right

Most EV mistakes start at the nameplate.

- **Input, not output.** A fast charger sold as 150 kW puts out 150 kW. It
  takes more than that in. Size from the input line.
- **kW is not kWh.** kW is how hard it pulls. kWh is how much energy over time.
  The calculators ask which one you have.
- **The amp setting.** A charger turned down to 32 A only counts at 32 A if the
  setting is restricted so only qualified people can change it (a lock, a
  cover that needs a tool, or a password), and only on NEC 2020 and later.

### Which code applies to you

Every EV section number in these cards has not
been checked against the printed code yet. The worksheet says so every time.
Check each one in your own book.

| Edition | What changes for EV charging |
| --- | --- |
| NEC 2017 | Each charger at its nameplate, continuous load. Load management can set the EV load (believed 625.42). |
| NEC 2020 | Adds the locked amp setting (believed 625.42). Worked both ways and held. |
| NEC 2023 | At least 7,200 VA per charger in a feeder or service (believed 220.57). Energy management rules (believed 625.42(A), 750.30, 220.70). Chargers may share a circuit under energy management (believed 625.40). |
| NEC 2026 | Not keyed yet. Worked both ways like 2020, and held. |

Then the local layer: city and state amendments, EV ready parking rules, and
the utility's rules for added load. Work through
[checking local rules for new technology](../workflows/check-local-rules-new-tech.md)
before you price the job.

### What these cards do not cover

The utility's transformer, voltage drop, derating, fault current, harmonics,
and the charger maker's own instructions. Those are separate checks, and the
manual wins when it asks for more.

## Solar

### Solar 1 · PV string voltage

[<img src="../docs/assets/spellbook/pv-string-voltage.svg" width="100%" alt="Ten modules in series. At -23 C each module makes 55.92 V, so the string makes 559.2 V, under the 600 V limit. On a hot afternoon it drops to 341.1 V, over the 250 V MPPT low end. 8 to 10 modules work.">](../knowledge/calculations/pv-string-voltage.md)

Find the string's voltage on the coldest morning and the hottest afternoon,
and how many modules a string can have.

**Ask your agent:** “How many of these modules can I put on a string into a 600-volt inverter? Coldest it gets here is minus 23.”<br>
[Learn it yourself](../knowledge/calculations/pv-string-voltage.md) · [Worked example](../knowledge/calculations/pv-string-voltage.md#worked-example) · `pv-string-voltage`

### Solar 2 · PV circuit: the 156 percent

[<img src="../docs/assets/spellbook/pv-circuit.svg" width="100%" alt="One string, Isc 10.4 A. Maximum current 13.0 A, 16.25 A at the terminals. #10 copper PV wire carries 30 A at the 60 C lugs and 19.38 A after heat and bundling. 20 A fuse if the string needs one.">](../knowledge/calculations/pv-circuit.md)

Size the wire and the fuse for a string, a combiner home run or the
inverter output, with the roof sun adder and the terminal limit.

**Ask your agent:** “What wire and fuse for one string, Isc 10.4, PV wire in a pipe lying on the roof?”<br>
[Learn it yourself](../knowledge/calculations/pv-circuit.md) · [Does the string need a fuse?](../knowledge/calculations/pv-circuit.md#does-the-string-need-a-fuse-at-all) · `pv-circuit`

### Solar 3 · Solar on the bus

[<img src="../docs/assets/spellbook/pv-interconnection.svg" width="100%" alt="An 800 A board with an 800 A main at the top and four 69.4 A inverters at the far end. 800 + 1.25 × 277.6 = 1,147 A, over 960 A. It does not fit; this bus takes 128 A, about 46 kW.">](../knowledge/calculations/pv-interconnection.md)

Check the 100 percent, 120 percent and sum-of-breakers rules, find how much
solar the board takes, and lay out the ways out when it doesn't fit.

**Ask your agent:** “Will four 25 kW inverters fit on this 800 amp switchboard with an 800 amp main?”<br>
[Learn it yourself](../knowledge/calculations/pv-interconnection.md) · [The ways out](../knowledge/calculations/pv-interconnection.md#the-ways-out) · `pv-interconnection`

### Rapid shutdown inspection checklist

Rapid shutdown arrived in 2014, changed in 2017 and again in 2020, and
2023 carried most of the 2020 rules forward, with new exceptions and the
labels moved into 690.12(D). Walk the boundary, the initiation device, the labels and the test with your agent
before the inspector comes.

**Ask your agent:** “Get me ready for the rapid shutdown inspection.”<br>
[The checklist](../workflows/pv-rapid-shutdown.md) · [What changed by edition](../workflows/pv-rapid-shutdown.md#what-changed-by-edition)

### Where the solar values come from

The [solar sources](../docs/solar-sources.md) list every code value these
tools use, the edition and section each is believed to match, and what is
still open.

## Battery storage

A battery on a commercial job raises three questions: does it fit on the
panel with the solar, how long does it run the loads that matter, and
where is it allowed to go. The first two are calculators. The third is
mostly fire code, so it is a checklist you work with the fire marshal.

### Battery 1 · Solar and battery on one bus

[<img src="../docs/assets/spellbook/ess-interconnection.svg" width="100%" alt="An 800 A bus with an 800 A main and three inverter breakers at the far end: two 48 A solar and one 60 A battery. 1.25 × 156 A = 195 A. 800 + 195 = 995 A against 120 percent of the bus, 960 A: over by 35 A.">](../knowledge/calculations/ess-interconnection.md)

Add every inverter on the bus, solar and battery together, at 125 percent, to the main. Find out if it fits and, if not, what will.

**Ask your agent:** “We're adding a 60 amp battery inverter to the switchboard that already has 96 amps of solar. Does it still fit?”<br>
[Learn it yourself](../knowledge/calculations/ess-interconnection.md) · [Worked example](../knowledge/calculations/ess-interconnection.md#worked-example) · [How the agent runs it](../src/ohmni_calc/skills/ess-interconnection/SKILL.md) · `ess-interconnection`

### Battery 2 · Backup runtime

[<img src="../docs/assets/spellbook/ess-backup.svg" width="100%" alt="A 120 kWh usable battery, full, at 90 percent efficiency gives 108 kWh of AC. Loads use 218 kWh a day, so it runs about 11.9 hours, and 7.2 hours if the outage starts as they all come on: it lasts the 6 hours it has to. The walk-in cooler starting with the others on is 46 of a 50 kVA surge.">](../knowledge/calculations/ess-backup.md)

How many hours the battery runs the critical loads, whether the inverter carries them, and whether it can start each motor with the rest running.

**Ask your agent:** “How long will a 120 kWh battery run the cooler, the lights and the network, and can it start the cooler?”<br>
[Learn it yourself](../knowledge/calculations/ess-backup.md) · [Worked example](../knowledge/calculations/ess-backup.md#worked-example) · [How the agent runs it](../src/ohmni_calc/skills/ess-backup/SKILL.md) · `ess-backup`

### Where the battery can go

The battery's location, its disconnect, working space, labels and the fire
code limits on how much can sit in one place. Fire code rules come from
the fire marshal and the adopted fire code, and they vary a lot by place.

**Ask your agent:** “Where can this battery go, and what will the fire marshal want?”<br>
[Battery installation checklist](../workflows/ess-installation-checklist.md) · [Storage sources](../docs/storage-sources.md)
