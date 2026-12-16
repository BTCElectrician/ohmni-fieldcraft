# Panel schedule to study loads, NEC 2017

**CODE CHECK ON HOLD. The numbers below are provisional.**
- The calculator identified an unresolved prerequisite. See the checks.

## Checks that need attention

- [HOLD] Neutral exclusion from conductor count. The schedule suggests three current-carrying conductors, but the modeled neutral harmonic allowance is 18.95 A. Verify neutral treatment and the harmonic basis before using a three-conductor service comparison. Do not replace the allowance with zero.

## The answer

- **code decision** On hold. Arithmetic and conclusions below are provisional.
- **connected VA by phase** {'A': '8634', 'B': '5948', 'C': '6415'}
- **demand VA by phase** {'A': '9682.5', 'B': '6410', 'C': '7263.75'}
- **receptacle connected (VA)** 9660
- **receptacle demand (VA)** 9660
- **nonlinear share** {'connected load': '21.7%', 'demand load': '22.3%', 'line-to-neutral connected load': '32.0%'}
- **current carrying conductors** 3
- **current carrying conductors reason** Nonlinear load is not the major portion (more than half) by any measure: 21.7% of the 20.997 kVA connected load (4.547 kVA nonlinear); 22.3% of the 23.357 kVA demand load (5.209 kVA nonlinear); 32.0% of the 14.207 kVA line-to-neutral connected load (4.547 kVA nonlinear). Under NEC 2017 310.15(B)(5)(a) and (c) the neutral of this 3-phase 4-wire wye carries mainly the unbalanced current and is not counted, so the count is 3.
- **study load rows** 20

## Watch for

- The continuous, nonlinear and receptacle marks are the reader's judgment from the drawing. Check them against the schedule and notes before relying on the study.
- Merge commercial\_service\_study\_input into the commercial-service-study input with the same nec\_edition or jurisdiction. Conductors, terminals, insulation, ambient, the service device and fault data still come from the drawing or are labeled assumed there.

Code edition: NEC 2017, the edition this study uses for the job.

method\_id: panel-schedule-loads-v1

commercial\_service\_study\_input: {'line\_to\_line\_voltage\_v': '208', 'line\_to\_neutral\_voltage\_v': '120', 'system\_basis': 'ABC four-wire wye', 'load\_basis': "Fieldcraft reconstruction from E2.01, the Panel A schedule of the Bullhead City Community Park Restroom sealed electrical drawings, bid 25-P-003 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), permit set issued 2025-09-29, with equipment data from E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1), not the engineer's phase calculation. Each circuit is placed on the phase or phases the schedule prints (connected 8.634 / 5.948 / 6.415 kVA on A / B / C). Continuous, nonlinear and receptacle marks were read from the drawing for each row (see each row's source); continuous rows take 125% in the study. Receptacle rows total 9660 VA; NEC 2017 Table 220.44 takes the first 10,000 VA at 100% and the rest at 50%, 9660 VA, shared in proportion. Line-to-line loads are entered at full line-to-line current on both phases; three-pole loads as three equal line-to-line legs. Assumed where a row gives none: power factor 1 (the schedule gives VA only, and the study's sizing sums current magnitudes). Total demand used: 23.357 kVA.", 'load\_basis\_edition': 2017, 'load\_basis\_established': True, 'loads': \[{'connection': 'A-N', 'apparent\_va': '144', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 1 RR EF/LTG, lighting part. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2) prints 0.744 kVA on phase A; E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) puts six 0.1 kVA exhaust fans EF-A1 to EF-A6 on A-1, leaving 0.144 kVA of lighting (E2.01 lighting 0.847 kVA = 0.144 + 0.703). Continuous: E2.01 takes lighting at 125%.'}, {'connection': 'A-N', 'apparent\_va': '600', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 1 exhaust fans EF-A1 to EF-A6, 0.1 kVA each on A-1 per the E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) equipment schedule. E1.01 calculates them at 125% (0.13 kVA each); E2.01 counts them at 100% under other motors. Fieldcraft reconstruction uses the larger, 125%, so continuous.'}, {'connection': 'B-N', 'apparent\_va': '703', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 3 STORGE/EX LTG, 0.703 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). Continuous: E2.01 takes lighting at 125%.'}, {'connection': 'C-N', 'apparent\_va': '600', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 5 CLG. FAN, 0.6 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'connection': 'A-N', 'apparent\_va': '900', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 7 CLG. FAN, 0.9 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'connection': 'B-N', 'apparent\_va': '360', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 9 EXT.REC.GFCI, 0.36 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles 9.66 kVA at 100% (under 10 kVA).'}, {'connection': 'C-N', 'apparent\_va': '360', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 11 EXT.REC.GFCI, 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'A-N', 'apparent\_va': '540', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 2 CUSTODIAL STR REC., 0.54 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'B-N', 'apparent\_va': '540', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 4 DRY STR REC., 0.54 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'C-N', 'apparent\_va': '360', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 6 T.M.B. REC., 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'A-N', 'apparent\_va': '1200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 8 BLDG.SIGN., 1.2 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 continuous 1.2 kVA at 125%.'}, {'connection': 'B-N', 'apparent\_va': '200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 10 FACP, 0.2 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'connection': 'C-N', 'apparent\_va': '200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 12 TAMPER &amp; FLOW, 0.2 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'connection': 'A-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 14 MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 counts it in receptacles at 100%.'}, {'connection': 'B-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 16 MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'C-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 18 MISC. REF., 1.5 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'A-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 20 FUTURE MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'B-N', 'apparent\_va': '1500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 22 FUTURE MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'C-A', 'apparent\_va': '4500', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'Ckts 35/37 WH-A water heater, 30/2, 2.25 kVA on phases C and A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 21.63 A, 4.5 kVA, calc 5.63 kVA. E2.01 takes it as the largest motor at 125%, so continuous.'}, {'connection': 'B-C', 'apparent\_va': '2290', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': "Ckts 39/41 OU-A1 outdoor unit, 20/2, 1.14 kVA on phases B and C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 11 A, 2.29 kVA, calc 2.86 kVA at 125%. E2.01 counts it at 100% under other motors; Fieldcraft reconstruction uses the larger, E1.01's 2.29 kVA at 125%, so continuous."}\], 'phase\_harmonic\_bound\_a': {'A': '11.85', 'B': '3.7625', 'C': '3.34'}, 'neutral\_harmonic\_bound\_a': '18.95', 'harmonic\_basis': "Assumed by Fieldcraft's panel-schedule-loads method; not the engineer's or utility's record. The drawing gives no harmonic data. Allowance: harmonic RMS current equal to 50% of the fundamental current of the rows marked nonlinear, from their connected load. phase A 23.7 A nonlinear x 0.5 = 11.85 A; phase B 7.525 A nonlinear x 0.5 = 3.7625 A; phase C 6.6667 A nonlinear x 0.5 = 3.34 A. Line-to-line nonlinear rows count on both of their phases. Neutral bound 18.95 A: every line-to-neutral nonlinear allowance is taken as triplen, so the three phases add in the neutral.", 'current\_carrying\_conductors': 3, 'neutral\_minimum\_a': '57.25', 'neutral\_minimum\_basis': "Fieldcraft reconstruction from E2.01, the Panel A schedule of the Bullhead City Community Park Restroom sealed electrical drawings, bid 25-P-003 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), permit set issued 2025-09-29, with equipment data from E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) under 220.61(A), not the engineer's neutral calculation: the largest phase's line-to-neutral demand with continuous rows at 125% and no neutral reduction. Phase A: 6870 VA / 120 V = 57.25 A."}

## What you gave me

- line\_to\_line\_voltage\_v: 208
- line\_to\_neutral\_voltage\_v: 120
- system\_basis: ABC four-wire wye
- schedule\_source: E2.01, the Panel A schedule of the Bullhead City Community Park Restroom sealed electrical drawings, bid 25-P-003 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), permit set issued 2025-09-29, with equipment data from E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1)
- phase\_load\_unit: kVA
- panel\_circuits: \[{'circuit\_number': '1', 'load\_name': 'RR EF/LTG', 'poles': 1, 'phase\_a': '0.144', 'continuous': True, 'nonlinear': True, 'demand\_category': 'none', 'source': 'Ckt 1 RR EF/LTG, lighting part. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2) prints 0.744 kVA on phase A; E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) puts six 0.1 kVA exhaust fans EF-A1 to EF-A6 on A-1, leaving 0.144 kVA of lighting (E2.01 lighting 0.847 kVA = 0.144 + 0.703). Continuous: E2.01 takes lighting at 125%.'}, {'circuit\_number': '1', 'load\_name': 'RR EF/LTG', 'poles': 1, 'phase\_a': '0.6', 'continuous': True, 'nonlinear': True, 'demand\_category': 'none', 'source': 'Ckt 1 exhaust fans EF-A1 to EF-A6, 0.1 kVA each on A-1 per the E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) equipment schedule. E1.01 calculates them at 125% (0.13 kVA each); E2.01 counts them at 100% under other motors. Fieldcraft reconstruction uses the larger, 125%, so continuous.'}, {'circuit\_number': '3', 'load\_name': 'STORGE/EX LTG', 'poles': 1, 'phase\_b': '0.703', 'continuous': True, 'nonlinear': True, 'demand\_category': 'none', 'source': 'Ckt 3 STORGE/EX LTG, 0.703 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). Continuous: E2.01 takes lighting at 125%.'}, {'circuit\_number': '5', 'load\_name': 'CLG. FAN', 'poles': 1, 'phase\_c': '0.6', 'continuous': False, 'nonlinear': True, 'demand\_category': 'none', 'source': 'Ckt 5 CLG. FAN, 0.6 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'circuit\_number': '7', 'load\_name': 'CLG. FAN', 'poles': 1, 'phase\_a': '0.9', 'continuous': False, 'nonlinear': True, 'demand\_category': 'none', 'source': 'Ckt 7 CLG. FAN, 0.9 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'circuit\_number': '9', 'load\_name': 'EXT.REC.GFCI', 'poles': 1, 'phase\_b': '0.36', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 9 EXT.REC.GFCI, 0.36 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles 9.66 kVA at 100% (under 10 kVA).'}, {'circuit\_number': '11', 'load\_name': 'EXT.REC.GFCI', 'poles': 1, 'phase\_c': '0.36', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 11 EXT.REC.GFCI, 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit\_number': '2', 'load\_name': 'CUSTODIAL STR REC.', 'poles': 1, 'phase\_a': '0.54', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 2 CUSTODIAL STR REC., 0.54 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit\_number': '4', 'load\_name': 'DRY STR REC.', 'poles': 1, 'phase\_b': '0.54', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 4 DRY STR REC., 0.54 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit\_number': '6', 'load\_name': 'T.M.B. REC.', 'poles': 1, 'phase\_c': '0.36', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 6 T.M.B. REC., 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit\_number': '8', 'load\_name': 'BLDG.SIGN.', 'poles': 1, 'phase\_a': '1.2', 'continuous': True, 'nonlinear': True, 'demand\_category': 'none', 'source': 'Ckt 8 BLDG.SIGN., 1.2 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 continuous 1.2 kVA at 125%.'}, {'circuit\_number': '10', 'load\_name': 'FACP', 'poles': 1, 'phase\_b': '0.2', 'continuous': False, 'nonlinear': True, 'demand\_category': 'none', 'source': 'Ckt 10 FACP, 0.2 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'circuit\_number': '12', 'load\_name': 'TAMPER &amp; FLOW', 'poles': 1, 'phase\_c': '0.2', 'continuous': False, 'nonlinear': True, 'demand\_category': 'none', 'source': 'Ckt 12 TAMPER &amp; FLOW, 0.2 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'circuit\_number': '14', 'load\_name': 'MISC. REF.', 'poles': 1, 'phase\_a': '1.5', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 14 MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 counts it in receptacles at 100%.'}, {'circuit\_number': '16', 'load\_name': 'MISC. REF.', 'poles': 1, 'phase\_b': '1.5', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 16 MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit\_number': '18', 'load\_name': 'MISC. REF.', 'poles': 1, 'phase\_c': '1.5', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 18 MISC. REF., 1.5 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit\_number': '20', 'load\_name': 'FUTURE MISC. REF.', 'poles': 1, 'phase\_a': '1.5', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 20 FUTURE MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit\_number': '22', 'load\_name': 'FUTURE MISC. REF.', 'poles': 1, 'phase\_b': '1.5', 'continuous': False, 'nonlinear': False, 'demand\_category': 'receptacle', 'source': 'Ckt 22 FUTURE MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit\_number': '35/37', 'load\_name': 'WH-A', 'poles': 2, 'trip': '30', 'phase\_c': '2.25', 'phase\_a': '2.25', 'continuous': True, 'nonlinear': False, 'demand\_category': 'none', 'source': 'Ckts 35/37 WH-A water heater, 30/2, 2.25 kVA on phases C and A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 21.63 A, 4.5 kVA, calc 5.63 kVA. E2.01 takes it as the largest motor at 125%, so continuous.'}, {'circuit\_number': '39/41', 'load\_name': 'OU-A1', 'poles': 2, 'trip': '20', 'phase\_b': '1.145', 'phase\_c': '1.145', 'continuous': True, 'nonlinear': False, 'demand\_category': 'none', 'source': "Ckts 39/41 OU-A1 outdoor unit, 20/2, 1.14 kVA on phases B and C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 11 A, 2.29 kVA, calc 2.86 kVA at 125%. E2.01 counts it at 100% under other motors; Fieldcraft reconstruction uses the larger, E1.01's 2.29 kVA at 125%, so continuous."}\]
- nec\_edition: 2017

## The work

- 1\. Receptacle demand, NEC 2017 Table 220.44
  first 10,000 VA at 100%, the remainder at 50%, shared across the receptacle rows in proportion
  9660 VA connected
  \= 9660 VA demand
- 2\. Row 1 (ckt 1 RR EF/LTG): A-N, line to neutral
  continuous, nonlinear, full value
  A 144 VA
  \= 144 VA per study row
- 3\. Row 2 (ckt 1 RR EF/LTG): A-N, line to neutral
  continuous, nonlinear, full value
  A 600 VA
  \= 600 VA per study row
- 4\. Row 3 (ckt 3 STORGE/EX LTG): B-N, line to neutral
  continuous, nonlinear, full value
  B 703 VA
  \= 703 VA per study row
- 5\. Row 4 (ckt 5 CLG. FAN): C-N, line to neutral
  noncontinuous, nonlinear, full value
  C 600 VA
  \= 600 VA per study row
- 6\. Row 5 (ckt 7 CLG. FAN): A-N, line to neutral
  noncontinuous, nonlinear, full value
  A 900 VA
  \= 900 VA per study row
- 7\. Row 6 (ckt 9 EXT.REC.GFCI): B-N, line to neutral
  noncontinuous, linear, receptacle demand
  B 360 VA
  \= 360 VA per study row
- 8\. Row 7 (ckt 11 EXT.REC.GFCI): C-N, line to neutral
  noncontinuous, linear, receptacle demand
  C 360 VA
  \= 360 VA per study row
- 9\. Row 8 (ckt 2 CUSTODIAL STR REC.): A-N, line to neutral
  noncontinuous, linear, receptacle demand
  A 540 VA
  \= 540 VA per study row
- 10\. Row 9 (ckt 4 DRY STR REC.): B-N, line to neutral
  noncontinuous, linear, receptacle demand
  B 540 VA
  \= 540 VA per study row
- 11\. Row 10 (ckt 6 T.M.B. REC.): C-N, line to neutral
  noncontinuous, linear, receptacle demand
  C 360 VA
  \= 360 VA per study row
- 12\. Row 11 (ckt 8 BLDG.SIGN.): A-N, line to neutral
  continuous, nonlinear, full value
  A 1200 VA
  \= 1200 VA per study row
- 13\. Row 12 (ckt 10 FACP): B-N, line to neutral
  noncontinuous, nonlinear, full value
  B 200 VA
  \= 200 VA per study row
- 14\. Row 13 (ckt 12 TAMPER &amp; FLOW): C-N, line to neutral
  noncontinuous, nonlinear, full value
  C 200 VA
  \= 200 VA per study row
- 15\. Row 14 (ckt 14 MISC. REF.): A-N, line to neutral
  noncontinuous, linear, receptacle demand
  A 1500 VA
  \= 1500 VA per study row
- 16\. Row 15 (ckt 16 MISC. REF.): B-N, line to neutral
  noncontinuous, linear, receptacle demand
  B 1500 VA
  \= 1500 VA per study row
- 17\. Row 16 (ckt 18 MISC. REF.): C-N, line to neutral
  noncontinuous, linear, receptacle demand
  C 1500 VA
  \= 1500 VA per study row
- 18\. Row 17 (ckt 20 FUTURE MISC. REF.): A-N, line to neutral
  noncontinuous, linear, receptacle demand
  A 1500 VA
  \= 1500 VA per study row
- 19\. Row 18 (ckt 22 FUTURE MISC. REF.): B-N, line to neutral
  noncontinuous, linear, receptacle demand
  B 1500 VA
  \= 1500 VA per study row
- 20\. Row 19 (ckt 35/37 WH-A): C-A, line to line
  continuous, linear, full value
  A 2250 VA + C 2250 VA
  \= 4500 VA per study row
- 21\. Row 20 (ckt 39/41 OU-A1): B-C, line to line
  continuous, linear, full value
  B 1145 VA + C 1145 VA
  \= 2290 VA per study row
- 22\. Nonlinear share and current-carrying conductors
  neutral counts when nonlinear load is more than half by any measure
  21.7% of the 20.997 kVA connected load (4.547 kVA nonlinear); 22.3% of the 23.357 kVA demand load (5.209 kVA nonlinear); 32.0% of the 14.207 kVA line-to-neutral connected load (4.547 kVA nonlinear)
  \= 3 current-carrying conductors

This is an electrician's study. It is not a stamped design, and the
inspector and the engineer of record still decide.
