"""The one insulation reader (ohmni_calc/insulation.py), table check round two, 2026-11-20.

Every entry, in every form a person types, reads as its plain name; a contradictory or leftover-token name is refused;
and a cable named with a wire type is never read more loosely than the cable alone, in every calculator that takes an
insulation word."""
import itertools
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import ohmni_calc  # noqa: E402
from ohmni_calc import insulation as I  # noqa: E402

SINGLES = sorted(set(I.TYPES.values()) - {"RHH"}) + ["NM-B", "UF", "UF-B", "NM", "NMC", "bare"]
DUALS = [sorted(d) for d in I.DUALS]


def forms(name: str):
    """The ways a person writes one name: case, dash or not, a space for the dash, a word of filler around it."""
    base = {name, name.lower(), name.replace("-", ""), name.replace("-", " "), name.lower().replace("-", "")}
    out = set(base)
    for b in base:
        out |= {f"{b} copper", f"stranded {b}", f"type {b}", f" {b} "}
    return sorted(out)


class Spellings(unittest.TestCase):
    def test_every_single_entry_in_every_form(self):
        for name in SINGLES:
            plain = I.resolve(name)
            for f in forms(name):
                got = I.resolve(f)
                self.assertEqual((got.name, got.members, got.cable, got.bare),
                                 (plain.name, plain.members, plain.cable, plain.bare), f)

    def test_every_dual_in_every_order_and_separator(self):
        for members in DUALS:
            plain = I.resolve("/".join(members))
            for order in itertools.permutations(members):
                for sep in ("/", " / ", " ", ", ", "-", "\\\\"):
                    for spell in (lambda m: m, lambda m: m.lower(), lambda m: m.replace("-", "")):
                        said = sep.join(spell(m) for m in order)
                        got = I.resolve(said)
                        self.assertEqual((got.name, got.members), (plain.name, plain.members), said)

    def test_romex_is_nm_b_and_nmc_is_its_own_cable(self):
        for said in ("Romex", "romex", "nm-b", "NM B", "NMB", "nm b cable"):
            self.assertEqual(I.resolve(said).cable, "NM-B", said)
        # Round three: NMC is not NM-B. 334.10(B) lets NMC run damp, where 334.12(B)(4) bars NM-B.
        for said in ("NMC", "nmc", "Type NMC", "NMC cable"):
            self.assertEqual(I.resolve(said).cable, "NMC", said)
        self.assertEqual(I.resolve("NM").cable, "NM")     # plain NM: could be old 60 C cable, kept apart

    def test_contradictions_and_leftovers_are_refused(self):
        types = sorted(set(I.TYPES.values()))
        for a, b in itertools.combinations(types, 2):
            if frozenset((a, b)) in I.DUALS:
                continue
            with self.assertRaises(ValueError, msg=f"{a}/{b}"):
                I.resolve(f"{a}/{b}")
        for bad in ("NM-B/UF", "UF/NM", "bare THHN", "bare/NM-B", "THHNX", "THHN X", "XTHHN", "THHN 3", "MTW",
                    "THHN or XHHW-2", "cable", "THHN cable", "SIS", "NMS", "N/A", "None", "unknown", "compact THHN"):
            with self.assertRaises(ValueError, msg=bad):
                I.resolve(bad)

    def test_a_cable_with_a_wire_type_is_the_cable(self):
        for cable in ("NM-B", "UF", "UF-B", "NM", "NMC"):
            for t in sorted(set(I.TYPES.values())):
                for said in (f"{cable}/{t}", f"{t}/{cable}", f"{cable} {t}"):
                    got = I.resolve(said)
                    self.assertEqual((got.cable, got.members), (cable, (cable,)), said)
                    self.assertIn(t, got.dropped, said)


def _derate(ins, **kw):
    job = {"material": "cu", "size": "12", "insulation": ins, "ambient_c": 40, "ccc": 2, "load_amps": 20,
           "continuous": False, "device_amps": 20, "rooftop_in_sun": False, "wet_location": False,
           "damp_location": False, "multi_outlet_receptacle_circuit": True}
    job.update(kw)
    try:
        r = ohmni_calc.run("wire-derating", job)
    except ValueError as exc:
        return ("refused", str(exc).replace(repr(ins), "<insulation>"))
    return (r.answer.get("the load"), r.answer["derated"], r.answer["terminal limit"])


class NMC(unittest.TestCase):
    def test_astra_round_three_nmc_damp_is_allowed(self):
        # #12 NMC, 30 C, 15 A on 15 A, damp. 334.10(B)(1) permits NMC damp: 30 x 1.000 = 30 A, held to 60 C 20 A.
        # Carries it. Before: read as NM-B and FAILED "not allowed in a damp location".
        got = _derate("NMC", ambient_c=30, load_amps=15, device_amps=15, damp_location=True)
        self.assertEqual(got, ("carries it on a 15 A device", "30 x 1.000 x 1.00 = 30.0 A", "20 A at 60C"))
        # NM-B the same way still fails damp (334.12(B)(4)).
        self.assertTrue(_derate("NM-B", ambient_c=30, load_amps=15, device_amps=15,
                                damp_location=True)[0].startswith("not allowed in a damp location"))
        # Wet is not one of NMC's uses: refused by name, citing 334.10(B)(1).
        got = _derate("NMC", wet_location=True, nec_edition=2017)
        self.assertEqual(got[0], "refused")
        self.assertIn("334.10(B)(1)", got[1])
        # NEC 2023 334.10(B)(1) permits NMC in wet locations (printed 70-225): 30 x 0.913 = 27.4 A at 40 C, held
        # to the 60 C 20 A of 334.80, carries 20 A on 20 A (hand2023 case 5).
        self.assertEqual(_derate("NMC", wet_location=True),
                         ("carries it on a 20 A device", "30 x 0.913 x 1.00 = 27.4 A", "20 A at 60C"))
        # Held to 60 C like the rest of Article 334 (334.80): at 40 C, 30 x 0.913 = 27.4 A derated, 20 A at 60 C.
        self.assertEqual(_derate("NMC", load_amps=16, device_amps=20)[1:], ("30 x 0.913 x 1.00 = 27.4 A", "20 A at 60C"))

    def test_nmc_in_chicago_is_refused_by_name(self):
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", {"material": "cu", "size": "12", "insulation": "NMC", "ambient_c": 30,
                                             "ccc": 2, "load_amps": 15, "continuous": False, "device_amps": 15,
                                             "rooftop_in_sun": "no", "wet_location": "no",
                                             "jurisdiction": "chicago"})
        self.assertIn("NMC", str(cm.exception))


class NeverLooserInEveryCalculator(unittest.TestCase):
    def test_astra_blocks_1_and_2(self):
        # BLOCKS 1: "UF-B/THHN" derated from 90 C and carried 20 A. It is UF-B: 20 x 0.816 = 16.3 A, does not carry it.
        got = _derate("UF-B/THHN")
        self.assertEqual(got, _derate("UF-B"))
        self.assertEqual(got[1], "20 x 0.816 x 1.00 = 16.3 A")
        self.assertTrue(got[0].startswith("does not carry it"))
        # BLOCKS 2: "NM-B/THWN-2" in a wet location carried it. NM is not permitted wet: refused like NM-B alone.
        got = _derate("NM-B/THWN-2", wet_location=True)
        self.assertEqual(got[0], "refused")
        self.assertIn("NM cable is not permitted in a wet location", got[1])
        self.assertEqual(got, _derate("NM-B", wet_location=True))
        # and damp: FAIL, like NM-B alone
        self.assertEqual(_derate("NM-B/THWN-2", damp_location=True), _derate("NM-B", damp_location=True))
        self.assertTrue(_derate("NM-B/THWN-2", damp_location=True)[0].startswith("not allowed in a damp location"))

    def test_wire_derating_every_cable_and_type(self):
        for cable in ("NM-B", "UF", "UF-B", "NM", "NMC"):
            for t in sorted(set(I.TYPES.values())):
                for wet in (False, True):
                    for said in (f"{cable}/{t}", f"{t}/{cable}"):
                        self.assertEqual(_derate(said, wet_location=wet), _derate(cable, wet_location=wet),
                                         (said, wet))

    def test_the_fill_and_pull_calculators_read_a_cable_as_a_cable(self):
        # conduit-fill: a cable has no Table 5 diameter, so with no od_in it is refused, the same as the cable alone.
        for said in ("UF-B/THHN", "NM-B/THWN-2", "THHN/UF"):
            for ins in (said, said.split("/")[0] if said.split("/")[0] in ("UF-B", "NM-B") else "UF"):
                with self.assertRaises(ValueError, msg=ins):
                    ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1",
                                                    "conductors": [{"size": "12", "count": 3, "insulation": ins}]})
        # With od_in both read the same diameter, so the same fill.
        a = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1", "conductors": [
            {"size": "12", "count": 3, "insulation": "UF-B/THHN", "od_in": 0.4}]})
        b = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1", "conductors": [
            {"size": "12", "count": 3, "insulation": "UF-B", "od_in": 0.4}]})
        self.assertEqual(a.answer["fill"], b.answer["fill"])
        # trapeze-weight: no weight table for a cable, with or without the wire type.
        from ohmni_calc.calc_trapeze_weight import _insulation_name
        for ins in ("UF-B", "UF-B/THHN", "NM-B/THWN-2"):
            with self.assertRaises(ValueError, msg=ins):
                _insulation_name(ins, "row 1")
        # pulling-tension: a cable is not in the wire tables, so it needs its own outside diameter either way.
        from ohmni_calc.calc_pulling_tension import _ins_kind
        for ins in ("UF-B", "UF-B/THHN", "NM-B/THWN-2"):
            self.assertFalse(_ins_kind(ins, 1)[1], ins)
        self.assertTrue(_ins_kind("THHN/THWN-2", 1)[1])
        with self.assertRaises(ValueError):
            _ins_kind("THHN/XHHW-2", 1)


if __name__ == "__main__":
    unittest.main()
