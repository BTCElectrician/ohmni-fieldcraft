"""Table check round five, 2026-11-20: a possible cable is a cable everywhere; a generic raceway word never borrows
one article's verdict; each check stands on its own facts; a recommended size prints the column it was read at."""
import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import ohmni_calc  # noqa: E402
from ohmni_calc import core, insulation as I  # noqa: E402

TOWNS = {"NM": ("Wood Dale", "Willowbrook", "Hinsdale"), "UF": ("Lisle", "Villa Park", "Darien")}


def run_or_none(calc, job):
    try:
        return ohmni_calc.run(calc, job)
    except ValueError:
        return None


def clean(r):
    return r is not None and all(c.state == "pass" for c in r.checks)


def fill(ins, where):
    return run_or_none("conduit-fill", {"conduit_type": "EMT", "trade_size": "1", "jurisdiction": where,
                                        "conductors": [{"size": "12", "count": 2, "insulation": ins, "od_in": 0.3}]})


def pull(ins, where):
    return run_or_none("pulling-tension", {
        "conductors": [{"size": "12", "count": 2, "material": "copper", "insulation": ins, "cable_od_in": 0.3}],
        "conduit_type": "EMT", "trade_size": "1", "attachment": "eye", "friction": 0.5, "jurisdiction": where,
        "segments": [{"type": "straight", "length_ft": 20}]})


def derate(ins, where):
    return run_or_none("wire-derating", {"material": "cu", "size": "12", "insulation": ins, "ambient_c": 30, "ccc": 2,
                                         "load_amps": 15, "continuous": False, "device_amps": 15, "jurisdiction": where,
                                         "rooftop_in_sun": "no", "wet_location": "no", "damp_location": "no"})


def trapeze(ins, where):
    ex = copy.deepcopy(core.REGISTRY["trapeze-weight"]["example"])
    ex["raceways"][3]["conductors"] = [{"size": "12", "count": 2, "material": "cu", "insulation": ins}]
    ex["jurisdiction"] = where
    return run_or_none("trapeze-weight", ex)


class PossibleCableIsACable(unittest.TestCase):
    def test_astra_wood_dale_nmc_or_thwn2_is_marginal_naming_it(self):
        r = fill("NMC or THWN-2", "Wood Dale")
        c = [c for c in r.checks if c.name == "Wiring method in Wood Dale" and c.state != "pass"]
        self.assertEqual([x.state for x in c], ["marginal"])
        self.assertTrue(c[0].detail.startswith("MARGINAL. Which is it on row 1 of the conductors: NMC or THWN-2?"))
        self.assertIn("If it is THWN-2: nothing in Wood Dale's wiring methods restricts it.", c[0].detail)

    def test_astra_chicago_nm_b_thwn2_in_fill_and_pull(self):
        for r in (fill("NM-B/THWN-2", "chicago"), pull("NM-B/THWN-2", "chicago")):
            self.assertEqual([c.state for c in r.checks if c.name == "Wiring method in Chicago"], ["fail"])

    def test_never_clean_where_the_cable_alone_is_not(self):
        calcs = (fill, pull, derate, trapeze)
        for cable, kind in I.CABLE_KIND.items():
            for where in TOWNS[kind] + ("chicago",):
                spellings = [f"{cable}/THWN-2", f"THHN/{cable}", f"{cable} XHHW-2", f"{cable} or THHN",
                             f"THWN-2 or {cable}"]
                for calc in calcs:
                    alone = calc(cable, where)
                    if clean(alone):
                        continue
                    for said in spellings:
                        self.assertFalse(clean(calc(said, where)), (calc.__name__, said, where))


class GenericWords(unittest.TestCase):
    def runs(self, calc, word, town):
        e = copy.deepcopy(core.REGISTRY[calc]["example"])
        if calc == "fault-current":
            for sg in e["segments"]:
                sg["conduit"] = word
        else:
            def walk(bs):
                for b in bs:
                    if isinstance(b.get("feeder"), dict) and "conduit" in b["feeder"]:
                        b["feeder"]["conduit"] = word
                    walk(b.get("children", []))
            walk(e["buses"])
        e["jurisdiction"] = town
        r = ohmni_calc.run(calc, e)
        return [c for c in r.checks if c.name.startswith("Wiring method")]

    def test_astra_rigid_nonmetallic_in_fault_and_one_line(self):
        for calc in ("fault-current", "one-line-study"):
            # Glendale Heights deletes 353 and 355 (HDPE, RTRC) and limits PVC: not alike, so MARGINAL, asking.
            got = self.runs(calc, "rigid nonmetallic", "Glendale Heights")
            self.assertTrue(got and all(c.state == "marginal" for c in got), calc)
            self.assertTrue(got[0].detail.startswith("MARGINAL. Which raceway is it"), calc)
            # Wood Dale allows PVC, HDPE and RTRC as the NEC has them: clean.
            got = self.runs(calc, "rigid nonmetallic", "Wood Dale")
            self.assertTrue(got and all(c.state == "pass" for c in got), calc)
            # RTRC said is its own verdict: Glendale Heights deletes it.
            got = self.runs(calc, "RTRC", "Glendale Heights")
            self.assertTrue(got and all(c.state == "fail" for c in got), calc)

    def test_pvc_is_specific_and_keeps_its_verdict(self):
        r = ohmni_calc.run("voltage-drop", dict(core.REGISTRY["voltage-drop"]["example"], conduit="PVC",
                                                jurisdiction="Itasca"))
        self.assertEqual([c.state for c in r.checks if c.name == "Wiring method in Itasca"], ["marginal"])
        self.assertFalse([c for c in r.checks if "Which raceway is it" in c.detail])

    def test_continuous_load_steel_follows_the_generic_rule(self):
        e = core.REGISTRY["continuous-load"]["example"]
        # Woodridge limits EMT (not in wet or damp locations or in earth) and allows rigid: steel is MARGINAL.
        r = ohmni_calc.run("continuous-load", dict(e, wiring_method="steel", jurisdiction="Woodridge"))
        got = [c for c in r.checks if c.name == "Wiring method in Woodridge"]
        self.assertEqual([c.state for c in got], ["marginal"])
        self.assertTrue(got[0].detail.startswith("MARGINAL. Which raceway is it"))
        r = ohmni_calc.run("continuous-load", dict(e, wiring_method="steel", jurisdiction="Wood Dale"))
        self.assertEqual([c.state for c in r.checks if c.name == "Wiring method in Wood Dale"], ["pass"])
        # Chicago: raceway covers ENT, which Chicago did not adopt: MARGINAL, asking.
        r = ohmni_calc.run("continuous-load", dict(e, wiring_method="raceway", jurisdiction="chicago"))
        self.assertEqual([c.state for c in r.checks if c.name == "Wiring method in Chicago"], ["marginal"])


class EachCheckOnItsOwnFacts(unittest.TestCase):
    def test_astra_number_1_at_120_a_on_a_100_a_device(self):
        r = ohmni_calc.run("wire-derating", {"material": "cu", "size": "1", "insulation": "THWN-2", "ambient_c": 30,
                                             "ccc": 3, "load_amps": 120, "continuous": False, "device_amps": 100,
                                             "rooftop_in_sun": "no", "wet_location": "no"})
        st = {c.name.split(":")[0]: c for c in r.checks}
        self.assertEqual(st["Condition 1"].state, "marginal")           # 110 A at 60 C, 130 A at 75 C
        self.assertTrue(st["Condition 1"].detail.startswith("MARGINAL. Read the temperature marked on the lugs"))
        self.assertEqual(st["The load fits the 100 A device"].state, "fail")   # 120 A on 100 A: certain
        self.assertTrue(r.answer["the load"].startswith("the device is too small"))
        self.assertIn("Also MARGINAL", r.answer["the load"])


class PrintedColumn(unittest.TestCase):
    def test_astra_voltage_drop_aluminum_1_0(self):
        e = dict(core.REGISTRY["voltage-drop"]["example"], amps=120, size="1", length_ft=20)
        r = ohmni_calc.run("voltage-drop", e)
        # 1/0 Al is past the #14 through #1 terminals and 120 A is over 100: read at 75 C, 120 A. Printed so.
        self.assertTrue(r.answer["smallest aluminum for the drop and the amps"].startswith("1/0 at 75C"))
        # Copper: #1 is held to 60 C with the lugs not said (110 A), so 1/0 at 75 C; with lugs marked, #1.
        self.assertTrue(r.answer["smallest copper for the drop and the amps"].startswith("1/0 at 75C"))
        self.assertIn("With the lugs marked 75 C, #1 would do", r.answer["smallest copper for the drop and the amps"])


if __name__ == "__main__":
    unittest.main()
