# 2017 ordinary commercial service study

**FAILED COMPARISONS: Direct service protection**

National study. A local service decision requires the job jurisdiction.

## Checks that need attention

- [FAIL] Direct service protection. 200 A candidate; needs 112.34 A with the phase angles and 113.92 A added straight (phase A); 180 A conductor/equipment ceiling

## The answer

- **study edition** NEC 2017
- **phase fundamental (A)** {'A': '72.744899786949', 'B': '49.86439125233', 'C': '53.700822653066'}
- **neutral fundamental (A)** 24.292164088675
- **phase pre adjustment floors (A)** {'A': '113.91826923077', 'B': '64.657852564103', 'C': '74.309455128206'}
- **phase post adjustment loads (A)** {'A': '98.534615384616', 'B': '58.559615384616', 'C': '64.480897435898'}
- **phase pre adjustment with angles (A)** {'A': '112.340613481333', 'B': '64.007473327686', 'C': '69.461107237476'}
- **phase post adjustment with angles (A)** {'A': '97.272490785067', 'B': '58.039311995482', 'C': '60.602219123314'}
- **conservative neutral requirement (A)** 171.275
- **current carrying conductors** 4
- **phase terminal ampacity (A)** 200
- **phase adjusted ampacity (A)** 180
- **neutral terminal ampacity (A)** 200
- **neutral adjusted ampacity (A)** 180
- **grounded conductor minimum size** 4

## Checks

- [PASS] Phase conductor at terminals. 200 A compared with 112.34 A with the phase angles and 113.92 A added straight (phase A)
- [PASS] Phase conductor after adjustment. 180 A compared with 97.27 A with the phase angles and 98.53 A added straight (phase A)
- [PASS] Neutral conductor at terminals and after adjustment. 180 A compared with 171.28 A
- [PASS] Grounded conductor minimum size. 3/0 AWG copper compared with 4 AWG copper minimum from Table 250.102(C)(1)
- [PASS] Device interrupting rating. 200000 A versus 13900 A
- [PASS] Equipment SCCR threshold. 42000 A versus 13900 A

## Watch for

- Scope: one ordinary ABC wye service. Separate utility, equipment and installation review is required.
- The Article 220 demands and neutral minimum are independently supplied. Each phase is worked two ways: with the phase angles, the way a panel schedule counts a phase, and with every load's current added straight, a safe bound. A phase comparison passes only on the straight sum and fails on the figure with the angles; between the two it is MARGINAL and goes to the engineer. The neutral passes only on the straight sum over all three phases, fails only when it cannot carry the heaviest one phase or the supplied minimum, and takes no allowed neutral reduction. Next-size and series-rating exceptions are outside this method.

NEC 2017 Service load and rating (Article 220, 230.42(A) and (B), 230.79(D)): reviewed
- Printed 70-87 and 70-90. https://link.nfpa.org/free-access/publications/70/2017
- Sourced demands, continuous load, adjusted ampacity and the ordinary service minimum.

NEC 2017 Neutral sizing (220.61(A), 230.42(C), 250.24(C)(1)): reviewed
- Printed 70-73, 70-88 and 70-107. https://link.nfpa.org/free-access/publications/70/2017
- Conservative unreduced load and a separate minimum conductor size. No neutral reduction.

NEC 2017 Current-carrying conductor count (310.15(B)(3)(a) and (c), 310.15(B)(5)(a) and (c)): reviewed
- Article 310. https://link.nfpa.org/free-access/publications/70/2017
- Confirm the design ambient and whether the neutral counts for the actual load and wiring arrangement.

NEC 2017 Direct service protection (230.90(A)): reviewed
- Printed 70-90 and 70-91. https://link.nfpa.org/free-access/publications/70/2017
- Direct protection of each ungrounded conductor within its ampacity. Exceptions excluded.

NEC 2017 Equipment comparison (110.9, 110.10, 110.14(C)): reviewed
- Printed 70-44 and 70-45. https://link.nfpa.org/free-access/publications/70/2017
- Actual-voltage interrupting and SCCR thresholds. Confirm listed 75°C terminations independently.

Code edition: NEC 2017, the edition this study uses for the job.

Selected NEC 2017 reference for ampacity\_cu: https://link.nfpa.org/free-access/publications/70/2017
- Table 310.15(B)(16), copper #8 through 4/0, 75°C and 90°C, NFPA viewer p. 153
- Selected entries checked against the printed 2017 NEC on 2026-11-20

Selected NEC 2017 reference for bundling\_adjustment: https://link.nfpa.org/free-access/publications/70/2017
- Table 310.15(B)(3)(a), 4–6 conductor row for a count of four, NFPA viewer p. 151
- Selected entries checked against the printed 2017 NEC on 2026-11-20

Selected NEC 2017 reference for supply\_side\_bonding\_jumper: https://link.nfpa.org/free-access/publications/70/2017
- Table 250.102(C)(1), copper columns of rows 1–4, NFPA viewer p. 122
- Selected entries checked against the printed 2017 NEC on 2026-11-20

Selected NEC 2017 reference for standard\_ocpd: https://link.nfpa.org/free-access/publications/70/2017
- Table 240.6(A), fixed-trip ratings from 60 through 200 A, NFPA viewer p. 98
- Selected entries checked against the printed 2017 NEC on 2026-11-20

method\_id: commercial-service-study-v7

## What you gave me

- line\_to\_line\_voltage\_v: 208
- line\_to\_neutral\_voltage\_v: 120
- system\_basis: ABC four-wire wye
- load\_basis: Fieldcraft reconstruction from E2.01, not the engineer's phase calculation. Bullhead City Community Park Restroom, bid 25-P-003, sealed electrical drawing sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), permit set issued 2025-09-29, with equipment data from E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1). Each Panel A circuit is placed on the phase or phases the panel schedule prints (connected 8.634 / 5.943 / 6.410 kVA on A / B / C; the sheet rounds to 8.63 / 5.95 / 6.41). Each circuit takes the larger demand treatment the drawing prints for it, E2.01's service demand summary or E1.01's equipment calc column: lighting, exhaust fans, the sign, the water heater and the outdoor unit are continuous (125%); receptacles, refrigerators, ceiling fans and fire alarm loads are 100% (receptacles total 9.66 kVA, under 10 kVA). Line-to-line loads are entered at full line-to-line current on both phases. The total demand is 23.36 kVA against the sheet's 22.6 kVA (22.64 summed). The drawing names the 2017 NEC on E2.01 and Bullhead City adopted the 2017 NEC. Also assumed for this worked example, not the engineer's or UniSource's record: power factor 1 on every row (the drawing gives kVA only, and this study's sizing sums current magnitudes, which do not depend on power factor) and ABC phase sequence. The 208Y/120 V 3-phase 4-wire system is printed on E2.01.
- load\_basis\_edition: 2017
- load\_basis\_established: True
- loads: \[{'connection': 'A-N', 'apparent\_va': '144', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 1 RR EF/LTG, lighting part. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2) prints 0.744 kVA on phase A; E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) puts six 0.1 kVA exhaust fans EF-A1 to EF-A6 on A-1, leaving 0.144 kVA of lighting (E2.01 lighting 0.847 kVA = 0.144 + 0.703). Continuous: E2.01 takes lighting at 125%.'}, {'connection': 'A-N', 'apparent\_va': '600', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 1 exhaust fans EF-A1 to EF-A6, 0.1 kVA each on A-1 per the E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) equipment schedule. E1.01 calculates them at 125% (0.13 kVA each); E2.01 counts them at 100% under other motors. Fieldcraft reconstruction uses the larger, 125%, so continuous.'}, {'connection': 'B-N', 'apparent\_va': '703', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 3 STORGE/EX LTG, 0.703 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). Continuous: E2.01 takes lighting at 125%.'}, {'connection': 'C-N', 'apparent\_va': '600', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 5 CLG. FAN, 0.6 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'connection': 'A-N', 'apparent\_va': '900', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 7 CLG. FAN, 0.9 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'connection': 'B-N', 'apparent\_va': '360', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 9 EXT.REC.GFCI, 0.36 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles 9.66 kVA at 100% (under 10 kVA).'}, {'connection': 'C-N', 'apparent\_va': '360', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 11 EXT.REC.GFCI, 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'A-N', 'apparent\_va': '540', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 2 CUSTODIAL STR REC., 0.54 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'B-N', 'apparent\_va': '540', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 4 DRY STR REC., 0.54 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'C-N', 'apparent\_va': '360', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 6 T.M.B. REC., 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'A-N', 'apparent\_va': '1200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 8 BLDG.SIGN., 1.2 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 continuous 1.2 kVA at 125%.'}, {'connection': 'B-N', 'apparent\_va': '200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 10 FACP, 0.2 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'connection': 'C-N', 'apparent\_va': '200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 12 TAMPER &amp; FLOW, 0.2 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'connection': 'A-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 14 MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 counts it in receptacles at 100%.'}, {'connection': 'B-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 16 MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'C-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 18 MISC. REF., 1.5 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'A-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 20 FUTURE MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'B-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 22 FUTURE MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'C-A', 'apparent\_va': '4500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckts 35/37 WH-A water heater, 30/2, 2.25 kVA on phases C and A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 21.63 A, 4.5 kVA, calc 5.63 kVA. E2.01 takes it as the largest motor at 125%, so continuous.'}, {'connection': 'B-C', 'apparent\_va': '2290', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': "Ckts 39/41 OU-A1 outdoor unit, 20/2, 1.14 kVA on phases B and C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 11 A, 2.29 kVA, calc 2.86 kVA at 125%. E2.01 counts it at 100% under other motors; Fieldcraft reconstruction uses the larger, E1.01's 2.29 kVA at 125%, so continuous."}\]
- phase\_harmonic\_bound\_a: {'A': '23.7', 'B': '7.525', 'C': '6.67'}
- neutral\_harmonic\_bound\_a: 37.895
- harmonic\_basis: Assumed for this worked example; not the engineer's or UniSource's record. The drawing gives no harmonic data. Conservative stated bound: every line-to-neutral electronic or fan load (lighting, exhaust fans, ceiling fans, sign, fire alarm panel, tamper and flow) is taken to draw harmonic RMS current equal to its full fundamental current (100% distortion, well above typical LED-driver figures). Phase A 2,844 VA / 120 V = 23.7 A; phase B 903 VA / 120 V = 7.525 A; phase C 800 VA / 120 V = 6.667 A, rounded up to 6.67 A. All of it is taken as triplen, so it adds in the neutral: 23.7 + 7.525 + 6.67 = 37.895 A. Receptacle and refrigerator circuits are taken as linear, and the 208 V water heater and outdoor unit put no current on the neutral.
- installation\_basis: Assumed for this worked example; not the engineer's or UniSource's record. From the drawing: service conductors 2-inch conduit, 3 #3/0 + #3/0 N + #4 G copper per the E2.01 feeder schedule (200 A, feeding the SES); copper per general note D; 75 C terminations for 1/0 and larger per the feeder schedule's sizing method; feeders below grade or in ceiling space and never in direct sun per general note C; one 200 A, 208/120 V, 3-phase 4-wire NEMA-3R service entrance section. Assumed: one ordinary service under 230.79(D), 90 C insulation (THWN-2; the drawing names no insulation), 30 C design ambient for the underground service run (Bullhead City summer air is far hotter, so any length in hot air would need a correction this method does not cover), the neutral counted as a current-carrying conductor because nonlinear loads are assumed above (four current-carrying conductors), and Bullhead City's local amendments to the 2017 NEC not reviewed.
- ordinary\_installation\_confirmed: True
- phase\_conductor\_size: 3/0
- neutral\_conductor\_size: 3/0
- ambient\_c: 30
- current\_carrying\_conductors: 4
- neutral\_minimum\_a: 57.25
- neutral\_minimum\_basis: Fieldcraft reconstruction from E2.01 under 220.61(A), not the engineer's neutral calculation: the largest phase's line-to-neutral demand with no 220.61(B) reduction. Phase A line-to-neutral: continuous 144 + 600 + 1,200 = 1,944 VA x 1.25 = 2,430 VA, plus noncontinuous 900 + 540 + 1,500 + 1,500 = 4,440 VA, total 6,870 VA / 120 V = 57.25 A. E2.01 prints NEUTRAL 100% for Panel A and a full-size #3/0 service neutral.
- service\_device\_a: 200
- service\_equipment\_limit\_a: 200
- device\_basis: Sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), one-line: service entrance section 200 A, 208/120 V, 3-phase 4-wire, NEMA-3R, with a 200 A 3P 200AF fused disconnect, fuse class 'LPN-RK'. Taken as listed fixed-trip protection directly protecting the service conductors under 230.90(A), with no next-size or other exception credit. The 200 A equipment limit is the SES rating printed on E2.01. The approved gear submittal was not reviewed.
- fault: {'available\_a': '13900', 'interrupting\_a': '200000', 'equipment\_sccr\_a': '42000', 'complete\_terminal\_basis\_confirmed': True, 'source': "Available fault 13,900 A: sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), one-line note 'AVAILABLE FAULT PER UNISOURCE = 13,900 A.I.C. SYMM.' and the fault current schedule (SES, 120 V, utility fault 13,900). Equipment SCCR 42,000 A: E2.01 'BRACED @ 42,000 A.I.C.' and the schedule's SES AIC rating 42,000. Device interrupting rating 200,000 A: assumed for this worked example from the fuse class printed on E2.01 (Class R, 'LPN-RK'), whose listed interrupting rating is at least 200,000 A; the approved submittal was not seen. Also assumed for this worked example, not the engineer's or UniSource's record: that UniSource's 13,900 A is the maximum at these service terminals and that both ratings apply to the installed device and gear at 208 V."}
- nec\_edition: 2017

## The work

- 1\. Conservative neutral sizing bound
  Sum line-to-neutral current magnitudes with continuous and harmonic allowances, then compare with the sourced minimum
  171.28 A versus 57.25 A
  \= 171.28 A
- 2\. Phase currents, two ways
  With the phase angles: 1.25 x (\|continuous phasor sum\| + harmonic) + \|noncontinuous phasor sum\| at the terminals, and \|continuous\| + \|noncontinuous\| + harmonic after adjustment. Added straight: the same with every load's current magnitude summed, the safe bound.
  phase A: 112.34 A with the angles, 113.92 A straight; after adjustment 97.27 A and 98.53 A
- 3\. Apply the confirmed conductor count
  Three phase conductors and the neutral counted for adjustment.
  4 current-carrying conductors
- 4\. Apply conductor adjustment
  90°C ampacity × conductor-count factor
  0.8

This is an electrician's study. It is not a stamped design, and the
inspector and the engineer of record still decide.
