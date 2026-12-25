# 2017 ordinary commercial service study

National study. A local service decision requires the job jurisdiction.

## The answer

- **study edition** NEC 2017
- **phase fundamental (A)** {'A': '72.744899786949', 'B': '49.86439125233', 'C': '53.700822653066'}
- **neutral fundamental (A)** 24.292164088675
- **phase pre adjustment floors (A)** {'A': '99.10576923077', 'B': '59.954727564103', 'C': '70.146955128206'}
- **phase post adjustment loads (A)** {'A': '86.684615384616', 'B': '54.797115384616', 'C': '61.150897435898'}
- **phase pre adjustment with angles (A)** {'A': '97.528113481333', 'B': '59.304348327686', 'C': '65.298607237476'}
- **phase post adjustment with angles (A)** {'A': '85.422490785067', 'B': '54.276811995482', 'C': '57.272219123314'}
- **conservative neutral requirement (A)** 123.90625
- **current carrying conductors** 3
- **phase terminal ampacity (A)** 200
- **phase adjusted ampacity (A)** 225
- **neutral terminal ampacity (A)** 200
- **neutral adjusted ampacity (A)** 225
- **grounded conductor minimum size** 4

## Checks

- [PASS] Phase conductor at terminals. 200 A compared with 97.53 A with the phase angles and 99.11 A added straight (phase A)
- [PASS] Phase conductor after adjustment. 225 A compared with 85.42 A with the phase angles and 86.68 A added straight (phase A)
- [PASS] Neutral conductor at terminals and after adjustment. 200 A compared with 123.91 A
- [PASS] Grounded conductor minimum size. 3/0 AWG copper compared with 4 AWG copper minimum from Table 250.102(C)(1)
- [PASS] Direct service protection. 200 A candidate; needs 97.53 A with the phase angles and 99.11 A added straight (phase A); 200 A conductor/equipment ceiling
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
- phase\_harmonic\_bound\_a: {'A': '11.85', 'B': '3.7625', 'C': '3.34'}
- neutral\_harmonic\_bound\_a: 0
- harmonic\_basis: Assumed for this worked example; not the engineer's or UniSource's record. The drawing gives no harmonic data. The nonlinear loads (lighting, fans, sign, fire alarm panel, tamper and flow) are a minor share of this service: Nonlinear share from the printed Panel A rows on E2.01: lighting 0.847 kVA (ckt 1 lighting 0.144 + ckt 3 0.703), exhaust fans 0.6, ceiling fans 0.9 + 0.6, sign 1.2, fire alarm panel 0.2 and tamper and flow 0.2 = 4.547 kVA, with every fan counted as nonlinear to stay on the safe side. That is 21.7% of the 20.987 kVA connected (8.634 + 5.943 + 6.410; the sheet prints 21), 22.3% of the 23.36 kVA demand used here (5.21 kVA), and 32.0% of the 14.207 kVA that is connected line to neutral. The water heater and outdoor unit are 208 V line-to-line loads with no neutral current; receptacles and refrigerators are treated as linear. Phase bounds: a generous allowance of harmonic RMS current equal to 50% of those loads' fundamental current, above typical LED-driver distortion. Phase A 2,844 VA / 120 V = 23.7 A x 0.5 = 11.85 A; phase B 903 VA / 120 V = 7.525 A x 0.5 = 3.7625 A; phase C 800 VA / 120 V = 6.667 A x 0.5 = 3.333 A, rounded up to 3.34 A. Neutral bound 0: with nonlinear loads not the major portion, 310.15(B)(5)(a) and (c) treat the neutral as carrying only the unbalanced current, and this method's three-conductor path requires a zero neutral harmonic bound. The real triplen current from these loads is small but not zero: adding all three phase allowances to the neutral would raise its bound by about 1.25 x 18.95 = 23.7 A, still far under the 3/0 neutral's ampacity.
- installation\_basis: Assumed for this worked example; not the engineer's or UniSource's record. From the drawing: service conductors 2-inch conduit, 3 #3/0 + #3/0 N + #4 G copper per the E2.01 feeder schedule (200 A, feeding the SES); copper per general note D; 75 C terminations for 1/0 and larger per the feeder schedule's sizing method; feeders below grade or in ceiling space and never in direct sun per general note C; one 200 A, 208/120 V, 3-phase 4-wire NEMA-3R service entrance section. Assumed: one ordinary service under 230.79(D), 90 C insulation (THWN-2; the drawing names no insulation), 30 C design ambient for the underground service run (Bullhead City summer air is far hotter, so any length in hot air would need a correction this method does not cover), three current-carrying conductors, with the neutral not counted because nonlinear loads are not the major portion of the load (see neutral\_exclusion\_basis), and Bullhead City's local amendments to the 2017 NEC not reviewed.
- ordinary\_installation\_confirmed: True
- phase\_conductor\_size: 3/0
- neutral\_conductor\_size: 3/0
- ambient\_c: 30
- current\_carrying\_conductors: 3
- neutral\_exclusion\_basis: Fieldcraft reading of E2.01 under 310.15(B)(5)(a) and (c), not the engineer's statement. Nonlinear share from the printed Panel A rows on E2.01: lighting 0.847 kVA (ckt 1 lighting 0.144 + ckt 3 0.703), exhaust fans 0.6, ceiling fans 0.9 + 0.6, sign 1.2, fire alarm panel 0.2 and tamper and flow 0.2 = 4.547 kVA, with every fan counted as nonlinear to stay on the safe side. That is 21.7% of the 20.987 kVA connected (8.634 + 5.943 + 6.410; the sheet prints 21), 22.3% of the 23.36 kVA demand used here (5.21 kVA), and 32.0% of the 14.207 kVA that is connected line to neutral. The water heater and outdoor unit are 208 V line-to-line loads with no neutral current; receptacles and refrigerators are treated as linear. Nonlinear loads are therefore not the major portion (more than half) of the load, so the neutral of this 3-phase 4-wire wye carries mainly the unbalanced current and is not counted. Assumed for this worked example; not the engineer's or UniSource's record.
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
  123.91 A versus 57.25 A
  \= 123.91 A
- 2\. Phase currents, two ways
  With the phase angles: 1.25 x (\|continuous phasor sum\| + harmonic) + \|noncontinuous phasor sum\| at the terminals, and \|continuous\| + \|noncontinuous\| + harmonic after adjustment. Added straight: the same with every load's current magnitude summed, the safe bound.
  phase A: 97.53 A with the angles, 99.11 A straight; after adjustment 85.42 A and 86.68 A
- 3\. Apply the confirmed conductor count
  Three phase conductors with source-confirmed eligibility to exclude the neutral.
  3 current-carrying conductors
- 4\. Apply conductor adjustment
  90°C ampacity × conductor-count factor
  1

This is an electrician's study. It is not a stamped design, and the
inspector and the engineer of record still decide.
