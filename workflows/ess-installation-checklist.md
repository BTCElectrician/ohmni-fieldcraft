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

The fire and residential code numbers in section 3 were compared on
December 18, 2026 with the free online text of the International Fire Code
(2018, 2021 and 2024) and the International Residential Code (2018, 2021 and
2024) on ICC's website. That is the model code. Your state or city may have
changed it, and the fire marshal still decides. The NEC section numbers are
**believed to match** and have **not** been checked against the printed book.
Check each one in the edition your job is under before you rely on it.

## Agent instructions

Walk the sections in order, one or two questions at a time. Record each
answer with where it came from: the drawings, the data sheet, the
manufacturer's manual, the inspector, the fire marshal, the utility. A
blank stays blank; never fill a fire code limit from memory. When an answer
depends on the edition, ask which edition the job is under first (see
[choose the edition for the job](../calculators/steps/engine-calculations.md#choose-the-edition-for-the-job)).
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
| A one- or two-family house or townhouse? Which residential code (IRC) edition? | Small residential systems have their own section, and its number moves: R327 in IRC 2018, R328 in IRC 2021, R330 in IRC 2024. |
| Any local amendment, utility rule or fire department policy? | Ask the building department, the fire marshal and the utility. These change often. |

What changed by NEC edition, as best this pack knows it (check your book):

| Edition | What to know |
| --- | --- |
| NEC 2014 and earlier | No Article 706. Batteries under Article 480 (storage batteries) and 690 for solar. Hold anything this checklist says about 706. |
| NEC 2017 | Article 706, energy storage systems, is new. It covers systems over 50 volts ac or 60 volts dc. The disconnect is believed 706.7, and location, ventilation and working space 706.10. Article 480 stays for the batteries themselves. |
| NEC 2020 | Article 706 reorganized. It now covers systems over 1 kWh, at any voltage. The disconnect is believed 706.15; for a one- or two-family dwelling, the battery's disconnect or its remote control goes outside, readily accessible (believed 706.15(A)). Location, ventilation and working space are believed 706.20. A power control system in 705.13 is new. The service's own outdoor emergency disconnect for dwellings (believed 230.85) is new too; it is a separate rule from the battery's. |
| NEC 2023 | Believed numbered like 2020 for 706. The battery disconnect is believed in the system, or within sight and within 10 feet, or lockable open where it is not in sight. For a dwelling the outside device is believed an emergency shutdown that stops the battery feeding the house wiring, not a disconnect. Article 480 is believed retitled to cover stationary standby batteries. |
| NEC 2026 | Not keyed by this pack. The storage calculators run it on the 2023 tables, also work the 2017 tables, show the stricter where they differ, and hold the code check. Read the book. |

## 2. Is the equipment listed?

- [ ] The battery system is listed to **UL 9540** (energy storage systems) as a whole system: battery, inverter and controls together. A listed battery module alone is not the same.
- [ ] The battery cells or modules have **UL 9540A** test data (a fire test method, not a listing). The fire marshal uses it to decide spacing and whether a bigger group is allowed. Get the report from the manufacturer before you pick the location.
- [ ] The inverter is listed to UL 1741, and for grid support, UL 1741 SB where the utility requires it.
- [ ] The manufacturer's installation manual is on site. Its clearances, mounting and ventilation rules are part of the listing.

## 3. Where it can go

Fire code limits from the International Fire Code: Section 1206 in IFC 2018, Section 1207 in IFC 2021 and 2024. Much of IFC 2024's Section 1207 is marked as taken from NFPA 855 (2023). The numbers below match the model code text; every one is still **for you to check with the fire marshal**, because your state or city may have changed it.

| Question | What the codes are believed to say |
| --- | --- |
| How much energy is it, in kWh? | The fire code section applies above a threshold: 20 kWh for lithium-ion and 70 kWh for lead-acid (IFC 2018 Table 1206.2, 2021 Table 1207.1.1, 2024 Table 1207.1.3). In 2021 and 2024 that is the nameplate (total) energy, not the usable figure. Under it, most of the section does not apply. A house or townhouse goes to the dwelling rules below instead. |
| How big is each group? | Groups of 50 kWh or less, 3 feet from other groups and from the room's walls (IFC 2021 and 2024 1207.5.1; IFC 2018 1206.2.8.3, which also allows a listed packaged system up to 250 kWh and leaves out lead-acid). The fire marshal can approve bigger groups or less space on large-scale fire test data (UL 9540A). |
| How much in one fire area? | 600 kWh of lithium-ion; lead-acid has no limit (IFC 2021 and 2024 Table 1207.5, IFC 2018 Table 1206.2.9). Over it is not allowed unless the fire marshal approves it on a hazard mitigation analysis and large-scale fire testing, or the building is used only for the batteries. In IFC 2018, going over makes it a high-hazard (Group H-2) occupancy unless approved the same way. |
| Which room? | Separated from the rest of the building by 2-hour fire barriers and floors (IFC 2021 and 2024 1207.7.4). Under IFC 2018 it went by the building code's table: 1 hour in business, factory, mercantile, storage and utility buildings, 2 hours in assembly, school, institutional and residential ones. Not in sleeping units or the living space of a dwelling unit (1207.7.3). Not on a floor more than 75 feet above fire department vehicle access, or below the lowest level of exit discharge, without the fire marshal's approval (1207.5.3). Smoke or radiant-energy detection and sprinklers (1207.5.4, 1207.5.5), and for some systems exhaust ventilation or explosion control. |
| Outdoors, on a commercial job? | Away from lot lines, public ways, buildings, stored combustibles, hazardous materials and other exposures: 5 feet in IFC 2018 (1206.2.8.7.1), less only on large-scale fire test data the fire marshal accepts. 10 feet in IFC 2021 and 2024 (1207.8.3). That can drop to 3 feet three ways: a 1-hour freestanding fire barrier reaching 5 feet above and 5 feet past the battery; or, from a building only, a 2-hour noncombustible wall with no openings or combustible overhang; or, from a building only, a noncombustible enclosure over the battery with large-scale fire test data. Outdoors or in an open parking garage it also stays at least 10 feet from any exit path unless test data supports less (1207.5.8). Units of 20 kWh or less on an outside wall: 3 feet apart and 5 feet from doors, windows, other openings and air intakes (1207.8.4). The fire marshal decides. |
| A house or townhouse? | IRC R328 (2021) or R330 (2024), IFC 1207.11 (2021 and 2024), NFPA 855 Chapter 15. Each unit 20 kWh at most. Totals of 40 kWh in utility closets, basements and storage or utility spaces; 80 kWh in an attached or detached garage or accessory building; 80 kWh on an outside wall; 80 kWh outdoors on the ground. Over those, the commercial fire code rules apply. Units 3 feet apart unless test data (2021) or the listing and manual (IRC 2024) allow less. Outdoors or on an outside wall, 3 feet from doors and windows into the house. Only in those places: never in a sleeping room or a closet or space opening into one. An unfinished wood-framed room needs 5/8-inch Type X drywall on its walls and ceiling. Smoke alarms where it sits, or a heat detector tied to them where smoke alarms can't go. A barrier where a vehicle could hit it; IRC 2024 spells out where and how. IRC 2018 (R327) had no kWh limits: listed, and not in the living space. Watch the exceptions: IRC 2021 lets out a UL 9540 system marked for use in dwellings, and IRC 2024 one listed for habitable spaces. The fire marshal or building official decides. |
| Parking garage or rooftop? | Extra rules (IFC 2021 and 2024 1207.9). Ask the fire marshal. |
| Vehicle impact? | Bollards or another barrier where a vehicle could hit it. |

## 4. The disconnect

- [ ] A disconnect for the energy storage system, believed 706.7 in NEC 2017 and 706.15 in NEC 2020 and 2023. It must open all ungrounded conductors and be readily accessible, or have a remote control that is.
- [ ] Within sight of the battery (believed within 10 feet in NEC 2023), or lockable open with a sign at the battery saying where the disconnect is. Where it is not within sight of the service disconnect, a sign at the service says where it is (IFC 1207.4.1).
- [ ] Labeled with the system's maximum voltage and, where required, the available fault current and the date it was calculated.
- [ ] Where the battery and the inverter are separate, the DC circuit between them has its own disconnect and overcurrent protection as the listing requires.
- [ ] One- and two-family dwellings: the battery's own outside control. NEC 2020: its disconnect or a remote control for it, outside and readily accessible (believed 706.15(A)). NEC 2023: an emergency shutdown with its switch outside, showing on or off (believed 706.15). The service's emergency disconnect (believed 230.85, 2020 and later) is a separate rule.
- [ ] A label at the service showing every power source on the building and where each disconnect is (believed 705.10 and 706.21 in 2020 and later).

## 5. Working space and the room

- [ ] Working space in front of the battery cabinet, inverter and disconnect, believed 110.26: 3 feet deep for 0 to 150 volts to ground at most, more above that; 30 inches wide or the width of the equipment; 6.5 feet high. Battery racks with live parts on both sides need it on both sides. Check 706.10(C) in 2017 or 706.20(C) in 2020 and 2023 for any battery-specific space.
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
