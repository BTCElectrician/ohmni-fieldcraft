# What the calculator checks mean

A result answers a question about the inputs on the worksheet. A source check
tells you where a number came from. For example, a manufacturer's table can
confirm a rod's listed load while leaving the actual anchor and deck capacity
open. Review the job conditions before using a result.

## Find a tool

| Tools | What to check |
| --- | --- |
| [14 circuit and load calculators](circuit-sources.md) | Load records, conductor and protection rules, equipment, power and harmonics |
| [9 installation calculators](installation-sources.md) | Pulling, fill, bends, supports, lighting and arc-flash study preparation |
| [33 study and comparison tools](study-sources.md) | Supplied inputs, code components, product examples, takeoffs and drawing checks |
| [3 EV charging calculators](ev-sources.md) | Chargers on an existing service, one charger's circuit, and a fleet site's feeder and transformer. Their EV code values are unverified |
| [3 solar calculators](solar-sources.md) | String voltage, PV circuit current and wire, and where the solar ties in |
| [Fault current and one-line study](#fault-current-and-one-line-study) | How the source, conductors, motors and device ratings affect the answer |
| [2 battery storage calculators](storage-sources.md) | Solar and battery on one bus, battery backup runtime and motor starting. Code values not yet checked |
| [Local rules](local-sources.md) | Which Chicago and DuPage-area provisions were reread, which are earlier readings and what remains open |

The [calculator list](../tools/README.md) gives examples of what to ask.
Some tools check a label, compare two records or total entered quantities.
Their evidence is the input and the comparison rule. They have no electrical
design formula to approve.

## What was compared

The [December 16 source checks](reference-checks.md) cover 56 National
Electrical Code (NEC) entries in both 2017 and 2023, 57 other technical
references and 17 companion records. The [local guide](local-sources.md)
covers the remaining 37 entries in the 150-entry calculator registry.
The [solar guide](solar-sources.md) lists 6 more entries added with the
solar calculators. None of them has been checked against the printed book yet.
The review used the original editions to check the rules and compared
1,133 numeric positions in 17 of the 2023 tables. The records identify
which checks were visual and which also included numeric comparisons.
The older fingerprints remain available to detect changes.

The worksheet identifies
what needs confirmation. The JSON field `unverified_tables` keeps entries
without the applicable code comparison, including catalog values reviewed
separately. Its presence alone says nothing about the arithmetic.

The [source checks](https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/tests/calc_pack/test_source_coverage.py) cover the
tool list, selected product data, breaker factors and worked results.
The source guides distinguish published values, independent arithmetic,
recorded comparisons and limits. A passing example checks that case.
Qualified technical review of the methods and each installation remains open.

## Fault current and one-line study

### `fault-current`

- **Source current.** [Schneider Electric FA105006](https://www.se.com/us/en/faqs/FA105006/)
  gives single- and three-phase examples. Its 75 kVA three-phase example at
  208 V and 5% impedance gives about 4.16 kA from an unlimited source at
  nameplate impedance. Fieldcraft calculates 4,164 A before motors and 4,626 A
  in the reduced-impedance case. [Eaton AN 10367, p. 7](https://www.eaton.com/content/dam/eaton/products/electrical-circuit-protection/fuses/sccr-made-easy/bus-ele-an-10367-sccr-equipment-personnel.pdf#page=7)
  supports the 10% reduction for UL 1561 listed transformers from 25 kVA.
  Extending it to other units is a screening assumption. Voltage variation
  is separate. A utility letter can change the source contribution.
- **Path impedance.** [Schneider's installation guide, Figures G36–G38](https://www.electrical-installation.org/enwiki/3-phase_short-circuit_current_%28Isc%29_at_any_point_within_a_LV_installation)
  treats the supply, transformer and conductors as series impedances. The
  engine uses Chapter 9 Table 9 resistance and reactance and adjusts the
  resistance for its temperature scenarios. Its kVA-based transformer
  reactance-to-resistance ratios (X/R) and assumed utility X/R of 15 are
  estimates. Obtain actual test data. These values cannot establish an upper
  bound for a particular system.
- **Ground and neutral faults.** [SEL, single-line-to-ground network](https://selinc.com/api/download/3417/#page=8)
  supports adding the three sequence impedances. [AESO, Transformer Modelling
  Guide, p. 62](https://www.aeso.ca/assets/linkfiles/4040.002-Rev02-Transformer-Modelling-Guide.pdf#page=62)
  gives the 0.85 approximation for the indicated delta to grounded-wye
  arrangement. Fieldcraft assumes solid grounding in that case and uses a
  simplified feeder return path. Confirm connections and actual sequence
  impedance. [Eaton Bussmann, pp. 195 and 197](https://www.eaton.com/content/dam/eaton/products/electrical-circuit-protection/fuses/solution-center/bus-ele-tech-lib-short-circuit-current-calculations.pdf#page=4)
  supports the center-tap multipliers on their stated voltage and kVA bases.
  The listed examples change at 167 kVA. Extrapolation requires engineering review.
- **Transformer banks.** [Xcel Tables IV–V](https://www.xcelenergy.com/staticfiles/xe-responsive/Working%20With%20Us/How%20to%20Interconnect/Xcel%20Energy-Standard%20For%20Electric%20Installation%20and%20Use.pdf#page=66)
  distinguish open and closed delta banks. The 10 + 10 + 100 kVA closed bank
  has a published 25,516 A value at 240/480 V. A reconstructed 1.4% unit
  impedance applied to a 120 kVA total would incorrectly clear 22 kA.
  Both tools exclude banks and delta secondaries. Three-phase clearance
  requires confirmation of one grounded-wye transformer. At 220–250 V the
  1.5× illustration leaves unbalanced duty unresolved even with confirmation.
- **Motors.** The [Bussmann guide, p. 192](https://www.eaton.com/content/dam/eaton/products/electrical-circuit-protection/fuses/solution-center/bus-ele-tech-lib-short-circuit-current-calculations.pdf#page=1)
  describes 4 to 6 times full-load current for running motors. Fieldcraft's
  50 hp split, application at each point, and fallback when the motor list
  is missing are study choices. Confirm the running motors and contribution.
- **Breaker duty.** [Tri-Service Electrical Working Group TP-6, Tables 1–4](https://www.wbdg.org/FFC/DOD/STC/twewg_tp6.pdf)
  gives breaker test ratios and example multiplying factors. The molded-case
  reference values now retain two decimal places. The 10 and 20 kA boundaries
  are inclusive. The tests compare the factors at published system X/R values.
  The continuous power-breaker approximation can differ from the tabulation.
  For example, at X/R 20 it gives about 1.18 for an unfused power breaker
  versus 1.15 in Table 4. Use the actual device data for selection.
  [Littelfuse, Power Factor (X/R), p. 302](https://www.littelfuse.com/assetdocs/powr-gard-catalog?assetguid=85d36235-a32b-4608-bfed-f9878aa43af0#page=302)
  supports the test power factor used above 10 kA for fuses. A fuse, like a fused
  power breaker, is judged on the total asymmetrical rms first-cycle current, so its
  factor uses the rms formula, not the molded-case peak ratio
  ([EC&M, Short-Circuit Current Duties, Part 2](https://www.ecmweb.com/design/short-circuit-current-duties-circuit-breakers-and-fuses-part-2)). The small-fuse
  proxy, the 22 kA classification cutoff and the list of common ratings are
  internal screening choices. Check the device label at the system voltage.

### `one-line-study`

The [steady-load voltage drop method](https://www.electrical-installation.org/enwiki/Calculation_of_voltage_drop_in_steady_load_conditions)
uses length, current, power factor, resistance and reactance. Fieldcraft
accumulates drops along the path and estimates the aggregate power factor.
The 80% loading alert, 125% aggregate screen, 2% light-load check, 15%
resistance allowance for unclassified raceways and 85% duty warning are
internal criteria. The 3% and 5% design targets may have different legal
effects depending on the [local rules](local-sources.md).

In the shipped example, T1 is 1,500 kVA, 480 V and 5.75% impedance. The
example gives 450 A of motors and no utility fault level. The infinite-source
case, assumed transformer X/R of 9 and the modeled ground path produce
**29,766 A of duty at DP-2 against 22,000 A**. The three segments to LP-3A
drop about 0.42, 14.39 and 10.48 V, **5.27% in total**. These are two
separate flags. The motor inventory, utility level, transformer data, device
test conditions and actual return path still matter on a job.

## Shared installation references

| Reference | Comparison | What still depends on the job |
| --- | --- | --- |
| [Wheatland EMT and Conduit, weights and dimensions](https://www.wheatland.com/wp-content/uploads/2018/03/EMT-and-Conduit-Brochure.pdf) | All 22 populated outside diameters and all 20 weights in the EMT and rigid steel columns agree. | Actual material, coating, fittings and mounting hardware |
| [Klein Conduit Bending Basics, p. 2](https://data.kleintools.com/sites/all/product_assets/documents/instructions/klein/ConduitBenderGuide.pdf#page=2) | All four listed EMT stub deducts agree. The separate gain column has no matching comparison here. | The exact bender, shoe, radius and gain |
| [AAA Technology Fig. 400](https://aaatech.com/products/fig-400-all-thread-rod) | All five loads match the 650 °F column for this SA-36 all-thread rod. | Actual rod, temperature, load path, anchor and substrate |
| [Installation sources](installation-sources.md) | PVC, channel, cable, device boxes, geometric fit and pulling limits have separate scopes. | Clamp and coupling weights, feed effort, actual friction, equipment limits and photometric data |

Fieldcraft uses estimates where an exact product or field measurement is
missing. The presence of a catalog example does not establish a product
match. Use the selected manufacturer's limits and verify the job data
before acting on a sizing, pulling or support result.
