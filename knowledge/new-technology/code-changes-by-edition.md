# EV, solar and battery code: what changed by edition

[Back to the spell book](../../tools/README.md) · [Check your area's rules](../../workflows/check-local-rules-new-tech.md) · [Which edition your area uses](#which-edition-your-area-uses)

## Read this first

This page tells you where the rules for EV charging, solar and battery work
live in the NEC, and roughly what moved between the 2017, 2020 and 2023
editions. It is a map to help you find the right page in your own book.
It is not the code.

**Every row on this page is marked "believed to match; check your book."**
It was written from general trade knowledge, not checked line by line
against a printed copy. Section numbers moved a lot between these editions.
Before you size, order or build anything, open the edition your job is
permitted under and read the section yourself. Where we didn't know what
an edition changed, the cell says **not checked**. That means we don't
know. It doesn't mean nothing changed.

Your job is built to the edition **your permit office adopted**, on the date
its rule uses, plus any local changes. The newest book isn't always the one
that applies. [Find out which one applies](#which-edition-your-area-uses)
before you use any row here.

The fire code, the building code and the utility's rules sit on top of the
NEC for this work. A job can follow every NEC row below and still be held
up by the fire marshal or the utility. The
[local rules check](../../workflows/check-local-rules-new-tech.md) covers
those.

## Article 625: EV charging

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status |
| --- | --- | --- | --- | --- | --- |
| What the article covers | EV charging, including wireless charging equipment, which was added around this edition. | Article retitled to cover power moving both ways between the car and the building, not only charging. | Not checked. | If the car can feed the house or the grid, read the bidirectional rules too, not only the charging rules. | Believed to match; check your book. |
| Its own branch circuit (625.40) | Each charging outlet gets its own branch circuit with no other outlets. | Same idea. Not checked whether a parallel rule also appeared in Article 210. | Same idea. | Don't put the charger on a circuit you share with anything else. | Believed to match; check your book. |
| Sizing the circuit (625.41, 625.42) | Charging is a continuous load, so overcurrent protection and conductors are sized at 125% of the charger's maximum load. Where an automatic load management system is used, the load it allows sets the charger load on the service and feeder. | Believed to add a charger whose setting can be changed only by qualified people (restricted access), sized at that setting. Load management wording not checked. | Believed to reword load management as an energy management system under 750.30. Sources disagree on whether that wording arrived in 2020 or 2023. | A 48 A charger usually means a 60 A circuit. If you plan to turn the charger down or use load management, read the exact conditions first. | Believed to match; check your book. |
| Disconnect (625.43) | A disconnect is required for equipment rated over 60 A or over 150 V to ground, readily accessible and lockable open. | Not checked. | Not checked. | Big commercial chargers need a lockable disconnect where the inspector expects to find it. | Believed to match; check your book. |
| GFCI for charging receptacles (625.54) | Receptacles installed for EV charging need GFCI protection for personnel. | Same. | Same idea; not checked for amperage or voltage changes. | A plug-in charger on a receptacle needs GFCI protection, and some GFCI breakers nuisance-trip with some chargers. Check the charger maker's instructions. | Believed to match; check your book. |
| Car powering the building (625.48 and related) | Interactive equipment has to be listed for that use. | Believed expanded when the article started covering power flowing both ways. | Not checked. | Vehicle-to-home or vehicle-to-grid equipment is interconnected power production. Also read Article 705 and call the utility. | Believed to match; check your book. |

## Article 690: solar PV

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status |
| --- | --- | --- | --- | --- | --- |
| Rapid shutdown (690.12) | Introduced the "array boundary," 1 ft out from the array. Outside it, controlled conductors drop to 30 V or less within 30 seconds. Inside it, three options: a listed or field-labeled rapid shutdown PV array, 80 V or less within 30 seconds, or no exposed wiring or conductive parts (believed with a distance condition from grounded metal). The inside-the-boundary rule took effect January 1, 2019. | Same three options inside the boundary. The first is renamed a listed PV hazard control system. The delayed start date is believed dropped. Outside the boundary, the rule stayed the same. | Not checked; believed close to 2020. | Rooftop systems usually need module-level electronics or a listed system. Match the inverter and module-level parts to what the edition allows. | Believed to match; check your book. |
| Where the shutdown switch goes (690.12) | Service disconnect, PV disconnect, or a readily accessible switch that shows whether the system is on or off. | Believed to add that one- and two-family homes need the initiation device outside, readily accessible. | Not checked. | Ask the fire department where they want the shutdown switch and its label. Many have a preference beyond the code. | Believed to match; check your book. |
| Maximum dc voltage (690.7) | Homes up to 600 V dc. Other buildings up to 1000 V. Systems of 100 kW or more can use an engineered calculation stamped by a licensed engineer. Not checked whether a higher limit for systems not on buildings existed yet. | Believed to allow up to 1,500 V for systems not on or in buildings. Home and building limits believed unchanged. | Believed the same as 2020. Not checked. | String voltage on the coldest day sets your limit. Use the module maker's temperature coefficient or the code's table, never the nameplate voltage alone. | Believed to match; check your book. |
| Circuit names and sizing (690.1, 690.2, 690.8) | Source and output circuits named the older way, defined in 690.2. | Not checked. | Believed to move almost all definitions, including the PV source and output circuit definitions, into Article 100, and to rework those definitions, including dc-to-dc converter circuits. | Read the definitions in your edition before you size a circuit. In a 2023 book, look in Article 100, not 690.2. The same wire can carry a different name in a different edition. | Believed to match; check your book. |
| DC arc-fault protection (690.11) | Required for PV systems at 80 V dc or more between any two conductors. | Believed the same. | Not checked. | Most inverters have it built in. Confirm it's on the spec sheet. | Believed to match; check your book. |
| Disconnects (690.13, 690.15) | Split into the PV system disconnect (690.13) and the means to isolate equipment for service (690.15). | Believed to revise 690.15. | Not checked. | Know which switch takes the system off the building and which one lets you work on an inverter or combiner. | Believed to match; check your book. |
| Labels for rapid shutdown and disconnects (690.56) | New rapid shutdown label rules. | Believed revised. | Not checked. | Labels change by edition. Use the wording and colors your edition calls for. | Believed to match; check your book. |

## Article 691: large-scale PV (brief)

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status |
| --- | --- | --- | --- | --- | --- |
| Utility-scale solar plants | New article for very large plants, believed 5,000 kW and up, with an engineered design and restricted access. | Not checked. | Not checked. | Rooftop and commercial jobs stay in Article 690. This one is for plants with their own engineering. | Believed to match; check your book. |

## Article 705: connecting to the building or the grid

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status |
| --- | --- | --- | --- | --- | --- |
| Where the connection lives in the book | Supply-side and load-side connections were both in 705.12, as 705.12(A) and 705.12(B). | **Renumbered.** Supply-side connections moved to 705.11. Load-side connections stayed in 705.12. | Believed to keep the 2020 numbering. | An old drawing note that says "705.12(A)" in a 2020 or 2023 job means the supply side, now 705.11. Fix the reference. | Believed to match; check your book. |
| Load-side busbar limit (the "120% rule," 705.12) | 125% of the inverter's output current plus the main breaker rating can't exceed 120% of the busbar rating, with the solar breaker at the far end from the main. A sum rule and other options were also listed. | Same choices; paragraph numbers changed. | Believed the same; not checked for new options. | On a 200 A panel with a 200 A main, this usually limits the solar breaker to 40 A. More solar usually means a smaller main, a supply-side tap or a power control system. | Believed to match; check your book. |
| Supply-side connection (705.11) | In 705.12(A). The sum of the source ratings can't exceed the service rating. | Believed to add rules for conductor size, overcurrent protection and connection methods. | Believed changed further; not checked. | A tap ahead of the main is service-side work. The utility may need to approve it and may have to cut the seal. Call first. | Believed to match; check your book. |
| Power control systems (705.13) | Not in this edition. | **New.** A listed power control system can limit current on busbars and conductors electronically, so you size to its setting, not the full inverter output. | Not checked. | Lets more solar or battery fit on an existing panel without a service change, if the inspector and the utility both accept it. | Believed to match; check your book. |
| Disconnect for the power source (705.20 area) | Not checked. | Believed reorganized. | Not checked. | The utility's external disconnect rule is separate from the NEC. Check both. | Believed to match; check your book. |

## Article 706: energy storage systems

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status |
| --- | --- | --- | --- | --- | --- |
| The article itself | **New.** First article for energy storage systems as a whole: batteries plus their controls and conversion equipment. Believed to have a size threshold for what it covered. | Believed rewritten, with listing and disconnect requirements tightened. Not checked in detail. | Not checked. | A home battery is an energy storage system, not just "a battery." Article 706 and the fire code both apply. | Believed to match; check your book. |
| Battery system disconnect (706.7, then 706.15) | In 706.7. A disconnect is required for the system's ungrounded conductors, readily accessible and within sight. | Moved to 706.15. Believed to allow the disconnect to be built into listed equipment. | Still 706.15. Believed restructured for location and remote control options. Not checked in detail. | Ask the inspector and the fire marshal where they want the battery disconnect and its label. Cite the section number for your edition. | Believed to match; check your book. |
| Where the battery goes | Mostly left to the fire and building codes. | Not checked. | Not checked. | Garages, utility closets, bedrooms and exits all have limits in the fire or residential code, not the NEC. See the local rules check. | Believed to match; check your book. |

## Article 480: storage batteries

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status |
| --- | --- | --- | --- | --- | --- |
| Battery installations | Titled "Storage Batteries." Covers the batteries themselves: wiring, racks, ventilation and working space. Believed to add a dc disconnect rule for battery systems. | Not checked. | Believed retitled "Stationary Standby Batteries" and narrowed to batteries that sit on float charge waiting for an outage, now that 706 covers energy storage systems. | Packaged home batteries are usually handled under 706 and their listing. Standby batteries, such as racks for UPS or switchgear tripping, bring Article 480 into play. The 2026 edition is believed to change the title again, not checked. | Believed to match; check your book. |

## Articles 710 and 702: off-grid and standby

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status |
| --- | --- | --- | --- | --- | --- |
| Off-grid systems (710) | **New article.** Stand-alone rules moved here from the PV article so they cover any off-grid source. | Not checked. | Not checked. | A cabin on solar and batteries with no utility follows 710, plus the source articles. | Believed to match; check your book. |
| Optional standby (702) | A transfer switch that picks up the whole load automatically needs a source sized for the full load, unless load management limits it. | Not checked. | Not checked. | "Battery backup for the whole house" usually means load management or a smaller backed-up panel. Sizing is the first question. | Believed to match; check your book. |

## Load calculations and the service

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status |
| --- | --- | --- | --- | --- | --- |
| EV charger load (220.57) | Not in this edition. Chargers were counted at nameplate as a continuous load. | Not in this edition. | **New.** Count each EV charger at 7,200 W (VA) or its nameplate, whichever is larger. | Adding a 48 A charger to a home load calc counts at least 7.2 kW, even if the owner says they'll turn it down. | Believed to match; check your book. |
| Energy management in the load calc (220.70, 750.30) | Article 750 already existed. 750.30 covers load management that sheds or limits loads. | Not checked. Sources disagree on whether Article 625 began pointing to 750.30 here or in 2023. | Believed new 220.70, which lets a load calc use the limit set by an energy management system. | A load management device can avoid a service upgrade. It has to be the kind and setting the code allows, and the utility may have its own view. | Believed to match; check your book. |
| Using real meter data for existing loads (220.87) | Size additions from a year of demand data at 125%, or from 30 days of recorded 15-minute demand when a year isn't available. | Believed the same. | Believed the same. Not checked in which edition the 30-day shortcut was ruled out for sites with solar, wind or peak shaving. | Solar hides the building's true demand on the meter. Use the method your edition allows, and ask the utility for interval data. | Believed to match; check your book. |
| What can connect ahead of the service disconnect (230.82) | The list included solar, fuel cells, wind, energy storage and interconnected sources. | Not checked. May have added the outdoor emergency disconnect (230.85) to the list. | Believed to add items such as meter-mounted equipment. Not checked. | A meter collar adapter or supply-side tap has to be on your edition's list and approved by the utility. | Believed to match; check your book. |
| Outdoor emergency disconnect for homes (230.85) | Not in this edition. | **New.** One- and two-family homes need an outdoor, readily accessible emergency disconnect. | Believed retained. Not checked for changes. | A service upgrade for a charger or battery in a 2020 or 2023 area brings this with it. | Believed to match; check your book. |
| Surge protection for home services (230.67) | Not in this edition. | **New.** Dwelling unit services need surge protection. | Believed expanded. Not checked. | Same: a dwelling service replacement in a 2020 or 2023 area includes surge protection. | Believed to match; check your book. |
| Working space (110.26) | Clear space in front of equipment someone is likely to check, adjust, service or maintain while it's energized, set by voltage and what's behind you. | Not checked. | Not checked. | Inverters, battery cabinets, disconnects and charger gear get that clear space when they're likely to be worked on energized. Ask the inspector how they read it for the gear on your job. Garage layouts and parking spots cause most of the trouble. | Believed to match; check your book. |

## The 2026 edition

We have **not checked** the 2026 NEC against any row above. Some areas
began adopting it in 2026. It is believed to reorganize parts of the code,
including moving load calculations out of Article 220 into a new Article 120,
but that is not checked. If your job is under 2026, read the book directly
and treat every row here as "not checked."

## Which edition your area uses

Fieldcraft doesn't keep a nationwide list. It would go stale. Areas adopt
new editions every few years, on their own schedule, and many add their own
changes. Here's how to find it for a real job.

1. **Start with the permit.** The office that issues your electrical permit
   decides the edition. That can be a city, a county (for unincorporated
   land) or a state electrical program. A mailing address or ZIP code
   doesn't tell you which. The permit or application receipt does.
2. **Use a national map only to get pointed in the right direction.** NFPA
   keeps a [map of where the NEC is enforced](https://www.nfpa.org/NEC/NEC-adoption-and-use/NEC-adoption-maps)
   (located December 18, 2026). It's a starting point, not the authority.
   It can lag, and it doesn't show local changes.
3. **Read the authority's own page.** That might be the state's code adoption
   page, the city's published municipal code, or the permit office's code
   page or bulletin. Look for four things: the edition, the date it took
   effect, what that date applies to (permit application, plan submittal or
   permit issue), and any local changes.
4. **Write down what you read, with the link and the date.** Use the
   [job code profile](../calculations/job-code-profile.md) fields so it can
   be reused on the next job in the same area.

### Worked examples already checked

These come from Fieldcraft's [local code sources](../../docs/local-sources.md),
rechecked December 16, 2026:

- **Chicago.** The city code adopts the 2017 NEC with its own Title 14E
  changes, with the switch on March 1, 2018. A newer national edition
  doesn't change that. Chicago decides when it moves.
- **Unincorporated DuPage County, Illinois.** The county is on a 2020 base
  and moves to 2023 on January 1, 2027. A job across that date needs the
  rule's date event from the permit. The towns inside the county each have
  their own adoption, and several are on different editions.
- **Commerce City, Colorado.** The city applies its 2023 adoption to
  permits applied for after August 1, 2023. See the
  [job code profile](../calculations/job-code-profile.md#worked-example-from-commerce-city-colorado).

Those three show the pattern. A big city can stay on an older book on
purpose. A county and the towns inside it can differ. The date that counts
is the one the adoption rule names, not the day you start work.
