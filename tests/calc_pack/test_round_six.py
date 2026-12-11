"""Table check round six, 2026-11-20. The lug question survives every other failure (a property, in each terminal
column calculator); a method given as alternatives is a question; a percent never prints on a line it is not on."""
import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import ohmni_calc  # noqa: E402
from ohmni_calc import core  # noqa: E402
from ohmni_calc.core import REGISTRY, edge_pct  # noqa: E402

LUG_WORDS = ("Read the temperature marked on the lugs", "Read the lugs", "read the breaker and the gear",
             "Read the breaker and the gear")


def find(buses, name):
    for b in buses:
        if b["name"] == name:
            return b
        got = find(b.get("children", []), name)
        if got:
            return got


class LugQuestionSurvivesEverything(unittest.TestCase):
    """For each calculator: a base case MARGINAL only on unsaid lugs, then each other independent problem it can
    have, one at a time. The lug-dependent check stays MARGINAL with its question; the added problem is its own
    FAIL (or its own MARGINAL where the problem itself is a question)."""

    def assert_property(self, calc, base, lug_check, problems):
        def run(j):
            return ohmni_calc.run(calc, j)

        r = run(base)
        lug = [c for c in r.checks if c.name.startswith(lug_check)]
        self.assertEqual([c.state for c in lug], ["marginal"], (calc, "base"))
        self.assertTrue(any(w in lug[0].detail for w in LUG_WORDS), (calc, lug[0].detail))
        others = [c for c in r.checks if not c.name.startswith(lug_check) and c.state != "pass"
                  and not (c.state == "marginal" and any(w in c.detail for w in LUG_WORDS))]
        self.assertEqual(others, [], (calc, "base has another problem", others))
        for tag, change, problem, state in problems:
            j = copy.deepcopy(base)
            change(j)
            r = run(j)
            lug = [c for c in r.checks if c.name.startswith(lug_check)]
            self.assertEqual([c.state for c in lug], ["marginal"], (calc, tag))
            self.assertTrue(any(w in lug[0].detail for w in LUG_WORDS), (calc, tag))
            got = [c.state for c in r.checks if c.name.startswith(problem)]
            self.assertIn(state, got, (calc, tag, got))

    def test_wire_derating(self):
        base = {"material": "cu", "size": "1", "insulation": "THWN-2", "ambient_c": 30, "ccc": 3, "nipple": "no",
                "load_amps": 120, "continuous": False, "device_amps": 125, "rooftop_in_sun": "no",
                "wet_location": "no", "multi_outlet_receptacle_circuit": "no"}
        self.assert_property("wire-derating", base, "Condition 1", [
            ("bundling over the limit", lambda j: j.update(ccc=10), "Condition 2", "fail"),
            ("Chicago's nine-wire limit", lambda j: j.update(ccc=10, jurisdiction="chicago"),
             "No more than nine current-carrying wires", "fail"),
            ("undersized device", lambda j: j.update(device_amps=100), "The load fits", "fail"),
        ])
        # small-conductor limit: #12 at 24 A on a 25 A device (20 A at 60 C, 25 A at 75 C; #12 capped at 20 A)
        small = dict(base, size="12", load_amps=24, device_amps=25)
        r = ohmni_calc.run("wire-derating", small)
        self.assertEqual([c.state for c in r.checks if c.name.startswith("Condition 1")], ["marginal"])
        self.assertEqual([c.state for c in r.checks if c.name.startswith("The wire is protected")], ["fail"])
        # aluminum where a town asks about it: #1 Al, 90 A on a 90 A device (85 A at 60 C, 100 A at 75 C)
        al = dict(base, material="al", load_amps=90, device_amps=90)
        self.assert_property("wire-derating", al, "Condition 1", [
            ("aluminum in Lombard", lambda j: j.update(jurisdiction="Lombard"), "Aluminum in Lombard", "marginal"),
        ])
        # Astra's input: ten wires, not a nipple, in Chicago, 120 A on 125 A, #1, lugs not said
        r = ohmni_calc.run("wire-derating", dict(base, ccc=10, jurisdiction="chicago"))
        self.assertEqual([c.state for c in r.checks if c.name.startswith("Condition 1")], ["marginal"])

    def test_voltage_drop(self):
        base = dict(REGISTRY["voltage-drop"]["example"], amps=120, size="1", length_ft=20)
        self.assert_property("voltage-drop", base, "#1 Cu carries", [
            ("drop over the target", lambda j: j.update(length_ft=600), "4.32% drop", "fail"),
            ("Chicago's drop limit", lambda j: j.update(length_ft=900, jurisdiction="chicago"),
             "Chicago voltage drop limit", "fail"),
            ("a town wiring method", lambda j: j.update(jurisdiction="Wood Dale", conduit="ENT"),
             "Wiring method in Wood Dale", "fail"),
        ])

    def test_transformer(self):
        base = dict(REGISTRY["transformer"]["example"], secondary_device_amps=125, load_kva=30,
                    phase_loads_kva=[10, 10, 10], secondary_conductor_size="1")
        self.assert_property("transformer", base, "Secondary wire #1 Cu against your", [
            ("primary device too big", lambda j: j.update(primary_device_amps=400), "Primary device 400 A", "fail"),
            ("load over the transformer", lambda j: j.update(load_kva=90, phase_loads_kva=[30, 30, 30]),
             "Phase loads", "fail"),
        ])
        al = dict(base, material="al", secondary_device_amps=100)
        self.assert_property("transformer", al, "Secondary wire #1 Al against your", [
            ("aluminum banned", lambda j: j.update(jurisdiction="Lombard"), "Aluminum in Lombard", "fail"),
        ])

    def test_motor_circuit(self):
        base = dict(REGISTRY["motor-circuit"]["example"], hp=75, nameplate_fla=92, conductor_size="1")
        base.pop("design_letter")
        base.pop("terminals_marked_75c")
        self.assert_property("motor-circuit", base, "#1 Cu carries", [
            ("breaker too big", lambda j: j.update(breaker_amps=800), "800 A inverse-time breaker", "fail"),
        ])
        al = dict(REGISTRY["motor-circuit"]["example"], conductor_size="6", material="al")
        al.pop("design_letter")
        al.pop("terminals_marked_75c")
        self.assert_property("motor-circuit", al, "#6 Al carries", [
            ("aluminum banned", lambda j: j.update(jurisdiction="Lombard"), "Aluminum in Lombard", "fail"),
        ])

    def test_one_line_study(self):
        e = copy.deepcopy(REGISTRY["one-line-study"]["example"])
        find(e["buses"], "LP-2A")["load_amps"] = 120
        r = ohmni_calc.run("one-line-study", e)
        # the example already carries real failures (DP-2's fault duty, LP-3A's drop); LP-2A's two lug checks
        # stay MARGINAL beside them
        self.assertIn("fail", [c.state for c in r.checks])
        for name in ("LP-2A feeder ampacity", "LP-2A feeder protected"):
            got = [c for c in r.checks if c.name.startswith(name)]
            self.assertEqual([c.state for c in got], ["marginal"], name)
            self.assertTrue(got[0].detail.startswith("MARGINAL. Read the lugs"), name)
        # and with a town wiring-method failure on that feeder
        find(e["buses"], "LP-2A")["feeder"]["conduit"] = "ENT"
        e["jurisdiction"] = "Wood Dale"
        r = ohmni_calc.run("one-line-study", e)
        self.assertIn("fail", [c.state for c in r.checks if c.name == "Wiring method in Wood Dale"])
        for name in ("LP-2A feeder ampacity", "LP-2A feeder protected"):
            self.assertEqual([c.state for c in r.checks if c.name.startswith(name)], ["marginal"], name)

    def test_continuous_load_has_no_lug_dependent_check(self):
        # continuous-load checks the device against the load; the wire it names is a recommendation, worked at
        # 60 C with the smaller 75 C wire named. So no check of it can turn on the lugs.
        r = ohmni_calc.run("continuous-load", dict(REGISTRY["continuous-load"]["example"], circuit_amps=125,
                                                   count=None, amps_each=None, continuous_amps=88,
                                                   feeds="one load"))
        self.assertFalse([c for c in r.checks if any(w in c.detail for w in LUG_WORDS)])


class MethodAlternatives(unittest.TestCase):
    def test_astra_chicago_alternatives_are_refused_by_name_not_failed(self):
        for calc, key in (("voltage-drop", "conduit"), ("continuous-load", "wiring_method"),
                          ("conduit-fill", "conduit_type"), ("offset-bend", "conduit_type"),
                          ("parallel-rack", "conduit_type")):
            for said in ("NM-B or THWN-2", "THWN-2 or NM-B", ["NM-B", "THWN-2"], "EMT or PVC 40"):
                for where in ("chicago", "Wood Dale", None):
                    job = dict(REGISTRY[calc]["example"], **{key: said})
                    if where:
                        job["jurisdiction"] = where
                    with self.assertRaises(ValueError, msg=(calc, said, where)) as cm:
                        ohmni_calc.run(calc, job)
                    self.assertIn("names more than one wiring method", str(cm.exception), (calc, said, where))

    def test_fault_and_pulling_and_trapeze_refuse_method_alternatives(self):
        fc = copy.deepcopy(REGISTRY["fault-current"]["example"])
        fc["segments"][0]["conduit"] = "EMT or PVC"
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("fault-current", fc)
        self.assertIn("names more than one wiring method", str(cm.exception))
        pt = dict(REGISTRY["pulling-tension"]["example"], conduit_type="EMT or rigid")
        with self.assertRaises(ValueError):
            ohmni_calc.run("pulling-tension", pt)
        tw = copy.deepcopy(REGISTRY["trapeze-weight"]["example"])
        tw["raceways"][0]["type"] = "EMT or rigid"
        with self.assertRaises(ValueError):
            ohmni_calc.run("trapeze-weight", tw)

    def test_insulation_alternatives_judge_every_one(self):
        def fill(ins, where):
            r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1", "jurisdiction": where,
                                                "conductors": [{"size": "12", "count": 2, "insulation": ins,
                                                                "od_in": 0.3}]})
            return [c for c in r.checks if c.name.startswith("Wiring method") and c.state != "pass"]
        for where in ("Wood Dale", "chicago"):
            for said in ("NMC or THWN-2", "THWN-2 or NMC", ["THWN-2", "NMC"]):
                got = fill(said, where)
                self.assertEqual([c.state for c in got], ["marginal"], (said, where))
                self.assertIn("Which is it", got[0].detail)
            # every alternative fails: FAIL
            got = fill("NM-B or NMC", where)
            self.assertEqual([c.state for c in got], ["fail"], where)
            # every alternative clean: clean
            self.assertEqual(fill("THHN or THWN-2", where), [], where)
        # NM-B or UF in Wood Dale: NM fails, UF is allowed there: MARGINAL naming both
        got = fill(["NM-B", "UF"], "Wood Dale")
        self.assertEqual([c.state for c in got], ["marginal"])
        self.assertIn("If it is NM-B: In Wood Dale, NM cable", got[0].detail)
        self.assertIn("If it is UF: nothing in Wood Dale's wiring methods restricts it.", got[0].detail)


class PercentAtTheLine(unittest.TestCase):
    def test_astra_load_study_762_6_of_760(self):
        r = ohmni_calc.run("load-study", dict(REGISTRY["load-study"]["example"], rating_amps=800, new_load_amps=150))
        self.assertEqual(r.answer["total against the limit"], "762.6 A against the 760 A conductor ampacity (100.3%)")

    def test_edge_pct_never_lands_on_a_line_it_is_not_on(self):
        self.assertEqual(edge_pct(100.34), "100.3")
        self.assertEqual(edge_pct(100.04), "100.04")
        self.assertEqual(edge_pct(99.96), "99.96")
        self.assertEqual(edge_pct(100.0), "100")
        self.assertEqual(edge_pct(72.4), "72")
        self.assertEqual(edge_pct(3.004, (3.0,), 2), "3.004")
        self.assertEqual(edge_pct(40.04, (40.0,), 1), "40.04")


if __name__ == "__main__":
    unittest.main()
