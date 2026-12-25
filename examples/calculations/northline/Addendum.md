<img src="../../../docs/assets/fieldcraft.png" width="224" alt="Ohmni Fieldcraft">

# 2023 ordinary commercial service study

**FAILED COMPARISONS: Direct service protection**

National study. A local service decision requires the job jurisdiction.

## Checks that need attention

- [FAIL] Direct service protection. 125 A candidate; needs 149.09 A with the phase angles and 165.19 A added straight (phase A); 125 A conductor/equipment ceiling

## The answer

- **study edition** NEC 2023
- **phase fundamental (A)** {'A': '123.271673440811', 'B': '118.271673440811', 'C': '113.271673440811'}
- **neutral fundamental (A)** 8.660254037844
- **phase pre adjustment floors (A)** {'A': '165.192307692308', 'B': '160.192307692308', 'C': '155.192307692308'}
- **phase post adjustment loads (A)** {'A': '136.153846153847', 'B': '131.153846153847', 'C': '126.153846153847'}
- **phase pre adjustment with angles (A)** {'A': '149.089591801015', 'B': '144.089591801015', 'C': '139.089591801015'}
- **phase post adjustment with angles (A)** {'A': '123.271673440812', 'B': '118.271673440812', 'C': '113.271673440812'}
- **conservative neutral requirement (A)** 120
- **current carrying conductors** 4
- **phase terminal ampacity (A)** 150
- **phase adjusted ampacity (A)** 136
- **neutral terminal ampacity (A)** 150
- **neutral adjusted ampacity (A)** 136
- **grounded conductor minimum size** 6

## Checks

- [MARGINAL] Phase conductor at terminals. MARGINAL: 150 A covers 149.09 A with the phase angles but not 165.19 A added straight (phase A). What settles it: the engineer's demand for phase A. With the phase angles is how a panel schedule counts a phase; added straight is this method's safe bound for loads that may not run together at their stated power factors.
- [MARGINAL] Phase conductor after adjustment. MARGINAL: 136 A covers 123.27 A with the phase angles but not 136.15 A added straight (phase A). What settles it: the engineer's demand for phase A. With the phase angles is how a panel schedule counts a phase; added straight is this method's safe bound for loads that may not run together at their stated power factors.
- [PASS] Neutral conductor at terminals and after adjustment. 136 A compared with 120 A
- [PASS] Grounded conductor minimum size. 1/0 AWG copper compared with 6 AWG copper minimum from Table 250.102(C)(1)
- [PASS] Device interrupting rating. 22000 A versus 10000 A
- [PASS] Equipment SCCR threshold. 25000 A versus 10000 A

## Watch for

- Scope: one ordinary ABC wye service. Separate utility, equipment and installation review is required.
- The Article 220 demands and neutral minimum are independently supplied. Each phase is worked two ways: with the phase angles, the way a panel schedule counts a phase, and with every load's current added straight, a safe bound. A phase comparison passes only on the straight sum and fails on the figure with the angles; between the two it is MARGINAL and goes to the engineer. The neutral passes only on the straight sum over all three phases, fails only when it cannot carry the heaviest one phase or the supplied minimum, and takes no allowed neutral reduction. Next-size and series-rating exceptions are outside this method.

NEC 2023 Service load and rating (Article 220, 230.42(A) and (B), 230.79(D)): reviewed
- Printed 70-110 and 70-113. https://link.nfpa.org/free-access/publications/70/2023
- Sourced demands, continuous load, adjusted ampacity and the ordinary service minimum.

NEC 2023 Neutral sizing (220.61(A), 230.42(C), 250.24(D)(1)): reviewed
- Printed 70-98, 70-110 and 70-140. https://link.nfpa.org/free-access/publications/70/2023
- Conservative unreduced load and a separate minimum conductor size. No neutral reduction.
- NFPA errata: https://docinfofiles.nfpa.org/files/AboutTheCodes/70/Errata%2070\_23\_5.pdf

NEC 2023 Current-carrying conductor count (310.15(B)(2), 310.15(C)(1), 310.15(E)(1) and (3)): reviewed
- Printed 70-184 through 70-186. https://link.nfpa.org/free-access/publications/70/2023
- Confirm the design ambient and whether the neutral counts for the actual load and wiring arrangement.

NEC 2023 Direct service protection (230.90(A)): reviewed
- Printed 70-115. https://link.nfpa.org/free-access/publications/70/2023
- Direct protection of each ungrounded conductor within its ampacity. Exceptions excluded.

NEC 2023 Equipment comparison (110.9, 110.10, 110.14(C)): reviewed
- Printed 70-64 and 70-65. https://link.nfpa.org/free-access/publications/70/2023
- Actual-voltage interrupting and SCCR thresholds. Confirm listed 75°C terminations independently.

Code edition: NEC 2023, the edition this study uses for the job.

Selected NEC 2023 reference for ampacity\_cu: https://link.nfpa.org/free-access/publications/70/2023
- Table 310.16, copper #8 through 4/0, 75°C and 90°C, printed 70-187
- Selected entries checked against the printed 2023 NEC on 2026-11-23

Selected NEC 2023 reference for bundling\_adjustment: https://link.nfpa.org/free-access/publications/70/2023
- Table 310.15(C)(1), 4–6 conductor row for a count of four, printed 70-186
- Selected entries checked against the printed 2023 NEC on 2026-11-23

Selected NEC 2023 reference for supply\_side\_bonding\_jumper: https://link.nfpa.org/free-access/publications/70/2023
- Table 250.102(C)(1), copper columns of rows 1–4, printed 70-152
- Selected entries checked against the printed 2023 NEC on 2026-11-23

Selected NEC 2023 reference for standard\_ocpd: https://link.nfpa.org/free-access/publications/70/2023
- Table 240.6(A), fixed-trip ratings from 60 through 200 A, printed 70-124
- Selected entries checked against the printed 2023 NEC on 2026-11-23

method\_id: commercial-service-study-v7

## What you gave me

- line\_to\_line\_voltage\_v: 208
- line\_to\_neutral\_voltage\_v: 120
- system\_basis: ABC four-wire wye
- load\_basis: Fictional L-01 NEC 2023 winter demand before continuous adjustment, Addendum
- load\_basis\_edition: 2023
- load\_basis\_established: True
- loads: \[{'connection': 'A-N', 'apparent\_va': '1200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'L-01 lighting A'}, {'connection': 'A-N', 'apparent\_va': '2400', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'L-01 small power A'}, {'connection': 'A-N', 'apparent\_va': '1200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'L-01 air handling allocation A'}, {'connection': 'A-B', 'apparent\_va': '10000', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'M-01 EH-1 Addendum element group 1'}, {'connection': 'B-N', 'apparent\_va': '1200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'L-01 lighting B'}, {'connection': 'B-N', 'apparent\_va': '1800', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'L-01 small power B'}, {'connection': 'B-N', 'apparent\_va': '1200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'L-01 air handling allocation B'}, {'connection': 'B-C', 'apparent\_va': '10000', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'M-01 EH-1 Addendum element group 2'}, {'connection': 'C-N', 'apparent\_va': '1200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'L-01 lighting C'}, {'connection': 'C-N', 'apparent\_va': '1200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'noncontinuous', 'source': 'L-01 small power C'}, {'connection': 'C-N', 'apparent\_va': '1200', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'L-01 air handling allocation C'}, {'connection': 'C-A', 'apparent\_va': '10000', 'power\_factor': '1', 'reactive\_direction': 'unity', 'classification': 'continuous', 'source': 'M-01 EH-1 Addendum element group 3'}\]
- phase\_harmonic\_bound\_a: {'A': '0', 'B': '0', 'C': '0'}
- neutral\_harmonic\_bound\_a: 0
- harmonic\_basis: Fictional study establishes these conservative RMS bounds
- installation\_basis: Fictional one ordinary service under 230.79(D), one copper set in raceway, 90 C listed conductors, 75 C listed terminals, applicable local amendments and direct protection checked
- ordinary\_installation\_confirmed: True
- phase\_conductor\_size: 1/0
- neutral\_conductor\_size: 1/0
- ambient\_c: 30
- current\_carrying\_conductors: 4
- neutral\_minimum\_a: 100
- neutral\_minimum\_basis: Fictional independently established unreduced neutral and service grounded-conductor minimum confirmed for this conductor
- service\_device\_a: 125
- service\_equipment\_limit\_a: 125
- device\_basis: Fictional listed fixed-trip device and equipment at actual voltage, direct 230.90(A), no next-size or other exception
- fault: {'available\_a': '10000', 'interrupting\_a': '22000', 'equipment\_sccr\_a': '25000', 'complete\_terminal\_basis\_confirmed': True, 'source': 'Fictional complete maximum fault study at device and equipment terminals, with independently confirmed actual-voltage nameplate ratings'}
- nec\_edition: 2023

## The work

- 1\. Conservative neutral sizing bound
  Sum line-to-neutral current magnitudes with continuous and harmonic allowances, then compare with the sourced minimum
  120 A versus 100 A
  \= 120 A
- 2\. Phase currents, two ways
  With the phase angles: 1.25 x (\|continuous phasor sum\| + harmonic) + \|noncontinuous phasor sum\| at the terminals, and \|continuous\| + \|noncontinuous\| + harmonic after adjustment. Added straight: the same with every load's current magnitude summed, the safe bound.
  phase A: 149.09 A with the angles, 165.19 A straight; after adjustment 123.27 A and 136.15 A
- 3\. Apply the confirmed conductor count
  Three phase conductors and the neutral counted for adjustment.
  4 current-carrying conductors
- 4\. Apply conductor adjustment
  90°C ampacity × conductor-count factor
  0.8

This is an electrician's study. It is not a stamped design, and the
inspector and the engineer of record still decide.
