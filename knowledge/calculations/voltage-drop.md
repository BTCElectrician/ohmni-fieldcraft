# AC voltage-drop estimate: source and scope

- **Source:** Southwire, *Power Cable Installation Guide*, chapter 6,
  pp. 6-11–6-13, equations 6-26, 6-27 and 6-30 and worked example.
  [Manufacturer PDF](https://www.southwire.com/medias/sys_master/installation-manuals/installation-manuals/hc5/hcd/8887676076062/Power-Cable-Installation-Guide-Southwire.pdf).
  Revision/date is not established; accessed 2026-11-08. Formula and example
  inspected in the source; qualified technical review remains pending.
- **Supported:** approximate single-phase two-wire and balanced three-phase
  line-to-line voltage drop, one uniform run with a concentrated load at its
  end, negligible shunt capacitance and supplied lagging power factor. The
  supplied per-conductor AC resistance at operating temperature and reactance
  must apply to the actual installation. No impedance table is distributed.
- **Units and precision:** source V, line A, one-way ft, impedance ohms/1,000 ft,
  lagging power factor; 80-digit decimal operations, report rounded to 12
  decimal places, half up. Percent divides by source voltage, distinct from
  the source's voltage regulation based on load voltage. Comparisons use
  unrounded values.
- **Example check:** the source's 440 V, 250 A, 750 ft, 0.063 and 0.037
  ohms/1,000 ft, 0.8 power factor three-phase example gives approximately
  23.5 V line-to-line drop; its rounded intermediate values explain the small
  difference from the unrounded calculation. The source's 5.64% is regulation
  on load voltage, not this tool's percent of source voltage.
- **Exclusions:** no code tables, ampacity, installation approval, distributed
  loads, parallel sets, leading power factor, harmonics or unbalanced circuits.
  No claim is made that an impedance source supplied by a user is correct.
  This is a study result, not a reviewed engineering determination.
