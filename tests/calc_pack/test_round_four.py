"""Table check round four, 2026-11-20: a cable read from an insulation name reaches every check a cable reaches; a
material word is not a method; tangent wires fit; an unsaid lug marking qualifies every check that uses the terminal
column; and the pack has one fill computation."""
import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import ohmni_calc  # noqa: E402
from ohmni_calc import core, insulation as I, methods  # noqa: E402

TYPES = ("THHN", "THWN-2", "XHHW-2", "USE-2")
# towns that delete the cable's article (local_codes): 334 for NM, NM-B, NMC; 340 for UF and UF-B
TOWNS = {"NM": ("Wood Dale", "Willowbrook", "Hinsdale"), "UF": ("Lisle", "Villa Park", "Darien")}


def outcome(calc, job, ins):
    """Every check's name and state and the whole answer, with the name as said written as the cable it resolves
    to, or the refusal: the same for a cable and that cable named with a wire type."""
    gov = I.resolve(ins).name
    try:
        r = ohmni_calc.run(calc, job)
    except ValueError as exc:
        return ("refused", str(exc).replace(repr(ins), "<ins>").replace(repr(gov), "<ins>"))
    clean = lambda t: str(t).replace(ins, gov)                         # noqa: E731
    return ([(clean(c.name), c.state) for c in r.checks], {k: clean(v) for k, v in r.answer.items()})


def derate(ins, **kw):
    job = {"material": "cu", "size": "12", "insulation": ins, "ambient_c": 30, "ccc": 2, "load_amps": 15,
           "continuous": False, "device_amps": 15, "rooftop_in_sun": "no", "wet_location": "no",
           "damp_location": "no"}
    job.update(kw)
    return outcome("wire-derating", job, ins)


class CableReachesEveryCheck(unittest.TestCase):
    def test_astra_wood_dale_nmc_thwn2(self):
        a = derate("NMC/THWN-2", jurisdiction="Wood Dale", damp_location="yes")
        b = derate("NMC", jurisdiction="Wood Dale", damp_location="yes")
        self.assertEqual(a, b)
        self.assertIn(("Wiring method in Wood Dale", "fail"), a[0])

    def test_every_cable_and_spelling_in_three_towns_and_chicago(self):
        for cable, kind in I.CABLE_KIND.items():
            for where in TOWNS[kind] + ("chicago",):
                alone = derate(cable, jurisdiction=where)
                if where != "chicago":
                    self.assertTrue(alone[0] == "refused" or any(st == "fail" and n.startswith("Wiring method")
                                                                 for n, st in alone[0]), (cable, where, alone))
                for t in TYPES:
                    for said in (f"{cable}/{t}", f"{t}/{cable}", f"{cable} {t}"):
                        self.assertEqual(derate(said, jurisdiction=where), alone, (said, where))

    def test_conduit_fill_and_pulling_hand_the_cable_to_the_town(self):
        for cable, kind in I.CABLE_KIND.items():
            town = TOWNS[kind][0]
            for said in (cable, f"{cable}/THHN"):
                job = {"conduit_type": "EMT", "trade_size": "1", "jurisdiction": town,
                       "conductors": [{"size": "12", "count": 2, "insulation": said, "od_in": 0.4}]}
                r = ohmni_calc.run("conduit-fill", job)
                states = {c.name: c.state for c in r.checks}
                self.assertEqual(states.get(f"Wiring method in {town}"), "fail", (said, town))
        self.assertEqual(I.town_facts("NMC/THWN-2"), {"method": "NMC", "resolved": "NM", "insulation": "NMC"})
        self.assertEqual(I.town_facts("USE-2"), {"insulation": "USE-2"})


class MaterialWords(unittest.TestCase):
    def test_astra_galv_nipple_and_wood_dale_plastic_are_refused(self):
        for word in ("galv", "galvanized"):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("conduit-fill", {"conduit_type": word, "trade_size": "1/2", "nipple": True,
                                                "conductors": [{"size": "12", "count": 14, "insulation": "THHN",
                                                                "compact": "no"}]})
            self.assertIn("EMT, IMC, or rigid", str(cm.exception))
        ex = dict(core.REGISTRY["voltage-drop"]["example"], jurisdiction="Wood Dale", conduit="plastic")
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("voltage-drop", ex)
        self.assertIn("ENT", str(cm.exception))

    def test_every_calculator_that_takes_a_raceway_word_refuses_material_words(self):
        words = ("galvanized", "galv", "plastic", "metal", "aluminum", "nonmetallic", "fiberglass",
                 "steel conduit", "galvanized conduit", "plastic conduit", "plastic pipe", "nonmetallic conduit")
        for w in words:
            with self.assertRaises(ValueError, msg=w):
                methods.resolve(w)
            for calc, key in (("conduit-fill", "conduit_type"), ("offset-bend", "conduit_type"),
                              ("voltage-drop", "conduit"), ("continuous-load", "wiring_method")):
                job = dict(core.REGISTRY[calc]["example"], **{key: w})
                with self.assertRaises(ValueError, msg=(calc, w)):
                    ohmni_calc.run(calc, job)

    def test_generic_column_words_stay_generic(self):
        # "steel" and "rigid nonmetallic" pick the impedance column in voltage-drop and the fault calculators; they
        # are never a fill or bend pipe and get no town method verdict. "raceway" stays continuous-load's column.
        vd = ohmni_calc.run("voltage-drop", dict(core.REGISTRY["voltage-drop"]["example"], conduit="steel"))
        self.assertTrue(vd.checks)
        ohmni_calc.run("voltage-drop", dict(core.REGISTRY["voltage-drop"]["example"], conduit="rigid nonmetallic"))
        with self.assertRaises(ValueError):
            methods.pipe_kind("steel")
        with self.assertRaises(ValueError):
            ohmni_calc.run("conduit-fill", dict(core.REGISTRY["conduit-fill"]["example"], conduit_type="steel"))
        ohmni_calc.run("continuous-load", dict(core.REGISTRY["continuous-load"]["example"], wiring_method="raceway"))
        # pairs that name the raceway still read
        for w, k in (("galvanized rigid", "RMC"), ("rigid steel", "RMC"), ("rigid PVC", "PVC"), ("PVC conduit", "PVC"),
                     ("fiberglass conduit", "RTRC"), ("aluminum conduit", "ALCONDUIT")):
            self.assertEqual(methods.resolve(w).kind, k, w)


class Tangency(unittest.TestCase):
    def test_astra_two_tangent_wires_fit_with_a_note(self):
        job = {"conduit_type": "EMT", "trade_size": "1/2", "nipple": True,
               "conductors": [{"size": "4", "count": 2, "insulation": "THHN", "compact": "yes", "od_in": 0.311}]}
        r = ohmni_calc.run("conduit-fill", job)
        # 0.311 + 0.311 = 0.622, exactly the bore: they fit, touching. 2 x 0.0760 = 0.1519 against 0.188 at 60%.
        self.assertEqual(r.answer["fits"], "yes")
        self.assertTrue(any("no clearance" in w for w in r.warnings))
        job["conductors"][0]["od_in"] = 0.312          # 0.624 is wider than 0.622: certain, FAIL
        self.assertEqual(ohmni_calc.run("conduit-fill", job).answer["fits"], "no")


class UnsaidLugs(unittest.TestCase):
    def test_astra_lp_2a_at_120_a_is_marginal_not_fail(self):
        e = copy.deepcopy(core.REGISTRY["one-line-study"]["example"])

        def find(buses, name):
            for b in buses:
                if b["name"] == name:
                    return b
                got = find(b.get("children", []), name)
                if got:
                    return got
        find(e["buses"], "LP-2A")["load_amps"] = 120
        r = ohmni_calc.run("one-line-study", e)
        lp = {c.name.split(":")[0]: c for c in r.checks if c.name.startswith("LP-2A feeder")}
        self.assertEqual(lp["LP-2A feeder ampacity"].state, "marginal")
        self.assertTrue(lp["LP-2A feeder ampacity"].detail.startswith("MARGINAL. Read the lugs"))
        self.assertEqual(lp["LP-2A feeder protected by its breaker"].state, "marginal")
        # marked 75 C: 120 A on 130 A, 92 percent, the ordinary 80 to 100 band
        find(e["buses"], "LP-2A")["terminals_marked_75c"] = True
        r = ohmni_calc.run("one-line-study", e)
        self.assertTrue(any(c.name.startswith("LP-2A feeder ampacity: 120 A on 130 A") for c in r.checks))
        # 140 A fails at 75 C too (108 percent of 130 A): FAIL stands with the lugs not said.
        find(e["buses"], "LP-2A")["load_amps"] = 140
        find(e["buses"], "LP-2A").pop("terminals_marked_75c")
        r = ohmni_calc.run("one-line-study", e)
        self.assertEqual([c.state for c in r.checks if c.name.startswith("LP-2A feeder ampacity")], ["fail"])

    def test_transformer_secondary_wire_with_lugs_not_said(self):
        ex = dict(core.REGISTRY["transformer"]["example"], secondary_device_amps=125, load_kva=30,
                  phase_loads_kva=[10, 10, 10])
        r = ohmni_calc.run("transformer", dict(ex, secondary_conductor_size="1"))      # 110 A at 60 C, 130 A at 75 C
        c = [c for c in r.checks if c.name.startswith("Secondary wire #1 Cu against your")][0]
        self.assertEqual(c.state, "marginal")
        self.assertTrue(c.detail.startswith("MARGINAL. Read the lugs"))
        r = ohmni_calc.run("transformer", dict(ex, secondary_conductor_size="2"))      # 115 A at 75 C: short either way
        self.assertEqual([c.state for c in r.checks if c.name.startswith("Secondary wire #2 Cu against your")],
                         ["fail"])


class OneFill(unittest.TestCase):
    def test_trapeze_sixteen_14_xhhw_in_3_4_rmc_is_within_fill(self):
        ex = copy.deepcopy(core.REGISTRY["trapeze-weight"]["example"])
        ex["raceways"][3] = {"type": "RMC", "trade_size": "3/4", "position_in": 18,
                             "conductors": [{"size": "14", "count": 16, "material": "cu", "insulation": "XHHW"}]}
        r = ohmni_calc.run("trapeze-weight", ex)
        self.assertFalse(any("fill limit" in w for w in r.warnings))      # 0.220 / 0.0139 = 15.83: sixteen
        ex["raceways"][3]["conductors"][0]["count"] = 17
        r = ohmni_calc.run("trapeze-weight", ex)
        self.assertTrue(any("fill limit" in w for w in r.warnings))

    def test_one_fill_computation_in_the_pack(self):
        import re
        root = pathlib.Path(ohmni_calc.__file__).parent
        hits = [p.name for p in root.glob("*.py") if re.search(r">= 0\.8 - 1e-9", p.read_text(encoding="utf-8"))]
        self.assertEqual(hits, ["tables.py"])


if __name__ == "__main__":
    unittest.main()
