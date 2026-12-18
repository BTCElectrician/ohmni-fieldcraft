# Battery installation checklist

Say "Where can this battery go?" or "What will the fire marshal want for
this battery?" The agent walks the list below with you for one battery
system on one job, and writes down what you found and who said so. This
list does not approve a location, a disconnect or a fire code limit.

**Read this first.** Where a battery can go, how big it can be in one spot,
and how far it has to be from the next one are mostly fire code, not the
electrical code. Fire code rules come from the fire marshal and the fire
code your city or state adopted, with its local changes. They vary a lot
from place to place: two towns next to each other can say different things.
Ask the fire marshal early, before the battery is bought, and get the answer
in writing.

Every section number and every number on this page is **believed to match**
the code named beside it and has **not** been checked against the printed
book. Check each one in the edition your job is under before you rely on it.

## Agent instructions

Walk the sections in order, one or two questions at a time. Record each
answer with where it came from: the drawings, the data sheet, the
manufacturer's manual, the inspector, the fire marshal, the utility. A
blank stays blank; never fill a fire code limit from memory. When an answer
depends on the edition, ask which edition the job is under first (see
[choose the edition for the job](engine-calculations.md#choose-the-edition-for-the-job)).
For the electrical numbers, run `ess-interconnection` for the panel and
`ess-backup` for the runtime; do not do that arithmetic here. For local
rules, use [check your local rules for new technology](check-local-rules-new-tech.md).
Save the notes in the job's own folder, never in this repository.

## 1. Which codes apply

| Question | Why it matters |
| --- | --- |
| Which NEC edition is the job under? | Article 706 is new in NEC 2017. Before that, batteries were mostly Article 480 and 690. Section numbers inside 706 moved in 2020. |
| Which fire code and edition? NFPA 1, the International Fire Code (IFC), or a state code? | The kWh limits, spacing and room rules live here. |
| Is NFPA 855 adopted, by itself or through the fire code? | NFPA 855 is the battery installation standard. Many fire codes point to it. |
| A one- or two-family house or townhouse? Which residential code (IRC) edition? | Small residential systems have their own section (believed IRC R328, 2021 and later). |
| Any local amendment, utility rule or fire department policy? | Ask the building department, the fire marshal and the utility. These change often. |

What changed by NEC edition, as best this pack knows it (check your book):

| Edition | What to know |
| --- | --- |
| NEC 2014 and earlier | No Article 706. Batteries under Article 480 (storage batteries) and 690 for solar. Hold anything this checklist says about 706. |
| NEC 2017 | Article 706, energy storage systems, is new. The disconnect is believed 706.7. Article 480 stays for the batteries themselves. |
| NEC 2020 | Article 706 reorganized. The disconnect is believed 706.15. Section 706.10 is believed to cover where the system goes and its working space. A power control system in 705.13 is new. Disconnects for one- and two-family dwellings at a readily accessible place outside (believed 230.85) are new, and some jurisdictions apply them to the battery. |
| NEC 2023 | Believed numbered like 2020 for 706. Article 480 is believed retitled to cover stationary standby batteries. Labels and the emergency disconnect wording tightened. |
| NEC 2026 | Not keyed by this pack. The storage calculators run it on the 2023 tables, also work the 2017 tables, show the stricter where they differ, and hold the code check. Read the book. |

## 2. Is the equipment listed?

- [ ] The battery system is listed to **UL 9540** (energy storage systems) as a whole system: battery, inverter and controls together. A listed battery module alone is not the same.
- [ ] The battery cells or modules have **UL 9540A** test data (a fire test method, not a listing). The fire marshal uses it to decide spacing and whether a bigger group is allowed. Get the report from the manufacturer before you pick the location.
- [ ] The inverter is listed to UL 1741, and for grid support, UL 1741 SB where the utility requires it.
- [ ] The manufacturer's installation manual is on site. Its clearances, mounting and ventilation rules are part of the listing.

## 3. Where it can go

Fire code limits, believed to match IFC 2021 Section 1207 and NFPA 855 (2020 and 2023). In IFC 2018 the battery section is believed numbered 1206. Every number here is **for you to check with the fire marshal**, not to rely on.

| Question | What the codes are believed to say |
| --- | --- |
| How much energy is it, in kWh? | Fire code rules start at a threshold, believed 20 kWh for lithium-ion and 70 kWh for lead-acid in a commercial building (IFC Table 1207.1.1). Under it, most of section 1207 may not apply. |
| How big is each group? | Believed 50 kWh per group in a room, with about 3 feet between groups and from walls, unless 9540A testing supports more. |
| How much in one fire area? | Believed 600 kWh of lithium-ion in one fire area before the room needs more protection (IFC Table 1207.5). |
| Which room? | A room with the fire separation the code calls for (believed a 1-hour or 2-hour separation, depending on the occupancy). Not in exits, corridors, or under stairs. Sprinklers, smoke detection, and for some systems explosion control or ventilation. |
| Outdoors, on a commercial job? | Separation from lot lines, public ways, buildings, stored combustibles and other exposures: believed 5 feet in IFC 2018 (1206.11.3) and 10 feet in IFC 2021 (1207.8.3) and NFPA 855. Believed reducible to 3 feet only with a fire barrier between them or large-scale fire test data the fire marshal accepts. The fire marshal decides. |
| A house or townhouse? | Believed IRC R328 and NFPA 855 Chapter 15. Each battery unit believed capped at 20 kWh. Totals per dwelling unit believed 40 kWh in utility closets, basements and storage or utility spaces, and 80 kWh in an attached or detached garage, on an outside wall, or outdoors. Believed 3 feet from doors and windows when outdoors or on an outside wall. Habitable rooms, sleeping rooms and closets opening into them are believed not allowed at all. Protection from vehicle impact in a garage. The fire marshal or building official decides. |
| Parking garage, rooftop, or over 75 feet up? | Extra rules. Ask the fire marshal. |
| Vehicle impact? | Bollards or another barrier where a vehicle could hit it. |

## 4. The disconnect

- [ ] A disconnect for the energy storage system, believed 706.7 in NEC 2017 and 706.15 in NEC 2020 and 2023. It must open all ungrounded conductors and be readily accessible, or have a remote control that is.
- [ ] Within sight of the battery, or lockable open with a sign at the battery saying where the disconnect is.
- [ ] Labeled with the system's maximum voltage and, where required, the available fault current and the date it was calculated.
- [ ] Where the battery and the inverter are separate, the DC circuit between them has its own disconnect and overcurrent protection as the listing requires.
- [ ] One- and two-family dwellings: an emergency disconnect outside, if the job's edition and the jurisdiction require it (believed 230.85 in 2020 and later).
- [ ] A label at the service showing every power source on the building and where each disconnect is (believed 705.10 and 706.21 in 2020 and later).

## 5. Working space and the room

- [ ] Working space in front of the battery cabinet, inverter and disconnect, believed 110.26: 3 feet deep for 0 to 150 volts to ground at most, more above that; 30 inches wide or the width of the equipment; 6.5 feet high. Battery racks with live parts on both sides need it on both sides. Check 706.10(C) (2020 and later) for any battery-specific space.
- [ ] Nothing in the working space: no storage, no pipes over the cabinet.
- [ ] Ventilation as the listing and the manufacturer say. Lead-acid gives off hydrogen; some lithium systems need explosion control or venting.
- [ ] Spill containment and neutralization for flooded lead-acid.
- [ ] Lighting and receptacle for service, and the room's temperature range from the data sheet.

## 6. Connecting it

- [ ] The connection to the panel or switchboard fits. Run `ess-interconnection` with every inverter that backfeeds the bus, solar and battery together.
- [ ] Backfed breakers listed for it and fastened (believed 408.36(D)), labeled as power sources.
- [ ] Every bus between the inverter and the service checked the same way, not only the one it lands in.
- [ ] A hybrid inverter's backup panel sized: run `ess-interconnection` with its backup panel, and `ess-backup` for the loads.
- [ ] Grounding and bonding per the listing, the inverter manual and Article 250.
- [ ] The utility's interconnection agreement, if the battery can export or charges from the grid.

## 7. Before you call for inspection

- [ ] The listing, the 9540A report, the manual and the fire marshal's written answer are in the job folder.
- [ ] Every label is on: disconnect, service directory, backfed breakers, 120 percent or sum of breakers labels, the battery's hazard signs the fire code calls for.
- [ ] The commissioning steps from the manufacturer are done and recorded.
- [ ] Anything still open is written down with who owns it.

## What this does not cover

Emergency (Article 700) and legally required (Article 701) systems have more
rules, including runtime and testing. Battery systems over 1,000 volts DC,
utility-scale systems, and flow or nickel batteries are outside this list. A
fire protection engineer or the manufacturer handles a hazard analysis when
the fire marshal asks for one.
