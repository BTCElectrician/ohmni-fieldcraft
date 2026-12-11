# Panel schedule to study loads, NEC 2017

```text
Panel schedule to study loads, NEC 2017
=======================================

Code edition: NEC 2017, the edition this study uses for the job.

What you gave me
  line_to_line_voltage_v: 208
  line_to_neutral_voltage_v: 120
  system_basis: ABC four-wire wye
  schedule_source: E2.01, the Panel A schedule of the Bullhead City Community Park Restroom sealed electrical drawings, bid 25-P-003 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), permit set issued 2025-09-29, with equipment data from E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1)
  phase_load_unit: kVA
  panel_circuits: [{'circuit_number': '1', 'load_name': 'RR EF/LTG', 'poles': 1, 'phase_a': '0.144', 'continuous': True, 'nonlinear': True, 'demand_category': 'none', 'source': 'Ckt 1 RR EF/LTG, lighting part. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2) prints 0.744 kVA on phase A; E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) puts six 0.1 kVA exhaust fans EF-A1 to EF-A6 on A-1, leaving 0.144 kVA of lighting (E2.01 lighting 0.847 kVA = 0.144 + 0.703). Continuous: E2.01 takes lighting at 125%.'}, {'circuit_number': '1', 'load_name': 'RR EF/LTG', 'poles': 1, 'phase_a': '0.6', 'continuous': True, 'nonlinear': True, 'demand_category': 'none', 'source': 'Ckt 1 exhaust fans EF-A1 to EF-A6, 0.1 kVA each on A-1 per the E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) equipment schedule. E1.01 calculates them at 125% (0.13 kVA each); E2.01 counts them at 100% under other motors. Fieldcraft reconstruction uses the larger, 125%, so continuous.'}, {'circuit_number': '3', 'load_name': 'STORGE/EX LTG', 'poles': 1, 'phase_b': '0.703', 'continuous': True, 'nonlinear': True, 'demand_category': 'none', 'source': 'Ckt 3 STORGE/EX LTG, 0.703 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). Continuous: E2.01 takes lighting at 125%.'}, {'circuit_number': '5', 'load_name': 'CLG. FAN', 'poles': 1, 'phase_c': '0.6', 'continuous': False, 'nonlinear': True, 'demand_category': 'none', 'source': 'Ckt 5 CLG. FAN, 0.6 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'circuit_number': '7', 'load_name': 'CLG. FAN', 'poles': 1, 'phase_a': '0.9', 'continuous': False, 'nonlinear': True, 'demand_category': 'none', 'source': 'Ckt 7 CLG. FAN, 0.9 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'circuit_number': '9', 'load_name': 'EXT.REC.GFCI', 'poles': 1, 'phase_b': '0.36', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 9 EXT.REC.GFCI, 0.36 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles 9.66 kVA at 100% (under 10 kVA).'}, {'circuit_number': '11', 'load_name': 'EXT.REC.GFCI', 'poles': 1, 'phase_c': '0.36', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 11 EXT.REC.GFCI, 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit_number': '2', 'load_name': 'CUSTODIAL STR REC.', 'poles': 1, 'phase_a': '0.54', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 2 CUSTODIAL STR REC., 0.54 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit_number': '4', 'load_name': 'DRY STR REC.', 'poles': 1, 'phase_b': '0.54', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 4 DRY STR REC., 0.54 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit_number': '6', 'load_name': 'T.M.B. REC.', 'poles': 1, 'phase_c': '0.36', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 6 T.M.B. REC., 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit_number': '8', 'load_name': 'BLDG.SIGN.', 'poles': 1, 'phase_a': '1.2', 'continuous': True, 'nonlinear': True, 'demand_category': 'none', 'source': 'Ckt 8 BLDG.SIGN., 1.2 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 continuous 1.2 kVA at 125%.'}, {'circuit_number': '10', 'load_name': 'FACP', 'poles': 1, 'phase_b': '0.2', 'continuous': False, 'nonlinear': True, 'demand_category': 'none', 'source': 'Ckt 10 FACP, 0.2 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'circuit_number': '12', 'load_name': 'TAMPER & FLOW', 'poles': 1, 'phase_c': '0.2', 'continuous': False, 'nonlinear': True, 'demand_category': 'none', 'source': 'Ckt 12 TAMPER & FLOW, 0.2 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'circuit_number': '14', 'load_name': 'MISC. REF.', 'poles': 1, 'phase_a': '1.5', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 14 MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 counts it in receptacles at 100%.'}, {'circuit_number': '16', 'load_name': 'MISC. REF.', 'poles': 1, 'phase_b': '1.5', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 16 MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit_number': '18', 'load_name': 'MISC. REF.', 'poles': 1, 'phase_c': '1.5', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 18 MISC. REF., 1.5 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit_number': '20', 'load_name': 'FUTURE MISC. REF.', 'poles': 1, 'phase_a': '1.5', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 20 FUTURE MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit_number': '22', 'load_name': 'FUTURE MISC. REF.', 'poles': 1, 'phase_b': '1.5', 'continuous': False, 'nonlinear': False, 'demand_category': 'receptacle', 'source': 'Ckt 22 FUTURE MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'circuit_number': '35/37', 'load_name': 'WH-A', 'poles': 2, 'trip': '30', 'phase_c': '2.25', 'phase_a': '2.25', 'continuous': True, 'nonlinear': False, 'demand_category': 'none', 'source': 'Ckts 35/37 WH-A water heater, 30/2, 2.25 kVA on phases C and A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 21.63 A, 4.5 kVA, calc 5.63 kVA. E2.01 takes it as the largest motor at 125%, so continuous.'}, {'circuit_number': '39/41', 'load_name': 'OU-A1', 'poles': 2, 'trip': '20', 'phase_b': '1.145', 'phase_c': '1.145', 'continuous': True, 'nonlinear': False, 'demand_category': 'none', 'source': "Ckts 39/41 OU-A1 outdoor unit, 20/2, 1.14 kVA on phases B and C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 11 A, 2.29 kVA, calc 2.86 kVA at 125%. E2.01 counts it at 100% under other motors; Fieldcraft reconstruction uses the larger, E1.01's 2.29 kVA at 125%, so continuous."}]
  nec_edition: 2017

The work
  1. Receptacle demand, NEC 2017 Table 220.44
     first 10,000 VA at 100%, the remainder at 50%, shared across the receptacle rows in proportion
     9660 VA connected
     = 9660 VA demand
  2. Row 1 (ckt 1 RR EF/LTG): A-N, line to neutral
     continuous, nonlinear, full value
     A 144 VA
     = 144 VA per study row
  3. Row 2 (ckt 1 RR EF/LTG): A-N, line to neutral
     continuous, nonlinear, full value
     A 600 VA
     = 600 VA per study row
  4. Row 3 (ckt 3 STORGE/EX LTG): B-N, line to neutral
     continuous, nonlinear, full value
     B 703 VA
     = 703 VA per study row
  5. Row 4 (ckt 5 CLG. FAN): C-N, line to neutral
     noncontinuous, nonlinear, full value
     C 600 VA
     = 600 VA per study row
  6. Row 5 (ckt 7 CLG. FAN): A-N, line to neutral
     noncontinuous, nonlinear, full value
     A 900 VA
     = 900 VA per study row
  7. Row 6 (ckt 9 EXT.REC.GFCI): B-N, line to neutral
     noncontinuous, linear, receptacle demand
     B 360 VA
     = 360 VA per study row
  8. Row 7 (ckt 11 EXT.REC.GFCI): C-N, line to neutral
     noncontinuous, linear, receptacle demand
     C 360 VA
     = 360 VA per study row
  9. Row 8 (ckt 2 CUSTODIAL STR REC.): A-N, line to neutral
     noncontinuous, linear, receptacle demand
     A 540 VA
     = 540 VA per study row
  10. Row 9 (ckt 4 DRY STR REC.): B-N, line to neutral
     noncontinuous, linear, receptacle demand
     B 540 VA
     = 540 VA per study row
  11. Row 10 (ckt 6 T.M.B. REC.): C-N, line to neutral
     noncontinuous, linear, receptacle demand
     C 360 VA
     = 360 VA per study row
  12. Row 11 (ckt 8 BLDG.SIGN.): A-N, line to neutral
     continuous, nonlinear, full value
     A 1200 VA
     = 1200 VA per study row
  13. Row 12 (ckt 10 FACP): B-N, line to neutral
     noncontinuous, nonlinear, full value
     B 200 VA
     = 200 VA per study row
  14. Row 13 (ckt 12 TAMPER & FLOW): C-N, line to neutral
     noncontinuous, nonlinear, full value
     C 200 VA
     = 200 VA per study row
  15. Row 14 (ckt 14 MISC. REF.): A-N, line to neutral
     noncontinuous, linear, receptacle demand
     A 1500 VA
     = 1500 VA per study row
  16. Row 15 (ckt 16 MISC. REF.): B-N, line to neutral
     noncontinuous, linear, receptacle demand
     B 1500 VA
     = 1500 VA per study row
  17. Row 16 (ckt 18 MISC. REF.): C-N, line to neutral
     noncontinuous, linear, receptacle demand
     C 1500 VA
     = 1500 VA per study row
  18. Row 17 (ckt 20 FUTURE MISC. REF.): A-N, line to neutral
     noncontinuous, linear, receptacle demand
     A 1500 VA
     = 1500 VA per study row
  19. Row 18 (ckt 22 FUTURE MISC. REF.): B-N, line to neutral
     noncontinuous, linear, receptacle demand
     B 1500 VA
     = 1500 VA per study row
  20. Row 19 (ckt 35/37 WH-A): C-A, line to line
     continuous, linear, full value
     A 2250 VA + C 2250 VA
     = 4500 VA per study row
  21. Row 20 (ckt 39/41 OU-A1): B-C, line to line
     continuous, linear, full value
     B 1145 VA + C 1145 VA
     = 2290 VA per study row
  22. Nonlinear share and current-carrying conductors
     neutral counts when nonlinear load is more than half by any measure
     21.7% of the 20.997 kVA connected load (4.547 kVA nonlinear); 22.3% of the 23.357 kVA demand load (5.209 kVA nonlinear); 32.0% of the 14.207 kVA line-to-neutral connected load (4.547 kVA nonlinear)
     = 3 current-carrying conductors

The answer
  method_id: panel-schedule-loads-v1
  connected_va_by_phase: {'A': '8634', 'B': '5948', 'C': '6415'}
  demand_va_by_phase: {'A': '9682.5', 'B': '6410', 'C': '7263.75'}
  receptacle_connected_va: 9660
  receptacle_demand_va: 9660
  nonlinear_share: {'connected load': '21.7%', 'demand load': '22.3%', 'line-to-neutral connected load': '32.0%'}
  current_carrying_conductors: 3
  current_carrying_conductors_reason: Nonlinear load is not the major portion (more than half) by any measure: 21.7% of the 20.997 kVA connected load (4.547 kVA nonlinear); 22.3% of the 23.357 kVA demand load (5.209 kVA nonlinear); 32.0% of the 14.207 kVA line-to-neutral connected load (4.547 kVA nonlinear). Under NEC 2017 310.15(B)(5)(a) and (c) the neutral of this 3-phase 4-wire wye carries mainly the unbalanced current and is not counted, so the count is 3.
  study_load_rows: 20
  commercial_service_study_input: {'line_to_line_voltage_v': '208', 'line_to_neutral_voltage_v': '120', 'system_basis': 'ABC four-wire wye', 'load_basis': "Fieldcraft reconstruction from E2.01, the Panel A schedule of the Bullhead City Community Park Restroom sealed electrical drawings, bid 25-P-003 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), permit set issued 2025-09-29, with equipment data from E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1), not the engineer's phase calculation. Each circuit is placed on the phase or phases the schedule prints (connected 8.634 / 5.948 / 6.415 kVA on A / B / C). Continuous, nonlinear and receptacle marks were read from the drawing for each row (see each row's source); continuous rows take 125% in the study. Receptacle rows total 9660 VA; NEC 2017 Table 220.44 takes the first 10,000 VA at 100% and the rest at 50%, 9660 VA, shared in proportion. Line-to-line loads are entered at full line-to-line current on both phases; three-pole loads as three equal line-to-line legs. Assumed where a row gives none: power factor 1 (the schedule gives VA only, and the study's sizing sums current magnitudes). Total demand used: 23.357 kVA.", 'load_basis_edition': 2017, 'load_basis_established': True, 'loads': [{'connection': 'A-N', 'apparent_va': '144', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 1 RR EF/LTG, lighting part. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2) prints 0.744 kVA on phase A; E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) puts six 0.1 kVA exhaust fans EF-A1 to EF-A6 on A-1, leaving 0.144 kVA of lighting (E2.01 lighting 0.847 kVA = 0.144 + 0.703). Continuous: E2.01 takes lighting at 125%.'}, {'connection': 'A-N', 'apparent_va': '600', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 1 exhaust fans EF-A1 to EF-A6, 0.1 kVA each on A-1 per the E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) equipment schedule. E1.01 calculates them at 125% (0.13 kVA each); E2.01 counts them at 100% under other motors. Fieldcraft reconstruction uses the larger, 125%, so continuous.'}, {'connection': 'B-N', 'apparent_va': '703', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 3 STORGE/EX LTG, 0.703 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). Continuous: E2.01 takes lighting at 125%.'}, {'connection': 'C-N', 'apparent_va': '600', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 5 CLG. FAN, 0.6 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'connection': 'A-N', 'apparent_va': '900', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 7 CLG. FAN, 0.9 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group (1.9 kVA at 100%).'}, {'connection': 'B-N', 'apparent_va': '360', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 9 EXT.REC.GFCI, 0.36 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles 9.66 kVA at 100% (under 10 kVA).'}, {'connection': 'C-N', 'apparent_va': '360', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 11 EXT.REC.GFCI, 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'A-N', 'apparent_va': '540', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 2 CUSTODIAL STR REC., 0.54 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'B-N', 'apparent_va': '540', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 4 DRY STR REC., 0.54 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'C-N', 'apparent_va': '360', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 6 T.M.B. REC., 0.36 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'A-N', 'apparent_va': '1200', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'continuous', 'source': 'Ckt 8 BLDG.SIGN., 1.2 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 continuous 1.2 kVA at 125%.'}, {'connection': 'B-N', 'apparent_va': '200', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 10 FACP, 0.2 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'connection': 'C-N', 'apparent_va': '200', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 12 TAMPER & FLOW, 0.2 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 noncontinuous group at 100%.'}, {'connection': 'A-N', 'apparent_va': '1500', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 14 MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 counts it in receptacles at 100%.'}, {'connection': 'B-N', 'apparent_va': '1500', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 16 MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'C-N', 'apparent_va': '1500', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 18 MISC. REF., 1.5 kVA on phase C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'A-N', 'apparent_va': '1500', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 20 FUTURE MISC. REF., 1.5 kVA on phase A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'B-N', 'apparent_va': '1500', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'noncontinuous', 'source': 'Ckt 22 FUTURE MISC. REF., 1.5 kVA on phase B. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E2.01 receptacles at 100%.'}, {'connection': 'C-A', 'apparent_va': '4500', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'continuous', 'source': 'Ckts 35/37 WH-A water heater, 30/2, 2.25 kVA on phases C and A. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 21.63 A, 4.5 kVA, calc 5.63 kVA. E2.01 takes it as the largest motor at 125%, so continuous.'}, {'connection': 'B-C', 'apparent_va': '2290', 'power_factor': '1', 'reactive_direction': 'unity', 'classification': 'continuous', 'source': "Ckts 39/41 OU-A1 outdoor unit, 20/2, 1.14 kVA on phases B and C. Panel A schedule on sheet E2.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2). E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1): 208 V 2P, 11 A, 2.29 kVA, calc 2.86 kVA at 125%. E2.01 counts it at 100% under other motors; Fieldcraft reconstruction uses the larger, E1.01's 2.29 kVA at 125%, so continuous."}], 'phase_harmonic_bound_a': {'A': '11.85', 'B': '3.7625', 'C': '3.34'}, 'neutral_harmonic_bound_a': '0', 'harmonic_basis': "Assumed by Fieldcraft's panel-schedule-loads method; not the engineer's or utility's record. The drawing gives no harmonic data. Allowance: harmonic RMS current equal to 50% of the fundamental current of the rows marked nonlinear, from their connected load. phase A 23.7 A nonlinear x 0.5 = 11.85 A; phase B 7.525 A nonlinear x 0.5 = 3.7625 A; phase C 6.6667 A nonlinear x 0.5 = 3.34 A. Line-to-line nonlinear rows count on both of their phases. Neutral bound 0: the neutral is not counted (310.15(B)(5)(a) and (c)), and the study's three-conductor path requires a zero neutral harmonic bound. The real triplen current is small but not zero: adding the line-to-neutral allowances to the neutral would raise its bound by about 1.25 x 18.95 A.", 'current_carrying_conductors': 3, 'neutral_minimum_a': '57.25', 'neutral_minimum_basis': "Fieldcraft reconstruction from E2.01, the Panel A schedule of the Bullhead City Community Park Restroom sealed electrical drawings, bid 25-P-003 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), permit set issued 2025-09-29, with equipment data from E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1) under 220.61(A), not the engineer's neutral calculation: the largest phase's line-to-neutral demand with continuous rows at 125% and no neutral reduction. Phase A: 6870 VA / 120 V = 57.25 A.", 'neutral_exclusion_basis': "Fieldcraft reading of E2.01, the Panel A schedule of the Bullhead City Community Park Restroom sealed electrical drawings, bid 25-P-003 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2), permit set issued 2025-09-29, with equipment data from E1.01 (https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1), not the engineer's statement. Nonlinear load is not the major portion (more than half) by any measure: 21.7% of the 20.997 kVA connected load (4.547 kVA nonlinear); 22.3% of the 23.357 kVA demand load (5.209 kVA nonlinear); 32.0% of the 14.207 kVA line-to-neutral connected load (4.547 kVA nonlinear). Under NEC 2017 310.15(B)(5)(a) and (c) the neutral of this 3-phase 4-wire wye carries mainly the unbalanced current and is not counted, so the count is 3."}

Watch for
  - The continuous, nonlinear and receptacle marks are the reader's judgment from the drawing. Check them against the schedule and notes before relying on the study.
  - Merge commercial_service_study_input into the commercial-service-study input with the same nec_edition or jurisdiction. Conductors, terminals, insulation, ambient, the service device and fault data still come from the drawing or are labeled assumed there.

This is an electrician's study. It is not a stamped design, and the
inspector and the engineer of record still decide.
```
