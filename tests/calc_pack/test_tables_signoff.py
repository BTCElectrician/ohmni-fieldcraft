"""The table check of 2026-11-20: three readers compared the pack's tables with the printed 2017 NEC, a
fourth read the Chapter 9 dimension tables, and the builder read the 700, 800 and 900 kcmil ampacity rows and two
motor rules. These tests hold what that check signed, what it added, and how a worksheet names it."""
import json
import math
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import ohmni_calc  # noqa: E402  registers every calculator's tables
from ohmni_calc import core, tables  # noqa: E402

VERIFIED = pathlib.Path(tables.__file__).with_name("verified.json")
VERIFIED_2023 = pathlib.Path(tables.__file__).with_name("verified_2023.json")


class SignOff(unittest.TestCase):
    def setUp(self):
        self.signed = json.loads(VERIFIED.read_text(encoding="utf-8"))

    def test_every_signed_table_holds_its_current_hash_and_says_who(self):
        self.assertEqual(len(self.signed), 56)
        for name, e in self.signed.items():
            self.assertEqual(e["hash"], tables.table_hash(name, 2017), name)
            self.assertEqual(e["by"], "machine reader, against the printed NFPA 70-2017 in NFPA's free access viewer")
            self.assertIn(e["date"], ("2026-11-20", "2026-12-09"))
            self.assertTrue(e["nec"].startswith("NFPA 70-2017, "), name)
            for k in ("viewer_pages", "values_compared"):
                self.assertTrue(e[k], (name, k))
            self.assertEqual(tables.status(name, 2017), "verified", name)

    def test_no_table_that_is_not_a_code_value_is_signed(self):
        for name in tables.names():
            said = tables.meta(name)["believed_to_match"]
            if said.startswith("Not a code value"):
                self.assertNotIn(name, self.signed, name)

    def test_the_readers_not_nec_tables_say_what_they_are(self):
        for name in ("arc_flash_model_range", "capacitor_overvoltage", "bend_shoe_heavy_end_factor", "box_yokes_max",
                     "breaker_test_x_r", "common_interrupting_ratings", "conduit_od_in",
                     "conduit_weight_lb_per_100ft", "emt_bender_takeup_in", "fault_check_line",
                     "fault_impedance_doubt", "fault_kva_doubt", "fault_letter_doubt", "fault_lighting_winding_bound",
                     "fault_primary_voltage_rules", "fault_utility_floors", "hanger_end_of_run_factor",
                     "lighting_llf_bounds", "lighting_target_fc", "load_study_bills_season", "load_study_coarse_raise",
                     "load_study_continuous_new_load", "load_study_heavy_ends", "load_study_holes",
                     "load_study_phase_allowance", "load_study_power_factor", "load_study_scale_check",
                     "load_study_year", "motor_contribution_multiplier", "one_line_lines", "pipe_coupling_weight_lb",
                     "pipe_ends_at_hanger_factor", "pipe_hardware_allowance", "pipe_strap_weight_lb",
                     "pull_alike_and_riders", "pulling_limits", "pull_clearance_minimum_in", "pull_feed_by_hand",
                     "pull_feed_tension_default", "pull_four_and_up_figures", "pull_gentle_slope_change_deg",
                     "pull_slope_change_stretch_ft", "pull_three_with_riders_raise", "pulling_attachment_limits",
                     "pulling_friction", "pvc_conduit_weight_lb_per_100ft", "single_phase_half_winding_factors",
                     "strut_weight_lb_per_ft", "threaded_rod_load_lb", "transformer_impedance_tolerance",
                     "transformer_k_ratings", "transformer_kva_standard", "transformer_zero_sequence_ratio",
                     "typical_transformer_x_r", "utility_x_r_default"):
            self.assertTrue(tables.meta(name)["believed_to_match"].startswith("Not a code value"), name)
            self.assertNotEqual(tables.status(name), "verified", name)

    def test_the_insulation_rules_were_read_on_the_page(self):
        # 2026-12-09: Table 310.104(A), 334.10(B)(1), 334.12(B)(4), 334.80, 334.112 and 340.80 read in the viewer
        # (pages 169-171, 194-196, 199), and Chapter 9 Table 8's circular mils (page 692).
        for name in ("insulation_temperature_column", "insulation_damp_rule", "nmc_cable_rule", "conductor_cmil"):
            self.assertEqual(tables.status(name), "verified", name)
            self.assertEqual(self.signed[name]["date"], "2026-12-09", name)

    def test_the_hvac_and_motor_feeder_tables_were_read_on_the_page(self):
        # 2026-12-09: Tables 430.248, 430.251(A) and 430.251(B), Article 440 Parts III, IV and VI, and 430.24, 430.62
        # and 430.63 read in the viewer (pages 306, 313, 324-331).
        for name in ("motor_flc_1ph", "motor_lrc_1ph", "motor_lrc_3ph", "hvac_percent", "motor_feeder_percent"):
            self.assertEqual(tables.status(name), "verified", name)
            self.assertEqual(self.signed[name]["date"], "2026-12-09", name)

    def test_a_signed_table_prints_what_it_was_checked_against_and_when(self):
        self.assertEqual(tables.checked_words("ampacity_cu", 2017),
                         "checked against the printed 2017 NEC (NFPA 70-2017, Table 310.15(B)(16), copper) on 2026-11-20")
        self.assertEqual(tables.checked_words("ampacity_cu"),
                         "checked against the printed 2023 NEC (NFPA 70-2023, Table 310.16, copper) on 2026-12-10")
        sheet = tables.check_sheet(2017)
        self.assertNotIn("machine", sheet.lower())
        self.assertNotIn("person has checked", sheet)
        self.assertIn("## ampacity_cu   [rule]   hash " + tables.table_hash("ampacity_cu", 2017)
                      + "   status: checked against the printed 2017 NEC", sheet)
        sheet23 = tables.check_sheet()
        self.assertNotIn("machine", sheet23.lower())
        self.assertIn("## standard_ocpd   [rule]   hash " + tables.table_hash("standard_ocpd", 2023)
                      + "   status: checked against the printed 2023 NEC", sheet23)
        self.assertEqual(tables.active_edition(), tables.DEFAULT_EDITION)
        self.assertIn("status: unverified: not checked against a printed code", sheet)
        # A run that reads one signed and one unsigned table names each in its own line.
        r = ohmni_calc.run("transformer", {"kva": 75, "primary_volts": 480, "secondary_volts": 208, "phase": 3,
                                           "material": "cu", "load_kva": 80, "nec_edition": 2017})
        ws = r.worksheet()
        self.assertIn("TABLE VALUES NOT YET CHECKED: ", ws)
        self.assertIn("Checked against the printed 2017 NEC on 2026-11-20: ", ws)
        self.assertNotIn("machine", ws.lower())
        self.assertNotIn("PERSON", ws.upper())

    def test_support_spacing_is_labeled_by_edition(self):
        self.assertTrue(tables.edition_entry("conduit_support_spacing_ft", 2017)["believed_to_match"]
                        .startswith("NEC 2017"))
        self.assertTrue(tables.meta("conduit_support_spacing_ft")["believed_to_match"].startswith("NEC 2023"))


class SignOff2023(unittest.TestCase):
    """2026-12-10: every table signed against the 2017 NEC was compared again with the printed 2023 NEC in NFPA's
    free access viewer and signed in verified_2023.json. Eight changed numbers; the rest carry over. (The rooftop
    line, 3/4 in in 2023, was found on the re-read of 2026-12-10 after review: it was first carried over as 7/8 in.)"""

    def setUp(self):
        self.signed = json.loads(VERIFIED_2023.read_text(encoding="utf-8"))
        self.signed17 = json.loads(VERIFIED.read_text(encoding="utf-8"))

    def test_every_2017_table_is_signed_for_2023_with_its_hash(self):
        self.assertEqual(set(self.signed), set(self.signed17))
        self.assertEqual(len(self.signed), 56)
        for name, e in self.signed.items():
            self.assertEqual(e["hash"], tables.table_hash(name, 2023), name)
            self.assertEqual(e["date"], "2026-12-10", name)
            self.assertTrue(e["nec"].startswith("NFPA 70-2023, "), name)
            for k in ("viewer_pages", "printed_pages", "values_compared"):
                self.assertTrue(e[k], (name, k))
            self.assertNotIn("machine", json.dumps(e).lower())
            self.assertNotIn("person", json.dumps(e).lower())
            self.assertEqual(tables.status(name, 2023), "verified", name)

    def test_the_eight_tables_that_changed_and_no_others(self):
        changed = {n for n in self.signed if tables.table_hash(n, 2017) != tables.table_hash(n, 2023)
                   and tables.edition_entry(n, 2017)["values"] != tables.edition_entry(n, 2023)["values"]}
        self.assertEqual(changed, {"standard_ocpd", "standard_fuse_only_ratings", "multi_outlet_branch_ratings",
                                   "egc_al", "conduit_id_in", "conduit_area_printed_in2", "nmc_cable_rule",
                                   "rooftop_sun_adder"})

    def test_2023_numbers(self):
        # Table 240.6(A) 2023 (printed 70-124): 10 A is standard; the fuse-only list is 1, 3, 6, 601.
        self.assertIn(10, tables.edition_entry("standard_ocpd", 2023)["values"]["ratings"])
        self.assertNotIn(10, tables.edition_entry("standard_ocpd", 2017)["values"]["ratings"])
        # Table 250.122 2023 (printed 70-158): aluminum at 5000 and 6000 A is 1250 kcmil.
        self.assertEqual(tables.edition_entry("egc_al", 2023)["values"]["6000"], "1250")
        self.assertEqual(tables.edition_entry("egc_al", 2017)["values"]["6000"], "1200")
        # 310.15(B)(2) 2023 (printed 70-184): the rooftop adder applies under 3/4 in; 2017 310.15(B)(3)(c): 7/8 in.
        self.assertEqual(tables.edition_entry("rooftop_sun_adder", 2023)["values"], {"under_in": 0.75, "adder_c": 33})
        self.assertEqual(tables.edition_entry("rooftop_sun_adder", 2017)["values"], {"under_in": 0.875, "adder_c": 33})

    def test_a_2023_run_prints_2023_section_numbers(self):
        # The ampacity adjustment table moved from 310.15(B)(3)(a) (2017) to 310.15(C)(1) (2023).
        ex = ohmni_calc.REGISTRY["wire-derating"]["example"]
        ws23 = ohmni_calc.run("wire-derating", ex).worksheet()
        ws17 = ohmni_calc.run("wire-derating", dict(ex, nec_edition=2017)).worksheet()
        self.assertIn("Table 310.15(C)(1)", ws23)
        self.assertNotIn("310.15(B)(3)(a)", ws23)
        self.assertIn("Table 310.15(B)(3)(a)", ws17)
        from ohmni_calc import nec2023
        self.assertEqual(nec2023.cite("Table 310.15(B)(16); 310.104(A); 310.10(H); Table 430.52; 240.4(D)(3)"),
                         "Table 310.16; 310.4(1); 310.10(G); Table 430.52(C)(1); 240.4(D)(4)")

    def test_edition_switch_restores_the_default(self):
        self.assertEqual(tables.active_edition(), 2023)
        tables.use_edition(2017)
        try:
            self.assertNotIn(10, tables.TABLES["standard_ocpd"]["values"]["ratings"])
        finally:
            tables.use_edition(tables.DEFAULT_EDITION)
        self.assertIn(10, tables.TABLES["standard_ocpd"]["values"]["ratings"])
        with self.assertRaises(ValueError):
            tables.use_edition(2020)

    def test_one_callers_edition_never_reaches_another(self):
        # Review finding 2 (2026-12-10): the edition was one global switch, so a 2017 check sheet built in one
        # thread let a default run in another read Table 250.122 as 2017 (1200 kcmil Al at 6000 A, not 1250).
        import threading
        wrong, errors, stop = [], [], threading.Event()

        def sheets():
            try:
                while not stop.is_set():
                    tables.check_sheet(2017)
            except Exception as exc:  # pragma: no cover - reported below
                errors.append(repr(exc))

        def grounds():
            try:
                for _ in range(40):
                    r = ohmni_calc.run("grounding", {"ocpd_amps": 6000, "material": "al", "phases_upsized": "no"})
                    if r.answer["equipment ground"] != "1250 kcmil Al" or r.table_edition != 2023:
                        wrong.append((r.answer["equipment ground"], r.table_edition))
                    if tables.TABLES["egc_al"]["values"]["6000"] != "1250":
                        wrong.append(("direct read", tables.TABLES["egc_al"]["values"]["6000"]))
            except Exception as exc:  # pragma: no cover - reported below
                errors.append(repr(exc))

        sheet_threads = [threading.Thread(target=sheets) for _ in range(2)]
        ground_threads = [threading.Thread(target=grounds) for _ in range(3)]
        for t in sheet_threads + ground_threads:
            t.start()
        for t in ground_threads:
            t.join(120)
        stop.set()
        for t in sheet_threads:
            t.join(120)
        self.assertEqual(errors, [])
        self.assertEqual(wrong, [])
        # and the 2017 sheet itself still reads 2017
        self.assertIn("6000: 1200", tables.check_sheet(2017))
        self.assertEqual(tables.active_edition(), 2023)
        with tables.in_edition(2017):
            self.assertEqual(tables.TABLES["egc_al"]["values"]["6000"], "1200")
        self.assertEqual(tables.TABLES["egc_al"]["values"]["6000"], "1250")


class BigWire(unittest.TestCase):
    """700, 800 and 900 kcmil, read off Table 310.15(B)(16), viewer page 153, and Tables 5 and 8 by reader 4."""

    def test_ampacity_rows_read_off_the_page(self):
        for mat, size, row in (("cu", "700", [385, 460, 520]), ("cu", "800", [410, 490, 555]),
                               ("cu", "900", [435, 520, 585]), ("al", "700", [315, 375, 425]),
                               ("al", "800", [330, 395, 445]), ("al", "900", [355, 425, 480])):
            self.assertEqual(tables.lookup("ampacity_" + mat, size), row, (mat, size))
        # The rows sit in order between 600 and 1000, every column rising.
        for mat in ("cu", "al"):
            col = [tables.lookup("ampacity_" + mat, z) for z in ("600", "700", "750", "800", "900", "1000")]
            for i in range(3):
                self.assertEqual([c[i] for c in col], sorted(c[i] for c in col), mat)

    def test_a_load_between_750_and_1000_now_takes_800_or_900(self):
        # 480 A at 75 C copper: 750 is 475, short; 800 is 490. Before, the next row was 1000 kcmil.
        self.assertEqual(tables.smallest_for_amps("cu", 480, "75C"), "800")
        self.assertEqual(tables.smallest_for_amps("cu", 500, "75C"), "900")
        # 800 kcmil Cu, 30 C, 3 wires, 450 A device: 555 x 1.000 x 1.00 = 555 A, 75 C limit 490 A.
        r = ohmni_calc.run("wire-derating", {"material": "cu", "size": "800", "insulation": "THHN", "ambient_c": 30,
                                             "ccc": 3, "device_amps": 450, "rooftop_in_sun": "no",
                                             "wet_location": "no"})
        self.assertEqual(r.answer["terminal limit"], "490 A at 75C")

    def test_diameters_read_by_reader_4(self):
        for name, row in (("thhn_diameter_in", (1.122, 1.188, 1.252)), ("xhhw_diameter_in", (1.124, 1.190, 1.254)),
                          ("bare_diameter_in", (0.964, 1.030, 1.094))):
            self.assertEqual(tuple(tables.lookup(name, z) for z in ("700", "800", "900")), row, name)

    def test_table_9_has_no_700_800_or_900_and_says_so(self):
        for size in ("700", "800", "900"):
            with self.assertRaises(ValueError) as cm:
                tables.impedance("cu", size)
            self.assertIn("Chapter 9 Table 9 prints no resistance or reactance", str(cm.exception))
        ex = dict(core.REGISTRY["voltage-drop"]["example"], size="900")
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("voltage-drop", ex)
        self.assertIn("900 kcmil", str(cm.exception))


class BookAreas(unittest.TestCase):
    """Conduit fill on the areas Chapter 9 prints: raceway to 3 places, conductor to 4 (reader 4's finding)."""

    def fits(self, kind, ts, size, ins, n):
        rows = [{"size": size, "count": n, "insulation": ins}]
        if tables.size_index(size) >= tables.size_index("8"):
            rows[0]["compact"] = "no"
        r = ohmni_calc.run("conduit-fill", {"conduit_type": kind, "trade_size": ts, "conductors": rows})
        return r.answer["fits"]

    def test_areas_round_as_the_book_prints_them(self):
        self.assertEqual(tables.conduit_area_in2("EMT", "1"), 0.864)
        self.assertEqual(tables.conduit_area_in2("RMC", "2"), 3.408)
        self.assertEqual(tables.wire_area_in2("12", "THHN"), 0.0133)
        self.assertEqual(tables.wire_area_in2("4/0", "XHHW-2"), 0.3197)
        self.assertEqual(tables.wire_area_in2("14", "THHN"), 0.0097)
        self.assertEqual(tables.wire_area_in2("14", "XHHW"), 0.0139)
        self.assertEqual(tables.permitted_area_in2("EMT", "1-1/4", 40), 0.598)
        self.assertEqual(tables.permitted_area_in2("RMC", "3/4", 40), 0.220)
        # Weight still uses the full area: the rounding is for fill and counts only.
        d = tables.wire_diameter_in("12", "THHN")
        metal = tables.cmil("12") * math.pi / 4 * 1e-6
        want = tables.bare_weight_lb_per_ft("cu", "12") + (math.pi / 4 * d * d - metal) * 12 * 0.049
        self.assertAlmostEqual(tables.wire_weight_lb_per_ft("cu", "12", "THHN"), want, places=12)

    def test_14_thhn_in_1_1_4_emt_is_61(self):
        # 1.496 x 0.40 = 0.5984 / 0.0097 = 61.69, under the 0.8 round-up: 61. The full-precision areas gave 62.
        self.assertEqual(self.fits("EMT", "1-1/4", "14", "THHN", 61), "yes")
        self.assertEqual(self.fits("EMT", "1-1/4", "14", "THHN", 62), "no")

    def test_14_xhhw_in_3_4_rmc_is_16(self):
        # Table 4 prints 0.220 sq in at 40 percent for 3/4 RMC; Table 5 prints 0.0139 for #14 XHHW.
        # 0.220 / 0.0139 = 15.83, 0.8 or more rounds up: sixteen fit, seventeen do not. (Round one, which took 40
        # percent of the rounded total, 0.2196, said fifteen.)
        self.assertEqual(self.fits("RMC", "3/4", "14", "XHHW", 16), "yes")
        self.assertEqual(self.fits("RMC", "3/4", "14", "XHHW", 17), "no")

    def test_12_6_thhn_in_1_1_4_emt_does_not_fit(self):
        # Astra's input. Table 4 prints 0.598 at 40 percent for 1-1/4 EMT; Table 5 prints 0.0507 for #6 THHN.
        # 0.598 / 0.0507 = 11.79, under 0.8: eleven permitted, twelve fail.
        self.assertEqual(self.fits("EMT", "1-1/4", "6", "THHN", 11), "yes")
        self.assertEqual(self.fits("EMT", "1-1/4", "6", "THHN", 12), "no")

    def test_mixed_sizes_sum_the_printed_areas(self):
        # 4 x 500 THHN (0.7073) + 1 x 3 THHN (0.0973) = 2.9265 sq in against the 3.538 printed for 3 inch EMT at
        # 40 percent: fits. Against 2-1/2 inch EMT's 2.343: does not.
        rows = [{"size": "500", "count": 4, "insulation": "THHN", "compact": "no"},
                {"size": "3", "count": 1, "insulation": "THHN", "compact": "no"}]
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "3", "conductors": rows})
        self.assertEqual(r.answer["fits"], "yes")
        self.assertTrue(any(st.label == "Total wire area" and st.result == "2.9265 sq in" for st in r.steps))
        self.assertTrue(any(st.label == "Permitted area at 40%" and st.result.startswith("3.538 sq in")
                            for st in r.steps))
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "2-1/2", "conductors": rows})
        self.assertEqual(r.answer["fits"], "no")

    def test_printed_cells_that_differ_from_a_recomputed_figure(self):
        # Two cells read off the page that a recomputation would get wrong in the last place.
        self.assertEqual(tables.conduit_area_in2("IMC", "2"), 3.630)          # pi / 4 x 2.150^2 = 3.6305
        self.assertEqual(tables.permitted_area_in2("RMC", "3", 53), 3.974)    # 7.4991 x 0.53 = 3.9745
        self.assertEqual(tables.wire_area_in2("12", "bare"), 0.006)           # Table 8 prints 0.006

    def test_12_thhn_in_1_emt_is_still_26(self):
        # 0.864 x 0.40 = 0.3456 / 0.0133 = 25.98, 0.8 or more rounds up: 26.
        self.assertEqual(self.fits("EMT", "1", "12", "THHN", 26), "yes")
        self.assertEqual(self.fits("EMT", "1", "12", "THHN", 27), "no")

    def test_4_0_xhhw_2_in_2_rmc_is_still_4(self):
        # 3.408 x 0.40 = 1.3632 / 0.3197 = 4.26: 4.
        self.assertEqual(self.fits("RMC", "2", "4/0", "XHHW-2", 4), "yes")
        self.assertEqual(self.fits("RMC", "2", "4/0", "XHHW-2", 5), "no")


if __name__ == "__main__":
    unittest.main()


class TextFilesNameTheirEncoding(unittest.TestCase):
    """Windows reads text as cp1252 unless told. Every text read or write in the pack names utf-8."""

    def test_no_text_read_or_write_without_an_encoding(self):
        import pathlib
        import re
        checkout = pathlib.Path(__file__).resolve().parents[2]  # Fieldcraft layout, see src/ohmni_calc/SOURCE.md
        bad = []
        for folder in (checkout / "src" / "ohmni_calc", checkout / "tests" / "calc_pack", checkout / "ops" / "calc_pack"):
            self.assertTrue(any(folder.glob("*.py")), folder)
            for p in sorted(folder.glob("*.py")):
                for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                    if re.search(r"\.read_text\(\s*\)|\.write_text\((?![^\n]*encoding)", line) and "re.search" not in line:
                        bad.append(f"{p.name}:{n}")
        self.assertEqual(bad, [])
