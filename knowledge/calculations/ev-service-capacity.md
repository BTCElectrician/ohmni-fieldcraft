# EV chargers on the service you have

<img src="../../docs/assets/spellbook/ev-service-capacity.svg" width="100%" alt="Bar chart against a 760 A limit: existing load 575.1 A, with 30 chargers and no management 950.3 A, with 30 chargers managed at 16 A each 725.2 A. 13 of the 30 fit without management; all 30 fit managed. Setpoint 147.9 A.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

The owner wants chargers in the garage. The first question is always the same:
how many fit on the service that is already there? You answer it in two
halves. The building you can measure. The chargers you cannot, because they
are not there yet.

This builds on the [load study](load-study.md). Read that first if you have
not. The existing half of this page is a load study, done the same way.

### The math

| Step | How |
| --- | --- |
| Existing load | Highest 15 minute demand on the highest phase, plus anything not running, × 1.25 (the load study) |
| Limit | The service rating, or the conductor ampacity if that is lower |
| Room | Limit - existing |
| Each charger | Its input amps off the plate, as VA. On NEC 2023, at least 7,200 VA |
| Chargers, no management | Every charger in full, × 1.25, on the highest line |
| Energy management setpoint | Room ÷ 1.25 |

A charger runs for hours, so it is a continuous load and gets the 1.25. With
no energy management system, every charger counts, all at once. No demand
factor. With one, the system's setpoint is the EV load, and each car gets a
share when they all plug in.

Single-phase chargers on a three-phase service land on pairs of lines. Spread
them evenly, A-B, B-C, C-A. Ten on each pair is balanced. Uneven counts load
one line more, and that highest line is the one you check.

### Worked example

A parking garage. Recorder on the main for 30 days, 480 V three-phase, an
800 A service on conductors good for 760 A. The clamps read 430, 445 and 460 A
at the peak. The owner wants 30 Level 2 chargers, 40 A each at 208 V, behind a
480 to 208 V transformer. The tools ran this.

1. Existing, from the load study: 460.04 A × 1.25 = 575.05 A, shown to the
   tenth as **575.1 A**. The tool carries the unrounded figure through every
   step below and shows each answer to the tenth.
2. The limit is the conductors, **760 A**. Room: 760 - 575.05 = **184.95 A**.
3. Each charger: 40 A × 208 V = 8,320 VA. That is over 7,200, so 8,320 stands.
   On the 480 V lines that is 17.33 A across a pair, if a single-phase
   transformer feeds it. Through a three-phase 480 to 208Y/120 transformer
   (delta-wye), one charger puts 10.0 A on two 480 V lines and 20.0 A on the
   third. The tool works it both ways and keeps the higher.
4. Thirty chargers, ten on each pair: 300.22 A on each line.
   575.05 + 1.25 × 300.22 = **950.3 A**. Over 760. Does not fit.
5. How many do fit with no management? **13.** Thirteen sit 5, 4, 4 on the
   pairs. Through the delta-wye transformer the worst line carries 140.1 A
   (135.4 A the single-phase way): 1.25 × 140.1 = 175.1 A, under the 184.95 A
   of room. Fourteen sit 5, 5, 4 and put 150.1 A on the worst line the
   single-phase way (145.4 A through the delta-wye): 1.25 × 150.1 = 187.6 A.
   Over.
6. With an energy management system, the setpoint can be
   184.95 ÷ 1.25 = 147.96, so **147.9 A** at most. With all 30 charging, that is about
   **19.7 A each**.
7. The owner wants each car to keep at least 16 A. Thirty at 16 A is 120.1 A
   a line: 575.05 + 1.25 × 120.09 = **725.2 A**. Under 760. **All 30 fit
   managed.**
8. To run all 30 with no management, the service needs 950.3 A, so the next
   standard rating, **1000 A**. At 480Y/277 V a 1000 A service disconnect
   needs ground-fault protection of equipment (believed 230.95; check your
   book). The tool warns and leaves it to you.

### Try these

1. Same building, the owner wants 10 chargers. Do they fit with no management?
2. Same building, 40 chargers, each kept to at least 8 A under management.

<details>
<summary>Answers</summary>

1. Yes. Ten sit 4, 3, 3; through the delta-wye transformer the worst line
   carries 110.08 A. 575.05 + 1.25 × 110.08 = 712.7 A, under 760.
   Thirteen would fit.
2. With no management only 13 fit; 40 put 1,087.9 A on the service. Managed at
   8 A each: 677.6 A, under 760, so all 40 fit. The setpoint is still 147.9 A,
   about 14.4 A each with all 40 charging.

</details>

### When to stop and ask

- **The meter data has a doubt.** Holes, no clamps near the peak, hourly
  data, no power factor. The count comes back MARGINAL. Fix the data first,
  the way the [load study](load-study.md) says.
- **The utility transformer.** Your count stops at the service. The utility
  decides whether its transformer takes the added load. Call them early.
- **Each charger's share is tiny.** If the setpoint leaves each car only a few
  amps, the owner will hear about it. A charger needs at least 6 A to charge
  at all.
- **208 V chargers on a 240 V service.** A dual 208/240 plate runs at 240
  there, and counting it at 208 comes out low. The tool asks whether it is
  connected straight or through a transformer. Find out before you answer.
- **The plate says kW.** Ask which line: input, or charging output. And kW is
  not kWh. The tool refuses kW without the power factor.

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

> Run ev-service-capacity on my recorder data for the 800 A service, 30 Level 2
> chargers at 40 A on 208 V, minimum 16 A each. Show me the worksheet.

## Method record

The calculator follows its contract,
`ev-service-capacity` (in the calc engine's contracts folder),
and calls the load study's own code for the existing half. The EV code values
are listed in the [EV sources](../../docs/ev-sources.md), all unverified. The
practice values on this page were run through the tool.
