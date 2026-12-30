# Sources for Fieldcraft study tools

All 33 study tools listed here ran with their shipped examples. The tables
show what a person can check independently and where the method or source
numbers came from. A practice result checks the arithmetic or comparison
with those inputs. For a job, confirm the input source, equipment, governing
edition and local amendments before relying on the result.

The examples come from the public [tool catalog](https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/src/ohmni_fieldcraft/services/tools.py).
The [numerical checks](https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/tests/test_study_sources.py) include published
examples, the two catalog product diameters, and rounding boundaries.
Values marked “supplied” come from the request. The software does not check
the authenticity, currency or applicability of a reference typed into a
request.

## Code-based studies

The [new source review](reference-checks.md) checked the original
[2023 NEC](https://link.nfpa.org/free-access/publications/70/2023),
including the service protection rule on printed pages 70-114 and 70-115.
A code-development proposal alone cannot establish the published rule or local
adoption. The examples use authored values unless a source is named.

| Tool | Method source and location | Checked result and limits |
| --- | --- | --- |
| `branch-ampacity-2023` | [2023 NEC][nec] 210.19(A)(1), printed 70-84. [NFPA branch circuit development record][nfpa-branch], Article 210.19(A)(1), Public Input 1823, PDF p. 388. See 2023 NEC 210.19(A)(1) for the ordinary pre-adjustment and adjusted comparisons. | 20 A continuous and 10 A noncontinuous gave a 35 A floor and a separate 30 A adjusted threshold. Supplied 31 A passes only the second check. Actual load classification, conductor ampacity and factors are supplied. |
| `feeder-ampacity` | [2023 NEC][nec] 215.2(A)(1)–(2), printed 70-90. [Source record](../../src/ohmni_fieldcraft/resources/references/feeder-ampacity-2023-v1.json) lists the earlier original inspection and the related NFPA public input. | 80 A continuous plus 40 A noncontinuous gave 140 A before adjustments and 120 A adjusted. Ampacities and factors come from the request. Grounded, parallel, and exception paths require separate review. |
| `feeder-protection-2023` | [2023 NEC][nec] 215.3 and 240.4, 240.6, printed 70-90 and 70-122–124. [Source record](../../src/ohmni_fieldcraft/resources/references/feeder-protection-2023-v1.json). | The authored 53 A device fit the 32.5–55 A ordinary thermal range. Actual product rating, standard sizes, and exception eligibility are supplied. Short-circuit performance stays open. |
| `service-protection-2023` | [2023 NEC][nec] 230.90(A), 110.9, 110.10 and 408.36. [Seattle electrical code quick reference][seattle], printed 65, corroborates the direct 230.90(A) current comparison. [Source record](../../src/ohmni_fieldcraft/resources/references/service-protection-2023-v2.json). | A 70 A supplied device was at the lower end of the 70–80 A conductor range. Supplied 22 kA interrupting rating and 25 kA equipment short-circuit current rating each cleared the supplied 18 kA. Device ratings and maximum fault current at the relevant terminals are separate job inputs. |
| `lighting-load-2023` | [2023 NEC][nec] 220.5(C), 220.11(B), 220.14(D), Tables 220.42(A) and 220.45 and their notes, printed 70-93–95. [Source record](../../src/ohmni_fieldcraft/resources/references/lighting-load-2023-v1.json). | 1,000 ft² at a supplied 2.7 VA/ft² gave 2,700 VA. An authored 87% factor gave 2,349 VA. Look up the actual occupancy, notes and rates. The tool keeps the table-based minimum separate from actual lighting and applies no further continuous-load multiplier. |
| `receptacle-demand-2023` | [2023 NEC][nec] 220.14(I), 220.43, and Table 220.47, printed 70-93–95. [Source record](../../src/ohmni_fieldcraft/resources/references/receptacle-demand-2023-v1.json). | The two authored bands gave 6,643 VA plus 1,269 VA, or 7,912 VA. Office examples separately compare the office area floor. Yoke values, the breakpoint, percentages, and applicability are supplied. |
| `conduit-fill-2023` | [2023 NEC][nec] Chapter 9, Table 1 and notes (1)–(10), printed 70-715. [Source record](../../src/ohmni_fieldcraft/resources/references/conduit-fill-study-2023-v1.json). Round area follows [OpenStax geometry][geometry]. | Four 0.1-inch round entries in a 1-inch bore gave 4% and selected the over-two category. The allowed percentage and actual dimensions are supplied. Special assemblies, nipples, and maximum-count rounding are outside this study. |
| `commercial-feeder-2023` | [2023 NEC][nec] 215.1–2 and 220.11(B), 220.14(D), 220.42(A), 220.43, 220.47, printed 70-90 and 70-93–95. [Source record](../../src/ohmni_fieldcraft/resources/references/commercial-feeder-2023-v1.json). Balanced three-phase conversion follows [Schneider FA101694][transformer]. | Supplied actual lighting gave 3,600 VA against a 2,700 VA minimum. Receptacle demand of 5,984.16 VA at 240 V gave 24.934 A, separate from the 15 A actual lighting current. Exact raw currents feed the comparison when balanced inputs are confirmed. |
| `commercial-service-2023` | [2023 NEC][nec] 230.42(A)(1)–(2), (B), 230.79–80, printed 70-110, 70-113. [Source record](../../src/ohmni_fieldcraft/resources/references/commercial-service-2023-v3.json). | The supported all-others category has a 60 A minimum. A supplied 50 A minimum now stops the comparison. In the shipped example, 39.934 A of maximum load and a supplied 64 A independent service minimum gave a 64 A study threshold. The 64.8 A adjusted conductor capacity and 80 A limiting equipment rating cleared it. Utility capacity and all other service requirements need separate evidence. |
| `commercial-unbalanced-2023` | Fundamental current and triplen harmonic context, [Schneider Electrical Installation Guide][neutral], Fig. G65 and neutral-current discussion. [2023 NEC][nec] 220.61(A)–(C), printed 70-98, and [source record](../../src/ohmni_fieldcraft/resources/references/commercial-unbalanced-2023-v1.json). | In the authored wye case the line currents were about 69.90, 30 and 20 A. The fundamental neutral was about 61.31 A. The separately sourced candidate comparison used 105 A. Harmonics, code minimum, and eligibility for the 220.61(B)(2) reduction must be supplied. |
| `commercial-addition` | [2023 NEC][nec] 220.50(A), 430.24–26 and 430.122(A)–(D), printed 70-95, 70-345, 70-359. [Source record](../../src/ohmni_fieldcraft/resources/references/commercial-addition-v1.json). | The ordinary authored motor group rose from 35 to 67.5 A. The 32.5 A increase at balanced 400 V added about 22.517 kVA of demand. Actual motor or drive current, complete baseline and independent capacity remain job inputs. |

## Power, cable pulling, and quantities

| Tool | Method source and location | Checked result and limits |
| --- | --- | --- |
| `electrical-power` | [Schneider FA101694][transformer], Resolution equations and examples. [U.S. Department of Energy Electrical Science, Volume 3][doe], Module 9, equation 9-4 for power factor. | Published 240 V and 175 A gives 42 kVA single-phase. The published 208 V and 175 A balanced example rounds to 63.05 kVA. Real power requires a supplied power factor. |
| `transformer-capacity` | [Schneider FA101694][transformer], Resolution sizing and amperage examples. | At 75 kVA, balanced 480 V primary and 208 V secondary correspond to about 90.21 A and 208.18 A. Any sizing candidates and reserve are supplied. Special loads and application suitability require separate checks. |
| `motor-start` | [Schneider FA102209][motor-start], Resolution and the cited selection guide page 39, for the quick figure d. The second figure is derived here: with the motor as a fixed impedance behind the transformer, the dip is 1 − \|Zm\| ÷ \|Zt + Zm\| ≤ d ÷ (1 + d) by the triangle inequality, equal only at equal X/R. | The worked inputs give 12% quick and 10.71% with the motor's current falling; both are high for the transformer alone. Locked-rotor current, secondary full-load rating, impedance and any permitted dip come from the request. Starting success and feeder voltage drop remain separate. |
| `voltage-drop-given-impedance` | [Southwire Power Cable Manual][voltage], 4th edition, pp. 6-11–6-14, equations 6-26, 6-27 and 6-30. | Manufacturer example inputs (440 V, 250 A, 750 ft and 0.8 lagging power factor) produce about 23.58 V drop. The tool's 5.36% uses source voltage. The manual also reports regulation using load voltage. Resistance, reactance and any limit must match the job. |
| `conductor-options` | Same [Southwire Power Cable Manual][voltage] equations. The ampacity comparison uses the two supplied ampere values directly. | Candidate 300 A cleared supplied 250 A; 23.58 V is 5.36% of 440 V, above the supplied 5%. No wire ampacity values are looked up. |
| `cable-pull` | [Southwire Power Cable Installation Guide][cable], printed pp. 13 and 15, E-7 and one-cable E-16. | 2 lbf/ft over 100 ft at 0.4 dynamic friction added 80 lbf to 25 lbf incoming. Cable weight, site friction, and equipment limits are supplied. |
| `cable-incline` | [Southwire Power Cable Installation Guide][cable], printed p. 13, E-8–E-9, and p. 15, E-16. | The 30° worked example gave about 194.28 lbf outgoing, including 100 lbf gravity and 69.28 lbf friction. Nonpositive outgoing tension is held because the taut-pull assumption fails. |
| `cable-bend` | [Southwire Power Cable Installation Guide][cable], printed p. 13 E-10, p. 15 E-16, and p. 16 E-20. | The full horizontal-bend equation gave about 196.93 lbf outgoing, divided by a 3 ft bend radius for about 65.64 lbf/ft. Actual dynamic friction, radius, and limits are supplied. |
| `cable-sidewall` | [Southwire Power Cable Installation Guide][cable], printed p. 16 E-20, one cable or one common jacket. | 600 lbf leaving a 3 ft bend gave 200 lbf/ft. The tool makes no pressure-limit comparison without a supplied limit. |
| `cable-route` | [Southwire Power Cable Installation Guide][cable], printed pp. 13, 15–16 and 19. The guide describes segment-by-segment propagation and reviewing the reverse direction. | The example carried 105 lbf from the straight section into the bend and ended at about 196.93 lbf. Nonpositive tension or an exceeded supplied limit stops propagation. Separate reverse geometry, unmodeled bends or changing conditions require review. |
| `load-schedule` | Supplied schedule rows and factors in the [public practice input][catalog]. Multiplies each VA by its stated factor and adds the results. | 10,000 VA at 1 and 5,000 VA at 0.8 totaled 15,000 VA connected and 14,000 VA after the supplied factors. It performs no demand-factor lookup. |
| `unit-convert` | [NIST Handbook 44 Appendix C][nist], pp. C-5–6 and C-11, and [NIST SI prefixes][prefix], section 4.3. | Confirmed 12 in/ft, 27 ft³/yd³, 0.3048 m/international ft and the factor of 1,000 for kilo. The example converts 27 ft³ to 1 yd³. Unsupported pairs are rejected. |
| `concrete-volume` | [OpenStax geometry][geometry], rectangular solid, and [NIST Handbook 44 Appendix C][nist], p. C-6. | 540 ft³ gave 20 yd³, with 2 yd³ extra at the supplied 10% allowance. Displacement, extra volume, and allowance all come from the user. Calculations now retain precision until the final hundredth of a cubic yard. |
| `conduit-fill-picture` | [OpenStax geometry][geometry], circle area. [Belden 2412][belden], pp. 1 and 3 and [Southwire SPEC 10003][spec] p. 2, Table 1 and the [exact Southwire part][part]. | Belden 2412 0061000 is nominally 0.224 in. Southwire 22968278 is approximately 0.132 in. Both lookups were run against those published dimensions. Four 0.132-inch wires in a supplied 0.824-inch bore gave 10.264869%. Limit comparisons retain small positive areas even when the displayed percentage equals the limit. Area alone cannot establish pullability. |
| `rolling-offset` | [OpenStax geometry][geometry], right triangle, and [OpenStax right triangle trigonometry][trig], sine ratio. [Greenlee instructions][greenlee], p. 8, offset multiplier table for field context. | At 3 in rise and 4 in lateral, the true offset is 5 in. At 30° the ideal travel is 10 in. Bender marks, radius, shrink, and clearance are separate field checks. |

The visual catalog keeps the originally reviewed data-sheet revisions. The
current Southwire sheet is revision 1.000.046 and still lists the original
diameter. The current Belden sheet is revision 0.812 and still lists the same
part and diameter. The app does no live revision check at calculation time.

## Drawing and estimate comparisons

These tools compare project records or readings. For a real job the source
is the applicable sheet, schedule, export or estimate line. The linked
examples are authored controls, and this review exercised those records.

| Tool | Source and method | Checked result and limits |
| --- | --- | --- |
| `match-line-count` | Both cited drawing views and their symbol ownership, as in the [public practice input][catalog]. Each mark needs a single owning view. | Three views resolved to two distinct marks with one repeat. An unresolved, repeated or multiply owned mark withholds the comparison. |
| `circuit-crosscheck` | [Public practice input][catalog], plan assignments and schedule. Compares panel and breaker positions for each tag. | Correctly called out the two swapped heater tags. A swap finding flags a conflict for source review. |
| `panel-directory` | [Public practice input][catalog], named panel roster and the rendered schedule cells. Checks missing or unreadable cells, loaded blanks, and repeated descriptions. | The example held when positions 13 and 15 shared one description and another loaded cell was blank. |
| `panel-reconciliation` | [Public practice input][catalog], separate connected and demand VA columns. Subtracts each category sum from its printed total. | LP-1 gave 360 VA gaps in both columns. LP-2 gave a 360 VA connected gap and zero demand gap. The arithmetic cannot assign the cause of a gap. |
| `oracle-panel-rows` | [Public fictional Oracle export](../../examples/oracle-export/sheets/Electrical/fictional-e601/fictional-e601_structured.json), sheet E-601 panel LP. Copies explicit phase cells and groups positions using the available evidence. The lookup requires a compatible existing export. | Four loaded groups were returned, including the two-pole 3/5 row at 2,250 VA on A and C. The example leaves classifications open. Actual drawings remain the source for confirming machine readings. |
| `count-gap` | [Public practice input][catalog], two matched takeoff and estimate lines and supplied rates. | 24 versus 18 gave +6 each. The supplied rates extend that to $510 and 3 hours. Check matching scope, revision and unit before using the difference. |
| `reading-check` | [Public practice input][catalog], two cited readings and the requested quantity. Compares exact text, value, unit and source context. | Held the 12-inch trough versus 3-inch trap seal comparison. Two agreeing readings still require checking the original sheet. |

[belden]: https://catalog.belden.com/techdata/EN/2412_techdata.pdf
[cable]: https://www.southwire.com/medias/sys_master/installation-manuals/installation-manuals/h29/hb6/8887676141598/PowerCableInstallGuidepdf.pdf#page=16
[catalog]: https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/src/ohmni_fieldcraft/services/tools.py
[doe]: https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1011-92_VOL3.pdf#page=70
[geometry]: https://openstax.org/books/prealgebra/pages/c-geometric-formulas
[greenlee]: https://cdn.greenlee.com/resources/media?countryCode=US&key=ecb9fe70-3148-4581-ab7a-8ad45d4cae36&languageCode=en&type=document#page=8
[motor-start]: https://www.se.com/ca/en/faqs/FA102209/
[nec]: https://link.nfpa.org/free-access/publications/70/2023
[neutral]: https://www.electrical-installation.org/enwiki/Sizing_the_neutral_conductor
[nfpa-branch]: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2025_NEC_P02_PISubmittals.pdf#page=388
[nist]: https://www.nist.gov/document/nist-hb-44-2024-appendix-c-general-tables-units-measurement
[part]: https://www.southwire.com/wire-cable/building-wire/thhn-thwn-copper-silicone-free/p/22968278
[prefix]: https://www.nist.gov/pml/special-publication-811/nist-guide-si-chapter-4-two-classes-si-units-and-si-prefixes
[seattle]: https://www.seattle.gov/documents/Departments/SDCI/Codes/2023SECQuickReference.pdf#page=72
[spec]: https://cabletechsupport.southwire.com/en/cablespec/download_cable/?cable=50024&country=US
[transformer]: https://www.se.com/us/en/faqs/FA101694/
[trig]: https://openstax.org/books/precalculus-2e/pages/5-4-right-triangle-trigonometry
[voltage]: https://www.southwire.com/medias/sys_master/installation-manuals/installation-manuals/hc5/hcd/8887676076062/Power-Cable-Installation-Guide-Southwire.pdf#page=68
