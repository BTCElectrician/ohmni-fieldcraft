"""The one-line study contract (contracts/one-line-study.md): its 18 hand cases, its refusals, and the checks that
carried over from the earlier builds. Every figure is the page's or worked in an independent script (ol_ref2.py, with
fault figures from fc_ref2.py). Run: python3 -m unittest discover -s tests"""
import copy
import pathlib
import unittest
import xml.etree.ElementTree as ET

import ohmni_calc
from ohmni_calc import svg
from ohmni_calc.calc_one_line_study import EXAMPLE, TALK

PACK = pathlib.Path(__file__).resolve().parents[2] / "src" / "ohmni_calc"  # Fieldcraft layout
SOURCE = {"name": "T1", "phase": 3, "transformer_kva": 1500, "main_amps": 1200, "secondary_volts": 480,
          "percent_impedance": 5.75}
TWO_BUS = {
    "source": SOURCE,
    "buses": [{"name": "MDP", "phase": 3, "load_amps": 1000, "load_pf": 0.85,
               "feeder": {"length_ft": 380, "material": "cu", "size": "600", "conduit": "steel", "sets": 4},
               "children": [{"name": "PP", "phase": 3, "load_amps": 150, "load_pf": 0.85, "interrupting_rating": 10000,
                             "feeder": {"length_ft": 100, "material": "cu", "size": "4/0", "conduit": "steel",
                                        "sets": 1}}]}],
}
C15 = {"source": {"name": "T1", "phase": 1, "transformer_kva": 167, "secondary_volts": 240, "percent_impedance": 1.8,
                  "main_amps": 600, "motor_load_amps": 0},
       "buses": [{"name": "Panel A", "breaker_amps": 200, "load_amps": 150, "load_pf": 0.9, "interrupting_rating": 22000,
                  "device_type": "molded case",
                  "feeder": {"length_ft": 50, "material": "al", "size": "4/0", "conduit": "PVC", "sets": 1}}]}


def check(r, starts):
    return next(c for c in r.checks if c.name.startswith(starts))


def step(r, starts):
    return next(s for s in r.steps if s.label.startswith(starts))


def one_bus(feeder, load, **bus):
    b = {"name": "B", "phase": 3, "load_amps": load, "load_pf": 0.9, "feeder": feeder}
    b.update(bus)
    return {"source": dict(SOURCE, motor_load_amps=0), "buses": [b]}


def board(e, name):
    def walk(bs):
        for b in bs:
            if b["name"] == name:
                return b
            hit = walk(b.get("children", []))
            if hit:
                return hit
    return walk(e["buses"])


def ex1():
    return copy.deepcopy(EXAMPLE)


def ol(e):
    # Historical arithmetic fixtures assume one grounded-wye transformer.
    src = e.get("source") if isinstance(e, dict) else None
    if isinstance(src, dict) and src.get("phase") == 3 and "three_phase_source" not in src:
        e = dict(e, source=dict(src, three_phase_source="single_grounded_wye"))
    return ohmni_calc.run("one-line-study", e)


def refused(test, e, *words):
    with test.assertRaises(ValueError) as cm:
        ol(e)
    for w in words:
        test.assertIn(w, str(cm.exception))
    return str(cm.exception)


def duty(r, name):
    return r.answer[f"duty checked at {name}"]


class HandCases(unittest.TestCase):
    def test_unresolved_240_v_secondary_holds_fault_clearance(self):
        feeder = {"length_ft": 25, "material": "cu", "size": "1/0", "conduit": "steel", "sets": 1}
        job = one_bus(feeder, 25, breaker_amps=100, interrupting_rating=65000, device_type="molded case")
        job["source"].update(transformer_kva=300, secondary_volts=240, main_amps=800,
                             terminals_rating=65000, terminals_device_type="molded case")
        for breaker in (100, 15):
            with self.subTest(breaker=breaker):
                job["buses"][0]["breaker_amps"] = breaker
                result = ol(job)
                self.assertEqual(check(result, "T1:").state, "hold")
                self.assertEqual(check(result, "B:").state, "hold")
                self.assertIn("HOLD", duty(result, "B"))
                self.assertIn("HOLD", result.answer["unbalanced fault duty"])
                texts = list(ET.fromstring(result.figure_svg).iter("{http://www.w3.org/2000/svg}text"))
                labels = [node.text for node in texts]
                hold_points = [node for node in texts if (node.text or "").startswith("HOLD  ")
                               and (node.text or "").endswith(" kA")]
                self.assertEqual(len(hold_points), 2)
                self.assertTrue(all(node.attrib["fill"] == svg.ACCENT for node in hold_points))
                self.assertIn("HOLD  unbalanced fault duty", labels)
                self.assertIn("on hold", labels)
                self.assertIn("not checked", labels)
                self.assertEqual(any((label or "").startswith("FAIL  ") for label in labels), breaker == 15)

    def test_case_01_the_example(self):
        r = ol(EXAMPLE)
        self.assertEqual(r.answer["total load"], "1,100 A: 55% of the 2,000 A main, 61% of the 1,804 A transformer")
        self.assertIn("1,100 A on 2,100 A at 75 C (52%)", check(r, "MSB feeder ampacity").name)
        self.assertTrue(duty(r, "MSB").startswith("41,623 A"))
        self.assertIn("64%", duty(r, "MSB"))
        self.assertIn("480 A on 760 A at 75 C (63%)", check(r, "DP-1 feeder ampacity").name)
        self.assertIn("(60%)", check(r, "DP-1 load on its breaker").name)
        self.assertIn("0.78%", check(r, "DP-1 drop").name)
        self.assertTrue(duty(r, "DP-1").startswith("25,013 A"))
        self.assertIn("265 A", check(r, "DP-2 feeder ampacity").name)
        self.assertTrue(duty(r, "DP-2").startswith("29,766 A"))
        self.assertIn("135%", duty(r, "DP-2"))
        self.assertEqual(check(r, "DP-2:").state, "fail")
        self.assertTrue(duty(r, "LP-2A").startswith("13,742 A"))
        self.assertEqual(check(r, "LP-2A:").state, "marginal")
        self.assertIn("0.90%", check(r, "LP-2A drop").name)
        c = check(r, "LP-2B load on its breaker")
        self.assertIn("(88%)", c.name)
        self.assertEqual(c.state, "marginal")
        self.assertTrue(duty(r, "LP-2B").startswith("11,844 A"))
        # Astra F3: 450 A of motors given in amps is also worked as large motors, 6 x 450 = 2,700 A, 900 A more:
        #   LP-2B 12,744 A, 91 percent at the heavy end. MARGINAL now, where it passed at 85.
        self.assertEqual(check(r, "LP-2B:").state, "marginal")
        self.assertIn("at 6 times, the duty here is 12,744 A, 91 percent", check(r, "LP-2B:").detail)
        self.assertIn("125 A on 150 A", check(r, "DP-3 feeder ampacity").name)
        self.assertEqual(check(r, "DP-3 feeder ampacity").state, "marginal")
        self.assertIn("3.08%", check(r, "DP-3 drop").name)
        self.assertEqual(check(r, "DP-3 drop").state, "marginal")
        self.assertIn("80 A on 85 A at 60 C (94%)", check(r, "LP-3A feeder ampacity").name)
        self.assertEqual(check(r, "LP-3A feeder ampacity").state, "marginal")
        self.assertIn("5.27%", check(r, "LP-3A drop").name)
        self.assertEqual(check(r, "LP-3A drop").state, "fail")
        self.assertTrue(duty(r, "DP-4").startswith("21,130 A"))
        self.assertEqual(check(r, "DP-4:").state, "marginal")
        self.assertIn("230 A on 335 A at 75 C (69%)", check(r, "DP-4 feeder ampacity").name)
        self.assertTrue(r.answer["checked against an interrupting rating"].startswith("8 of 9"))
        self.assertEqual(r.answer["boards checked for loading"], "8 of 8")
        self.assertEqual(r.answer["boards checked for drop"], "8 of 8")
        self.assertTrue(r.answer["boards checked against a breaker"].startswith("3 of 8"))
        self.assertEqual(check(r, "Main:").state, "pass")
        self.assertEqual(check(r, "Transformer:").state, "pass")

    def test_case_02_taken_out_inputs(self):
        e = ex1()
        e["target_vd_percent"] = 3
        refused(self, e, "'target_vd_percent'", "taken out on purpose")
        for k, val in (("load_phase", 3), ("load_confirmed", "yes"), ("motor_load_confirmed", "yes")):
            e = ex1()
            board(e, "DP-1")[k] = val
            refused(self, e, f"'{k}'", "taken out on purpose")
        for k, val in (("connection", "delta-wye"), ("x_r", 5)):
            e = ex1()
            e["source"][k] = val
            refused(self, e, f"'{k}'", "taken out on purpose")

    def test_case_03_board_phase(self):
        e = ex1()
        b = board(e, "DP-4")
        del b["load_amps"], b["phase"]
        b["load_kva"] = 75
        refused(self, e, "Missing input: phase for DP-4", "three-phase board", "3 or 1")
        b["phase"] = 3
        r = ol(e)
        self.assertEqual(step(r, "Load on DP-4, from kVA").result, "90.21 A")
        self.assertEqual(step(r, "Voltage drop on the feeder to DP-4").result, "0.99 V, 0.21%")
        b["phase"] = 1
        r = ol(e)
        self.assertEqual(step(r, "Load on DP-4, from kVA").result, "156.25 A")
        self.assertIn("(47%)", check(r, "DP-4 feeder ampacity").name)
        s = step(r, "Voltage drop on the feeder to DP-4")
        self.assertEqual(s.result, "1.98 V, 0.41%")
        self.assertIn("2 x 156.25", s.substitution)

    def test_case_04_motors_are_added_and_silence_counts_the_whole_transformer(self):
        e = ex1()
        e["source"]["motor_load_amps"] = 65
        b = board(e, "DP-4")
        b["load_amps"] = 40
        b["motor_load_amps"] = 65
        r = ol(e)
        s = step(r, "Own load on DP-4")
        self.assertEqual(s.result, "105 A")
        self.assertEqual(s.substitution, "40 A + 65 A of motors")
        self.assertIn("(31%)", check(r, "DP-4 feeder ampacity").name)
        self.assertEqual(step(r, "Motor contribution").result, "260 A")
        self.assertTrue(duty(r, "MSB").startswith("39,905 A"))
        self.assertTrue(duty(r, "DP-4").startswith("19,590 A"))
        self.assertIn("89%", duty(r, "DP-4"))
        self.assertEqual(check(r, "DP-4:").state, "marginal")
        del e["source"]["motor_load_amps"]
        r = ol(e)
        s = step(r, "Motors for the fault, with boards that gave nothing")
        self.assertEqual(s.result, "the whole transformer")
        for name in ("MSB", "DP-1", "DP-2", "LP-2A", "LP-2B", "DP-3", "LP-3A"):
            self.assertIn(name, s.formula)
        self.assertEqual(step(r, "Motor contribution").result, "7,217 A")
        self.assertTrue(duty(r, "DP-4").startswith("26,547 A"))
        self.assertIn("121%", duty(r, "DP-4"))
        self.assertEqual(check(r, "DP-4:").state, "fail")

    def test_case_05_the_whole_transformer_held_to_the_whole_load(self):
        e = ex1()
        del e["source"]["motor_load_amps"]
        board(e, "MSB")["load_amps"] = 0
        r = ol(e)
        self.assertEqual(step(r, "Motors for the fault").result, "the whole transformer, held to the job's whole load")
        self.assertEqual(step(r, "Motor contribution").result, "4,400 A")
        self.assertTrue(duty(r, "MSB").startswith("44,522 A"))
        self.assertIn("68%", duty(r, "MSB"))
        self.assertTrue(duty(r, "DP-2").startswith("32,408 A"))
        self.assertIn("147%", duty(r, "DP-2"))
        self.assertTrue(duty(r, "DP-4").startswith("23,730 A"))
        self.assertIn("108%", duty(r, "DP-4"))
        self.assertEqual(check(r, "DP-4:").state, "fail")
        self.assertIn("duty with no motors at MSB", r.answer)

    def test_case_06_motors_compared_by_current_fed_in(self):
        e = ex1()
        e["source"]["motor_load_amps"] = 125
        b = board(e, "LP-2B")
        del b["load_amps"]
        del b["load_pf"]
        b.update(motors_hp=[100], interrupting_rating=10000)
        b["feeder"]["length_ft"] = 190
        r = ol(e)
        self.assertEqual(step(r, "Motor contribution").result, "744 A")
        self.assertTrue(duty(r, "LP-2B").startswith("10,220 A"))
        self.assertIn("102%", duty(r, "LP-2B"))
        self.assertEqual(check(r, "LP-2B:").state, "fail")
        self.assertEqual(step(r, "Own load on LP-2B").result, "124 A")
        c = check(r, "LP-2B feeder ampacity")
        self.assertIn("124 A on 150 A", c.name)
        self.assertIn("(83%)", c.name)
        self.assertEqual(c.state, "marginal")

    def test_case_07_a_light_feeder(self):
        e = ex1()
        b = board(e, "DP-2")
        b["load_amps"] = 3
        del b["children"]
        r = ol(e)
        w = next(w for w in r.warnings if "feeder to DP-2 is 3 A, 0.7 percent of its 420 A" in w)
        self.assertNotIn("room either way", w)
        self.assertIn("loading and the drop below it", w)
        self.assertEqual(r.answer["light feeders, read the load back"], "DP-2")
        self.assertEqual(check(r, "DP-2 feeder ampacity").state, "pass")

    def test_case_08_aluminum_conduit_and_pvc_coated_rigid(self):
        e = ex1()
        board(e, "DP-4")["feeder"]["conduit"] = "aluminum conduit"
        r = ol(e)
        self.assertTrue(duty(r, "DP-4").startswith("22,718 A"))
        self.assertIn("103%", duty(r, "DP-4"))
        self.assertEqual(check(r, "DP-4:").state, "fail")
        self.assertEqual(step(r, "Voltage drop on the feeder to DP-4").result, "2.75 V, 0.57%")
        self.assertIn("0.66%", check(r, "DP-4 drop").name)
        s = step(r, "Drop column for the feeder to DP-4")
        self.assertIn("R raised 15 percent", s.formula)
        self.assertIn("the fault takes its own column", s.formula)
        board(e, "DP-4")["feeder"]["conduit"] = "PVC coated rigid"
        r = ol(e)
        self.assertEqual(step(r, "Voltage drop on the feeder to DP-4").result, "2.53 V, 0.53%")
        self.assertIn("0.61%", check(r, "DP-4 drop").name)
        self.assertIn("a PVC coating included", step(r, "Drop column for the feeder to DP-4").formula)

    def test_case_09_open_overhead_wire(self):
        e = ex1()
        board(e, "DP-3")["feeder"]["conduit"] = "overhead"
        r = ol(e)
        base = ol(EXAMPLE)
        for name in ("DP-3", "LP-3A"):
            c = check(r, f"{name} drop")
            self.assertEqual(c.state, "marginal")
            self.assertIn("overhead wire", c.detail)
            self.assertEqual(duty(r, name), duty(base, name))
            self.assertEqual(check(r, f"{name} feeder ampacity").name, check(base, f"{name} feeder ampacity").name)
        self.assertIn("MARGINAL: drop not worked at DP-3 (overhead)", r.figure_svg)

    def test_case_10_sums_over_100_percent(self):
        e = ex1()
        board(e, "DP-1")["load_amps"] = 600
        b = board(e, "DP-4")
        b["load_amps"] = 950
        b["feeder"].update(size="500", sets=3)
        r = ol(e)
        self.assertIn("(97%)", check(r, "Main:").name)
        self.assertEqual(check(r, "Main:").state, "marginal")
        self.assertEqual(check(r, "Transformer:").state, "marginal")
        self.assertIn("108 percent", check(r, "Transformer:").detail)
        self.assertIn("the calculated load decides", check(r, "Transformer:").detail)
        self.assertIn("(92%)", check(r, "MSB feeder ampacity").name)
        self.assertEqual(check(r, "MSB feeder ampacity").state, "marginal")
        b["load_amps"] = 1150
        r = ol(e)
        self.assertIn("(107%)", check(r, "Main:").name)
        self.assertEqual(check(r, "Main:").state, "marginal")
        self.assertIn("119 percent", check(r, "Transformer:").detail)
        self.assertEqual(check(r, "Transformer:").state, "marginal")
        self.assertIn("(102%)", check(r, "MSB feeder ampacity").name)
        self.assertEqual(check(r, "MSB feeder ampacity").state, "marginal")
        self.assertIn("the calculated load decides", check(r, "MSB feeder ampacity").detail)
        self.assertIn("(101%)", check(r, "DP-4 feeder ampacity").name)
        self.assertEqual(check(r, "DP-4 feeder ampacity").state, "fail")

    def test_case_11_close_coupled_and_busway(self):
        e = ex1()
        board(e, "MSB")["feeder"] = "close coupled"
        r = ol(e)
        self.assertTrue(duty(r, "MSB").startswith("43,610 A"))
        self.assertIn("67%", duty(r, "MSB"))
        self.assertFalse(any(c.name.startswith("MSB feeder") or c.name.startswith("MSB drop") for c in r.checks))
        self.assertTrue(duty(r, "DP-1").startswith("25,526 A"))
        self.assertIn("0.69%", check(r, "DP-1 drop").name)
        self.assertTrue(duty(r, "DP-2").startswith("30,716 A"))
        self.assertIn("140%", duty(r, "DP-2"))
        for word in ("bused", "bus"):
            board(e, "MSB")["feeder"] = word
            self.assertTrue(ol(e).answer["duty checked at MSB"].startswith("43,610 A"))
        for word in ("busway", "bus duct"):
            board(e, "MSB")["feeder"] = word
            r = ol(e)
            self.assertTrue(duty(r, "MSB").startswith("43,610 A"))
            self.assertTrue(duty(r, "DP-2").startswith("30,716 A"))
            self.assertIn("busway, loading not checked, at MSB", r.answer["boards checked for loading"])
            for name in ("MSB", "DP-1", "DP-2", "LP-2A", "LP-2B", "DP-3", "DP-4"):
                self.assertEqual(check(r, f"{name} drop").state, "marginal", name)
            # LP-3A's worked part alone is 5.18 percent, over the 5 percent line: a known failure stays failed.
            self.assertEqual(check(r, "LP-3A drop").state, "fail")

    def test_case_12_a_breaker_larger_than_its_feeder(self):
        e = ex1()
        board(e, "LP-2A")["breaker_amps"] = 150
        # #1 Cu: a terminal made for #14 through #1 is 60 C on any breaker unless marked 75 C (110.14(C)(1)(a)).
        # Not said: 110 A at 60 C, next standard size 125 A, under 150. Marked 75 C: 130 A, next size 150, protected.
        # The unsaid marking decides it, so MARGINAL leading with the question (table check round three; it was FAIL).
        r = ol(e)
        self.assertEqual(check(r, "LP-2A feeder protected").state, "marginal")
        self.assertIn("110 A feeder at 60 C", check(r, "LP-2A feeder protected").name)
        self.assertTrue(check(r, "LP-2A feeder protected").detail.startswith("MARGINAL. Read the lugs"))
        self.assertTrue(any("#1 and smaller on breakers over 100 A at LP-2A" in w for w in r.warnings))
        board(e, "LP-2A")["terminals_marked_75c"] = True
        c = check(ol(e), "LP-2A feeder protected")
        self.assertTrue(c.passed)
        self.assertIn("next standard size above 130 A", c.detail)
        board(e, "LP-2A")["breaker_amps"] = 175
        self.assertEqual(check(ol(e), "LP-2A feeder protected").state, "fail")
        board(e, "LP-2A")["motors_hp"] = [25]
        c = check(ol(e), "LP-2A feeder protected")
        self.assertEqual(c.state, "marginal")
        self.assertIn("motor-feeder", c.detail)

    def test_case_13_a_board_in_the_wrong_place(self):
        e = ex1()
        dp4 = board(e, "DP-4")
        board(e, "MSB")["children"].remove(dp4)
        board(e, "LP-2A")["children"] = [dp4]
        board(e, "LP-2A")["terminals_marked_75c"] = True    # #1 feeder read at 75 C, 130 A
        r = ol(e)
        c = check(r, "DP-4:")
        self.assertTrue(duty(r, "DP-4").startswith("11,074 A"))
        self.assertIn("50%", duty(r, "DP-4"))
        # H1 as closed: worked as fed from the transformer's terminals over DP-4's own feeder. 21,488 A, 98 percent:
        #   worse than 50, so MARGINAL.
        self.assertEqual(step(r, "DP-4 if it is fed from higher up").result, "duty 21,488 A, 98 percent of 22,000 A")
        self.assertEqual(step(r, "DP-4 if it is fed from higher up").substitution,
                         "DP-4 fed from T1 and not from LP-2A")
        self.assertEqual(c.state, "marginal")
        self.assertIn("If this board is fed from T1 and not from LP-2A it sees 21,488 A, 98 percent of the rating, "
                      "MARGINAL. Check the one-line for which board feeds it", c.detail)
        c = check(r, "LP-2A feeder ampacity")
        self.assertIn("325 A on 130 A", c.name)
        self.assertIn("(250%)", c.name)
        self.assertEqual(c.state, "fail")

    def test_case_14_a_transformer_below_the_main(self):
        e = ex1()
        board(e, "DP-4").update(name="T2", description="75 kVA 480-208 transformer")
        refused(self, e, "names a transformer", "its own study")
        e = ex1()
        board(e, "DP-4")["name"] = "XFMR-2"
        refused(self, e, "names a transformer")
        for word in ("Step-down to 208", "Transformer T3"):
            e = ex1()
            board(e, "DP-4")["description"] = word
            refused(self, e, "names a transformer")
        for word in ("45 kVA 480-208", "Kitchen, 75kVA, 480/208"):
            e = ex1()
            board(e, "DP-4")["description"] = word
            refused(self, e, "from another system than this study's", "is its own study")
        # Second read, U6 and H5: tags refused by name; a kVA size alone, and what a board feeds, run.
        for tag in ("TX-2", "XF-2", "XFR-2", "TX2"):
            e = ex1()
            board(e, "DP-4")["name"] = tag
            refused(self, e, "names a transformer", "the tag")
        for name, desc in (("T-2", ""), ("TR-2", ""), ("DP-4", "Kitchen, 75 kVA"), ("DP-4", "Kitchen equipment, 45 kVA "
                           "calculated"), ("DP-4", "Feeds XFMR T-2 (480-208)"), ("DP-4", "Serving the transformer room"),
                           ("DP-4", "Kitchen, 75 kVA, 480Y/277")):
            e = ex1()
            board(e, "DP-4").update(name=name, description=desc)
            self.assertTrue(ol(e).answer["boards studied"], (name, desc))

    def test_case_15_single_phase(self):
        r = ol(C15)
        c = check(r, "Panel A feeder ampacity")
        self.assertIn("150 A on 180 A", c.name)
        self.assertEqual(c.state, "marginal")
        self.assertIn("(75%)", check(r, "Panel A load on its breaker").name)
        self.assertIn("0.67%", check(r, "Panel A drop").name)
        self.assertIn("2 x 150", step(r, "Voltage drop on the feeder to Panel A").substitution)
        self.assertTrue(duty(r, "Panel A").startswith("17,653 A"))
        self.assertIn("80%", duty(r, "Panel A"))
        self.assertEqual(check(r, "Panel A:").state, "pass")

    def test_case_16_no_breakers_anywhere(self):
        e = ex1()

        def strip(bs):
            for b in bs:
                b.pop("breaker_amps", None)
                strip(b.get("children", []))
        strip(e["buses"])
        r = ol(e)
        self.assertTrue(r.answer["boards checked against a breaker"].startswith("0 of 8"))
        self.assertNotIn("every limit checked", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        self.assertNotEqual(r.answer["boards with a problem"], "none")

    def test_case_17_no_load_and_motors_with_no_load(self):
        e = ex1()
        b = board(e, "DP-4")
        del b["load_amps"]
        del b["load_pf"]
        del b["phase"]
        r = ol(e)
        self.assertTrue(r.answer["boards checked for loading"].startswith("7 of 8"))
        self.assertTrue(r.answer["boards checked for drop"].startswith("7 of 8"))
        # U3 and the closing check's N3: DP-4 is silent. With no breaker its bound is its feeder, 400 at 75 C, 335 A.
        #   At that figure MSB carries 1,205 A of 2,100 (57 percent) and the main 60 percent: no state moves, so no
        #   mark.
        self.assertEqual(r.answer["boards that gave no load"], "DP-4; every load and drop above it is at least what is shown")
        self.assertEqual(step(r, "Bound on silent DP-4").result, "335 A")
        self.assertFalse(any("No load was given" in c.detail for c in r.checks))
        # On a 1,000 A breaker the bound is 1,000 A: MSB 89 percent, the main 94: worse, so MARGINAL with both figures.
        b["breaker_amps"] = 1000
        r = ol(e)
        for pt, pct in (("MSB feeder ampacity", "(41%)"), ("Main:", "(44%)")):
            c = check(r, pt)
            self.assertIn(pct, c.name)
            self.assertEqual(c.state, "marginal")
            self.assertIn("At least 870 A, and up to 1,870 A with DP-4 at its 1,000 A breaker. No load was given for "
                          "DP-4. Give its load.", c.detail)
        self.assertIn("main (at least 870 A, no load given for DP-4)", r.answer["boards marginal, engineer to confirm"])
        self.assertNotIn("load over nameplate", r.answer["boards marginal, engineer to confirm"])
        self.assertEqual(check(r, "DP-1 drop").state, "pass")
        # A silent board with neither a breaker nor a feeder (busway) has no bound: every point above it is marked.
        del b["breaker_amps"]
        b["feeder"] = "busway"
        r = ol(e)
        c = check(r, "Main:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("At least 870 A. No load was given for DP-4. Give its load.", c.detail)
        b["feeder"] = {"length_ft": 120, "material": "cu", "size": "400", "conduit": "steel", "sets": 1}
        b["phase"] = 3
        b["motor_load_amps"] = 50
        b["load_pf"] = 0.9
        r = ol(e)
        self.assertEqual(step(r, "Own load on DP-4").result, "50 A")
        self.assertIn("50 A on 335 A", check(r, "DP-4 feeder ampacity").name)

    def test_case_18_refusals_that_say_what_to_give(self):
        e = ex1()
        board(e, "DP-4")["name"] = "dp-1"
        refused(self, e, "share a name")
        e = ex1()
        board(e, "DP-4")["name"] = "T1"
        refused(self, e, "share a name")
        e = ex1()
        board(e, "DP-4")["name"] = "   "
        refused(self, e, "blank name is refused")
        e = ex1()
        board(e, "DP-4").update(load_kva=50, phase=3)
        refused(self, e, "more than one way")
        e = ex1()
        b = board(e, "DP-4")
        del b["load_amps"]
        del b["load_pf"]
        b.update(load_kw=50, phase=3)
        refused(self, e, "Missing input: load_pf")


class Carried(unittest.TestCase):
    """Checks from the earlier builds that still hold, with figures reworked where the page moved them."""

    def test_two_bus_hand_case(self):
        # No motor input anywhere and every board gave its load: the whole transformer is held to the job's whole
        #   load, 1,150 A, feeding 4 x 1,150 = 4,600 A. MDP: lower 20,151, high 21,674 + 4,600 = 26,274 A.
        #   PP: lower 13,317, high 14,315 + 4,600 = 18,915 A; line to ground 19,198 A at X/R 2.12, no device type,
        #   so molded case at test X/R 1.73: MF 1.055, duty 20,256 A on 10,000. (fc_ref2.py.)
        r = ol(TWO_BUS)
        self.assertEqual(step(r, "Motor contribution").result, "4,600 A")
        self.assertEqual(step(r, "Fault current at MDP").result, "lower 20,151 A, high 26,274 A")
        self.assertEqual(step(r, "Fault current at PP").result, "lower 13,317 A, high 18,915 A")
        self.assertIn("20,256 A line-to-ground duty", check(r, "PP:").name)
        self.assertFalse(check(r, "PP:").passed)
        # MDP: 1,150 A on 4 x 420 = 1,680 A, 68 percent. Drop to PP 2.27 percent: passes at or under 3.
        self.assertIn("1,150 A on 1,680 A", check(r, "MDP feeder ampacity").name)
        self.assertIn("2.27%", check(r, "PP drop").name)
        self.assertEqual(check(r, "PP drop").state, "pass")

    def test_motors_on_every_board_are_the_boards_motors(self):
        # Motors on every board (0 on MDP, 150 on PP): the boards' motors, 4 x 150 = 600 A. PP's own load is its
        #   150 A plus 150 A of motors.
        t = copy.deepcopy(TWO_BUS)
        t["buses"][0]["motor_load_amps"] = 0
        t["buses"][0]["children"][0]["motor_load_amps"] = 150
        r = ol(t)
        self.assertEqual(step(r, "Fault current at MDP").result, "lower 20,151 A, high 22,274 A")
        self.assertEqual(step(r, "Fault current at PP").result, "lower 13,317 A, high 14,915 A")
        self.assertEqual(step(r, "Own load on PP").result, "300 A")

    def test_motors_by_horsepower_on_a_board(self):
        # 50 hp 65 A at 6 times + 25 hp 34 A at 4 times = 526 A. MDP 21,674 + 526 = 22,200 A.
        t = copy.deepcopy(TWO_BUS)
        t["buses"][0]["motor_load_amps"] = 0
        t["buses"][0]["children"][0]["motors_hp"] = [50, 25]
        r = ol(t)
        self.assertEqual(step(r, "Motors on PP, from horsepower").result, "99 A")
        self.assertEqual(step(r, "Fault current at MDP").result, "lower 20,151 A, high 22,200 A")

    def test_silent_boards_never_lower_the_motors(self):
        # A lone 0 on LP-2A, nothing at the source, MSB gave no load: the whole transformer, 7,217 A.
        e = ex1()
        del e["source"]["motor_load_amps"]
        board(e, "LP-2A")["motor_load_amps"] = 0
        r = ol(e)
        self.assertEqual(step(r, "Motor contribution").result, "7,217 A")
        self.assertTrue(any("Silence is never read as no motors" in w for w in r.warnings))
        # A zero on every board is their word: no motors.
        for n in ("MSB", "DP-1", "DP-2", "LP-2A", "LP-2B", "DP-3", "LP-3A", "DP-4"):
            board(e, n)["motor_load_amps"] = 0
        self.assertEqual(ol(e).answer["motor load counted"], "none counted: no motors, by your numbers")

    def test_single_phase_counts_out_and_back(self):
        src = {"phase": 1, "transformer_kva": 167, "main_amps": 600, "secondary_volts": 240, "percent_impedance": 2,
               "motor_load_amps": 0}
        r = ol({"source": src, "buses": [
            {"name": "LP", "load_amps": 150, "load_pf": 0.9,
             "feeder": {"length_ft": 100, "material": "cu", "size": "3/0", "conduit": "steel", "sets": 1}}]})
        # Lower 57,050 A and high 63,389 A line to neutral at the terminals; LP 9,819 / 10,871 A (fc_ref2.py).
        self.assertEqual(r.answer["fault current at the transformer, line-to-neutral, lower figure"], "57,050 A")
        self.assertEqual(r.answer["fault current at the transformer, line-to-neutral, high figure"], "63,389 A")
        self.assertEqual(step(r, "Fault current at LP").result, "lower 9,819 A, high 10,871 A")
        # Drop: 2 x 150 x 100 / 1000 x (0.079 x 0.9 + 0.052 x 0.43589) = 2.813 V = 1.17 percent.
        self.assertIn("1.17%", check(r, "LP drop").name)

    def test_breaker_against_feeder(self):
        one = {"length_ft": 20, "material": "cu", "size": "500", "conduit": "steel", "sets": 1}
        self.assertTrue(check(ol(one_bus(one, 300, breaker_amps=400)), "B feeder protected").passed)
        self.assertFalse(check(ol(one_bus(one, 300, breaker_amps=500)), "B feeder protected").passed)
        three = {"length_ft": 20, "material": "cu", "size": "400", "conduit": "steel", "sets": 3}
        self.assertFalse(check(ol(one_bus(three, 900, breaker_amps=1200)), "B feeder protected").passed)

    def test_100_amp_breaker_uses_the_60_c_column(self):
        f = {"length_ft": 50, "material": "cu", "size": "3", "conduit": "steel", "sets": 1}
        r = ol(one_bus(f, 70, breaker_amps=100))
        self.assertIn("85 A feeder at 60 C on a 100 A breaker", check(r, "B feeder protected").name)
        r = ol(one_bus(f, 70, breaker_amps=100, terminals_marked_75c="yes"))
        self.assertIn("100 A feeder at 75 C", check(r, "B feeder protected").name)
        with self.assertRaises(ValueError):
            ol(one_bus(f, 70, breaker_amps=100, terminals_marked_75c="yes", terminals_marked_60c_only="yes"))

    def test_parallel_sets_under_1_0_fail(self):
        f = {"length_ft": 20, "material": "cu", "size": "2", "conduit": "steel", "sets": 2}
        r = ol(one_bus(f, 100))
        self.assertFalse(check(r, "B parallel sets").passed)
        self.assertIn("parallel sets under 1/0", r.answer["boards with a problem"])

    def test_twelve_boards_three_levels_deep(self):
        e = ex1()
        board(e, "DP-1")["children"] = [
            {"name": "LP-1A", "phase": 3, "load_amps": 60, "breaker_amps": 100,
             "feeder": {"length_ft": 90, "material": "al", "size": "4/0", "conduit": "steel", "sets": 1},
             "children": [{"name": "LP-1A1", "phase": 3, "load_amps": 20, "breaker_amps": 60,
                           "feeder": {"length_ft": 60, "material": "cu", "size": "6", "conduit": "steel", "sets": 1}}]}]
        board(e, "DP-4")["children"] = [{"name": f"LP-4{x}", "phase": 3, "load_amps": 30, "breaker_amps": 70,
                                         "feeder": {"length_ft": 50, "material": "cu", "size": "4", "conduit": "steel",
                                                    "sets": 1}} for x in "AB"]
        r = ol(e)
        self.assertEqual(r.answer["boards studied"], "12")
        self.assertTrue(r.figure_svg.startswith("<svg"))
        for name in ("LP-1A1", "LP-4B"):
            self.assertIn(name, r.figure_svg)

    def test_same_duty_as_fault_current_on_the_same_gear(self):
        src = {"phase": 3, "transformer_kva": 2500, "main_amps": 2000, "secondary_volts": 480,
               "percent_impedance": 5.75, "utility_fault_kva": 100000, "utility_x_r": 10, "motor_load_amps": 0}
        msb_feeder = {"length_ft": 0, "material": "cu", "size": "600", "conduit": "steel", "sets": 8}
        dp_feeder = {"length_ft": 50, "material": "cu", "size": "500", "conduit": "steel", "sets": 2}
        one = ol({"source": dict(src, name="T1"), "buses": [
            {"name": "MSB", "interrupting_rating": 42000, "device_type": "power circuit breaker", "load_amps": 1000,
             "phase": 3, "feeder": msb_feeder,
             "children": [{"name": "DP", "interrupting_rating": 42000, "load_amps": 400, "phase": 3,
                           "feeder": dp_feeder}]}]})
        fcr = ohmni_calc.run("fault-current", dict(src, segments=[
            dict(msb_feeder, name="MSB", interrupting_rating=42000, device_type="power circuit breaker"),
            dict(dp_feeder, name="DP", interrupting_rating=42000)]))
        for name in ("MSB", "DP"):
            self.assertEqual(check(one, name + ":").name, check(fcr, name + ":").name)
        self.assertIn("48,685 A line-to-ground duty", check(one, "MSB:").name)

    def test_unit_substation_with_close_coupled_gear(self):
        src = {"name": "USS-1", "phase": 3, "transformer_kva": 2500, "main_amps": 2000, "secondary_volts": 480,
               "percent_impedance": 5.75, "utility_fault_mva": 250, "utility_x_r": 15, "terminals_rating": 100000,
               "terminals_device_type": "power circuit breaker"}
        swgr = {"name": "SWGR", "interrupting_rating": 100000, "device_type": "power circuit breaker",
                "load_kva": 1600, "phase": 3, "motor_load_amps": 0, "feeder": "close coupled",
                "children": [{"name": "DP-1", "interrupting_rating": 42000, "device_type": "molded case",
                              "breaker_amps": 600, "load_kw": 300, "load_pf": 0.9, "phase": 3, "motor_load_amps": 0,
                              "feeder": {"length_ft": 90, "material": "cu", "size": "350", "conduit": "steel",
                                         "sets": 2}}]}
        r = ol({"source": src, "buses": [swgr]})
        a, b = check(r, "USS-1:"), check(r, "SWGR:")
        self.assertEqual(a.name.replace("USS-1", "SWGR"), b.name)
        self.assertTrue(r.answer["checked against an interrupting rating"].startswith("3 of 3"))
        self.assertFalse(any(c.name.startswith("SWGR feeder") or c.name.startswith("SWGR drop") for c in r.checks))
        refused(self, {"source": src, "buses": [dict(swgr, feeder="")]}, "Missing input: feeder")

    def test_no_power_factor_takes_the_worst_angle(self):
        # 80 A with no power factor, 300 ft of #3 Cu in PVC at 208 V: R 0.25, X 0.047. Worst angle: square root of
        #   (0.25^2 + 0.047^2) = 0.254380. VD = 1.732 x 80 x 0.3 x 0.254380 = 10.574 V = 5.08 percent: fails over 5.
        src = {"name": "T2", "phase": 3, "transformer_kva": 150, "main_amps": 120, "secondary_volts": 208,
               "percent_impedance": 3.5, "motor_load_amps": 0}
        bus = {"name": "LP-9", "interrupting_rating": 10000, "breaker_amps": 100, "terminals_marked_75c": "yes",
               "load_amps": 80, "phase": 3, "feeder": {"length_ft": 300, "material": "cu", "size": "3", "conduit": "pvc", "sets": 1}}
        c = check(ol({"source": src, "buses": [bus]}), "LP-9 drop")
        self.assertIn("5.08%", c.name)
        self.assertEqual(c.state, "fail")
        # At 0.85: 4.74 percent, MARGINAL between 3 and 5.
        c = check(ol({"source": src, "buses": [dict(bus, load_pf=0.85)]}), "LP-9 drop")
        self.assertIn("4.74%", c.name)
        self.assertEqual(c.state, "marginal")

    def test_loads_in_kva_and_kw(self):
        # 300 kVA, 208 V. 75 kVA three-phase: 75,000 / (208 x 1.732) = 208.18 A. 60 kW at 0.8: the same.
        src = {"name": "T1", "phase": 3, "transformer_kva": 300, "main_amps": 800, "secondary_volts": 208,
               "percent_impedance": 4.0, "motor_load_amps": 0}
        bus = {"name": "LP-1", "breaker_amps": 200, "interrupting_rating": 22000,
               "feeder": {"length_ft": 80, "material": "cu", "size": "3/0", "conduit": "steel", "sets": 1}}
        r = ol({"source": src, "buses": [dict(bus, load_kva=75, phase=3)]})
        self.assertEqual(step(r, "Load on LP-1, from kVA").result, "208.18 A")
        self.assertEqual(check(r, "LP-1 feeder ampacity").state, "fail")
        r = ol({"source": src, "buses": [dict(bus, load_kw=60, load_pf=0.8, phase=3)]})
        self.assertEqual(step(r, "Load on LP-1, from kW").result, "208.18 A")
        refused(self, {"source": src, "buses": [dict(bus, load_amps=75, load_pf=85, phase=3)]}, "0.85")

    def test_names_are_case_blind_and_reserved(self):
        for bad in ("terminals", "Transformer"):
            e = ex1()
            board(e, "DP-4")["name"] = bad
            refused(self, e)
        e = ex1()
        del board(e, "DP-4")["feeder"]["sets"]
        refused(self, e, "Missing input: sets")


class Contract(unittest.TestCase):
    def test_registered_as_a_contract_calculator(self):
        self.assertTrue(ohmni_calc.REGISTRY["one-line-study"]["contract"])

    def test_notes_and_unknown_inputs_are_refused(self):
        for d in (dict(ex1(), note="x"), dict(ex1(), _x=1)):
            refused(self, d, "reads no notes")
        e = ex1()
        board(e, "DP-1")["breaker"] = 800
        refused(self, e, "'breaker' on board DP-1")
        e = ex1()
        board(e, "DP-1")["feeder"]["parallel_sets"] = 2
        refused(self, e, "in the feeder to DP-1")
        e = ex1()
        e["source"]["segments"] = []
        refused(self, e, "in the source")

    def test_main_amps_is_a_must_have(self):
        e = ex1()
        del e["source"]["main_amps"]
        refused(self, e, "Missing input: main_amps")

    def test_said_out_loud_on_every_worksheet(self):
        text = ol(EXAMPLE).worksheet()
        for words in ("no demand factors", "run wire-derating", "60 C lug", "branch circuits beyond it",
                      "tap's own end", "Neutral current and harmonic loads"):
            self.assertIn(words, text)

    def test_the_fixed_figures_print_as_keyed_tables(self):
        from ohmni_calc import tables
        v = tables.TABLES["one_line_lines"]["values"]
        self.assertEqual(v["loading MARGINAL at, percent"], 80)
        self.assertEqual(v["sum of boards: MARGINAL up to, percent"], 125)
        self.assertEqual(v["light feeder warning under, percent of ampacity"], 2)
        self.assertEqual(v["other raceway, R raised by, percent"], 15)
        self.assertEqual((v["drop passes at or under, percent"], v["drop fails over, percent"]), (3, 5))
        self.assertIn("Fieldcraft screens", tables.TABLES["one_line_lines"]["believed_to_match"])
        self.assertIn("one_line_lines", ol(EXAMPLE).tables_used)

    def test_a_failed_transformer_or_main_is_listed_first(self):
        src = {"name": "T1", "phase": 3, "transformer_kva": 300, "main_amps": 400, "secondary_volts": 480,
               "percent_impedance": 5.0, "motor_load_amps": 0}
        r = ol({"source": src, "buses": [{"name": "MDP", "load_amps": 450, "phase": 3, "interrupting_rating": 22000,
                                          "feeder": {"length_ft": 20, "material": "cu", "size": "500",
                                                     "conduit": "steel", "sets": 2}}]})
        self.assertTrue(r.answer["boards with a problem"].startswith("T1 (load over nameplate); main"))
        self.assertEqual(check(r, "Transformer:").state, "fail")
        self.assertEqual(check(r, "Main:").state, "fail")

    def test_the_answer_never_says_none_while_something_went_unchecked(self):
        r = ol({"source": dict(SOURCE, motor_load_amps=0), "buses": [
            {"name": "B", "phase": 3, "load_amps": 100, "load_pf": 0.9, "breaker_amps": 150,
             "feeder": {"length_ft": 20, "material": "cu", "size": "350", "conduit": "steel", "sets": 1}}]})
        self.assertTrue(r.answer["boards with a problem"].startswith("none among the checks that ran"))

    def test_every_answer_says_what_the_fault_page_has_it_say(self):
        r = ol(EXAMPLE)
        self.assertIn("one source", r.answer["not counted"])
        self.assertIn("10 percent low", r.answer["what leaned high"])
        self.assertTrue(r.answer["feeder lengths"].startswith("one-way"))

    def test_the_example_reads_like_a_real_job(self):
        self.assertFalse(any("device_type" in b for b in EXAMPLE["buses"]))

    def test_talk_and_skill(self):
        talk = " ".join(TALK).lower()
        for phrase in ("bank of three", "main breaker or main fuse", "anything else feed this bus",
                       "transformer anywhere below the main", "which board feeds it", "one way", "digit by digit",
                       "close coupled", "busway", "single-phase board", "a tap", "not counting its motors",
                       "interrupting rating of the gear at the transformer's secondary"):
            self.assertIn(phrase, talk)
        self.assertNotIn("connected?", talk)
        skill = (PACK / "skills" / "one-line-study" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("contracts/fault-current.md", skill)
        self.assertIn("contracts/one-line-study.md", skill)
        for stale in ("20 MVA", "delta-delta gets", "load_confirmed: yes", "0.925", "load_phase`:",
                      "target_vd_percent`"):
            self.assertNotIn(stale, skill)
        for body in (skill, (PACK / "calc_one_line_study.py").read_text(encoding="utf-8")):
            self.assertNotIn("—", body)
            self.assertNotIn("–", body)

    def test_red_only_for_a_failure(self):
        e = ex1()
        board(e, "DP-3")["feeder"]["conduit"] = "overhead"
        for d in (EXAMPLE, e, C15):
            r = ol(d)
            # The legend's "fails" swatch is red on every picture; anything more is a failure drawn.
            self.assertEqual(r.figure_svg.count("#b42318") > 1, any(c.state == "fail" for c in r.checks))

    def test_the_pictures_have_no_overlaps(self):
        from .test_fault_current import text_boxes, line_segments, _meet, _seg_hits_box
        jobs = [EXAMPLE, C15]
        e = ex1()
        board(e, "DP-3")["feeder"]["conduit"] = "overhead"
        board(e, "MSB")["feeder"] = "busway"
        jobs.append(e)
        for d in jobs:
            svg = ol(d).figure_svg
            boxes = text_boxes(svg)
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    self.assertFalse(_meet(boxes[i], boxes[j], 1.0), (boxes[i][4], boxes[j][4]))
            for seg in line_segments(svg):
                for box in boxes:
                    self.assertFalse(_seg_hits_box(seg, box), (seg, box[4]))


SECOND = (pathlib.Path(__file__).resolve().parent / "review_evidence" / "contract_reviews" / "one-line-study"
          / "second_read")


def saved(name, phased=True):
    """A second-read input. with_phase/ holds the same input with phase 3 on every board that gives a load or lists
    motors (ruling U4); the old build took 3 when it was not given, so it reads as the original did there."""
    import json
    path = SECOND / "with_phase" / f"{name}.json" if phased else SECOND / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))["inputs"]


class SecondRead(unittest.TestCase):
    """The second reader's saved inputs, each with the answer its ruling calls for (2026-11-19)."""

    def test_u1_a_motor_feeder_has_a_bound_too(self):
        # 2 A of motors on LP-2A: 3 x 2 + 95 = 101 A. A 400 A breaker on #1 is over it: FAIL, as with no motor.
        for name in ("p10_lp2a_400A_breaker_on_no1_motor_2", "p10_lp2a_400A_breaker_on_no1_motor_None"):
            c = check(ol(saved(name)), "LP-2A feeder protected")
            self.assertEqual(c.state, "fail", name)
        r = ol(saved("p10_lp2a_400A_breaker_on_no1_motor_2"))
        self.assertEqual(step(r, "Motor feeder bound on LP-2A").result, "101 A, 103 A at 4 times against a 400 A breaker")
        self.assertIn("the motor feeder bound is 101 A", check(r, "LP-2A feeder protected").detail)
        # 1 A of motors on #10 with a 100 A breaker: 3 x 1 + 20 = 23 A. FAIL.
        self.assertEqual(check(ol(saved("p11_lp3a_no10_on_100A_motor_1")), "LP-3A feeder protected").state, "fail")
        # A silent board below makes the bound a lower limit: MARGINAL, not a failure.
        e = ex1()
        lp = board(e, "LP-2A")
        lp.update(breaker_amps=400, motor_load_amps=2)
        lp["children"] = [{"name": "LP-2A1", "breaker_amps": 60,
                           "feeder": {"length_ft": 20, "material": "cu", "size": "6", "conduit": "emt", "sets": 1}}]
        c = check(ol(e), "LP-2A feeder protected")
        self.assertEqual(c.state, "marginal")
        self.assertIn("the motor feeder bound is at least 101 A", c.detail)
        self.assertIn("No load was given for LP-2A1. Give its load.", c.detail)

    def test_u2_one_board_over_the_line_fails_with_anything_added(self):
        for name, pt in (("p1d_dp1_700_on_600_alone", "DP-1 load on its breaker"),
                         ("p1e_dp1_700_on_600_plus_5A_child", "DP-1 load on its breaker"),
                         ("p1c_dp4_own_400_plus_10A_child", "DP-4 feeder ampacity"),
                         ("p1b_dp4_own_400_plus_20A_child", "DP-4 feeder ampacity")):
            self.assertEqual(check(ol(saved(name)), pt).state, "fail", name)
        c = check(ol(saved("p1e_dp1_700_on_600_plus_5A_child")), "DP-1 load on its breaker")
        self.assertIn("DP-1's own load alone is 117 percent", c.detail)
        # A figure at a line prints enough digits to show which side it is on.
        self.assertIn("(125.4%)", check(ol(saved("p1b_dp4_own_400_plus_20A_child")), "DP-4 feeder ampacity").name)

    def test_u3_boards_that_gave_no_load_are_worked_at_their_bound(self):
        # p2: LP-2A and LP-2B at their 125 A breakers put DP-2 at 310 A of 420 (74 percent): no state moves.
        r = ol(saved("p2_lp2a_lp2b_silent"))
        self.assertFalse(any("No load was given" in c.detail for c in r.checks))
        self.assertEqual(r.answer["boards that gave no load"],
                         "LP-2A, LP-2B; every load and drop above them is at least what is shown")
        # o5: LP-2B and LP-2C at their 100 A breakers put DP-2 at 390 A, over its 380 A feeder: MARGINAL.
        r = ol(saved("o5_some_boards_no_load"))
        c = check(r, "DP-2 feeder ampacity")
        self.assertEqual(c.state, "marginal")
        self.assertIn("At least 190 A, and up to 390 A with LP-2B at its 100 A breaker and LP-2C at its 100 A breaker",
                      c.detail)
        self.assertEqual(check(r, "Main:").state, "pass")
        self.assertNotIn("MCC-1", r.answer["boards that gave no load"])

    def test_u4_phase_is_a_must_have_with_a_load(self):
        for name in ("p3_lp3a_amps_phase_None", "o1_office_500kva"):
            refused(self, saved(name, phased=False), "Missing input: phase for", "3 or 1")
        a = ol(saved("p3_lp3a_amps_phase_None"))
        b = ol(saved("p3_lp3a_amps_phase_1"))
        self.assertIn("5.27%", check(a, "LP-3A drop").name)
        self.assertIn("5.90%", check(b, "LP-3A drop").name)

    def test_u5_the_held_figure_keeps_big_motors_at_6_times(self):
        r = ol(saved("p8_held_with_big_motors"))
        self.assertEqual(step(r, "Motor contribution").substitution, "6 x 372 + 4 x 1,100")
        self.assertEqual(step(r, "Motor contribution").result, "6,632 A")
        self.assertTrue(duty(r, "MSB").startswith("47,012 A"))
        self.assertTrue(duty(r, "DP-4").startswith("25,962 A"))

    def test_u6_and_h5_transformer_names(self):
        e = ex1()
        board(e, "DP-4")["name"] = "XF-2"
        refused(self, e, "the tag")
        e = ex1()
        board(e, "DP-4")["description"] = "Kitchen equipment, 45 kVA calculated"
        self.assertEqual(ol(e).answer["boards studied"], "8")

    def test_u7_steel_wins_for_the_drop(self):
        from ohmni_calc.calc_one_line_study import _drop_column
        self.assertEqual(_drop_column("rigid steel conduit with PVC jacket"), "steel")
        self.assertEqual(_drop_column("PVC coated rigid"), "steel")
        self.assertEqual(_drop_column("rigid PVC"), "pvc")
        e = ex1()
        board(e, "DP-4")["feeder"]["conduit"] = "rigid steel conduit with PVC jacket"
        r = ol(e)
        self.assertEqual(step(r, "Voltage drop on the feeder to DP-4").result, "2.53 V, 0.53%")

    def test_h1_a_far_panel_upsized_for_drop_is_worked_as_a_bound(self):
        r = ol(saved("p5_far_panel_upsized_for_drop"))
        self.assertEqual(step(r, "LP-2F if it is fed from higher up").result, "duty 5,939 A, 27 percent of 22,000 A")
        self.assertEqual(step(r, "LP-2G if it is fed from higher up").result, "duty 5,077 A, 51 percent of 10,000 A")
        for pt in ("LP-2F:", "LP-2G:"):
            self.assertEqual(check(r, pt).state, "pass", pt)

    def test_h2_a_motor_only_board_has_given_its_load(self):
        r = ol(saved("p9_o2_mcc_motor_only_blocks_hold"))
        self.assertEqual(step(r, "Motors for the fault").result, "the whole transformer, held to the job's whole load")
        self.assertEqual(step(r, "Motor contribution").result, "4,860 A")
        self.assertTrue(duty(r, "LP-2A").startswith("17,634 A"))
        self.assertEqual(check(r, "LP-2C:").state, "marginal")
        self.assertEqual(check(r, "MCC-1 feeder ampacity").state, "pass")
        # The step names what stops the hold when it is stopped.
        e = ex1()
        del e["source"]["motor_load_amps"]
        self.assertIn("no load was given for MSB", step(ol(e), "Motors for the fault").formula)

    def test_h3_the_busway_drop_says_what_to_add(self):
        c = check(ol(saved("o3_busway_riser")), "P-1 drop")
        self.assertEqual(c.state, "marginal")
        self.assertIn("The drop shown does not count the busway. Add the busway's drop from the maker's table at this "
                      "load.", c.detail)

    def test_h4_and_words_say_what_settles_it(self):
        r = ol(EXAMPLE)
        self.assertIn("If this load already counts its continuous part at 125 percent, it is within the rating. If it "
                      "does not, run continuous-load with the continuous part.", check(r, "LP-2B load on its").detail)
        self.assertIn("A larger feeder or a shorter run clears it, or a branch drop that keeps the two together at or "
                      "under 5 percent.", check(r, "DP-3 drop").detail)
        e = ex1()
        b = board(e, "LP-2B")
        del b["load_amps"], b["load_pf"]
        b["motors_hp"] = [100]
        c = check(ol(e), "LP-2B feeder ampacity")
        self.assertEqual(c.state, "marginal")
        self.assertIn("run motor-circuit", c.detail)  # 430.24 load band: still points to motor-circuit


CLOSING = SECOND / "closing"


class ClosingCheck(unittest.TestCase):
    """The second reader's closing-check inputs (2026-11-19)."""

    def run_saved(self, name):
        import json
        return ol(json.loads((CLOSING / f"{name}.json").read_text(encoding="utf-8"))["inputs"])

    def test_n1_a_silent_board_marks_only_its_own_path(self):
        # LP-1C is blank under DP-1. Its load never passes through MCC-1's feeder, and at its 100 A breaker it moves
        #   no state on its own path either.
        r = self.run_saved("j2b_office_spare_blank")
        self.assertFalse(any("No load was given" in c.detail for c in r.checks))
        self.assertEqual(check(r, "MCC-1 drop").state, "pass")
        self.assertEqual(sum(c.state == "marginal" for c in r.checks), 1)

    def test_n3_one_silent_panel_is_worked_at_its_bound(self):
        r = self.run_saved("j1a_dp4_silent")
        self.assertFalse(any("No load was given" in c.detail for c in r.checks))
        # LP-2B by Astra F3, and LP-2A's feeder: #1 Cu on a 125 A breaker with the lugs not said is 60 C, 110 A
        # (110.14(C)(1)(a), terminals for #14 through #1), and 95 A on it is 86 percent, over the 80 percent line.
        # And LP-2A's feeder against its 125 A breaker: 110 A at 60 C fails, 130 A at 75 C passes on the next size
        # up, and the marking was not said: MARGINAL with the question (round three; it was FAIL).
        self.assertEqual(sum(c.state == "marginal" for c in r.checks), 9)
        self.assertEqual(check(r, "LP-2A feeder ampacity").name, "LP-2A feeder ampacity: 95 A on 110 A at 60 C (86%)")

    def test_n2_the_summary_says_at_least(self):
        r = ol(saved("o5_some_boards_no_load"))
        text = r.answer["boards marginal, engineer to confirm"]
        self.assertIn("DP-2 (at least 190 A, no load given for LP-2B and LP-2C", text)
        self.assertFalse(any("80 percent or more" in w and "DP-2" in w for w in r.warnings))

    def test_n4_feed_words_and_voltages(self):
        for desc in ("Panel for 2nd floor, transformer fed", "Loads to roof, via XFMR T-4"):
            e = ex1()
            board(e, "DP-4")["description"] = desc
            refused(self, e, "names a transformer")
        for desc in ("120/208 panel, 2nd floor", "45 kVA, 480/208", "Kitchen, 75 kVA at 208 V"):
            e = ex1()
            board(e, "DP-4")["description"] = desc
            refused(self, e, "from another system than this study's", "leave the voltage out of the description")
        for desc in ("Feeds XFMR T-2 (480-208)", "Feeds the transformer", "Serves T-5 (45 kVA 480-208)",
                     "Kitchen, 75 kVA, 480Y/277", "Room 208 panel"):
            e = ex1()
            board(e, "DP-4")["description"] = desc
            self.assertEqual(ol(e).answer["boards studied"], "8", desc)

    def test_the_busway_board_itself_prints_no_zero_drop(self):
        c = check(ol(saved("o3_busway_riser")), "BUS-1 drop")
        self.assertNotIn("at least 0.00 percent", c.detail)


class ClosingCheckTwo(unittest.TestCase):
    """The second closing check's inputs (2026-11-19)."""

    def run_saved(self, name):
        import json
        return ol(json.loads((SECOND / "closing2" / f"{name}.json").read_text(encoding="utf-8"))["inputs"])

    def test_p1_a_voltage_of_the_study_s_own_system_runs(self):
        self.run_saved("p1_mcc_460v_motors")
        self.run_saved("p1_single_phase_120_240")
        e = ex1()
        e["source"].update(secondary_volts=208, transformer_kva=500, main_amps=1200, motor_load_amps=100)
        for desc in ("230 V rooftop units", "120/208 panel"):
            board(e, "DP-4")["description"] = desc
            self.assertEqual(ol(e).answer["boards studied"], "8", desc)
        board(e, "DP-4")["description"] = "480 V chiller"
        refused(self, e, "from another system than this study's", "is behind a transformer and is its own study")
        for desc in ("MCC-1, 460 V motors", "480Y/277 lighting", "277/480 V panel", "265 V fixtures"):
            e = ex1()
            board(e, "DP-4")["description"] = desc
            self.assertEqual(ol(e).answer["boards studied"], "8", desc)

    def test_p1_a_wye_pair_written_with_a_y_is_read(self):
        """The confirming read (2026-11-20): "208Y/120" is a voltage, and 115 is a nameplate on a 120 V leg."""
        for desc in ("208Y/120 lighting panel", "Panel LP-2, 208 Y/120, 3PH 4W"):
            e = ex1()
            board(e, "DP-4")["description"] = desc
            refused(self, e, "from another system than this study's, 208 V")
        e = ex1()
        e["source"].update(secondary_volts=208, transformer_kva=500, main_amps=1200, motor_load_amps=100)
        for desc in ("208Y/120 lighting", "115 V receptacles"):
            board(e, "DP-4")["description"] = desc
            self.assertEqual(ol(e).answer["boards studied"], "8", desc)
        board(e, "DP-4")["description"] = "480Y/277 panel"
        refused(self, e, "from another system than this study's, 480 V")

    def test_p1_a_120_208_pair_on_a_240_delta_is_a_wye_system(self):
        from ohmni_calc.calc_one_line_study import names_transformer
        self.assertIn("208 V", names_transformer("120/208 panel", 240, ph=3))
        self.assertIn("208 V", names_transformer("208Y/120 panel", 240, ph=3))
        for text in ("208 V high leg", "120/240 V lighting, high-leg delta", "115 V receptacles"):
            self.assertIsNone(names_transformer(text, 240, ph=3), text)
        self.assertIsNone(names_transformer("115/230 V well pump", 240, ph=1))

    def test_p1_spellings_of_a_voltage(self):
        """The last confirming read (2026-11-20): VAC, no space before the phase, a dash after the Y."""
        from ohmni_calc.calc_one_line_study import names_transformer
        for text in ("208 VAC panel", "208VAC panel", "208V3PH panel", "208Y-120 panel", "LP-2 208V-3PH-4W"):
            self.assertIn("208 V", names_transformer(text, 480, ph=3) or "", text)
        self.assertIn("480 V", names_transformer("480VAC chiller", 208, ph=3))
        for text in ("480VAC MCC", "Room 208 Vending", "Bldg 240 vault panel", "460V motors"):
            self.assertIsNone(names_transformer(text, 480, ph=3), text)
        self.assertIsNone(names_transformer("120/208/240 V high-leg delta", 240, ph=3))

    def test_astra_voltage_spellings_and_feed_words(self):
        """The outside review by GPT-6 Astra (2026-11-20)."""
        from ohmni_calc.calc_one_line_study import names_transformer
        for text in ("208-V panel", "208.0 V panel", "120 V / 208 V panel"):
            self.assertIn("another system", names_transformer(text, 480, ph=3) or "", text)
        self.assertIn("208 V", names_transformer("120 V / 208 V panel", 240, ph=3))
        for text in ("Feeds 75 kVA transformer T-2", "Feeds lighting transformer 480-208", "LP 100-200 A panel",
                     "480-V MCC, 460-V motors"):
            self.assertIsNone(names_transformer(text, 480, ph=3), text)
        for text in ("Feeds roof via transformer", "Panel for 2nd floor, transformer fed"):
            self.assertIn("the word", names_transformer(text, 480, ph=3) or "", text)

    def test_astra_a_tap_does_not_get_the_next_size_up(self):
        # #1 copper carries 130 A. On a 150 A breaker at the head of a feeder that is the next size up and passes.
        # At the end of a tap it fails: 240.21(B) rules out 240.4(B) for tap conductors.
        e = ex1()
        b = board(e, "LP-2A")
        b["breaker_amps"] = 150
        b["terminals_marked_75c"] = True     # #1 is 60 C on any breaker unless marked 75 C
        self.assertEqual(check(ol(e), "LP-2A feeder protected by its breaker").state, "pass")
        for change in ({"feeder_is_tap": True}, {"description": "25 ft feeder tap"}):
            e = ex1()
            b = board(e, "LP-2A")
            b["breaker_amps"] = 150
            b["terminals_marked_75c"] = True
            b.update(change)
            c = check(ol(e), "LP-2A feeder protected by its breaker")
            self.assertEqual(c.state, "fail")
            self.assertIn("A tap conductor does not get the next size up", c.detail)
        e = ex1()
        board(e, "LP-2A")["feeder_is_tap"] = "yes"
        refused(self, e, "feeder_is_tap on LP-2A")

    def test_astra_a_line_to_neutral_board_is_refused(self):
        e = ex1()
        board(e, "LP-2A").update(description="277 V single-phase two-wire panel, line to neutral", phase=1)
        refused(self, e, "two-wire, line-to-neutral board", "on two hot wires")

    def test_p2_a_silent_board_with_no_phase_takes_the_worse_factor(self):
        a = self.run_saved("b_silent_lp3a_phase_None")
        b = self.run_saved("b_silent_lp3a_phase_1")
        self.assertEqual(check(a, "DP-3 drop").state, "marginal")
        self.assertEqual(check(a, "DP-3 drop").detail, check(b, "DP-3 drop").detail)

    def test_p3_one_mark_per_board_in_the_summary(self):
        text = ol(saved("o5_some_boards_no_load")).answer["boards marginal, engineer to confirm"]
        self.assertEqual(text, "DP-2 (at least 190 A, no load given for LP-2B and LP-2C)")


ASTRA_SRC = {"name": "T1", "phase": 3, "transformer_kva": 500, "secondary_volts": 480, "percent_impedance": 5.75,
             "main_amps": 600, "motor_load_amps": 0, "terminals_rating": 65000, "terminals_device_type": "molded case"}


def astra_p(**kw):
    b = {"name": "P", "phase": 3, "load_amps": 50, "load_pf": 1, "breaker_amps": 90, "interrupting_rating": 65000,
         "device_type": "molded case",
         "feeder": {"length_ft": 100, "material": "cu", "size": "3", "conduit": "EMT", "sets": 1}}
    for k, v in kw.items():
        if k in ("length_ft", "size"):
            b["feeder"][k] = v
        elif v is None:
            b.pop(k, None)
        else:
            b[k] = v
    return b


class AstraReview(unittest.TestCase):
    """GPT-6 Astra's outside review, 2026-11-20: its exact inputs, with the answer each ruling calls for."""

    def test_o1_horsepower_on_a_single_phase_board_is_refused(self):
        # 10 hp read off the three-phase table at 208 V is 30.8 A; the single-phase table gives 55 A. No single-phase
        #   table is keyed in the pack, so the horsepower is refused and the nameplate amps asked for.
        e = {"source": dict(ASTRA_SRC, transformer_kva=75, secondary_volts=208, main_amps=225),
             "buses": [astra_p(phase=1, motors_hp=[10], load_amps=None, size="8", length_ft=50, breaker_amps=40)]}
        refused(self, e, "single-phase board", "motor_load_amps")

    def test_o2_o6_line_to_neutral_and_two_hot_wires(self):
        e = {"source": dict(ASTRA_SRC, phase=1, transformer_kva=50, secondary_volts=240, main_amps=200),
             "buses": [astra_p(phase=1, load_kva=12, load_amps=None,
                               description="120 V two-wire panel, line to neutral")]}
        refused(self, e, "line-to-neutral")
        src208 = dict(ASTRA_SRC, transformer_kva=150, secondary_volts=208, main_amps=400)
        for desc in ("120 V L/N panel", "120 V two-wire panel", "one hot and neutral", "hot and neutral loads"):
            refused(self, {"source": src208, "buses": [astra_p(phase=1, description=desc)]}, "line-to-neutral")
        for desc in ("208 V two-wire panel on two hot wires", "two-wire panel", "208 V two-wire panel"):
            r = ol({"source": src208, "buses": [astra_p(phase=1, description=desc)]})
            self.assertEqual(r.answer["boards studied"], "1", desc)

    def test_o3_a_three_phase_board_below_a_single_phase_one(self):
        a = astra_p(name="A", phase=1, size="1/0", length_ft=20, load_amps=0, breaker_amps=150)
        a["children"] = [astra_p(name="B", length_ft=20)]
        refused(self, {"source": ASTRA_SRC, "buses": [a]}, "Board B is three-phase", "Ask which board feeds B")

    def _motor_board(self, name, **kw):
        return astra_p(name=name, size="8", length_ft=30, breaker_amps=90, terminals_marked_75c=True, load_amps=0,
                       **kw)

    def test_o4_the_motor_bound_counts_motors_below(self):
        # #8 at 75 C is 50 A; 90 A breakers. B has 34 A of motors: bound 3 x 34 = 102 A on B and on A, which feeds
        #   the same motor. Both MARGINAL.
        a = self._motor_board("A")
        a["children"] = [self._motor_board("B", motor_load_amps=34)]
        r = ol({"source": ASTRA_SRC, "buses": [a]})
        for pt in ("A feeder protected", "B feeder protected"):
            self.assertEqual(check(r, pt).state, "marginal", pt)
        self.assertEqual(step(r, "Motor feeder bound on A").result, "102 A, 136 A at 4 times against a 90 A breaker")

    def test_o5_up_to_400_percent_for_a_motor_of_100_a_or_less(self):
        # 34 A of motors, 125 A breaker on #8: over 3 x 34 = 102 A, within 4 x 34 = 136 A: MARGINAL. 140 A fails.
        e = {"source": ASTRA_SRC, "buses": [astra_p(size="8", load_amps=0, motor_load_amps=34, breaker_amps=125,
                                                     terminals_marked_75c=True,
                                                     description="Motor feeder, breaker increased for starting")]}
        c = check(ol(e), "P feeder protected")
        self.assertEqual(c.state, "marginal")
        self.assertIn("430.52(C)(1)(b), carried into 430.62", c.detail)
        e["buses"][0]["breaker_amps"] = 150
        self.assertEqual(check(ol(e), "P feeder protected").state, "fail")

    def test_o7_not_a_tap(self):
        # #1 at 75 C is 130 A; 150 A is the next size up, allowed on a feeder that is not a tap. The lugs are said
        # to be marked 75 C: #1 and smaller is 60 C on any breaker otherwise (110.14(C)(1)(a)).
        e = {"source": ASTRA_SRC, "buses": [astra_p(size="1", load_amps=60, breaker_amps=150, feeder_is_tap=False,
                                                     terminals_marked_75c=True,
                                                     description="Ordinary feeder, not a tap")]}
        self.assertEqual(check(ol(e), "P feeder protected").state, "pass")
        for desc in ("no tap", "non-tap feeder"):
            e["buses"][0].pop("feeder_is_tap", None)
            e["buses"][0]["description"] = desc
            self.assertEqual(check(ol(e), "P feeder protected").state, "pass", desc)
        e["buses"][0]["description"] = "tap to P"
        self.assertEqual(check(ol(e), "P feeder protected").state, "fail")
        e["buses"][0]["feeder_is_tap"] = False
        self.assertEqual(check(ol(e), "P feeder protected").state, "pass")


class AstraConfirmingRead(unittest.TestCase):
    """GPT-6 Astra's confirming read, 2026-11-20: its exact inputs."""

    R1 = {"name": "T1", "phase": 3, "transformer_kva": 300, "secondary_volts": 480, "percent_impedance": 5.75,
          "main_amps": 400, "motor_load_amps": 0, "terminals_rating": 200000, "terminals_device_type": "molded case"}

    def lp1(self, **kw):
        b = {"name": "LP1", "phase": 3, "load_kva": 24, "load_pf": 1, "breaker_amps": 100, "terminals_marked_75c": True,
             "interrupting_rating": 200000, "device_type": "molded case",
             "feeder": {"length_ft": 100, "material": "cu", "size": "3", "conduit": "EMT", "sets": 1}}
        for k, v in kw.items():
            if k == "length_ft":
                b["feeder"][k] = v
            else:
                b[k] = v
        return b

    def test_1_a_single_phase_board_naming_only_the_line_to_neutral_voltage(self):
        # 12 kVA at 120 V is 100 A and 6.25 percent drop; at 208 V it read 57.69 A and 2.08. Refused with both ways
        #   out. A three-phase board with those words runs.
        src = dict(self.R1, secondary_volts=208, main_amps=800)
        e = {"source": src, "buses": [self.lp1(phase=1, load_kva=12, description="120 V single-phase panel",
                                               length_ft=150)]}
        refused(self, e, "name only 120 V", "give both, like 120/208", "not worked here")
        e["buses"][0]["description"] = "120/208 V single-phase panel"
        self.assertEqual(ol(e).answer["boards studied"], "1")
        e["buses"][0].update(phase=3, description="120 V lighting panel")
        self.assertEqual(ol(e).answer["boards studied"], "1")

    def test_2_motors_in_amps_cannot_make_a_fail_the_hp_list_would_not(self):
        # 107 A of motors on 1/0 with a 350 A breaker. As one motor: 3 x 107 = 321 A. Unknown largest: 107 + 300 =
        #   407 A (largest 100 A at 4 times, the rest beside it). 350 is within it: MARGINAL. As [75, 7.5] hp, 96 + 11:
        #   4 x 96 + 11 = 395 A, MARGINAL too. 420 A fails either way.
        p = astra_p(load_amps=0, motor_load_amps=107, breaker_amps=350, terminals_marked_75c=True, size="1/0")
        c = check(ol({"source": ASTRA_SRC, "buses": [p]}), "P feeder protected")
        self.assertEqual(c.state, "marginal")
        self.assertIn("the bound is 407 A", c.detail)
        p["breaker_amps"] = 450
        c = check(ol({"source": ASTRA_SRC, "buses": [p]}), "P feeder protected")
        self.assertEqual(c.state, "fail")
        # Last read: the reason gives the bound it was judged against, 107 + 300 = 407 A, not the 321 A.
        self.assertIn("over the upper bound for motors whose sizes were not given, 407 A", c.detail)
        self.assertIn("107 + 300 = 407 A", c.detail)
        self.assertNotIn("321", c.detail)

    def test_3_a_three_phase_board_serving_line_to_neutral_loads_runs(self):
        e = {"source": self.R1, "buses": [self.lp1(description="480 V three-phase panel serving line-to-neutral "
                                                               "loads")]}
        self.assertEqual(ol(e).answer["boards studied"], "1")

    def test_4_three_plain_words_between_the_feed_word_and_the_transformer(self):
        e = {"source": self.R1, "buses": [self.lp1(description="Feeds lighting isolation transformer T-2")]}
        self.assertEqual(ol(e).answer["boards studied"], "1")
        e["buses"][0]["description"] = "Panel fed from lighting transformer T-2"
        refused(self, e, "names a transformer")
        # Last read: a voltage after an excused transformer word describes that transformer.
        e["buses"][0]["description"] = "Feeds lighting isolation transformer T-2 (480-208)"
        self.assertEqual(ol(e).answer["boards studied"], "1")
        e["buses"][0]["description"] = "120/208 panel, feeds lighting transformer T-2"
        refused(self, e, "from another system than this study's")


class OneLineReview(unittest.TestCase):
    def test_full_transformer_and_listed_motors_compete_at_both_ends(self):
        mcc = {"name": "MCC", "phase": 3, "feeder": "close coupled", "motor_load_amps": 1680}
        lp = {"name": "LP", "phase": 3, "interrupting_rating": 14000,
              "feeder": {"length_ft": 275, "material": "cu", "size": "3", "conduit": "EMT", "sets": 1}}
        e = {"source": dict(SOURCE, main_amps=2000), "buses": [mcc, lp]}
        r = ol(e)
        c = check(r, "LP:")
        self.assertTrue(duty(r, "LP").startswith("11,608 A"))
        self.assertEqual(c.state, "marginal", c.detail)
        self.assertIn("14,471 A", c.detail)
        self.assertIn("7,217 A and 10,080 A", step(r, "Motors given in amps").result)
        self.assertIn("7,217 A", r.answer["motor load counted"])
        self.assertIn("10,080 A", r.answer["motor load counted"])
        self.assertNotIn("none given", r.answer["motor load counted"])
        self.assertFalse(any("runs high" in w for w in r.warnings))
        mcc["motor_load_amps"] = 960
        self.assertEqual(check(ol(e), "LP:").state, "pass")
        del mcc["motor_load_amps"]
        mcc["motors_hp"] = [200] * 7
        r = ol(e)
        self.assertTrue(duty(r, "LP").startswith("14,471 A"))
        self.assertEqual(check(r, "LP:").state, "fail")

    def test_outgoing_transformer_primary_secondary_parenthesis(self):
        e = one_bus({"length_ft": 80, "material": "cu", "size": "3/0", "conduit": "steel", "sets": 1},
                    90, description="Feeds XFMR T-4 (primary 480 V, secondary 208Y/120 V)")
        self.assertTrue(ol(e).checks)
        e["buses"][0]["description"] += ", incoming 208Y/120 V"
        refused(self, e, "another system", "208 V")

    def test_silent_sibling_does_not_erase_unsized_motors(self):
        mcc = {"name": "MCC", "phase": 3, "feeder": "close coupled", "motor_load_amps": 960}
        lp = {"name": "LP", "phase": 3, "load_amps": 20, "interrupting_rating": 10000,
              "feeder": {"length_ft": 275, "material": "cu", "size": "3", "conduit": "EMT", "sets": 1}}
        e = {"source": dict(SOURCE, main_amps=2000), "buses": [mcc, lp]}
        r = ol(e)
        self.assertTrue(duty(r, "LP").startswith("8,311 A"))
        c = check(r, "LP:")
        self.assertEqual(c.state, "marginal", c.detail)
        self.assertIn("10,231 A", c.detail)
        lp["motor_load_amps"] = 0
        self.assertIn("10,151 A", check(ol(e), "LP:").detail)
        mcc["motor_load_amps"] = 0
        self.assertTrue(duty(ol(e), "LP").startswith("4,391 A"))
        del mcc["motor_load_amps"], lp["motor_load_amps"]
        mcc["motors_hp"] = [200] * 4
        self.assertEqual(check(ol(e), "LP:").state, "fail")

    def test_terminal_rating_and_utility_basis_are_visible(self):
        e = ex1()
        e["source"].update(motor_load_amps=400, utility_fault_amps=4000, utility_primary_volts=7200)
        msb = e["buses"][0]
        del msb["children"]
        msb.update(phase=3, load_amps=800, breaker_amps=2000)
        r = ol(e)
        self.assertIn("31.3 kA", r.figure_svg)
        self.assertIn("raw high", r.figure_svg)
        self.assertIn("not checked", r.figure_svg)
        self.assertIn("1 of 2 rated", r.figure_svg)
        self.assertNotIn("every limit checked", r.figure_svg)
        self.assertIn("49.88", r.figure_svg)
        self.assertIn("86.4 MVA", r.figure_svg)
        e["source"]["terminals_rating"] = 35000
        r = ol(e)
        self.assertEqual(check(r, "T1:").state, "fail")
        self.assertIn("35,948 A", check(r, "T1:").name)
        self.assertNotIn("raw high", r.figure_svg)
        e["source"]["terminals_rating"] = 42000
        r = ol(e)
        self.assertEqual(check(r, "T1:").state, "marginal")
        self.assertIn("43,384 A", check(r, "T1:").detail)
        e["source"]["utility_primary_volts"] = 12470
        self.assertIn("utility 86.39 MVA", ol(e).figure_svg)

    def test_incoming_voltage_after_outgoing_equipment_is_still_checked(self):
        for desc in ("Serves offices; incoming 208Y/120 V", "Feeds XFMR T-3; this panel is supplied at 208Y/120 V",
                     "Feeds XFMR T-3. 208Y/120 V panel", "Feeds XFMR T-3 incoming 208Y/120 V",
                     "Serves offices supplied at 208Y/120 V"):
            with self.subTest(description=desc):
                e = one_bus({"length_ft": 80, "material": "cu", "size": "3/0", "conduit": "steel", "sets": 1},
                            90, description=desc)
                refused(self, e, "another system", "208 V")


class Chicago(unittest.TestCase):
    """The City of Chicago's amendments (Municipal Code 14E), on a Chicago run and the same input off it."""

    def test_wiring_methods_in_chicago(self):
        # DP-3 and LP-3A are in PVC: Chicago limits it (352.10 as amended). One warning and one answer line naming
        #   both; no verdict moves. ENT is not adopted in Chicago: refused. Off Chicago, neither.
        r = self.chi(EXAMPLE)
        self.assertIn("DP-3, LP-3A: PVC", r.answer["Chicago wiring method, PVC"])
        self.assertEqual(sum("Chicago limits it" in w for w in r.warnings), 1)
        self.assertEqual(check(r, "LP-3A drop").state, check(ol(EXAMPLE), "LP-3A drop").state)
        self.assertNotIn("Chicago wiring method, PVC", ol(EXAMPLE).answer)
        e = ex1()
        board(e, "DP-4")["feeder"]["conduit"] = "ENT"
        with self.assertRaises(ValueError) as cm:
            self.chi(e)
        self.assertIn("Chicago does not allow it", str(cm.exception))
        self.assertTrue(ol(e).answer)

    def chi(self, e):
        return ohmni_calc.run("one-line-study", dict(e, jurisdiction="chicago"))

    def test_the_feeder_drop_is_code_at_3_percent(self):
        # The example: DP-3's feeders drop 3.08 percent from the source (hand case 1). Off Chicago that is MARGINAL,
        #   over 3 up to 5. In Chicago 3 percent on a feeder is code (215.2(A)(1)(b) as amended): FAIL.
        off = check(ol(EXAMPLE), "DP-3 drop")
        self.assertEqual(off.state, "marginal")
        r = self.chi(EXAMPLE)
        on = check(r, "DP-3 drop")
        self.assertEqual(on.state, "fail")
        self.assertIn("215.2(A)(1)(b) as amended by Chicago", on.detail)
        # DP-1 at 0.78 percent passes either way, and the Chicago words say the limit.
        self.assertEqual(check(r, "DP-1 drop").state, "pass")
        self.assertIn("Chicago's code limit for a feeder", check(r, "DP-1 drop").detail)
        self.assertIn("chicago_voltage_drop", r.tables_used)
        self.assertIn("3 percent on the feeders is code", r.answer["drop limits"])
        self.assertNotIn("drop limits", ol(EXAMPLE).answer)
        self.assertFalse(any("Chicago" in str(v) for v in ol(EXAMPLE).answer.values()))

    def test_busway_and_plans_sentences(self):
        # A 2,000 A main is 400 A or more: the plans sentence (215.5 as amended). MSB fed by busway: the busway
        #   sentence (368.12(F), added by Chicago). Neither appears off Chicago.
        e = ex1()
        board(e, "MSB")["feeder"] = "busway"
        r = self.chi(e)
        self.assertTrue(any("Busway where a sprinkler would wet it" in w for w in r.warnings))
        self.assertTrue(any("plans before a permit" in w and "2,000 A" in w for w in r.warnings))
        off = ol(e)
        self.assertFalse(any("sprinkler" in w or "plans before a permit" in w for w in off.warnings))
        # A main under 400 A gets no plans sentence.
        small = {"source": dict(ASTRA_SRC, main_amps=225, transformer_kva=150),
                 "buses": [astra_p(load_amps=40)]}
        self.assertFalse(any("plans before a permit" in w for w in self.chi(small).warnings))

    def test_the_fault_figures_do_not_change(self):
        a, b = ol(EXAMPLE), self.chi(EXAMPLE)
        for name in ("MSB", "DP-2", "LP-3A"):
            self.assertEqual(duty(a, name), duty(b, name))

    @staticmethod
    def src(e, **kw):
        e = copy.deepcopy(e)
        e["source"].update(kw)
        return e

    def test_the_example_s_2000_amp_main_asks_whether_it_is_the_service(self):
        # T1's 2,000 A main is over 1,200 A. Nothing says it is the service; it is within 3,000 A for one service
        #   disconnect either way, so nothing moves: the question and the special service words, "if this main is
        #   the service". Off Chicago, none of it.
        r = self.chi(EXAMPLE)
        self.assertTrue(r.answer["Chicago service size"].startswith("not checked: Is this main"))
        self.assertTrue(r.answer["Chicago special service"].startswith("If this 2,000 A main is the service"))
        self.assertFalse(any(c.name.startswith("Chicago") for c in r.checks))
        self.assertNotIn("main (", r.answer["boards marginal, engineer to confirm"])
        self.assertNotIn("main (", r.answer["boards with a problem"])
        self.assertNotIn("Chicago special service", ol(EXAMPLE).answer)

    def test_a_main_over_3000_amps(self):
        # 3,000 kVA at 480 V is 3,608.4 A full-load: a 3,500 A main is 0.97 times it. Over Chicago's 3,000 A for one
        #   service disconnect (408.11(J)).
        e = self.src(EXAMPLE, transformer_kva=3000, main_amps=3500)
        # Not said whether it is the service: MARGINAL, the main listed first among the marginal with the question.
        r = self.chi(e)
        self.assertEqual(check(r, "Chicago service size").state, "marginal")
        self.assertTrue(r.answer["boards marginal, engineer to confirm"].startswith("main (Chicago: Is this main"))
        # The service disconnect: FAIL, the main named among the boards with a problem.
        f = self.chi(self.src(e, chicago_main_is="service disconnect"))
        self.assertEqual(check(f, "Chicago service size").state, "fail")
        self.assertTrue(f.answer["boards with a problem"].startswith(
            "main (3,500 A is over the 3,000 A Chicago allows for one service disconnect)"))
        self.assertIn("stamps them with the available fault current", f.answer["Chicago special service"])
        # Below the service, on a transformer the building owns: no check, no special service.
        b = self.chi(self.src(e, chicago_main_is="below the service"))
        self.assertFalse(any(c.name.startswith("Chicago") for c in b.checks))
        self.assertNotIn("Chicago special service", b.answer)
        # Off Chicago: nothing, and the answer is refused there.
        self.assertFalse(any(c.name.startswith("Chicago") for c in ol(e).checks))
        refused(self, self.src(e, chicago_main_is="service disconnect"), "only counts on a City of Chicago run")
        for name in ("MSB", "DP-2", "LP-3A"):
            self.assertEqual(duty(f, name), duty(ol(e), name))

    def test_a_main_of_1200_or_less_asks_nothing(self):
        small = {"source": dict(ASTRA_SRC, main_amps=600), "buses": [astra_p(load_amps=40)]}
        r = self.chi(small)
        self.assertNotIn("Chicago service size", r.answer)
        self.assertNotIn("Chicago special service", r.answer)
        self.assertFalse(any(c.name.startswith("Chicago") for c in r.checks))

if __name__ == "__main__":
    unittest.main()
