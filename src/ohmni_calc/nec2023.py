"""NEC 2023 values and citations for the pack's NEC tables.

Each entry is what changes from the 2017 table of the same name: the 2023 citation always, and the values
where the 2023 page prints a different number. tables.use_edition(2023) lays these over the 2017 tables.
Every entry here was checked against the printed NFPA 70-2023 in NFPA's free access viewer on 2026-12-10;
verified_2023.json holds the sign-off for each. Generated once, then kept by hand.
"""
import re

EDITION = 2023

CHANGES = {'ampacity_cu': {'believed_to_match': 'Table 310.16, copper, 30 C ambient, 3 or fewer current-carrying conductors. '
                                      'The ** on #14, #12 and #10: see 240.4(D) for the largest breaker or fuse'},
 'ampacity_al': {'believed_to_match': 'Table 310.16, aluminum or copper-clad aluminum, 30 C ambient, 3 or fewer '
                                      'current-carrying conductors. The ** on #12 and #10: see 240.4(D) for the '
                                      'largest breaker or fuse'},
 'conduit_fill_limit': {'believed_to_match': 'Chapter 9, Table 1, percent of raceway cross-section; Note 4: a nipple '
                                             'not over 24 in between boxes, cabinets and similar enclosures may be '
                                             'filled to 60 percent'},
 'bend_radius_one_shot_in': {'believed_to_match': 'Chapter 9 Table 2, one shot and full shoe benders'},
 'pull_tightest_standard_bend_in': {'believed_to_match': 'Chapter 9, Table 2, one shot and full shoe benders column: '
                                                         'the tightest standard bend by trade size, centerline '
                                                         'radius in inches. Used when no radius is given, and no '
                                                         'radius under it is taken.'},
 'bend_radius_other_in': {'believed_to_match': "Chapter 9 Table 2, other bends. The printed heading is only 'Other "
                                               "Bends'; this pack reads it as segment bends and every bend not made "
                                               'with a one shot or full shoe bender'},
 'conduit_area_printed_in2': {'believed_to_match': 'Chapter 9, Table 4, the printed areas in square inches by '
                                                   'raceway and trade size: over 2 wires 40 percent, 60 percent (a '
                                                   'nipple), 1 wire 53 percent, 2 wires 31 percent, total 100 '
                                                   'percent. Fill and the Note 7 count are worked from these printed '
                                                   'figures, never recomputed from the diameter NEC 2023 also prints '
                                                   'EMT and IMC in trade sizes 5 and 6',
                              'values': {'EMT 1/2': [0.122, 0.182, 0.161, 0.094, 0.304],
                                         'EMT 3/4': [0.213, 0.32, 0.283, 0.165, 0.533],
                                         'EMT 1': [0.346, 0.519, 0.458, 0.268, 0.864],
                                         'EMT 1-1/4': [0.598, 0.897, 0.793, 0.464, 1.496],
                                         'EMT 1-1/2': [0.814, 1.221, 1.079, 0.631, 2.036],
                                         'EMT 2': [1.342, 2.013, 1.778, 1.04, 3.356],
                                         'EMT 2-1/2': [2.343, 3.515, 3.105, 1.816, 5.858],
                                         'EMT 3': [3.538, 5.307, 4.688, 2.742, 8.846],
                                         'EMT 3-1/2': [4.618, 6.927, 6.119, 3.579, 11.545],
                                         'EMT 4': [5.901, 8.852, 7.819, 4.573, 14.753],
                                         'RMC 1/2': [0.125, 0.188, 0.166, 0.097, 0.314],
                                         'RMC 3/4': [0.22, 0.329, 0.291, 0.17, 0.549],
                                         'RMC 1': [0.355, 0.532, 0.47, 0.275, 0.887],
                                         'RMC 1-1/4': [0.61, 0.916, 0.809, 0.473, 1.526],
                                         'RMC 1-1/2': [0.829, 1.243, 1.098, 0.642, 2.071],
                                         'RMC 2': [1.363, 2.045, 1.806, 1.056, 3.408],
                                         'RMC 2-1/2': [1.946, 2.919, 2.579, 1.508, 4.866],
                                         'RMC 3': [3.0, 4.499, 3.974, 2.325, 7.499],
                                         'RMC 3-1/2': [4.004, 6.006, 5.305, 3.103, 10.01],
                                         'RMC 4': [5.153, 7.729, 6.828, 3.994, 12.882],
                                         'RMC 5': [8.085, 12.127, 10.713, 6.266, 20.212],
                                         'RMC 6': [11.663, 17.495, 15.454, 9.039, 29.158],
                                         'PVC40 1/2': [0.114, 0.171, 0.151, 0.088, 0.285],
                                         'PVC40 3/4': [0.203, 0.305, 0.269, 0.157, 0.508],
                                         'PVC40 1': [0.333, 0.499, 0.441, 0.258, 0.832],
                                         'PVC40 1-1/4': [0.581, 0.872, 0.77, 0.45, 1.453],
                                         'PVC40 1-1/2': [0.794, 1.191, 1.052, 0.616, 1.986],
                                         'PVC40 2': [1.316, 1.975, 1.744, 1.02, 3.291],
                                         'PVC40 2-1/2': [1.878, 2.817, 2.488, 1.455, 4.695],
                                         'PVC40 3': [2.907, 4.361, 3.852, 2.253, 7.268],
                                         'PVC40 3-1/2': [3.895, 5.842, 5.161, 3.018, 9.737],
                                         'PVC40 4': [5.022, 7.532, 6.654, 3.892, 12.554],
                                         'PVC40 5': [7.904, 11.856, 10.473, 6.126, 19.761],
                                         'PVC40 6': [11.427, 17.14, 15.141, 8.856, 28.567],
                                         'IMC 1/2': [0.137, 0.205, 0.181, 0.106, 0.342],
                                         'IMC 3/4': [0.235, 0.352, 0.311, 0.182, 0.586],
                                         'IMC 1': [0.384, 0.575, 0.508, 0.297, 0.959],
                                         'IMC 1-1/4': [0.659, 0.988, 0.873, 0.51, 1.647],
                                         'IMC 1-1/2': [0.89, 1.335, 1.179, 0.69, 2.225],
                                         'IMC 2': [1.452, 2.178, 1.924, 1.125, 3.63],
                                         'IMC 2-1/2': [2.054, 3.081, 2.722, 1.592, 5.135],
                                         'IMC 3': [3.169, 4.753, 4.199, 2.456, 7.922],
                                         'IMC 3-1/2': [4.234, 6.351, 5.61, 3.281, 10.584],
                                         'IMC 4': [5.452, 8.179, 7.224, 4.226, 13.631],
                                         'PVC80 1/2': [0.087, 0.13, 0.115, 0.067, 0.217],
                                         'PVC80 3/4': [0.164, 0.246, 0.217, 0.127, 0.409],
                                         'PVC80 1': [0.275, 0.413, 0.365, 0.213, 0.688],
                                         'PVC80 1-1/4': [0.495, 0.742, 0.656, 0.383, 1.237],
                                         'PVC80 1-1/2': [0.684, 1.027, 0.907, 0.53, 1.711],
                                         'PVC80 2': [1.15, 1.725, 1.523, 0.891, 2.874],
                                         'PVC80 2-1/2': [1.647, 2.471, 2.183, 1.277, 4.119],
                                         'PVC80 3': [2.577, 3.865, 3.414, 1.997, 6.442],
                                         'PVC80 3-1/2': [3.475, 5.213, 4.605, 2.693, 8.688],
                                         'PVC80 4': [4.503, 6.755, 5.967, 3.49, 11.258],
                                         'PVC80 5': [7.142, 10.713, 9.463, 5.535, 17.855],
                                         'PVC80 6': [10.239, 15.359, 13.567, 7.935, 25.598],
                                         'EMT 5': [8.085, 12.127, 10.713, 6.266, 20.212],
                                         'EMT 6': [11.663, 17.495, 15.454, 9.039, 29.158],
                                         'IMC 5': [8.528, 12.792, 11.3, 6.61, 21.32],
                                         'IMC 6': [12.304, 18.456, 16.302, 9.536, 30.76]}},
 'conduit_id_in': {'believed_to_match': 'Chapter 9, Table 4, nominal internal diameter in inches, by trade size: EMT '
                                        '(Article 358), RMC (344), PVC schedule 40 (352), IMC (342), PVC schedule 80 '
                                        '(352). EMT and IMC stop at 4 NEC 2023 also prints EMT and IMC in trade '
                                        'sizes 5 and 6',
                   'values': {'1/2': [0.622, 0.632, 0.602, 0.66, 0.526],
                              '3/4': [0.824, 0.836, 0.804, 0.864, 0.722],
                              '1': [1.049, 1.063, 1.029, 1.105, 0.936],
                              '1-1/4': [1.38, 1.394, 1.36, 1.448, 1.255],
                              '1-1/2': [1.61, 1.624, 1.59, 1.683, 1.476],
                              '2': [2.067, 2.083, 2.047, 2.15, 1.913],
                              '2-1/2': [2.731, 2.489, 2.445, 2.557, 2.29],
                              '3': [3.356, 3.09, 3.042, 3.176, 2.864],
                              '3-1/2': [3.834, 3.57, 3.521, 3.671, 3.326],
                              '4': [4.334, 4.05, 3.998, 4.166, 3.786],
                              '5': [5.073, 5.073, 5.016, 5.21, 4.768],
                              '6': [6.093, 6.093, 6.031, 6.258, 5.709]}},
 'thhn_area_in2': {'believed_to_match': 'Chapter 9, Table 5, Types THHN, THWN and THWN-2, approximate area in square '
                                        'inches as printed'},
 'thhn_diameter_in': {'believed_to_match': 'Chapter 9, Table 5, Types THHN, THWN and THWN-2, approximate diameter in '
                                           'inches'},
 'xhhw_area_in2': {'believed_to_match': 'Chapter 9, Table 5, Types XHHW, XHHW-2 and XHH, approximate area in square '
                                        'inches as printed'},
 'xhhw_diameter_in': {'believed_to_match': 'Chapter 9, Table 5, Types XHHW, XHHW-2 and XHH, approximate diameter in '
                                           'inches'},
 'bare_diameter_in': {'believed_to_match': 'Chapter 9, Table 8, stranded conductors, overall diameter in inches (7 '
                                           'strands #14 to #2, 19 strands #1 to 4/0, 37 and 61 strands above). Note '
                                           '3: compact and compressed stranding run about 9 and 3 percent smaller'},
 'bare_area_in2': {'believed_to_match': 'Chapter 9, Table 8, stranded conductors, overall area in square inches as '
                                        'printed (3 places; 12 AWG prints 0.006)'},
 'conductor_cmil': {'believed_to_match': 'Chapter 9, Table 8, area in circular mils as printed, 18 AWG through 4/0. '
                                         'Sizes 250 kcmil and up are their own name in thousands of circular mils. '
                                         'Used where the code works in circular mils, as 250.122(B) does'},
 'impedance_cu': {'believed_to_match': 'Chapter 9, Table 9, copper, ohms to neutral per 1000 ft at 75 C. A computed '
                                       'estimate can replace this.'},
 'impedance_al': {'believed_to_match': 'Chapter 9, Table 9, aluminum, ohms to neutral per 1000 ft at 75 C'},
 'terminal_temperature_rule': {'believed_to_match': '110.14(C)(1)(a): circuits rated 100 A or less, or terminals '
                                                    'marked for 14 AWG through 1 AWG, use the 60 C column unless the '
                                                    'equipment is listed and identified for the higher rated '
                                                    'conductors; a motor marked design letter B, C or D may use 75 C '
                                                    'wire at its 75 C ampacity. 110.14(C)(1)(b): over 100 A, or '
                                                    'terminals for wire larger than 1 AWG, 75 C'},
 'terminal_60c_wire_sizes': {'believed_to_match': '110.14(C)(1)(a): the 60 C rule covers circuits rated 100 A or '
                                                  'less OR terminals marked for #14 through #1, unless the equipment '
                                                  'is listed and identified for use with the higher rated wire. So '
                                                  '#1 and smaller is taken at 60 C on a circuit of any rating unless '
                                                  'the gear is said to be marked 75 C. A motor marked design letter B, '
                                                  'C or D may also use 75 C wire (110.14(C)(1)(a)(4)); only '
                                                  'motor-circuit reads that'},
 'multi_outlet_branch_ratings': {'believed_to_match': '210.18, NEC 2023: a branch circuit to more than one outlet is '
                                                      'rated 10, 15, 20, 30, 40, or 50 A, and 210.18 Exception No. 2 '
                                                      'keeps a 10 A branch circuit off receptacle outlets. 210.23(A) '
                                                      'limits what a 10 A one may feed; 210.23(B) limits 15 and 20 A '
                                                      'ones (one cord-and-plug item at most 80 percent of the '
                                                      'rating, fastened-in-place equipment at most 50 percent when '
                                                      'lighting or other loads are on it too); 210.23(C) and (D) '
                                                      'limit what a 30, 40, or 50 A one may feed, and over 50 A '
                                                      '(210.23(E)) it feeds only nonlighting outlets on industrial '
                                                      'premises with qualified maintenance. The limited list below '
                                                      'is the 30, 40 and 50 A ones; this pack does not pick a 10 A '
                                                      'multi-outlet circuit, because it cannot see whether a '
                                                      'receptacle is on it',
                                 'values': {'ratings': [10, 15, 20, 30, 40, 50], 'limited ratings': [30, 40, 50]}},
 'continuous_load_factor': {'believed_to_match': '210.19(A)(1), 210.20(A), 215.2(A)(1), 215.3: the continuous load '
                                                 'counts at 125 percent, plus 100 percent of the noncontinuous load, '
                                                 'for the device and the wire; 100 percent where the assembly with '
                                                 'its device is listed for 100 percent operation. The wire also has '
                                                 'to carry the load after correction and adjustment (210.19(A)(2), '
                                                 '215.2(A)(2)), and a grounded conductor not landed on a device may '
                                                 'be sized at 100 percent (215.2(A)(1) Exception No. 3)'},
 'load_study_rule': {'believed_to_match': '220.87: existing load is the maximum demand from a year of data (the code '
                                          'names no window for the year; this pack reads it at 15 minutes, as '
                                          'utility demand meters do), or, by the Exception, the highest average kW '
                                          'over a 15 minute interval from at least 30 days of recording, times 125 '
                                          'percent, plus the new load. The 30 day recording has to be on the highest '
                                          'loaded phase, with the building occupied, and include by measurement or '
                                          'calculation the larger of the heating or cooling load and other periodic '
                                          "or seasonal loads; this pack's phase allowance and season lines carry "
                                          "those. 'Monthly bills for a year' is this pack's reading of 'a 1-year "
                                          "period'; the code does not name bills."},
 'next_size_up_rule': {'believed_to_match': '240.4(B): the next standard device size up is allowed at or under this '
                                            'rating, when the conductors are not a branch circuit to more than one '
                                            'receptacle for cord-and-plug loads, and the ampacity is not itself a '
                                            'standard rating. Over 800 A, 240.4(C): the ampacity has to be at least '
                                            'the device'},
 'small_conductor_ocpd_limit': {'believed_to_match': '240.4(D)(4), (6) and (8), copper, #14 through #10. 18 AWG (7 '
                                                     'A) and 16 AWG (10 A) are in 240.4(D)(1) and (2) with '
                                                     'conditions, and 14 AWG copper-clad aluminum (10 A) is in '
                                                     '240.4(D)(3); none of those is keyed. 240.4(E) and (G) set '
                                                     'other limits for some conductors and loads'},
 'small_conductor_ocpd_limit_al': {'believed_to_match': '240.4(D)(5) and (7), aluminum and copper-clad aluminum'},
 'standard_ocpd': {'believed_to_match': 'Table 240.6(A) standard ampere ratings. NEC 2023 prints 10 A as a standard '
                                        'rating for fuses and inverse time breakers (in 2017, 10 A was a fuse-only '
                                        'rating)',
                   'values': {'ratings': [10,
                                          15,
                                          20,
                                          25,
                                          30,
                                          35,
                                          40,
                                          45,
                                          50,
                                          60,
                                          70,
                                          80,
                                          90,
                                          100,
                                          110,
                                          125,
                                          150,
                                          175,
                                          200,
                                          225,
                                          250,
                                          300,
                                          350,
                                          400,
                                          450,
                                          500,
                                          600,
                                          700,
                                          800,
                                          1000,
                                          1200,
                                          1600,
                                          2000,
                                          2500,
                                          3000,
                                          4000,
                                          5000,
                                          6000]}},
 'standard_fuse_only_ratings': {'believed_to_match': '240.6(A): additional standard ampere ratings for fuses. NEC '
                                                     '2023 prints 1, 3, 6 and 601 A; 10 A moved into Table 240.6(A)',
                                'values': {'ratings': [1, 3, 6, 601]}},
 'gec_cu_national': {'believed_to_match': 'Table 250.66 (national), keyed by the largest ungrounded service '
                                          'conductor or its equal area for parallel sets (Note 1); with no service '
                                          'conductors, size from the conductor the load would need (Note 2); it also '
                                          'covers derived conductors of a separately derived system. It is never '
                                          'more than 6 AWG copper to a rod, pipe or plate electrode (250.66(A)) or 4 '
                                          'AWG copper to a concrete-encased electrode (250.66(B)), whatever the '
                                          'table says. No calculator in this pack sizes the electrode conductor from '
                                          'it. CHICAGO REPLACES THIS TABLE. Do not use in Chicago until the Chicago '
                                          'table is keyed.'},
 'supply_side_bonding_jumper': {'believed_to_match': '250.30(A)(2) and Table 250.102(C)(1): supply-side bonding '
                                                     'jumper by the area of the largest ungrounded conductor (or the '
                                                     'total area of parallel sets), and 12.5 percent of that area '
                                                     'past the last row. Note 1: never required larger than the '
                                                     'largest ungrounded conductor or set. Note 2: a jumper of '
                                                     'another metal is sized on an assumed set of its own metal'},
 'egc_cu': {'believed_to_match': 'Table 250.122, copper equipment grounding conductor by the rating of the '
                                 'overcurrent device ahead of it, not exceeding the amps listed. It goes up with the '
                                 'phases when they are upsized (250.122(B)), and it may need to be larger than the '
                                 'table to clear a fault (250.4(A)(5))'},
 'egc_al': {'believed_to_match': 'Table 250.122, aluminum or copper-clad aluminum equipment grounding conductor by '
                                 'overcurrent device rating; see 250.120 for where aluminum may be installed. It '
                                 'goes up with the phases when they are upsized (250.122(B)). NEC 2023 prints 1250 '
                                 'kcmil for 5000 and 6000 A (2017 printed 1200)',
            'values': {'15': '12',
                       '20': '10',
                       '60': '8',
                       '100': '6',
                       '200': '4',
                       '300': '2',
                       '400': '1',
                       '500': '1/0',
                       '600': '2/0',
                       '800': '3/0',
                       '1000': '4/0',
                       '1200': '250',
                       '1600': '350',
                       '2000': '400',
                       '2500': '600',
                       '3000': '600',
                       '4000': '750',
                       '5000': '1250',
                       '6000': '1250'}},
 'insulation_temperature_column': {'believed_to_match': 'Table 310.4(1) and the column headings of Table 310.16: the '
                                                        'column each insulation type starts from in a dry location. '
                                                        'THHW is 90 C dry only: damp or wet it is 75 C (see '
                                                        'insulation_damp_rule). NM-B starts from its 90 C wire '
                                                        'inside (334.112), which 334.80 lets NM use for correction '
                                                        'and adjustment. UF and UF-B start from 60 C: 340.80 (2023) '
                                                        'gives UF the ampacity of a 60 C conductor and no 90 C '
                                                        'start, whatever the wire inside is rated'},
 'insulation_wet_column': {'believed_to_match': 'Table 310.4(1): the column each insulation type is rated for in a '
                                                "wet location. 'not for wet' means the type is listed for dry and "
                                                'damp only (THHN), or the cable is not permitted wet or damp (NM-B, '
                                                '334.12(B)(4)). UF and UF-B are 60 C wet: 340.80 gives UF cable the '
                                                '60 C ampacity whatever the maker rates the wire inside. USE is '
                                                "printed 75 C with 'See Article 338'; 338.12(B)(1) keeps USE out of "
                                                'interior wiring'},
 'insulation_damp_rule': {'believed_to_match': 'Table 310.4(1): THHW is rated 90 C in a dry location and 75 C in a '
                                               'wet one, with no damp rating, so damp is worked at its wet column. '
                                               '334.12(B)(4): NM and NMS are not permitted in wet or damp locations. '
                                               'Every other type in the pack is rated the same dry and damp, so damp '
                                               'is asked only for these'},
 'parallel_min_size': {'believed_to_match': '310.10(G)(1): 1/0 and larger for each phase, polarity, neutral or '
                                            'grounded conductor run in parallel. Not worked here: Exception No. 1 '
                                            '(smaller for control power to instruments, contactors, relays and the '
                                            'like, or 360 Hz and up, under its conditions) and Exception No. 2 (2 '
                                            'and 1 AWG neutrals in existing installations under engineering '
                                            'supervision)'},
 'parallel_minimum_size': {'believed_to_match': '310.10(G)(1): 1/0 and larger for each phase, polarity, neutral or '
                                                'grounded conductor run in parallel. Not worked here: Exception No. '
                                                '1 (smaller for control power to instruments, contactors, relays and '
                                                'the like, or 360 Hz and up, under its conditions) and Exception No. '
                                                '2 (2 and 1 AWG neutrals in existing installations under engineering '
                                                'supervision)'},
 'rooftop_sun_adder': {'believed_to_match': '310.15(B)(2), NEC 2023: a raceway or cable in direct sun on or above a '
                                            'roof where the distance from the roof to the bottom of the raceway or '
                                            'cable is less than 3/4 in (19 mm) adds 33 C to the outdoor '
                                            'temperature. XHHW-2 is exempt (its Exception). 3/4 in or more above '
                                            'the roof takes no adder. NEC 2017 drew the line at 7/8 in',
                       'values': {'under_in': 0.75, 'adder_c': 33}},
 'short_raceway_no_bundling': {'believed_to_match': '310.15(C)(1)(b), NEC 2023 (310.15(B)(3)(a)(2) in 2017): no '
                                                    'bundling adjustment for conductors in a raceway 24 in or '
                                                    'shorter'},
 'bundling_adjustment': {'believed_to_match': 'Table 310.15(C)(1), more than 3 current-carrying conductors. The '
                                              'count is every conductor in the raceway or cable, spares included, '
                                              'adjusted by 310.15(E) and (F) for neutrals and grounds, and leaving '
                                              'out conductors that cannot be energized at the same time'},
 'box_volume_standard': {'believed_to_match': 'Table 314.16(A), metal boxes, cubic inches; 4 oct is the printed 4 in '
                                              'round or octagonal box. The 4 x 2-1/8 device boxes, masonry boxes and '
                                              'FS and FD bodies are not keyed'},
 'box_volume_allowance': {'believed_to_match': 'Table 314.16(B), volume allowance required per conductor, cubic '
                                               'inches. The double allowance for a device yoke and the single ones '
                                               'for clamps, fittings and grounds are in 314.16(B)(2) to (5), not '
                                               'this table'},
 'pull_box_rule': {'believed_to_match': '314.28(A), for raceways with conductors 4 AWG or larger: straight pull 8 x '
                                        'largest trade size; angle or U pull, and any box where splices are made, 6 '
                                        'x largest + sum of others in the row on the same wall; 6 x the larger trade '
                                        'size between entries of the same conductor. Not worked here: the exception '
                                        'for an entry opposite a removable cover, and listed smaller boxes under '
                                        '314.28(A)(3)'},
 'nmc_cable_rule': {'believed_to_match': 'Type NMC, its own cable, not NM-B: 334.10(B)(1), NEC 2023, permits it '
                                         'exposed and concealed in dry, wet, damp, or corrosive locations (2017 said '
                                         'dry, moist, damp, or corrosive, and wet was refused); 334.112 makes its '
                                         'conductors 90 C, and 334.80 holds NM, NMC and NMS to the 60 C ampacity '
                                         'with the 90 C rating used for correction and adjustment',
                    'values': {'dry': '90C', 'damp': '90C', 'wet': '90C', 'cable': '60C'}},
 'cable_ampacity_column': {'believed_to_match': '334.80 (NM-B: ampacity of a 60 C conductor; the 90 C rating may be '
                                                'used for correction and adjustment if the final number does not '
                                                'exceed the 60 C one) and 340.80 (UF and UF-B: ampacity of a 60 C '
                                                'conductor, and the 2023 text gives no 90 C start, so correction and '
                                                'adjustment start from the 60 C column too). NM in cable tray goes '
                                                'to 392.80(A), not here'},
 'conduit_support_spacing_ft': {'believed_to_match': 'NEC 2023 support spacing, feet (the same numbers as 2017): EMT '
                                                     '358.30(A); RMC 344.30(B)(1) and IMC 342.30(B)(1); RMC and IMC '
                                                     'on straight runs made up with threaded couplings that keep '
                                                     'stress off the terminations, Table 344.30(B), which '
                                                     '342.30(B)(2) also uses; rigid PVC Table 352.30(B). Each also '
                                                     'has to be fastened within 3 ft of every box or termination, '
                                                     'which this spacing does not check. Local amendments are not '
                                                     'applied.'},
 'motor_branch_percent': {'believed_to_match': '430.22 (branch wire, 125 percent of the motor full-load current '
                                               'rating), 430.32(A)(1) (overload, percent of the motor NAMEPLATE '
                                               'full-load current: 125 with a marked service factor 1.15 or more, '
                                               '125 with a marked temperature rise of 40 C or less, 115 for all '
                                               'others), 430.110(A) (disconnect, at least 115 percent, 1000 V or '
                                               'less; a listed unfused motor-circuit switch rated in horsepower at '
                                               "least the motor's may be under it)"},
 'motor_short_circuit_percent': {'believed_to_match': 'Table 430.52(C)(1) (Table 430.52 in 2017), largest '
                                                      'short-circuit and ground-fault device, percent of full-load '
                                                      'current, by motor type. The squirrel cage row is the printed '
                                                      "'squirrel cage, other than Design B energy-efficient'. "
                                                      'Footnote: the non-time-delay column also covers time-delay '
                                                      'Class CC fuses. The single-phase, synchronous and DC rows are '
                                                      'not keyed'},
 'motor_starting_ceiling_percent': {'believed_to_match': '430.52(C)(1)(b), NEC 2023 (430.52(C)(1) Exception No. 2 in '
                                                         '2017): the most a device may be where the motor will not '
                                                         'start on the Table 430.52(C)(1) value, percent of the same '
                                                         'full-load current. (1) a nontime-delay fuse not over 600 '
                                                         'A, or a time-delay Class CC fuse: 400. (2) a time-delay '
                                                         '(dual-element) fuse: 225. (3) an inverse time breaker: 400 '
                                                         'for a full-load current of 100 A or less, 300 over 100 A '
                                                         "(the split is the motor's current, not the breaker's "
                                                         'rating). (4) any fuse in the 601 to 6000 A class: 300, '
                                                         'dual-element too'},
 'motor_feeder_percent': {'believed_to_match': "430.24 (feeder conductors: 125 percent of the highest-rated motor's "
                                               'full-load current, 100 percent of the other motors, 125 percent of '
                                               'continuous and 100 percent of noncontinuous other loads; Exception '
                                               'No. 2 sends motor-operated electric heat to 424.4(B), 125 percent), '
                                               "430.62(A) and 430.63 (the feeder device: the largest branch device's "
                                               'maximum plus the full-load currents of the other motors, plus the '
                                               'other loads, continuous at 125 percent as 215.3 holds a feeder '
                                               'device), and the light end of a marked unit: its minimum circuit '
                                               'ampacity divided by 1.25, because the MCA carries 125 percent of the '
                                               "unit's largest motor (440.33, 440.4(B))"},
 'capacitor_conductor_percent': {'believed_to_match': '460.8(A), capacitor circuit conductor ampacity: at least 135 '
                                                      "percent of the capacitor's rated current, and where the "
                                                      'capacitor connects to a motor circuit, at least one third of '
                                                      'the ampacity of the motor circuit conductors and in no case '
                                                      'under the 135 percent: the larger of the two'},
 'hvac_percent': {'believed_to_match': "440.32 (one compressor's wire, 125 percent of the greater of its rated-load "
                                       'current and branch-circuit selection current), 440.33 (a compressor with '
                                       'other motors: 25 percent of the highest-rated added to the sum), 440.22(A) '
                                       '(branch breaker or fuse, 175 percent; Exception No. 1, the next standard size '
                                       'up where that is not a standard size; Exception No. 2, up to 225 percent '
                                       'where the unit will not start; Exception No. 3, not required under 15 A), 440.12(A)(1) and (B)(2) '
                                       '(disconnect, 115 percent), 440.12(C) (locked-rotor current taken as 6 times '
                                       'the rated-load current where not marked), 440.35 (wire ampacity at least the '
                                       'marked minimum circuit ampacity, no percent added)'},
 'transformer_ocpd_percent': {'believed_to_match': 'Table 450.3(B), 1000 V and less, percent of rated current. Note '
                                                   '1: the next higher standard rating is allowed only where the '
                                                   'percent is 125; the 167, 300 and 250 figures are maximums. Note '
                                                   '2 (up to six secondary devices together) and Note 3 '
                                                   '(transformers with coordinated thermal overload protection) are '
                                                   'not worked here'},
 'motor_flc_1ph': {'believed_to_match': 'Table 430.248, single-phase alternating-current motors, full-load current '
                                        'in amps. Rows by horsepower: 0.17 is 1/6, 0.25 is 1/4, 0.33 is 1/3'},
 'motor_flc_3ph': {'believed_to_match': 'Table 430.250, induction-type squirrel cage and wound rotor motors, '
                                        'full-load current in amps; the 115 V, 2300 V and synchronous columns are '
                                        'not keyed'},
 'motor_lrc_1ph': {'believed_to_match': 'Table 430.251(A), conversion table of single-phase locked-rotor currents '
                                        'for selection of disconnecting means and controllers as determined from '
                                        'horsepower and voltage rating, maximum locked-rotor current in amps'},
 'motor_lrc_3ph': {'believed_to_match': 'Table 430.251(B), conversion table of polyphase design B, C, and D maximum '
                                        'locked-rotor currents for selection of disconnecting means and controllers '
                                        'as determined from horsepower and voltage rating and design letter, in '
                                        'amps. The 115 V column is not keyed. Design A motors are not limited to a '
                                        "maximum locked-rotor current (the table's footnote)"}}

# Section numbers the calculators print in their 2017 form, and the 2023 number for each (read on the 2023 pages
# named in verified_2023.json). Longest first, so a subsection is renamed before its parent.
_RENUMBER = [
    (r"Table 310\.15\(B\)\(16\)", "Table 310.16"),
    (r"310\.15\(B\)\(16\)", "310.16"),
    (r"Table 310\.15\(B\)\(2\)\(a\)", "Table 310.15(B)(1)(1)"),
    (r"310\.15\(B\)\(2\)\(a\)", "310.15(B)(1)"),
    (r"310\.15\(B\)\(2\)(?!\()", "310.15(B)(1)"),
    (r"310\.15\(B\)\(3\)\(a\)\(2\)", "310.15(C)(1)(b)"),
    (r"310\.15\(B\)\(3\)\(a\)", "310.15(C)(1)"),
    (r"310\.15\(B\)\(3\)\(c\)", "310.15(B)(2)"),
    (r"310\.15\(B\)\(5\)\(a\)", "310.15(E)(1)"),
    (r"310\.15\(B\)\(5\)\(b\)", "310.15(E)(2)"),
    (r"310\.15\(B\)\(5\)\(c\)", "310.15(E)(3)"),
    (r"310\.15\(B\)\(5\)", "310.15(E)"),
    (r"310\.15\(B\)\(6\)", "310.15(F)"),
    (r"310\.15\(B\)\(7\)", "310.12"),
    (r"310\.104\(A\)", "310.4(1)"),
    (r"310\.10\(H\)", "310.10(G)"),
    (r"210\.19\(A\)\(1\)\(a\)", "210.19(A)(1)"),
    (r"210\.19\(A\)\(1\)\(b\)", "210.19(A)(2)"),
    (r"215\.2\(A\)\(1\)\(a\)", "215.2(A)(1)"),
    (r"215\.2\(A\)\(1\)\(b\)", "215.2(A)(2)"),
    # 2023 split 210.63 into (A), heating, air-conditioning and refrigeration equipment, and (B), other equipment.
    (r"(?<![\d.])210\.63(?![(\d])", "210.63(A)"),
    # 2023 made 430.52(C)(1)'s two exceptions its list items (a) and (b); "Exception 1" and "Exception No. 1" both.
    (r"430\.52\(C\)\(1\),? Exception (?:No\. )?1(?!\d)", "430.52(C)(1)(a)"),
    (r"430\.52\(C\)\(1\),? Exception (?:No\. )?2(?!\d)", "430.52(C)(1)(b)"),
    (r"Table 430\.52(?!\()", "Table 430.52(C)(1)"),
    (r"424\.3\(B\)", "424.4(B)"),
    (r"Table 344\.30\(B\)\(2\)", "Table 344.30(B)"),
    (r"Table 352\.30(?!\()", "Table 352.30(B)"),
]
_SHIFT = [  # one step down the list in 2023: 240.4(D)(3) was 14 AWG copper and is now 14 AWG copper-clad aluminum
    (r"240\.4\(D\)\(([3-7])\)", "240.4(D)({})"),
    (r"210\.23\(([A-D])\)", "210.23({})"),
]
# A citation said with its edition is left alone: "..., NEC 2017" or "2017: ..." is 2017's number on purpose, and
# "..., NEC 2023" or "2023: ..." is already the 2023 number (210.23(A), the 10 A rule, has no 2017 number to shift).
_KEEP_AFTER = re.compile(r"^[^.;]{0,24}\b(?:2017|2023)\b")
_KEEP_BEFORE = re.compile(r"\b(?:2017|2023)[:,]?\s*$")


def _bump(token: str) -> str:
    return chr(ord(token) + 1) if token.isalpha() else str(int(token) + 1)


def cite(text: str) -> str:
    """Rewrite the 2017 section numbers in a calculator's words to their 2023 numbers, once. Calculators write
    citations in 2017 numbering; a number said with its edition ("NEC 2017", "in 2023", "2023:") is left alone, so
    text already in 2023 numbering is marked that way and never shifted again."""
    if not isinstance(text, str) or not text:
        return text
    pattern = "|".join(f"(?:{p})" for p, _ in _RENUMBER + _SHIFT)

    def swap(m):
        before, after = text[max(0, m.start() - 12):m.start()], text[m.end():m.end() + 30]
        if _KEEP_AFTER.match(after) or _KEEP_BEFORE.search(before):
            return m.group(0)
        token = m.group(0)
        for p, new in _RENUMBER:
            if re.fullmatch(p, token):
                return new
        for p, new in _SHIFT:
            hit = re.fullmatch(p, token)
            if hit:
                return new.format(_bump(hit.group(1)))
        return token

    return re.sub(pattern, swap, text)


def cite_all(obj):
    """cite() through strings, lists and dicts (dict keys too)."""
    if isinstance(obj, str):
        return obj if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", obj) else cite(obj)
    if isinstance(obj, list):
        return [cite_all(v) for v in obj]
    if isinstance(obj, tuple):
        return tuple(cite_all(v) for v in obj)
    if isinstance(obj, dict):
        return {cite_all(k): cite_all(v) for k, v in obj.items()}
    return obj
