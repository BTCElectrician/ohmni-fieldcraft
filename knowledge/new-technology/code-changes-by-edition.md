# EV, solar and battery code: what changed by edition

[Back to the spell book](../../tools/README.md) · [Check your area's rules](../../workflows/check-local-rules-new-tech.md) · [Which edition your area uses](#which-edition-your-area-uses)

## Read this first

This page tells you where the rules for EV charging, solar and battery work
live in the NEC, and roughly what moved between the 2017, 2020 and 2023
editions. It is a map to help you find the right page in your own book.
It is not the code.

**Every row on this page is marked "believed to match; check your book."**
On December 18, 2026 we compared each row with public sources and listed
them in the last column. The best of them are NFPA's own committee reports
for the 2020 and 2023 editions. Those reports show the draft wording the
code panels voted on, not the printed book, and the wording could still
change before print. The rest are trade write-ups from IAEI, EC&M, Mike Holt,
Home Power, Electrical License Renewal and ExpertCE, plus state and fire
marshal bulletins and ICC's model code text. Where a source showed a row was
wrong, the row was fixed.
Where we still didn't find what an edition changed, the cell says **not
checked**. That means we don't know. It doesn't mean nothing changed.

Section numbers moved a lot between these editions. Before you size, order
or build anything, open the edition your job is permitted under and read
the section yourself.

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

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status and sources |
| --- | --- | --- | --- | --- | --- |
| What the article covers | Titled for EV charging. Wireless charging equipment was added in this edition. | Scope rewritten to cover power moving both ways between the car and the building, not only charging. Retitled as a power transfer system. | Same title and scope as 2020. | If the car can feed the house or the grid, read the bidirectional rules too, not only the charging rules. | Believed to match; check your book. [NFPA 2020 EV draft][ev20], [Mike Holt 2023][mh-625-1], [ELR 2017][elr-625-2]. |
| Its own branch circuit (625.40) | Each charging outlet gets its own branch circuit with no other outlets. | Same idea. A matching rule in 210.17 has been in the code since the 2014 edition. | **Changed.** The own-circuit rule is for outlets feeding chargers over 16 A or over 120 V, so a small Level 1 cord on a general receptacle is believed not to need its own circuit. A new exception lets one circuit feed several chargers when an energy management system or restricted settings under 625.42(A) or (B) hold the load. | Don't put a charger on a circuit you share with anything else unless your edition allows it and the chargers are managed or set up the way that exception asks. | Believed to match; check your book. [ELR 210.17][elr-210-17], [NFPA 2023 EV draft][ev23], [Mike Holt 625.40][mh-625-40], [EC&M 2023][ecm-home23]. |
| Sizing the circuit (625.41, 625.42) | Charging is a continuous load, so overcurrent protection and conductors are sized at 125% of the charger's maximum load. Where an automatic load management system is used, the load it allows sets the charger load on the service and feeder. | Added a charger whose current setting can be changed only by qualified people (restricted access: a cover that needs a tool, a locked door, or a password), sized at that setting, for fixed-in-place equipment. Still says automatic load management. No pointer to 750.30 yet. | **Energy management arrived here.** 625.42(A) lets an energy management system under 750.30 set the load on the service and feeder. 625.42(B) keeps restricted-access settings, now tied to 750.30(C). The fixed-in-place limit was dropped. | A 48 A charger usually means a 60 A circuit. If you plan to turn the charger down or use load management, read the exact conditions in your edition first. | Believed to match; check your book. The 2023 change to 750.30 is settled by the committee reports: the 2020 draft still says load management and the 2023 draft replaces it. [NFPA 2020 EV draft][ev20], [NFPA 2023 EV draft][ev23], [ELR 625.42][elr-625-42], [ELR 2020 settings][elr-625-adj], [ExpertCE 625.42][expertce-625], [Washington SBCC][wa-sbcc]. |
| Disconnect (625.43) | A disconnect is required for equipment rated over 60 A or over 150 V to ground, readily accessible and lockable open. | Same limits, reworded to name charging and wireless equipment, including chargers that send power both ways. | Same limits. If the disconnect is away from the charger, a plaque on the charger says where it is. Believed: on portable and fastened-in-place equipment the cord and plug can serve as the disconnect. | Big commercial chargers need a lockable disconnect where the inspector expects to find it. In 2026, a separate emergency shutoff was added for chargers at other than one- and two-family homes. | Believed to match; check your book. [NFPA 2020 EV draft][ev20], [NFPA 2023 EV draft][ev23], [NFPA TIA 1767][tia-1767], [EC&M 2026][ecm26]. |
| GFCI for charging receptacles (625.54) | Added by an amendment to this edition (TIA 17-2) for single-phase EV charging receptacles of 150 V or less to ground and 50 A or less. | Believed widened to every receptacle installed for EV charging. The 2020 draft revises the TIA wording, and the panel said the intent was GFCI for all cord-and-plug EV equipment. The copy we read doesn't show which words were struck, so confirm in your book. | All receptacles installed for EV charging, tied to 210.8. The panel called it a clarity change. | A plug-in charger on a receptacle needs GFCI protection, and some GFCI breakers nuisance-trip with some chargers. Check the charger maker's instructions. | Believed to match; check your book. Settled December 18, 2026: the single-phase, 150 V and 50 A limits came from TIA 17-2 to the 2017 edition; the 2020 draft shows that wording being revised, not added. [California bulletin 20-01][ca-bsc], [NFPA 2020 EV draft][ev20], [NFPA 2023 EV draft][ev23]. |
| Car powering the building (625.48 and related) | Interactive equipment has to be listed for that use. | Expanded with the power-both-ways scope. Points to Article 702 for standby use and Article 705 for interconnection. New 625.60 covers outlets on the vehicle. | Adds wireless equipment. New 625.49 lets a bidirectional charger run the building as an island, cut off from the grid. | Vehicle-to-home or vehicle-to-grid equipment is interconnected power production. Also read Article 705 and call the utility. | Believed to match; check your book. [NFPA 2020 EV draft][ev20], [EC&M 2023][ecm-home23], [ELR 625.49][elr-625-49]. |

## Article 690: solar PV

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status and sources |
| --- | --- | --- | --- | --- | --- |
| Rapid shutdown (690.12) | Introduced the "array boundary," 1 ft out from the array. Outside it, controlled conductors drop to 30 V or less within 30 seconds. Inside it, three options: a listed or field-labeled rapid shutdown PV array, 80 V or less within 30 seconds, or no exposed wiring or conductive parts and more than 8 ft from grounded metal. The inside-the-boundary rule took effect January 1, 2019. | Same three options inside the boundary. The first is renamed a listed PV hazard control system. The delayed start date was dropped. Outside the boundary, the rule stayed the same, with a list of which conductors are controlled. Inverter output circuits from inverters inside the boundary became controlled conductors too. | Revised again. Rapid shutdown labels moved into 690.12(D) from 690.56(C). New exceptions were added, including arrays not on buildings and PV on non-enclosed detached structures such as carports, trellises and shade canopies. The draft we read shows only the first two inside-the-boundary options. Check your book for whether the third one is still there. | Rooftop systems usually need module-level electronics or a listed system. Match the inverter and module-level parts to what the edition allows. | Believed to match; check your book. [Home Power 187][hp187], [IAEI 2017][iaei17], [ELR 690.12, 2017][elr-690-12], [Mike Holt 2017][mh-690-12-17], [IAEI 2020][iaei20], [Mike Holt 2020][mh-690-12-20], [NFPA 2020 PV draft][pv20], [IAEI 2023][iaei23], [ELR 690.12, 2023][elr-690-12-23], [NFPA 2023 PV draft][pv23]. |
| Where the shutdown switch goes (690.12(C)) | Service disconnect, PV disconnect, or a readily accessible switch that shows whether the system is on or off. One- and two-family homes need the switch outside, readily accessible. | Extended the outside rule to detached garages and storage buildings at those homes. | Outdoor location wording lined up with Article 230. Not checked further. | Ask the fire department where they want the shutdown switch and its label. Many have a preference beyond the code. | Believed to match; check your book. Fixed December 18, 2026: the outside rule for homes was already in 2017. [Home Power 187][hp187], [ELR 690.12(C)][elr-690-12c], [Mike Holt 2017][mh-690-12-17], [NFPA 2020 PV draft][pv20], [NFPA 2023 PV draft][pv23]. |
| Maximum dc voltage (690.7) | Homes up to 600 V dc. Other buildings up to 1000 V. Listed dc PV equipment up to 1500 V not on or in buildings was let off parts of Article 490; over 1000 V, Part IX of 690 also applies. Systems of 100 kW or more can use an engineered calculation stamped by a licensed engineer. | Same three limits, reworded. The draft also says the maximum dc voltage is the voltage to use for working space. | Set out as a list: circuits on, attached to or inside buildings up to 1000 V, homes up to 600 V, and circuits over 1000 V follow new 690.31(G), which lets that equipment go on the outside of buildings other than homes and buildings with habitable rooms, under conditions. New 690.7(D) requires marking the maximum dc voltage. | String voltage on the coldest day sets your limit. Use the module maker's temperature coefficient or the code's table, never the nameplate voltage alone. | Believed to match; check your book. Fixed December 18, 2026: the 1500 V rule for systems off buildings was already in 2017. Settled December 18, 2026: the 690.31(G) rule for over 1000 V is new in 2023; the 2020 draft of 690.7 doesn't point to it. [ELR 690.7, 2017][elr-690-7-17], [ELR 690.7][elr-690-7], [ELR 690.31(G)][elr-690-31g], [NFPA 2020 PV draft][pv20], [NFPA 2023 PV draft][pv23], [IAEI 2023][iaei23]. |
| Circuit names and sizing (690.1, 690.2, 690.8) | Source and output circuits named the older way, defined in 690.2. | Reworked many 690.2 definitions, including PV source and output circuits and dc-to-dc converter circuits. | Moved almost all the definitions from 690.2, and from 480, 691, 705 and 706, into Article 100. | Read the definitions in your edition before you size a circuit. In a 2023 book, look in Article 100, not 690.2. The same wire can carry a different name in a different edition. | Believed to match; check your book. [NFPA 2020 PV draft][pv20], [IAEI 2023][iaei23], [NFPA 2023 PV draft][pv23]. |
| DC arc-fault protection (690.11) | Required for PV systems at 80 V dc or more between any two conductors. | Same 80 V threshold. Exception edited. | Same 80 V threshold. Exception rewritten for systems not on buildings or on detached structures used only for PV. | Most inverters have it built in. Confirm it's on the spec sheet. | Believed to match; check your book. [NFPA 2020 PV draft][pv20], [NFPA 2023 PV draft][pv23], [IAEI 2023][iaei23]. |
| Disconnects (690.13, 690.15) | Split into the PV system disconnect (690.13) and the means to isolate equipment for service (690.15). | 690.15 rewritten: isolating devices versus equipment disconnects, when each is needed, and when one must be lockable. | Reorganized again, with new subsection titles for the type of disconnect and its location and control. | Know which switch takes the system off the building and which one lets you work on an inverter or combiner. | Believed to match; check your book. No source opened for the 2017 split itself. [NFPA 2020 PV draft][pv20], [NFPA 2023 PV draft][pv23], [IAEI 2023][iaei23]. |
| Labels for rapid shutdown and disconnects (690.56) | New rapid shutdown label rules in 690.56(C). | Believed revised. Not checked. | Rapid shutdown labels moved into 690.12(D). | Labels change by edition. Use the wording and colors your edition calls for. | Believed to match; check your book. [Home Power 187][hp187], [IAEI 2017][iaei17], [IAEI 2023][iaei23]. |

## Article 691: large-scale PV (brief)

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status and sources |
| --- | --- | --- | --- | --- | --- |
| Utility-scale solar plants | New article for very large plants, 5,000 kW and up, with an engineered design and restricted access. | Retitled for PV electric supply stations. | The 5,000 kW size moved into the 691.4 list. The panel said the size was unchanged. | Rooftop and commercial jobs stay in Article 690. This one is for plants with their own engineering. | Believed to match; check your book. [IAEI 2017][iaei17], [NFPA 2020 PV draft][pv20], [NFPA 2023 PV draft][pv23]. |

## Article 705: connecting to the building or the grid

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status and sources |
| --- | --- | --- | --- | --- | --- |
| Where the connection lives in the book | Supply-side and load-side connections were both in 705.12, as 705.12(A) and 705.12(B). | **Renumbered.** Supply-side connections moved to 705.11. Load-side connections stayed in 705.12. | Kept the 2020 numbering. | An old drawing note that says "705.12(A)" in a 2020 or 2023 job means the supply side, now 705.11. Fix the reference. | Believed to match; check your book. [IAEI 2020][iaei20], [ELR 705.12][elr-705-12], [NFPA PV input report, 2020 text][pv-pi22], [IAEI 2023][iaei23], [NFPA PV input report, 2023 text][pv-pi25]. |
| Load-side busbar limit (the "120% rule," 705.12) | 125% of the inverter's output current plus the main breaker rating can't exceed 120% of the busbar rating, with the solar breaker at the far end from the main. A sum rule, a center-fed panel option for homes (solar at either end, but not both) and an engineered option were also listed, five options in all at 705.12(B)(2)(3)(a) to (e). | **Options added.** Six busbar options at 705.12(B)(3)(1) to (6): the same rules plus one for busbars that feed through-lugs, and a wider engineered option for switchboards and center-fed busbars. The center-fed home option no longer says not both ends. | Condensed into two parts: feeders and taps at 705.12(A), and busbars at 705.12(B), with the six options at (B)(1) to (6) and the 120% rule at (B)(2). The source currents come from 705.28(A). Not checked for new options. | On a 200 A panel with a 200 A main, this usually limits the solar breaker to 40 A. More solar usually means a smaller main, a supply-side tap or a power control system. | Believed to match; check your book. Fixed December 18, 2026: 2020 added options, not only new numbers. Settled December 18, 2026: one check said 2020 kept the same choices, but the list grew from five options to six. [IAEI 2017][iaei17], [ELR 705.12][elr-705-12], [NFPA 2020 PV draft][pv20], [NFPA PV input report, 2020 text][pv-pi22], [IAEI 2023][iaei23], [NFPA PV input report, 2023 text][pv-pi25]. |
| Supply-side connection (705.11) | In 705.12(A). The sum of the source ratings can't exceed the service rating. | The sum of the sources' continuous output current, leaving out a source held by a power control system, can't exceed the service conductors' ampacity. Added rules for conductor size (at least 6 AWG copper or 4 AWG aluminum), overcurrent protection near the tap, connection methods, and ground-fault protection. | Retitled and rewritten. Each source counts at its 705.28(A) current, a controlled source at its set limit. The source conductors and disconnect are treated like service equipment under Article 230. | A tap ahead of the main is service-side work. The utility may need to approve it and may have to cut the seal. Call first. | Believed to match; check your book. [IAEI interconnects][iaei-interconnect], [IAEI 2020][iaei20], [ELR 705.11, 2020][elr-705-11-20], [IAEI 2023][iaei23], [ELR 705.11, 2023][elr-705-11-23], [NFPA PV input report, 2023 text][pv-pi25], [NFPA 2023 PV draft][pv23]. |
| Power control systems (705.13) | Not in this edition. | **New.** A listed power control system can limit current on busbars and conductors electronically, so you size to its setting, not the full inverter output. | **Retitled as energy management systems.** A power control system is now described as one kind of energy management system. | Lets more solar or battery fit on an existing panel without a service change, if the inspector and the utility both accept it. | Believed to match; check your book. [IAEI 2020][iaei20], [Mike Holt 705.13][mh-705-13], [NFPA 2023 PV draft][pv23], [NFPA PV input report, 2023 text][pv-pi25], [IAEI 2023][iaei23]. |
| Disconnect for the power source (705.20 area) | Not checked. | Revised. Details not checked. | Revised again. Details not checked. | The utility's external disconnect rule is separate from the NEC. Check both. | Believed to match; check your book. [NFPA 2020 PV draft][pv20], [NFPA 2023 PV draft][pv23]. |

## Article 706: energy storage systems

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status and sources |
| --- | --- | --- | --- | --- | --- |
| The article itself | **New.** First article for energy storage systems as a whole: batteries plus their controls and conversion equipment. It covered systems over 50 V ac or 60 V dc, a voltage line rather than a size. | Rewritten. The voltage line was replaced by a size line: stored energy over 1 kWh (3.6 MJ). Listing and disconnect rules tightened. | Same 1 kWh line, with a note sending standby batteries to Article 480. Definitions moved to Article 100. New commissioning rule, not for one- and two-family homes. | A home battery is an energy storage system, not just "a battery." Article 706 and the fire code both apply. | Believed to match; check your book. Settled December 18, 2026: the 2020 draft's panel statement says the voltage values were replaced by an energy size, not added to. [IAEI 2017][iaei17], [California 2017 text][cpuc-706], [IAEI 706][iaei-706], [NFPA 2020 ESS draft][ess20], [NFPA 2023 ESS draft][ess23], [EC&M 2023 ESS][ecm-ess23], [North Carolina fire marshal][nc-osfm]. |
| Battery system disconnect (706.7, then 706.15) | In 706.7. A disconnect is required for the system's ungrounded conductors, readily accessible and within sight. | Moved to 706.15. The disconnect can be built into listed equipment. At one- and two-family homes, the disconnect or its remote control goes outside, readily accessible. | Still 706.15. Location and remote control rules restructured, with an outside emergency shutdown switch for homes that stops the battery feeding the house wiring, and a new part for batteries kept separate from the rest of the system. Believed: the disconnect sits in the system, or within sight and within 10 ft, or lockable open where not in sight. | Ask the inspector and the fire marshal where they want the battery disconnect and its label. Cite the section number for your edition. | Believed to match; check your book. [California 2017 text][cpuc-706], [IAEI 706][iaei-706], [NFPA 2020 ESS draft][ess20], [NFPA 2023 ESS draft][ess23], [EC&M 2023 ESS][ecm-ess23]. |
| Where the battery goes | Mostly left to the fire and building codes. | Not checked. | Not checked. | Garages, utility closets, bedrooms and exits all have limits in the fire or residential code, not the NEC. See the local rules check. | Believed to match; check your book. No NEC edition source found. The fire and residential code limits match ICC's model code text: [IRC 2021][icc-irc21], [IFC 2021][icc-ifc21]. |

## Article 480: storage batteries

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status and sources |
| --- | --- | --- | --- | --- | --- |
| Battery installations | Titled "Storage Batteries." Covers the batteries themselves: wiring, racks, ventilation and working space. Has a dc disconnect rule (480.7) for battery systems over 60 V dc, believed new in this edition. | Not checked. | Retitled "Stationary Standby Batteries" and narrowed to batteries that sit on float charge waiting for an outage, now that 706 covers energy storage systems. | Packaged home batteries are usually handled under 706 and their listing. Standby batteries, such as racks for UPS or switchgear tripping, bring Article 480 into play. In 2026 the title becomes "Stationary Batteries," covering stationary batteries over 1 kWh. | Believed to match; check your book. [NFPA 2020 ESS draft][ess20], [NFPA 2023 ESS draft][ess23], [ELR 480 in 2026][elr-480]. |

## Articles 710 and 702: off-grid and standby

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status and sources |
| --- | --- | --- | --- | --- | --- |
| Off-grid systems (710) | **New article.** Stand-alone rules moved here from the PV and interconnection articles so they cover any off-grid source. | Not checked. | The last stand-alone rule left in the PV article (690.10) moved to 710.15. Scope believed reworded to systems in island mode that are not connected to a utility. A battery whose output can run stand-alone is believed sent to 710.15 by 706.16(F). | A cabin on solar and batteries with no utility follows 710, plus the source articles. For a grid-tied battery's backup, inspectors differ: some apply 710.15 (the source may be smaller than the calculated load if it runs the largest single load), others treat it as optional standby under 702. Ask. | Believed to match; check your book. [IAEI 2017][iaei17], [IAEI 2023][iaei23], [North Carolina fire marshal][nc-osfm]. |
| Optional standby (702) | A transfer switch that picks up the whole load automatically needs a source sized for the full load, unless load management limits it. | Believed at 702.4(B)(2). Not checked for changes. | 702.4(A)(2): with an automatic transfer, the source carries the full load it picks up, or the most an energy management system under 750.30 lets on. Manual load shedding does not count. Optional standby systems can include interconnection equipment. | "Battery backup for the whole house" usually means load management or a smaller backed-up panel. Sizing is the first question. | Believed to match; check your book. No source opened for 2017. [EC&M 2023][ecm-home23], [North Carolina fire marshal][nc-osfm]. |

## Load calculations and the service

| What the rule is about | 2017 | 2020 | 2023 | What it means in the field | Status and sources |
| --- | --- | --- | --- | --- | --- |
| EV charger load (220.57) | Not in this edition. Chargers were counted at nameplate as a continuous load. | Not in this edition. | **New.** Count each EV charger at 7,200 W (VA) or its nameplate, whichever is larger. | Adding a 48 A charger to a home load calc counts at least 7.2 kW, even if the owner says they'll turn it down. | Believed to match; check your book. [EC&M 2023][ecm-home23], [NFPA 2023 load calc draft][calc23]. |
| Energy management in the load calc (220.70, 750.30) | Article 750 already existed. 750.30 covers load management that sheds or limits loads. | Article 625 still says automatic load management system and does not point to 750.30 yet. | **New 220.70** lets a load calc use the limit set by an energy management system under 750.30, counted as a continuous load, and 750.30 was broadened. Article 625 points to it in the same edition. In 2026, energy management moved to a new Article 130. | A load management device can avoid a service upgrade. It has to be the kind and setting the code allows, and the utility may have its own view. | Believed to match; check your book. [Washington SBCC][wa-sbcc], [Mike Holt 220.70][mh-220-70], [ExpertCE 220.70][expertce-220-70], [NFPA 2023 load calc draft][calc23], [NFPA 2023 ESS draft][ess23], [EC&M 2026][ecm26]. |
| Using real meter data for existing loads (220.87) | Size additions from a year of demand data at 125%, or from 30 days of recorded 15-minute demand when a year isn't available. | **Not the same.** The 2020 text adds an exception: where the feeder or service has solar, wind or any peak shaving, this method isn't permitted. Fieldcraft's calculators read it as ruling out the 30-day way; check your book for whether it also rules out a year of data. Not checked whether 2017 already had it. | Not checked for further change. | Solar hides the building's true demand on the meter. Use the method your edition allows, and ask the utility for interval data. | Believed to match; check your book. Fixed December 18, 2026. [NFPA 2020 load calc draft][calc20]. |
| What can connect ahead of the service disconnect (230.82) | The list included solar, fuel cells, wind, energy storage and interconnected sources. | Added the outdoor emergency disconnect (230.85) and meter-mounted transfer switches to the list. | Added control power for protective relays, and the energy storage item now names energy management systems. | A meter collar adapter or supply-side tap has to be on your edition's list and approved by the utility. | Believed to match; check your book. Fixed December 18, 2026: meter-mounted transfer switches came in 2020, not 2023. [NFPA 2020 service draft][svc20], [NFPA 2023 service draft][svc23]. |
| Outdoor emergency disconnect for homes (230.85) | Not in this edition. | **New.** One- and two-family homes need an outdoor, readily accessible emergency disconnect. | Kept and reorganized. Applies when a service is replaced, not for a meter or conductor-only repair. Adds a label where other power sources must also be shut off. | A service upgrade for a charger or battery in a 2020 or 2023 area brings this with it. | Believed to match; check your book. [NFPA 2020 service draft][svc20], [NFPA 2023 service draft][svc23]. |
| Surge protection for home services (230.67) | Not in this edition. | **New.** Dwelling unit services need surge protection. | Expanded to dormitory units, hotel and motel guest rooms and nursing home sleeping rooms. | Same: a dwelling service replacement in a 2020 or 2023 area includes surge protection. | Believed to match; check your book. [Mike Holt 230.67][mh-230-67], [EC&M 2020][ecm-surge20], [ELR 230.67 in 2026][elr-230-67]. |
| Working space (110.26) | Clear space in front of equipment someone is likely to check, adjust, service or maintain while it's energized, set by voltage and what's behind you. | Not checked for 110.26 itself. 690.7 now says the PV maximum dc voltage is the voltage to use for working space. | Not checked. | Inverters, battery cabinets, disconnects and charger gear get that clear space when they're likely to be worked on energized. Ask the inspector how they read it for the gear on your job. Garage layouts and parking spots cause most of the trouble. | Believed to match; check your book. [NFPA 2020 PV draft][pv20]. |

## The 2026 edition

We have **not checked** the 2026 NEC against the rows above. Some areas
began adopting it in 2026. Colorado's electrical board, for one, adopted it
effective August 1, 2026 ([state notice][co-2026], read December 18, 2026).
EC&M's summary of the 2026 changes says load calculations moved out of
Article 220 into a new Article 120, and energy management moved out of
Article 750 into a new Article 130 ([EC&M 2026][ecm26]). If your job is
under 2026, read the book directly and treat every row here as "not
checked."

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

These come from Fieldcraft's [local code sources](../../docs/local-sources.md).
Each was read again on the authority's own page on December 18, 2026:

- **Chicago.** The city code adopts the 2017 NEC with its own Title 14E
  changes, with the switch on March 1, 2018. A newer national edition
  doesn't change that. Chicago decides when it moves.
- **Unincorporated DuPage County, Illinois.** The county is on a 2020 base
  and moves to 2023 on January 1, 2027. A job across that date needs the
  rule's date event from the permit. The towns inside the county each have
  their own adoption, and several are on different editions.
- **Commerce City, Colorado.** The city's page applies its 2023 adoption to
  permits applied for after August 1, 2023. See the
  [job code profile](../calculations/job-code-profile.md#worked-example-from-commerce-city-colorado).
  The state adopted the 2026 NEC effective August 1, 2026, and the city's
  page didn't mention 2026 when we read it. For a permit applied for now,
  ask the city which edition applies.

Those three show the pattern. A big city can stay on an older book on
purpose. A county and the towns inside it can differ. A city can lag its
own state. The date that counts is the one the adoption rule names, not the
day you start work.

[ev20]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2020_NEC_P12_FD_FRStatements.pdf
[ev23]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2022_NEC_P12_SD_SRStatements.pdf
[pv20]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2020_NEC_P04_FD_FRStatements.pdf
[pv23]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2022_NEC_P04_SD_SRStatements.pdf
[ess20]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2020_NEC_P13_FD_FRStatements.pdf
[ess23]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2022_NEC_P13_SD_SRStatements.pdf
[svc20]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2020_NEC_P10_FD_FRStatements.pdf
[svc23]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2022_NEC_P10_SD_SRStatements.pdf
[calc20]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2019_NEC_P02_SD_SRStatements.pdf
[calc23]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2022_NEC_P02_SD_SRStatements.pdf
[iaei17]: https://iaeimagazine.org/columns/photovoltaic/sleeker-clearer-more-understandable-pv-in-the-2017-nec-part-2/
[iaei20]: https://iaeimagazine.org/columns/photovoltaic/the-2020-national-electrical-code-and-pv-systems/
[iaei23]: https://iaeimagazine.org/columns/photovoltaic/2023-national-electrical-code-and-photovoltaic-power-systems
[hp187]: https://ressupply.com/homepower/HP187_pg48_Mehalic.pdf
[ecm-home23]: https://www.ecmweb.com/national-electrical-code/article/55236056/five-ways-the-2023-nec-is-impacting-the-electrified-home
[ecm-ess23]: https://ecmweb.com/national-electrical-code/article/21281761/top-changes-in-the-2023-nec-for-energy-storage-systems
[ecm-surge20]: https://ecmweb.com/power-quality-reliability/surge-protection/article/21179291/what-the-2020-nec-surge-protection-mandates-mean
[ecm26]: https://ecmweb.com/national-electrical-code/article/55330438/top-25-changes-to-the-2026-national-electrical-code
[mh-220-70]: https://www.mikeholt.com/files/PDF/23_CC_220.70%20.pdf
[mh-625-1]: https://www.mikeholt.com/files/PDF/23_UNEC2_625.1.pdf
[mh-230-67]: https://www.mikeholt.com/files/PDF/20CC_230.67.pdf
[elr-210-17]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=25
[elr-625-2]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=366
[elr-625-42]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=1534
[elr-625-49]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=1535
[elr-230-67]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=1872
[elr-480]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=1950
[co-2026]: https://content.govdelivery.com/accounts/CODORA/bulletins/42d1c89
[ca-bsc]: https://www.dgs.ca.gov/-/media/Divisions/BSC/06-News/Information-Bulletins/BSC-Bulletin-20-01-FINAL.pdf
[tia-1767]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/Proposed_TIA_1767_NFPA_70.pdf
[mh-625-40]: https://www.mikeholt.com/files/PDF/23_UNEC2_625.40.pdf
[elr-625-adj]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=954
[expertce-625]: https://expertce.com/courses/electricians-guide-for-nec-2023/lessons/how-do-2023-nec-changes-affect-evse-load-calculations-and-adjustable-settings/
[expertce-220-70]: https://expertce.com/courses/electricians-guide-for-nec-2023/lessons/how-does-the-2023-nec-handle-load-calculations-with-energy-management-systems/
[wa-sbcc]: https://sbcc.wa.gov/sites/default/files/2021-08/02%29%20Load%20Management%20System_Examples.pdf
[elr-690-7-17]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=961.1
[elr-690-7]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=377
[elr-690-31g]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=1556
[elr-690-12]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=379
[elr-690-12c]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=380
[elr-690-12-23]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=1549
[mh-690-12-17]: https://www.mikeholt.com/instructor2/img/product/pdf/17SOLB-1476-sample.pdf
[mh-690-12-20]: https://www.mikeholt.com/files/PDF/20SOLAR_690.12.pdf
[elr-705-12]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=972
[elr-705-11-20]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=1564
[elr-705-11-23]: https://www.electricallicenserenewal.com/Electrical-Continuing-Education-Courses/NEC-Content.php?sectionID=1565
[iaei-interconnect]: https://iaeimagazine.org/magazine/features/renewables/pv-system-and-utility-interconnects
[mh-705-13]: https://www.mikeholt.com/files/PDF/20_SOLAR_705.13.pdf
[pv-pi22]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2022_NEC_P04_FD_PIResponses.pdf
[pv-pi25]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2025_NEC_P04_FD_PIResponses.pdf
[cpuc-706]: https://webproda.cpuc.ca.gov/-/media/cpuc-website/divisions/safety-policy-division/documents/fire-marshal-ess-code-2017.pdf
[iaei-706]: https://iaeimagazine.org/2019/2019march/energy-storage-systems-nec-article-706/
[nc-osfm]: https://ncosfm.gov/electrical/articles-702-705-706-710-optional-standby-systems-stand-alone-systems-energy-storage-systems/open
[icc-irc21]: https://codes.iccsafe.org/content/IRC2021P2/chapter-3-building-planning
[icc-ifc21]: https://codes.iccsafe.org/content/IFC2021P2/chapter-12-energy-systems
