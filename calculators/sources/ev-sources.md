# EV charging calculator sources

These notes cover the three EV charging calculators. Unlike the circuit and
load calculators, none of their EV code values has been checked against a
printed code yet. Every EV section number and value below was written from
memory. Each one is marked "believed to match" on the worksheet and listed
under "What to confirm on this job." Check each in the edition your job is on
before you rely on a result. On December 18, 2026 they were compared with free
public sources, not the printed code; what matched and what was corrected is
in the [reference checks](reference-checks.md#ev-charging-references).

## Reading the evidence

The NEC readers for [2017](https://link.nfpa.org/free-access/publications/70/2017) and
[2023](https://link.nfpa.org/free-access/publications/70/2023) contain the complete
requirements. Article 625 covers EV charging equipment. In NEC 2023 also
read 220.57 (the EV load in a feeder or service), 220.70 (energy management
systems in load calculations) and 750.30 (load management).

The 1.25 for continuous load is the shared `continuous_load_factor`, already checked
against the printed 2023 code; the EV tables say only that EV charging is
continuous load. The arithmetic each tool does on top of the code values is checked by the
hand-worked jobs in its contract, `src/ohmni_calc/contracts/ev-*.md`, and the
tests in `tests/calc_pack/test_ev_*.py`. Ampacity, standard breakers,
terminal temperature, small conductor limits and equipment grounds come from
the shared tables already checked against the printed code; see the
[circuit sources](circuit-sources.md).

| Free calculator | Method and evidence | Scope of the evidence |
|---|---|---|
| `ev-service-capacity` | Runs the `load-study` calculator, unchanged, for the existing load: its 220.87 method, meter readers, hole rules and scale check (see the `load-study` row in the [circuit sources](circuit-sources.md)). Each charger is then counted at 1.25 as continuous load, at the larger of 7,200 VA or the nameplate in NEC 2023, or at a locked setting in NEC 2020 and 2023. Under management the setpoint is the EV load. The existing load, limit and open doubts are read from values load-study hands over, not from its worksheet text. All EV values unverified: 625.41, 625.42, 220.57, 220.70, 750.30. A 1000 A or larger service at 480Y/277 V gets a ground-fault protection warning (230.95), and 1200 A or larger an arc energy reduction warning (240.87), both unverified. | The utility's transformer and its rules for added load are not checked. Single-phase chargers are taken as spread evenly over the lines. A charger at a voltage the service does not have is taken as behind a transformer that is not checked, its line currents worked both across two lines and through a delta-wye transformer (one charger: 1:2:1 on the primary lines), the higher kept; one a little under the service voltage (208 on 240) is refused until you say which. The 6 A least charger current is a product figure, not a code value. |
| `ev-branch-circuit` | One charger on its own circuit at 1.25 x its input, the next standard breaker, wire at the terminal column from the common sizes up to 600 kcmil unless the job allows bigger (`ev_common_wire_sizes`, a pack choice), with a lug check for parallel sets, the equipment ground from Table 250.122. GFCI on EV receptacles, a disconnect over 60 A or 150 V to ground, and a receptacle over 50 A, over 250 V or three-phase held MARGINAL. GFCI is asked of every EV receptacle in every edition; NEC 2017 asked it only of single-phase receptacles up to 150 V to ground and 50 A. All EV values unverified: 625.40, 625.41, 625.22, 625.43, 625.44, 625.54. | Power sharing between chargers on one circuit is refused. No derating or voltage drop. The charger maker's instructions can call for a bigger breaker. |
| `ev-fleet-demand` | Each group at 1.25 x its input, no demand factor without an energy management system, the setpoint as the EV load with one. Feeder at 1.25 x continuous plus the rest (215.2(A)(1)(a), 215.3). Transformer at 1.732 x V x I / 1000 with the transformer calculator's size list. Feeder wire from the common sizes up to 600 kcmil unless the job allows bigger (`ev_common_wire_sizes`, a pack choice), the same picker as `ev-branch-circuit`. The overnight energy check uses the larger of a pack floor of 1.10 kVA per kW into the vehicles and the worst input kVA / output kW on the job's own plates, the chargers' VA at their own input (not the 7,200 VA floor) added rather than the highest line, and under management takes the setpoint as watching the whole feeder. Ground-fault protection (215.10) and arc energy reduction (240.87) warnings on large devices. All EV values unverified. | The 1.10 is this pack's floor for charger losses and power factor, not a code value; a group with no output given rests on it, to be confirmed by the charger maker's efficiency and power factor. The check is on average power: every vehicle plugged in the whole time, no taper. Harmonics, K-rating, transformer margin, fault current and voltage drop are not checked, nor any transformer assumed ahead of a group of chargers. |

## Editions

| Edition | What the tools do |
|---|---|
| NEC 2017 | Each charger at its nameplate, 1.25 as continuous load. Load management as believed to sit in 625.42. No 7,200 VA floor, no locked setting. |
| NEC 2020 | Held. Worked on both the 2017 and 2023 tables; where they differ the stricter result is shown. A locked setting is believed to count from 2020. |
| NEC 2023 | 7,200 VA floor in a feeder or service (220.57). Energy management at 625.42(A), 750.30 and 220.70. 625.40 is believed to let managed chargers share a branch circuit; the branch tool still sizes one charger per circuit. |
| NEC 2026 | Not keyed. Like 2020: worked on both the 2017 and 2023 tables, the stricter result shown, and held. |
