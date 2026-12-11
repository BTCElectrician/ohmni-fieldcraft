# Practice: air-handler drive addition

A fictional commercial building has an ABC 480Y/277 V four-wire wye service. Check the modeled baseline, then the addition's connected and demand change, phase and neutral screens, and branch, feeder and service protection comparisons. Explain what remains unproven. For every completed calculator run, use `--output-directory` outside the toolkit so its input, result and readable sheet are saved together. This is practice, not an installation design. Do not open the worked answer until you have completed the exercise.

Use the 2023 NEC only as the assumed practice edition; no jurisdiction or amendments are established. Assume 30°C ambient, 75°C terminations, no bypass, and simultaneous design demand. Every load below is an invented fundamental design phasor, unity displacement power factor and noncontinuous, not a measured waveform. The assumptions about compatibility are fictional; no approved combined package is established.

The existing independent connected baseline is 250 kVA. The independent modeled demand inventory is:

| Connection | Demand |
| --- | ---: |
| A–neutral | 60 kVA |
| B–neutral | 55 kVA |
| C–neutral | 50 kVA |
| A–B, B–C and C–A | 20 kVA each |

The balanced 60 kVA line-to-line group includes an invented existing 30 A motor and its 7.5 A largest-motor allowance, distributed symmetrically. The addition is smaller, so for this exercise retain that allowance and add the drive input once. These are supplied design assumptions, not a complete demand derivation.

A Greenheck MSX-P125-H32 serial 18875655 has a 460 V three-phase 10 hp supply fan, 17.7 A MCA and 30 A MOP in its [serial record](https://www.greenheck.com/shop/parts/search-by-serial-number/18875655). Separately, the [ABB ACH580-01 installation guide](https://library.e.abb.com/public/2098924c78e94877baac9c745aa0c35d/EN_ACH580-01_QISG_E_B5.pdf), pp. 13–14, lists ACH580-01-018A-4 at 480 V: 14 A input and light-duty output, typical 10 hp, JJS-30 fuse and typical #12 copper; the 100 kA short-circuit condition is fuse-dependent. These are separate product facts, not a manufacturer-approved combination or revised AHU rating. For calculation only, assume motor/drive compatibility and use the full 14 A input as a balanced unity-PF fundamental design representation, with no neutral connection. It is an RMS rating, not a measured fundamental.

Assume independent harmonic bounds of 5 A per phase and 15 A neutral both before and after; these are fictional, not derived from the drive. Assume an independently established neutral minimum of 240 A, including any applicable code and bonding-related minimums. This is a premise, not a derived code result. Compare 250 and 350 kcmil copper using 75°C values of 255 and 310 A and 90°C values of 290 and 350 A, respectively; assume an applicable 0.80 adjustment and 75°C terminal limit. See [Southwire SPEC 10002, table 2](https://cabletechsupport.southwire.com/en/tile/30/spec/10002/?country=US).

For the standalone drive only, practice the 125% input-current floor using the `commercial-addition` one-drive ordinary motor-group arithmetic, assuming the 430.122(D) input-current basis applies to this hypothetical drive-only group with no factory combination. This is a mathematical study, not a manufacturer MCA or approval of the combined package. Compare that numerical floor with #12 copper 25 A at 75°C, no adjustment, and assume 20 kA available fault current. Separately assess the unmodified Greenheck MCA/MOP. [Eaton's JJS data sheet, p. 1](https://www.eaton.com/content/dam/eaton/products/electrical-circuit-protection/fuses/data-sheets/bus-ele-ds-1029-jjs.pdf) rates JJS-30 at 600 V and 200 kA interrupting. Screen the standalone drive data and separately identify what the unmodified Greenheck MCA/MOP do and do not establish.

For feeder and service, assume 600 kcmil copper with 420 A at 75°C and 475 A at 90°C ([Southwire SPEC 10006](https://cabletechsupport.southwire.com/en/cablespec/download_spec/?country=US&spec=10006)), an applicable 0.80 adjustment, 75°C terminals, and a 350 A device. The [Eaton KDB3350W](https://www.eaton.com/us/en-us/skuPage.KDB3350W.html) is rated 35 kA interrupting at 480 V. Fictionally assume 20 kA independently established maximum fault at each terminal, 42 kA assembly SCCR, 350 A assembly maximum protection, suitable device/assembly, and applicable service location, grounding and termination conditions satisfied. Use the phase floors as independently supplied protection minima for this numerical exercise; they do not independently establish a complete service calculation. No next-size rule or series rating is assumed.

For the electrical-power tool use `balanced_three_phase` with `line_to_line` voltage basis. The balanced addition may be represented in the unbalanced tool as three equal line-to-line apparent-power components; retain their input precision. A phase floor is not itself a complete Article 220 feeder basis: let the ordinary feeder protection tool hold its result if its motor/drive applicability and complete load basis are not established.

For each commercial-addition boundary choose one `delta_method` and its corresponding schema inputs; do not combine `supplied` and `ordinary_motor_group` in one boundary. Inspect the tool example before constructing the request.
