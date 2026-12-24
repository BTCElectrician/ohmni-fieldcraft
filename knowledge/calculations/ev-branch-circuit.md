# One EV charger's circuit

<img src="../../docs/assets/spellbook/ev-branch-circuit.svg" width="100%" alt="A panel with a 60 A breaker feeds #6 copper with a #10 copper ground to a 48 A Level 2 charger at 208 V. 48 A × 1.25 = 60 A.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

One charger, one circuit. The breaker and the wire come from the charger's
input current off the plate, times 1.25, because a car charges for hours.
That is it. The rest is reading the plate right and knowing when a receptacle
needs GFCI and when the charger needs a disconnect.

### The math

| Step | How |
| --- | --- |
| Load | The input amps off the plate. For kVA: kVA × 1000 ÷ volts (÷ 1.732 more on three-phase) |
| Continuous | Load × 1.25 |
| Breaker | The next standard size at or above that |
| Wire | Carries the 1.25 figure at the terminal temperature, and the breaker protects it. Common sizes up to 600 kcmil unless you allow bigger; a big DC fast charger gets parallel sets, and then check the lugs take them |
| Ground | From the equipment ground table at the breaker size |

Terminals at 100 A and under are taken at 60 C unless the breaker and the
charger are both marked 75 C. A receptacle for a charger gets GFCI
protection for personnel (believed 625.54). A charger over 60 A, or over
150 V to ground, needs a disconnect that locks open (believed 625.43). Each
charger gets its own circuit (believed 625.40). NEC 2023 lets chargers share
a circuit under an energy management system; this tool does not size that.

### Worked example

A 48 A Level 2 charger on 208 V, single-phase, hardwired. Copper. The breaker
and the charger are both marked 75 C. The tool ran this.

1. Continuous: 48 × 1.25 = **60 A**.
2. Breaker: **60 A**, a standard size.
3. Wire: #6 copper carries 65 A at 75 C. **#6 copper.**
4. Ground: at a 60 A breaker, **#10 copper**.
5. GFCI: hardwired, so the charger's own protection covers it.
6. Disconnect: 48 A and 150 V or less to ground, so not needed by the EV rule.

### Try these

1. A 32 A charger on 240 V, hardwired, copper, terminals not marked 75 C.
2. A 40 A charger on a 240 V receptacle, copper, terminals not marked 75 C.

<details>
<summary>Answers</summary>

1. 32 × 1.25 = 40 A. A 40 A breaker and #8 copper, good for 40 A at 60 C.
   #10 copper ground.
2. 40 × 1.25 = 50 A. A 50 A breaker. At 60 C you need #6 copper. The
   receptacle needs GFCI protection.

</details>

### When to stop and ask

- **The installation manual names a breaker.** It wins if it is bigger. Read it
  before you order.
- **Two chargers on one circuit.** Power sharing setups have their own listing
  rules. The tool will not size it. Check 625.40 in your book and the chargers'
  instructions.
- **A long run or a hot spot.** Voltage drop and derating are separate checks.
- **A receptacle over 50 A, over 250 V, or three-phase.** Plug-in charging is
  for smaller single-phase chargers (believed 625.44). The tool flags it.
  Hardwire it, or check your book and the charger's listing.
- **The amp setting is turned down.** It only counts if it is locked so only
  qualified people can change it, and only on NEC 2020 and later.

### Which code applies to you

EV charging rules moved a lot between code editions. Find out which edition
your job is on before you trust a number. Every section number on this page
was written from memory and has not been checked against the printed code.
Check each one in your own book.

| Edition | What changes for EV charging |
| --- | --- |
| NEC 2017 | Each charger counts at its nameplate, as a continuous load. Load management can set the EV load on a service or feeder (believed 625.42). |
| NEC 2020 | Same as 2017, plus an amp setting that only qualified people can change can set the load (believed 625.42). The tools work a 2020 job both ways and hold it. |
| NEC 2023 | Each charger counts at least 7,200 VA in a feeder or service (believed 220.57). Energy management systems get their own rules (believed 625.42(A), 750.30 and 220.70). Chargers may share a circuit under energy management (believed 625.40); the tools still size one charger per circuit. |
| NEC 2026 | Not keyed yet. Like 2020, the tools work it both ways and hold it. |

The edition is only the start. Your city or state can amend it, and the
utility has its own rules for added load, new services and transformers. Some
cities also require a share of parking spaces to be EV ready. Work through
[checking local rules for new technology](../../workflows/check-local-rules-new-tech.md)
before you price or promise anything.


### Have your agent check you

> Run ev-branch-circuit for a 48 A Level 2 on 208 V single-phase, hardwired,
> copper, 75 C terminals. Show me the worksheet.

## Method record

The calculator follows its contract,
`ev-branch-circuit` (in the calc engine's contracts folder).
Ampacity, breakers, terminal temperature and ground sizes come from the
checked shared tables. The EV code values are listed in the
[EV sources](../../docs/ev-sources.md), all unverified. The practice values on
this page were run through the tool.
