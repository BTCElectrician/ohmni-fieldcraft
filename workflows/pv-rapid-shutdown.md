# Get ready for the rapid shutdown inspection

Say "Get me ready for the rapid shutdown inspection." The agent works through
the checklist with you, one item at a time, and writes down what you saw and
what is still open. This is a checklist to get ready for the inspector, not a
calculator, and it does not decide that the system passes. The inspector does.

Rapid shutdown is there for firefighters. When they hit one switch, the DC
wiring on and coming off the roof has to drop to a low voltage fast, so a
firefighter cutting a hole or pulling a ceiling is not standing next to live
string voltage. The rule is 690.12. It arrived in 2014, changed in 2017 and
again in 2020, and 2023 carried most of the 2020 rules forward with a new
exception for open structures such as carports and the labels moved into
690.12(D), so the first question
is always which edition the job is under.

Every section number and value below is believed to match the code and is
not yet checked against the printed book. Check your book.

## Agent instructions

1. Ask which code the job is under: the edition and any city or state
   amendments. If they do not know, follow
   [choose the edition for the job](../calculators/steps/engine-calculations.md#choose-the-edition-for-the-job),
   and for the local rules and the utility, the
   [new technology local rules workflow](check-local-rules-new-tech.md).
   Never assume an edition. If it is NEC 2026, say this checklist does not
   cover 2026 yet and stop at the edition question.
2. Ask how the system does rapid shutdown: module-level shutdown devices or
   microinverters, a listed PV hazard control system, or an array with no
   exposed wiring. Ask for the make and model, and the data sheets or
   listing. Never infer the method from a brand name alone.
3. Walk the checklist below for that edition, one group at a time. Ask what
   they saw; record "seen", "not seen" or "open" with where they looked.
   Keep the record in the job folder, not in this repository.
4. Finish with the open items, each with who answers it (the installer, the
   maker, the inspector or the utility). Never say the system passes, is
   legal or is safe to energize.
5. Measuring voltage at the array is live work. Only a qualified person,
   with the right meter and protective equipment, follows the maker's test
   procedure. The agent never directs someone onto a roof or into gear.

## What changed by edition

| Edition | Where the limit applies | The limit | Notes |
|---|---|---|---|
| NEC 2014 | Conductors more than 10 ft from the array, or more than 5 ft inside a building | 30 V and 240 VA within 10 seconds | First edition with rapid shutdown. Controlled conductors are the ones leaving the array. |
| NEC 2017 | Outside the array boundary (1 ft from the array in every direction), or more than 3 ft inside a building past the point of entry | 30 V within 30 seconds | New: inside the array boundary, a listed or field-labeled rapid shutdown PV array (believed renamed "PV hazard control system" in 2020), or 80 V within 30 seconds, or no exposed wiring and no exposed conductive parts, with nothing exposed within 8 ft of grounded metal or ground. The inside-the-boundary requirement took effect in 2019. Also new: on one- and two-family dwellings, the initiation device is at a readily accessible place outside the building. |
| NEC 2020 | Same boundary as 2017 | 30 V outside; inside, a listed PV hazard control system or 80 V within 30 seconds, or no exposed wiring | The listed rapid shutdown PV array option is renamed a listed PV hazard control system. New: ac output circuits of inverters inside the array boundary are controlled conductors too. The dwelling initiation device rule carries forward from 2017. |
| NEC 2023 | Same boundary as 2017 and 2020 | 30 V outside; inside, believed a listed PV hazard control system or 80 V within 30 seconds | Believed to carry the 2020 rules forward with wording changes. The 2023 draft we read shows only those first two inside options: check your book for whether the no-exposed-wiring option is still there. Believed new: PV on non-enclosed detached structures such as carports, trellises and shade canopies is exempt (a second exception). The rapid shutdown labels moved from 690.56(C) into 690.12(D). |
| NEC 2026 | Not covered | Not covered | Hold by name. |

The 2017 and later editions keep an exception for ground-mounted arrays whose
wiring enters a building that houses only PV equipment (believed to match).

## The checklist

### The method

- [ ] The rapid shutdown method is named, with make and model: module-level
      devices, microinverters, a listed PV hazard control system, or no
      exposed wiring.
- [ ] Each device is listed for rapid shutdown, and the listing covers the
      module and inverter combination installed. Ask for the maker's
      compatibility list. A PV hazard control system is listed as a system
      (believed to be UL 3741).
- [ ] The number of modules per device and the device's input voltage limit
      match the data sheet.

### The boundary

- [ ] The array boundary is understood: 1 ft out from the array in every
      direction (2017 and later).
- [ ] The point where the DC conductors enter the building is found, and
      the run past 3 ft inside is controlled (2017 and later).
- [ ] On a 2014 job: the 10 ft and 5 ft distances are worked instead.

### The initiation device

- [ ] The initiation device is one of: the service disconnect, the PV
      system disconnect, or a readily accessible switch that plainly shows
      on and off (believed to match 690.12(C)).
- [ ] On a one- or two-family dwelling under 2017 or later, it is outside,
      readily accessible.
- [ ] Where there is more than one PV system, the number of initiation
      devices is within what the code allows (believed to be no more than
      six switches in one place; check your book).
- [ ] Turning it off shuts down the inverter's input as the maker describes.

### The labels

The code sets the label wording, colors and letter size. Read it from your
book; this checklist names what to look for, not the words.

- [ ] A rapid shutdown label at each service equipment location, or where
      the PV disconnect is, saying the system has rapid shutdown (believed
      to match 690.56(C) in 2014 to 2020, and 690.12(D) in 2023).
- [ ] On 2017 and later: the label shows which part of the array goes to
      low voltage when the switch is turned off, inside and outside the
      boundary. 2017 used two versions, one for systems that shut down the
      whole array and one for systems that shut down only the conductors
      leaving it. Check which your edition asks for.
- [ ] The initiation switch has its own label, with the color and minimum
      letter height the code sets.
- [ ] Labels are permanent, weather-resistant and readable from where a
      firefighter would stand.

### The test

- [ ] The maker's test procedure is on hand.
- [ ] A qualified person has initiated shutdown and confirmed the voltage
      outside the boundary dropped below the limit in the time allowed, and
      inside the boundary where the method calls for it. Record the reading,
      the time, the meter and who did it.
- [ ] The system restarts as the maker describes.

### Local and utility

- [ ] Any city or state amendment to 690.12 is found, or "none" is
      confirmed with the inspector.
- [ ] The fire department's or the utility's own requirements, such as a
      placard showing the switch location or a directory at the service,
      are found or confirmed not required.

## What to hand back

A list of each item as seen, not seen or open, with where it was checked,
the edition, the method and the open questions with who answers each. The
inspector decides.
