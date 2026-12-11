"""Table check round seven, 2026-11-20: every verdict on a conductor given as alternatives goes through one combiner
(all clean is clean, FAIL only when every alternative fails, otherwise MARGINAL asking which); and percents at a
pass or fail line print on their true side."""
import itertools
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import ohmni_calc  # noqa: E402
from ohmni_calc.core import REGISTRY  # noqa: E402

TOWNS = ("Lombard", "Darien", "Hinsdale")       # each deletes Article 338 (SE and USE) and reaches USE wire
INS = ("THHN", "THWN-2", "XHHW-2", "USE-2", "NM-B", "NMC", "UF-B")
RANK = {"pass": 0, "marginal": 1, "fail": 2}


def run(ins, where, use="service-entrance cable"):
    texts = ins if isinstance(ins, list) else [ins]
    job = {"conduit_type": "EMT", "trade_size": "1", "jurisdiction": where,
           "conductors": [{"size": "12", "count": 2, "insulation": ins, "od_in": 0.3}]}
    if any("USE" in t for t in texts) and where != "chicago":
        job["use_insulation"] = use
    return ohmni_calc.run("conduit-fill", job)


def place_state(r, where):
    name = "Wiring method in " + ("Chicago" if where == "chicago" else where)
    got = [c.state for c in r.checks if c.name == name]
    return max(got, key=RANK.get) if got else "pass"


class Combiner(unittest.TestCase):
    def test_astra_use2_or_thwn2_in_lombard(self):
        for said in ("USE-2 or THWN-2", "THWN-2 or USE-2", ["USE-2", "THWN-2"], ["THWN-2", "USE-2"]):
            r = run(said, "Lombard")
            got = [c for c in r.checks if c.name == "Wiring method in Lombard" and c.state != "pass"]
            self.assertEqual([c.state for c in got], ["marginal"], said)
            self.assertIn("Which is it", got[0].detail, said)
            self.assertIn("If it is THWN-2: nothing in Lombard's wiring methods restricts it.", got[0].detail)
            self.assertIn("If it is USE-2: In Lombard, SE cable", got[0].detail)
        # USE-2 alone, judged as service-entrance cable, is a FAIL there; THWN-2 alone is clean
        self.assertEqual(place_state(run("USE-2", "Lombard"), "Lombard"), "fail")
        self.assertEqual(place_state(run("THWN-2", "Lombard"), "Lombard"), "pass")

    def test_combined_verdict_is_the_rule_on_the_two_single_runs(self):
        # Property: for every pair the calculator accepts, in three towns that reach USE and in Chicago, each place
        # check on the pair equals: both clean, clean; both fail, FAIL; otherwise MARGINAL.
        for where in TOWNS + ("chicago",):
            single = {i: place_state(run(i, where), where) for i in INS}
            for a, b in itertools.combinations(INS, 2):
                want = ("pass" if single[a] == single[b] == "pass" else
                        "fail" if single[a] == single[b] == "fail" else "marginal")
                for said in (f"{a} or {b}", f"{b} or {a}", [a, b], [b, a]):
                    self.assertEqual(place_state(run(said, where), where), want, (said, where, single[a], single[b]))
        # USE-2 said to be dual-rated building wire: clean alone, so clean with THHN
        self.assertEqual(place_state(run("USE-2 or THHN", "Lombard", use="dual-rated"), "Lombard"), "pass")


class Percents(unittest.TestCase):
    def test_astra_transformer_winding_at_25_05_of_25(self):
        r = ohmni_calc.run("transformer", dict(REGISTRY["transformer"]["example"], load_kva=75.15,
                                                phase_loads_kva=[25.05, 25.05, 25.05]))
        c = [c for c in r.checks if c.name.startswith("Phase loads")][0]
        self.assertEqual(c.state, "fail")
        self.assertIn("100.2%", c.detail)
        self.assertNotIn(" 100% ", c.detail)


if __name__ == "__main__":
    unittest.main()
