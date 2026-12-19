"""Guards every calculator gets from core.run: a bad input stops the run instead of giving a wrong answer.

Each of these was a real hole found by the second independent review.
"""
import copy
import json
import unittest

import ohmni_calc
from ohmni_calc import REGISTRY

GOOD = {"conduit_type": "EMT", "trade_size": "3",
        "conductors": [{"size": "500", "count": 4, "insulation": "THHN"}]}


class Guards(unittest.TestCase):
    def test_a_misspelled_top_level_key_stops_the_run(self):
        bad = dict(GOOD, tradesize="2")           # "trade_size" spelled wrong: would have been silently ignored
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("conduit-fill", bad)
        self.assertIn("tradesize", str(cm.exception))
        self.assertIn("Nothing was calculated", str(cm.exception))

    def test_a_misspelled_nested_key_stops_the_run(self):
        bad = {"conduit_type": "EMT", "conductors": [{"size": "500", "count": 4, "insullation": "XHHW-2"}]}
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("conduit-fill", bad)
        self.assertIn("conductors[0].insullation", str(cm.exception))

    def test_the_reviewers_case_parallel_sets_misspelled(self):
        # Review case: "parallel_sets": 4 ran as 1 set and showed a 22 kA board clean at 47 percent.
        ex = json.loads(json.dumps(ohmni_calc.REGISTRY["fault-current"]["example"]))
        ex["segments"][0]["parallel_sets"] = 4
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("fault-current", ex)
        self.assertIn("parallel_sets", str(cm.exception))

    def test_notes_are_refused_on_every_calculator(self):
        # The outside review, 2026-11-20: "Also one number 12 THHN ground" in a note got a clean pass on a pipe
        # the ground overfills. A fact parked in a note is a fact the answer never saw.
        for key in ("note", "notes", "comment", "_job"):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("conduit-fill", dict(GOOD, **{key: "Also one number 12 THHN ground"}))
            self.assertIn("reads no notes or comments", str(cm.exception))

    def test_nan_and_infinity_are_refused(self):
        for bad in (float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                ohmni_calc.run("power", {"phase": 3, "volts": 480, "kva": bad})

    def test_every_example_still_runs_clean(self):
        # No built-in example may carry an input its own calculator ignores.
        for name, entry in ohmni_calc.REGISTRY.items():
            with self.subTest(calc=name):
                ohmni_calc.run(name, json.loads(json.dumps(entry["example"])))

    def test_a_crash_inside_a_calculator_comes_back_as_a_question(self):
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "conductors": ["four 500s"]})
        self.assertIn("not shaped", str(cm.exception))

    def test_need_reads_commas_and_refuses_units(self):
        from ohmni_calc.core import need
        self.assertEqual(need({"a": "22,000"}, "a"), 22000.0)
        with self.assertRaises(ValueError) as cm:
            need({"a": "22kA"}, "a")
        self.assertIn("Leave the unit off", str(cm.exception))
        with self.assertRaises(ValueError):
            need({"sets": 2.6}, "sets", int)
        with self.assertRaises(ValueError):
            need({"volts": 4800}, "volts", float, maximum=600)
        with self.assertRaises(ValueError):
            need({"sets": 0}, "sets", int, positive=True)

    def test_marginal_prints_as_marginal(self):
        from ohmni_calc.core import Result
        r = Result("x", "X", {}, {})
        r.check("MDP interrupting rating", True, "MARGINAL 23,795 A is 95% of 25,000 A")
        self.assertIn("[MARGINAL]", r.worksheet())
        self.assertNotIn("[PASS] MDP", r.worksheet())


    def test_negative_and_impossible_zero_inputs_are_refused_everywhere(self):
        # Found by sweeping the calculators the reviewers did not look at: 12 of 14 took these quietly.
        cases = [("grounding", {"material": "cu", "ocpd_amps": -400}),
                 ("grounding", {"material": "cu", "ocpd_amps": 0}),
                 ("voltage-drop", dict(ohmni_calc.REGISTRY["voltage-drop"]["example"], sets=0)),
                 ("conduit-fill", {"conduit_type": "EMT", "conductors": [{"size": "500", "count": -4}]}),
                 ("conduit-fill", {"conduit_type": "EMT", "conductors": [{"size": "500", "count": 0}]})]
        for name, bad in cases:
            with self.subTest(calc=name, bad=bad):
                with self.assertRaises(ValueError):
                    ohmni_calc.run(name, bad)

    def test_numbers_typed_as_text_get_the_same_checks(self):
        # Third review: "-4" as text skipped the negative check and box-fill said "big enough: yes".
        ex = ohmni_calc.REGISTRY["voltage-drop"]["example"]
        for bad in (dict(ex, sets="0"), dict(ex, sets="-2"), dict(ex, volts="nan"), dict(ex, volts="inf"),
                    dict(ex, volts="-480"), dict(ex, volts="-1,200")):
            with self.subTest(bad={k: v for k, v in bad.items() if isinstance(v, str)}):
                with self.assertRaises(ValueError):
                    ohmni_calc.run("voltage-drop", bad)
        from ohmni_calc.core import _check_numbers
        with self.assertRaises(ValueError):
            _check_numbers({"conductors": [{"size": "12", "count": "-4"}]})
        # A wire size is text that looks like a number, and stays legal. So does 1/0.
        _check_numbers({"size": "12", "other": "250", "big": "1/0", "ambient_c": "-10"})

    def test_only_exact_names_may_be_negative(self):
        from ohmni_calc.core import _check_numbers
        with self.assertRaises(ValueError):
            _check_numbers({"temp_rise_c": -40})
        _check_numbers({"ambient_f": -20, "segments": [{"slope_deg": -90}]})

    def test_a_real_zero_is_not_refused(self):
        # Zero grounds in a box on EMT, a round fixture, a transformer with no load yet.
        from ohmni_calc.core import _check_numbers
        _check_numbers({"grounds": {"count": 0}, "fixture_length_ft": 0, "load_kva": 0, "noncontinuous_amps": 0})

    def test_no_traceback_on_absurd_numbers_or_depth(self):
        from ohmni_calc.core import _check_numbers
        with self.assertRaises(ValueError):
            _check_numbers({"length_ft": 10 ** 400})
        deep = cur = {}
        for _ in range(5000):
            cur["feeds"] = {}
            cur = cur["feeds"]
        with self.assertRaises(ValueError):
            ohmni_calc.run("voltage-drop", deep)

    def test_copper_clad_aluminum_is_never_read_as_copper(self):
        from ohmni_calc import tables
        for said in ("copper-clad aluminum", "Copper Clad Aluminum", "CCA", "copper_clad"):
            with self.assertRaises(ValueError):
                tables.mat(said)
        self.assertEqual(tables.mat("Copper"), "cu")
        self.assertEqual(tables.mat(" CU "), "cu")
        self.assertEqual(tables.mat("Aluminium"), "al")
        with self.assertRaises(ValueError):
            tables.mat("steel")

    def test_next_size_up_under_15_amps_is_a_fuse(self):
        from ohmni_calc import tables
        # NEC 2017: 8.8 A: the next breaker is 15 A, but 10 A is a standard fuse rating, so the next size up is 10 A.
        tables.use_edition(2017)
        try:
            self.assertEqual(tables.next_standard_ocpd(8.8), 15)
            self.assertEqual(tables.next_standard_ocpd(8.8, fuses=True), 10)
            self.assertEqual(tables.next_standard_ocpd(16, fuses=True), 20)
        finally:
            tables.use_edition(tables.DEFAULT_EDITION)
        # NEC 2023 (Table 240.6(A), printed 70-124): 10 A is a standard rating for breakers too.
        self.assertEqual(tables.next_standard_ocpd(8.8), 10)
        self.assertEqual(tables.next_standard_ocpd(8.8, fuses=True), 10)
        self.assertEqual(tables.next_standard_ocpd(16, fuses=True), 20)

    def test_numbers_the_way_a_man_writes_them(self):
        from ohmni_calc.core import number_from_text
        self.assertEqual(number_from_text("22,000", "rating_amps"), 22000)
        self.assertEqual(number_from_text("1-1/2", "offset_in"), 1.5)       # 1 + 1/2
        self.assertEqual(number_from_text("3/4", "depth_in"), 0.75)
        self.assertEqual(number_from_text("4 ft 6", "length_in"), 54)       # 4 x 12 + 6
        self.assertEqual(number_from_text("4'-6\"", "length_in"), 54)
        self.assertEqual(number_from_text("4 ft 6", "length_ft"), 4.5)
        self.assertEqual(number_from_text("90 A", "breaker_amps"), 90)
        self.assertEqual(number_from_text("60 kVA", "load_kva"), 60)
        self.assertIsNone(number_from_text("22kA", "rating_amps"))          # the wrong unit is never accepted
        self.assertEqual(number_from_text("24 in", "radius_ft"), 2.0)       # the other length unit is converted
        self.assertEqual(number_from_text("102 in", "mounting_height_ft"), 8.5)
        self.assertEqual(number_from_text("4 ft", "box_length_in"), 48)
        self.assertEqual(number_from_text("90\u00b0", "angle_deg"), 90)
        self.assertEqual(number_from_text("15 min", "interval_minutes"), 15)
        # a comma is a thousands separator or it is refused: "1,5" is never fifteen, "281,6" never 2,816
        self.assertIsNone(number_from_text("1,5", "depth_in"))
        self.assertIsNone(number_from_text("281,6", "reading_kw"))
        self.assertEqual(number_from_text("1,607", "weight_lb_per_kft"), 1607)
        # 480Y/277 and 120/240 are two voltages. Picking the larger halved the amps on a 120 V circuit and
        # turned a 5.3 percent drop into a 2.7 percent pass (sixth review), so it is refused and they say which.
        self.assertIsNone(number_from_text("480Y/277", "volts"))
        self.assertIsNone(number_from_text("480/277", "secondary_volts"))
        self.assertIsNone(number_from_text("120/240", "volts"))
        self.assertIsNone(number_from_text("3/4", "breaker_amps"))            # a fraction is only a length
        self.assertIsNone(number_from_text("about 90", "breaker_amps"))

    def test_yes_or_no_never_takes_a_number(self):
        from ohmni_calc.core import yes_no
        self.assertTrue(yes_no("Yes", "nipple"))
        self.assertFalse(yes_no("no", "nipple"))          # bool("no") is True, which once passed a full pipe
        self.assertFalse(yes_no(False, "nipple"))
        for bad in (60, 5.62, 1, 0, "60", "maybe", None):
            with self.assertRaises(ValueError):
                yes_no(bad, "nipple")

    def test_line_to_neutral_volts_are_refused_on_three_phase(self):
        from ohmni_calc.core import line_to_line
        for v in (120, 277, 347, 277.0):
            with self.assertRaises(ValueError):
                line_to_line(v, 3, "secondary_volts")
        self.assertEqual(line_to_line(480, 3), 480)
        self.assertEqual(line_to_line(208, "3"), 208)
        self.assertEqual(line_to_line(277, 1), 277)       # a 277 V lighting circuit is a real single-phase job
        self.assertEqual(line_to_line(120, 1), 120)

    def test_wire_and_pipe_sizes_however_he_writes_them(self):
        from ohmni_calc import tables
        for said, want in (("#12", "12"), ("12 AWG", "12"), ("500 MCM", "500"), ("350 kcmil", "350"), ("4.0", "4"),
                           ("000", "3/0"), ("0000", "4/0"), ("0", "1/0"), ("3/0", "3/0"), ("No. 2", "2")):
            self.assertEqual(tables.norm_wire_size(said), want)
        # 3/0 written as 000 used to be read as 1/0. Its area is 167,806 cmil, not 105,535.
        self.assertAlmostEqual(tables.cmil("000"), tables.cmil("3/0"))
        self.assertGreater(tables.cmil("000"), 160000)
        for said, want in (("1 1/4", "1-1/4"), ("1.25", "1-1/4"), ("2 1/2 in", "2-1/2"), ('3/4"', "3/4")):
            self.assertEqual(tables.norm_trade_size(said), want)
        with self.assertRaises(ValueError):
            tables.cmil("four ought")
        with self.assertRaises(ValueError):
            tables.conduit_kind("PVC")                     # schedule 40 or 80 has to be said
        self.assertEqual(tables.conduit_kind("sched 80"), "PVC80")
        self.assertEqual(tables.lookup("conduit_id_in", "2", "PVC80"), 1.913)

    def test_phase_however_he_says_it(self):
        from ohmni_calc.core import phase_of
        for said in (3, "3", "three-phase", "Three Phase", "3ph", "3-phase", "three"):
            self.assertEqual(phase_of(said), 3)
        for said in (1, "1", "single-phase", "single", "1 ph", "one phase"):
            self.assertEqual(phase_of(said), 1)
        for bad in (2, "2", "two", True, "delta", ""):
            with self.assertRaises(ValueError):
                phase_of(bad)

    def test_pipe_names_in_any_word_order(self):
        from ohmni_calc import tables
        for said, want in (("schedule 40 PVC", "PVC40"), ("sch 40 PVC", "PVC40"), ("SCH 80 PVC", "PVC80"),
                           ("PVC sch 80", "PVC80"), ("galvanized rigid", "RMC"), ("rigid steel conduit", "RMC"),
                           ("intermediate", "IMC"), ("thinwall", "EMT"), ("EMT conduit", "EMT")):
            self.assertEqual(tables.conduit_kind(said), want)
        for bad in ("PVC", "rigid aluminum", "flex", "rigid nonmetallic", "rigid fiberglass", "RNC"):
            with self.assertRaises(ValueError):
                tables.conduit_kind(bad)
        # a steel word beside a schedule or a coating is still steel pipe
        for said in ("PVC coated rigid", "schedule 40 steel", "sch 40 galvanized"):
            self.assertEqual(tables.conduit_kind(said), "RMC")

    def test_small_sizes_and_bare_wire(self):
        from ohmni_calc import tables
        self.assertEqual(tables.norm_wire_size("#18"), "18")
        self.assertEqual(tables.norm_wire_size("16 AWG"), "16")
        self.assertEqual(tables.norm_wire_size("3-0"), "3/0")
        self.assertEqual(tables.insulation_table("bare"), "bare_diameter_in")
        # no insulated 500 kcmil can be thinner than its own bare strand, 0.813 in
        self.assertEqual(tables.bare_diameter_in("500 MCM"), 0.813)
        self.assertLess(tables.bare_diameter_in("500"), tables.wire_diameter_in("500", "THHN"))

    def test_a_marginal_check_says_so_in_its_state(self):
        from ohmni_calc.core import Check
        self.assertEqual(Check("a", True, "MARGINAL 95 percent").state, "marginal")
        self.assertEqual(Check("a", True, "fine").state, "pass")
        self.assertEqual(Check("a", False, "over").state, "fail")

    def test_a_cold_ambient_is_still_allowed(self):
        # A temperature may honestly be below zero. The guard must not refuse it.
        from ohmni_calc.core import _check_numbers
        _check_numbers({"ambient_c": -10, "slope_deg": -15, "readings": [0, 5, 0]})

    def test_a_contract_calculator_reads_no_notes(self):
        # A fact parked in a note is a fact the answer never saw (trapeze review, 2026-11-19).
        import copy
        from ohmni_calc.core import REGISTRY
        for name in ("motor-circuit", "trapeze-weight"):
            self.assertTrue(REGISTRY[name]["contract"], name)
            for key in ("note", "notes", "comment", "_extra"):
                inp = copy.deepcopy(REGISTRY[name]["example"])
                inp[key] = "the pipe is really 4 inch rigid"
                with self.assertRaises(ValueError) as cm:
                    ohmni_calc.run(name, inp)
                self.assertIn("reads no notes", str(cm.exception))
                self.assertIn(key, str(cm.exception))

    def test_a_calculator_without_a_contract_refuses_a_note_too(self):
        import copy
        from ohmni_calc.core import REGISTRY
        self.assertFalse(REGISTRY["box-fill"]["contract"])
        inp = copy.deepcopy(REGISTRY["box-fill"]["example"])
        inp["note"] = "kitchen counter box"
        with self.assertRaises(ValueError):
            ohmni_calc.run("box-fill", inp)

    def test_insulation_none_is_never_read_as_bare(self):
        # "None" is what gets written when nobody said. Bare wire is thinner and lighter, so it leaned light.
        from ohmni_calc import tables
        for word in ("None", "none", "uninsulated", "N/A", "unknown"):
            with self.assertRaises(ValueError) as cm:
                tables.insulation_table(word)
            self.assertIn("bare", str(cm.exception))
        self.assertEqual(tables.insulation_table("bare"), "bare_diameter_in")
        self.assertEqual(tables.insulation_table("bare copper"), "bare_diameter_in")

    def test_spelling_hint_never_points_at_a_real_input(self):
        # A missing rod_size used to tell the AI to rename raceways[0].trade_size, a real input not yet read.
        import copy
        from ohmni_calc.core import REGISTRY
        inp = copy.deepcopy(REGISTRY["trapeze-weight"]["example"])
        del inp["rod_size"]
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("trapeze-weight", inp)
        self.assertIn("Missing input: rod_size", str(cm.exception))
        self.assertNotIn("trade_size", str(cm.exception))
        # A real misspelling still gets its hint.
        inp["rod_sise"] = "1/2"
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("trapeze-weight", inp)
        self.assertIn("rod_sise", str(cm.exception))


class RowNamesAndRows20261218(unittest.TestCase):
    """Fuzzing found a list given as a row's name printed as [None] on the worksheet, and a box-fill row given as
    null refused with a Python TypeError in the words."""

    def test_a_list_or_set_of_values_as_a_name_is_refused(self):
        for name, path, at in (("ess-backup", ("loads", 3), "loads[3].name"),
                               ("ess-interconnection", ("sources", 0), "sources[0].name"),
                               ("ev-fleet-demand", ("charger_groups", 0), "charger_groups[0].name"),
                               ("box-fill", ("devices", 0), "devices[0].name")):
            for bad in ([None], {"a": 1}):
                inp = copy.deepcopy(REGISTRY[name]["example"])
                inp[path[0]][path[1]]["name"] = bad
                with self.subTest(name=name, bad=bad), self.assertRaises(ValueError) as cm:
                    ohmni_calc.run(name, inp)
                self.assertIn(f"Input '{at}' is a name, written as text", str(cm.exception))

    def test_a_box_fill_device_with_no_name_is_a_device(self):
        inp = copy.deepcopy(REGISTRY["box-fill"]["example"])
        inp["devices"][0]["name"] = None
        r = ohmni_calc.run("box-fill", inp)
        self.assertFalse([s for s in r.steps if "None" in s.label])
        self.assertTrue([s for s in r.steps if s.label.startswith("device: each yoke counts twice")])

    def test_a_box_fill_row_that_is_not_a_row_is_refused_in_words(self):
        inp = copy.deepcopy(REGISTRY["box-fill"]["example"])
        inp["grounds"] = [None]
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("box-fill", inp)
        self.assertIn("Input 'grounds[0]' is None, not a row", str(cm.exception))
        self.assertNotIn("TypeError", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
