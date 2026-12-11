# Worked answer: fictional air-handler addition

Compare your own result first with [the exercise](exercise.md). This is a numerical practice study, not installation approval.

## What is real, and what we are inventing

Greenheck's serial-specific record for **MSX-P125-H32, serial 18875655**, lists a 460 V, three-phase, 10 hp supply fan, 17.7 A minimum circuit ampacity (MCA), and 30 A maximum overcurrent protection (MOP). The motor's actual model and full-load current and the drive supplied with this serial are not established. The 17.7 A and 30 A belong to that published, unmodified unit. [Greenheck serial record](https://www.greenheck.com/shop/parts/search-by-serial-number/18875655).

Separately, ABB's ACH580-01-018A-4 guide, ratings table page 13, shows at **480 V** 14.0 A input, 14.0 A light-duty output and a typical 10 hp motor; it lists Bussmann JJS-30 fuse and typical #12 copper cable. The neighboring 17 A columns are for 400 V; do not use them for this 480 V case. Page 14 states the rated 100 kA symmetrical prospective fault condition at 480 V maximum is conditional on the specified fuses, and gives R2 power-terminal wire range #20 to #6. [ABB quick installation guide, pp. 13–14](https://library.e.abb.com/public/2098924c78e94877baac9c745aa0c35d/EN_ACH580-01_QISG_E_B5.pdf).

**For the exercise only**, assume the 10 hp motor is compatible with the drive for this mathematical study, including voltage, inverter-duty insulation, current no more than 14 A, mechanical characteristics, programming, installation, and interface. This compatibility is fictional and no combined package approval is established; the sources do not establish an ABB drive in that specific Greenheck unit or establish revised package ratings. The Greenheck manual says some direct-drive plenum arrangements require a VFD, but the serial record doesn't identify whether this unit is that arrangement. [Greenheck manual, p. 19](https://content.greenheck.com/public/DAMProd/Original/10001/470658MSX_iom.pdf).

Use 2023 NEC as the **practice edition**, with the calculator's bounded method and applicable source conditions assumed for the exercise. Actual jurisdiction and amendments are not established. Assume ABC 480Y/277 V, four-wire grounded wye, 30°C ambient, 75°C terminations, no bypass, and simultaneous design demand. The 14 A input is an RMS rating, not a measured fundamental. We use the full 14 A as a conservative unity-PF fundamental design representation and independently assume conservative harmonic bounds; the modeled current is not a measured operating waveform.

## The load picture

These are **invented, independently supplied demand inputs**, not reconstructed from an actual job schedule. The individual figures are modeled fundamental *design loads*, not simultaneous meter readings or a reconstruction of a code demand calculation. The fictional 7.5 A motor allowance is distributed symmetrically into the balanced design group; it is a sizing allowance, not a physical current waveform. All have assumed unity displacement PF and noncontinuous classification. For this teaching case, the balanced 60 kVA group includes an assumed pre-existing 30 A motor or drive and its 7.5 A largest-motor allowance. It also includes all remaining existing balanced design loads. The 14 A addition is smaller than that 30 A basis, so the existing allowance stays in the baseline and the assumed increment is 14 A. Actual inventory, motor allowance and demand method must be independently established in a real job.

| Invented demand group | Design apparent load |
| --- | ---: |
| A to neutral | 60 kVA |
| B to neutral | 55 kVA |
| C to neutral | 50 kVA |
| A–B, B–C, C–A | 20 kVA on each connection |
| Total baseline modeled demand | 225 kVA |

The independently assumed connected baseline is 250 kVA. Because all these invented design loads use unity PF, the example's scalar kVA demand sum can be reconciled with its modeled phasor inventory. In general, adding kVA like this is not enough to establish phase currents or real power. No service capacity is inferred by dividing the 350 A breaker rating into a kVA headline.

| Quantity | Before | Change | After |
| --- | ---: | ---: | ---: |
| Connected load, assumed | 250.000 kVA | 11.639 kVA | 261.639 kVA |
| Modeled demand, assumed | 225.000 kVA | 11.639 kVA | 236.639 kVA |

The shared power calculator gives √3 × 480 × 14 ÷ 1,000 = **11.639 kVA**. This is the selected drive's rated-input apparent power under the fictional design treatment, not the unmodified Greenheck package's MCA or a measured demand. The increment is balanced; the existing service is not.

## Phase and neutral

Assume a separately established maximum harmonic contribution of 5 A per phase and 15 A in the neutral, applying before and after. These are invented bounds, not measured distortion and not inferred from PF. The phase tool conservatively applies its continuous treatment to harmonic bounds. It represents the three-phase addition by three equal 3,879.794 VA line-to-line components. Numbers below are modeled design phasors and conservative floors, not actual measured current:

| Phase | Before fundamental | After fundamental | Before conservative floor | After conservative floor |
| --- | ---: | ---: | ---: | ---: |
| A | 288.78 A | 302.78 A | 295.03 A | 309.03 A |
| B | 270.72 A | 284.72 A | 276.97 A | 290.97 A |
| C | 252.67 A | 266.67 A | 258.92 A | 272.92 A |

The computed fundamental neutral current is **31.26 A** in both models. The three-wire drive has no direct neutral load, but the neutral is not sized simply to this one operating-point vector. The calculator's conservative unreduced largest line-to-neutral phase load is 216.61 A; including its treatment of the assumed harmonic bound yields a 235.36 A conservative screen. No neutral reduction is assumed. Separately, the example supplies an **invented 240 A independently established neutral minimum** that includes the assumed applicable code and bonding-related minimums. This is a premise, not a calculated or verified actual service neutral requirement.

| Neutral candidate | 75°C base | 90°C adjustment base × 0.80 | Comparison to assumed 240 A |
| --- | ---: | ---: | --- |
| 250 kcmil copper | 255 A | 232 A | Below by 8 A |
| 350 kcmil copper | 310 A | 280 A | Above by 40 A |

The 0.80 factor is an invented applicable condition for four current-carrying conductors, and the 75°C terminal limitation is separately applied. Southwire publishes the 255/290 A and 310/350 A values from the 2023 NEC-based table. [Southwire SPEC 10002, table 2](https://cabletechsupport.southwire.com/en/tile/30/spec/10002/?country=US). The calculator labels this a fundamental study; the numeric screen does not prove the actual neutral or installation.

The neutral carries normal unbalanced load; the equipment grounding conductor carries fault current. In this assumed service arrangement, the main bonding jumper connects neutral to the equipment grounding path at the service, while the downstream neutral is isolated from its enclosure and separate from the equipment ground bar. Main bonding jumper, service grounded-conductor minimum, grounding electrode conductor, and downstream equipment grounding conductor each have their own rules and must be independently sized; the 240 A practice premise does not calculate them. [Schneider system grounding](https://productinfo.se.com/0100db2301_elecdistfunddesignguide/0100db2301-electrical-distribution-fundamentals-design-guide/English/0100DB2301%20Electrical%20Distribution%20Fundamentals%20Design%20Guide%20%28bookmap%29_DD00648155.xml/%24/SystemGrounding-A49F6611), [Schneider downstream neutral guidance](https://www.se.com/us/en/faqs/FA123020/).

## Branch, feeder and service protection

**Branch:** For the independent ABB drive example, the one-drive ordinary motor-group calculator demonstrates the hypothetical 430.122(D) input-current arithmetic: 14 A × 125% = **17.5 A**. It is a mathematical screen under the stated drive-only applicability assumption, not a manufacturer MCA or a combined-package approval. Assume #12 copper at 75°C terminals and no additional adjustment: 25 A is above 17.5 A. The separate Greenheck 17.7 A MCA is also below 25 A, but that does not establish a modified package's rating. ABB's specified JJS-30 is a 30 A, 600 V Class T fuse. Eaton rates that fuse 200 kA interrupting; ABB's 100 kA drive short-circuit condition depends on its specified fuse. For this exercise, assume 20 kA available at the drive line terminals: 20 < 100 kA and 20 < 200 kA. This is a numeric product-condition comparison, not proof of the modified package's listing, motor overload, output wiring, disconnect, grounding, or actual fault study. [Bussmann JJS data sheet, p. 1](https://www.eaton.com/content/dam/eaton/products/electrical-circuit-protection/fuses/data-sheets/bus-ele-ds-1029-jjs.pdf).

**Feeder and service:** Assume separate complete terminal-specific maximum fault studies each give 20 kA, the assembly has independently established 42 kA SCCR at 480 V, its independently established maximum protective rating is 350 A, and the exact device and assembly are suitable for this use. These are invented training conditions. Assume all required service location, termination, and ground-fault-protection applicability checks are satisfied; the real breaker offered below is sold without terminals, and no actual terminal kit or assembly compatibility is established here.

The real Eaton KDB3350W is a 350 A three-pole fixed thermal/fixed magnetic breaker, rated 35 kA interrupting at 480 V—not 65 kA at 480 V. [Eaton KDB3350W product data](https://www.eaton.com/us/en-us/skuPage.KDB3350W.html). For the training conductor, assume 600 kcmil copper, 420 A at 75°C and 475 A at 90°C. With four current-carrying conductors, the assumed 80% factor gives 475 × 0.80 = **380 A**; 75°C terminal limit is 420 A, so 380 A controls. [Southwire SPEC 10006](https://cabletechsupport.southwire.com/en/cablespec/download_spec/?country=US&spec=10006); values refer to the published 2023 table, with the assumed installation conditions stated separately.

| Check | Practice comparison | Result |
| --- | --- | --- |
| Feeder phase A and 350 A device | 309.03 ≤ 350 ≤ 380 A | Numerical comparison only; ordinary feeder method held |
| Service device and assumed gear limit | 309.03 ≤ 350 ≤ min(380, 350) A | Fits assumed envelope |
| Breaker interrupting | 20 kA assumed fault ≤ 35 kA at 480 V | Fits |
| Assembly SCCR | 20 kA assumed fault ≤ 42 kA assumed SCCR | Fits assumed rating |

The ordinary feeder calculator must hold: the phase A floor does not establish a complete Article 220 feeder basis or resolve special motor/drive treatment. The displayed feeder comparison is arithmetic only; the service calculator takes each phase floor as an independently assumed service-specific device minimum. The latter is an explicit teaching premise, not proof that the phase study alone establishes the NEC service calculation. The direct path does not invoke a next-size rule, series ratings, or current-limiting credit.


## Reproduce the calculation

The JSON fixtures are saved calculator inputs, not independent proof of correctness. Discover each calculator with `fieldcraft tools <name>` and run it with `fieldcraft calculate <name> --input <fixture> --output-directory <outside-repository-folder>`. Use `electrical-power` for `drive-power.json`, `commercial-addition` for both addition and drive-single-multiplier fixtures, `commercial-unbalanced-2023` for the neutral and phase-neutral fixtures, `service-protection-2023` for the service fixture. Review each generated input, structured result and sheet, including holds; qualified technical review remains open.
