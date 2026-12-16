"""DuPage County jurisdictions through the one front door, local_codes.

The town rules are data in ohmni_calc/local_codes.py, keyed from the DuPage research of 2026-11-20 (FINDINGS.md).
These tests hold the behavior, not the wording of any one town's code, except where a worked case names it.
"""
from __future__ import annotations

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import ohmni_calc  # noqa: E402
from ohmni_calc import chicago, local_codes  # noqa: E402
from ohmni_calc.core import REGISTRY  # noqa: E402


def example(name):
    return copy.deepcopy(REGISTRY[name]["example"])


def run(name, **kw):
    d = example(name)
    d.update(kw)
    return ohmni_calc.run(name, d)


def checks(r, town):
    return {c.name: c for c in r.checks if c.name.endswith(" in " + town)}


def all_checks(r, town):
    return [c for c in r.checks if c.name.endswith(" in " + town)]


def to_aluminum(o):
    if isinstance(o, dict):
        return {k: ("al" if k in ("material", "secondary_material") else to_aluminum(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [to_aluminum(v) for v in o]
    return o


class Names(unittest.TestCase):
    def test_plain_names_any_case_with_or_without_village_of(self):
        for said in ("Lisle", "LISLE", "village of lisle", "Village of Lisle", "Lisle, IL", "  lisle  "):
            self.assertEqual(local_codes.read(said), "lisle", said)
        self.assertEqual(local_codes.read("City of Naperville"), "naperville")
        self.assertEqual(local_codes.read("Unincorporated DuPage"), "unincorporated dupage")
        self.assertEqual(local_codes.read("unincorporated du page county"), "unincorporated dupage")
        self.assertEqual(local_codes.read("Oakbrook Terrace"), "oakbrook terrace")
        self.assertEqual(local_codes.read("Oak Brook"), "oak brook")

    def test_chicago_and_plain_nec_read_as_before(self):
        self.assertEqual(local_codes.read("chicago"), "chicago")
        self.assertEqual(local_codes.read("City of Chicago"), "chicago")
        self.assertIsNone(local_codes.read(None))
        self.assertIsNone(local_codes.read("2017"))
        self.assertEqual(local_codes.read("West Chicago"), "west chicago")

    def test_unknown_name_refused_with_the_list_never_a_near_match(self):
        for said in ("Napervile", "Evanston", "dupage county", "DuPage"):
            with self.assertRaises(ValueError) as cm:
                run("power", jurisdiction=said)
            text = str(cm.exception)
            self.assertIn(repr(said), text)
            self.assertIn("naperville", text)
            self.assertIn("unincorporated dupage", text)

    def test_permit_date_and_occupancy_refused_off_a_town_run(self):
        with self.assertRaises(ValueError):
            run("voltage-drop", permit_date="2027-02-01")
        with self.assertRaises(ValueError):
            run("voltage-drop", occupancy="commercial", jurisdiction="chicago")

    def test_permit_date_refused_in_a_town_with_one_code(self):
        with self.assertRaises(ValueError) as cm:
            run("voltage-drop", jurisdiction="lisle", permit_date="2027-02-01")
        self.assertIn("Lisle has no dated adoption keyed here", str(cm.exception))

    def test_bad_permit_date_and_occupancy_words_refused(self):
        with self.assertRaises(ValueError):
            run("voltage-drop", jurisdiction="unincorporated dupage", permit_date="next spring")
        with self.assertRaises(ValueError):
            run("voltage-drop", jurisdiction="lisle", occupancy="spaceship")


class Records(unittest.TestCase):
    def test_every_record_names_its_source_and_every_rule_its_section(self):
        for key, rec in local_codes.TOWNS.items():
            self.assertTrue(rec["findings"].startswith("FINDINGS section"), key)
            for c in rec["codes"]:
                self.assertIn(c["edition"], (2017, 2020, 2023), key)
                self.assertTrue(c["url"].startswith("https://"), key)
                self.assertTrue(c["adopted"], key)
            for kind, rule in (rec["methods"] or {}).items():
                self.assertIn(kind, local_codes.KIND_NAMES, (key, kind))
                self.assertIn(rule["status"], ("allowed", "limited", "not allowed", "unknown"), (key, kind))
                self.assertTrue(rule["section"], (key, kind))
            if rec["aluminum"]:
                self.assertTrue(rec["aluminum"]["section"], key)
            self.assertIn("local_" + key.replace(" ", "_"), ohmni_calc.tables.TABLES)

    def test_clarendon_hills_still_requires_manual_review(self):
        rec = local_codes.TOWNS["clarendon hills"]
        self.assertIsNone(rec["methods"])
        self.assertIsNone(rec["aluminum"])
        self.assertEqual(rec["confirmed"], "one read")
        self.assertEqual(rec["codes"][0]["edition"], 2023)

    def test_every_record_says_how_sure(self):
        one = {k for k, r in local_codes.TOWNS.items() if r["confirmed"] == "one read"}
        # Oakbrook Terrace and Hanover Park were read again against the published code on 2026-12-09.
        self.assertEqual(one, {"naperville", "west chicago", "clarendon hills"})
        for k, r in local_codes.TOWNS.items():
            self.assertIn(r["confirmed"], ("second read", "one read", "none"), k)
            self.assertTrue(r["astra"].startswith("astra_"), k)
        dupage = local_codes.TOWNS["unincorporated dupage"]["codes"]
        self.assertEqual([c["confirmed"] for c in dupage], ["second read", "second read"])
        self.assertEqual(dupage[1]["ordinance"], "DC-O-0039-26")
        self.assertEqual(dupage[1]["passed"], "2026-10-13")
        self.assertIn("dupage.legistar.com", dupage[1]["adoption_url"])
        self.assertIn("library.municode.com", dupage[0]["url"])

    def test_editions_the_outside_check_resolved(self):
        want = {"addison": 2023, "burr ridge": 2020, "clarendon hills": 2023, "carol stream": 2023,
                "hanover park": 2023, "downers grove": 2020, "warrenville": 2020, "oak brook": 2020, "winfield": 2023}
        for k, ed in want.items():
            self.assertEqual(local_codes.TOWNS[k]["codes"][0]["edition"], ed, k)
        self.assertIn("6-102(J)", local_codes.TOWNS["addison"]["codes"][0]["adopted"])
        self.assertIn("701.1", local_codes.TOWNS["burr ridge"]["codes"][0]["adopted"])
        self.assertIn("25-09-38", local_codes.TOWNS["carol stream"]["codes"][0]["adopted"])
        self.assertIn("Ord. 6124", local_codes.TOWNS["downers grove"]["codes"][0]["adopted"])
        self.assertEqual(local_codes.TOWNS["winfield"]["methods"], {})

    def test_no_em_dashes_in_the_records(self):
        import pathlib
        text = pathlib.Path(local_codes.__file__).read_text(encoding="utf-8")
        self.assertNotIn(chr(0x2014), text)
        self.assertNotIn(chr(0x2013), text)


class FrontDoor(unittest.TestCase):
    def tearDown(self):
        local_codes.end()
        chicago.set_on(False)

    def test_off_a_local_run_it_says_nothing(self):
        self.assertFalse(local_codes.on())
        self.assertEqual(local_codes.method("MC"), (None, None, ""))
        self.assertEqual(local_codes.aluminum(), ("allowed", ""))
        self.assertEqual(local_codes.not_checked(), "")

    def test_on_a_chicago_run_it_answers_from_chicago(self):
        chicago.set_on(True)
        self.assertTrue(local_codes.on())
        self.assertEqual(local_codes.name(), "Chicago")
        for word in ("MC", "NM-B", "PVC schedule 40", "EMT", "greenfield", "ocal coated rigid"):
            self.assertEqual(local_codes.method(word), chicago.method(word), word)
        self.assertEqual(local_codes.not_checked(), chicago.NOT_CHECKED)

    def test_method_statuses(self):
        local_codes.begin("lisle")
        self.assertEqual(local_codes.method("MC")[:2], ("MC", "limited"))
        self.assertEqual(local_codes.method("romex")[:2], ("NM", "not allowed"))
        self.assertEqual(local_codes.method("EMT")[:2], ("EMT", "allowed"))
        self.assertEqual(local_codes.method("SE cable")[:2], ("SE", "unknown"))
        self.assertEqual(local_codes.method("steel")[:2], (None, None))
        self.assertIn("330.10", local_codes.method("MC")[2])
        local_codes.begin("clarendon hills")
        self.assertEqual(local_codes.method("EMT")[:2], ("EMT", "unknown"))
        local_codes.begin("winfield")
        self.assertEqual(local_codes.method("MC")[:2], ("MC", "allowed"))
        local_codes.begin("burr ridge")
        self.assertEqual(local_codes.method("cable tray")[:2], ("TRAY", None))
        local_codes.begin("lombard")
        kind, status, condition = local_codes.method("UF cable")
        self.assertEqual((kind, status), ("UF", "limited"))
        self.assertIn("exterior underground", condition)
        self.assertIn("Written Permission", condition)

    def test_aluminum_statuses(self):
        local_codes.begin("darien")
        self.assertEqual(local_codes.aluminum()[0], "not allowed")
        local_codes.begin("wheaton")
        self.assertEqual(local_codes.aluminum(size="10")[0], "not allowed")
        self.assertEqual(local_codes.aluminum(size="2/0")[0], "limited")
        self.assertEqual(local_codes.aluminum()[0], "ask")            # no size: the size decides it
        local_codes.begin("glendale heights")
        self.assertEqual(local_codes.aluminum(use="egc")[0], "not allowed")
        self.assertEqual(local_codes.aluminum(use="feeder")[0], "limited")
        self.assertEqual(local_codes.aluminum()[0], "ask")            # no use: the use decides it
        local_codes.begin("oakbrook terrace")
        for use in ("egc", "gec", "feeder", "branch", "service", None):      # 158.03(R): all wire is copper
            self.assertEqual(local_codes.aluminum(use=use)[0], "not allowed", use)
        local_codes.begin("lombard")
        self.assertEqual(local_codes.aluminum(use="feeder")[0], "not allowed")
        self.assertEqual(local_codes.aluminum(use="service")[0], "ask")
        local_codes.begin("addison")
        self.assertEqual(local_codes.aluminum(use="feeder")[0], "not allowed")      # 6-804(A), no exception
        local_codes.begin("carol stream")
        self.assertEqual(local_codes.aluminum(size="4/0")[0], "not allowed")
        self.assertEqual(local_codes.aluminum(size="250")[0], "limited")
        local_codes.begin("lisle")
        self.assertEqual(local_codes.aluminum(method_word="SER")[0], "allowed")
        self.assertEqual(local_codes.aluminum(method_word="EMT")[0], "not allowed")
        local_codes.begin("bartlett")
        self.assertEqual(local_codes.aluminum()[0], "unknown")
        local_codes.begin("naperville")
        self.assertEqual(local_codes.aluminum()[0], "allowed")

    def test_minimum_size(self):
        local_codes.begin("lisle")
        self.assertEqual(local_codes.min_size()[::2], ("12", "ask"))
        self.assertEqual(local_codes.min_size("residential")[0], "14")
        local_codes.begin("villa park")
        self.assertIsNone(local_codes.min_size(volts=24)[2])
        local_codes.begin("naperville")
        self.assertIsNone(local_codes.min_size()[2])
        local_codes.begin("clarendon hills")
        self.assertEqual(local_codes.min_size()[2], "unknown")
        local_codes.begin("woodridge")
        self.assertEqual(local_codes.min_size("nonresidential")[0], "12")
        self.assertEqual(local_codes.drop_limit()["percent"], 5.0)
        local_codes.begin("lisle")
        self.assertIsNone(local_codes.drop_limit())


class WorkedCases(unittest.TestCase):
    def test_unincorporated_dupage_mc_deleted_aluminum_prohibited(self):
        # A 250 ft run of MC with aluminum in unincorporated DuPage: Article 330 is not adopted (8-600(B)(1)) and
        # conductors are copper only (310.1, 310.2(B) as amended). Both fail, and the answer leads with it.
        r = run("voltage-drop", jurisdiction="unincorporated dupage", conduit="MC", material="al")
        c = checks(r, "unincorporated DuPage County")
        self.assertEqual(c["Wiring method in unincorporated DuPage County"].state, "fail")
        self.assertIn("8-600(B)(1)", c["Wiring method in unincorporated DuPage County"].detail)
        self.assertEqual(c["Aluminum in unincorporated DuPage County"].state, "fail")
        first = next(iter(r.answer))
        self.assertEqual(first, "In unincorporated DuPage County")
        self.assertTrue(r.answer[first].startswith("FAILS"))
        self.assertIn("FAILS IN UNINCORPORATED DUPAGE COUNTY", r.figure_svg)
        self.assertTrue(r.figure_svg.startswith("<svg"))

    def test_unincorporated_dupage_names_both_codes_without_a_permit_date(self):
        r = run("voltage-drop", jurisdiction="unincorporated dupage")
        used = r.answer["code used"]
        self.assertIn("2020 NEC", used)
        self.assertIn("2023 NEC", used)
        self.assertIn("January 1, 2027", used)
        self.assertIn("2020 or the 2023", r.answer["edition"])

    def test_unincorporated_dupage_permit_date_picks_one_code(self):
        before = run("voltage-drop", jurisdiction="unincorporated dupage", permit_date="2026-12-31")
        after = run("voltage-drop", jurisdiction="unincorporated dupage", permit_date="2027-01-01")
        self.assertIn("2020 NEC", before.answer["code used"])
        self.assertNotIn("2023 NEC", before.answer["code used"])
        self.assertIn("2023 NEC", after.answer["code used"])
        self.assertNotIn("2020 NEC", after.answer["code used"])
        self.assertEqual(after.inputs["permit_date"], "2027-01-01")

    def test_naperville_nm_temporary_only_mc_allowed(self):
        # NM is temporary-only in Naperville (5-1F-4): the use is an asked fact, nm_use.
        nm = run("continuous-load", jurisdiction="naperville", wiring_method="NM")
        c = checks(nm, "Naperville")["Wiring method in Naperville"]
        self.assertEqual(c.state, "marginal")
        self.assertTrue(c.detail.startswith("MARGINAL. Is the NM cable on this circuit temporary wiring or "
                                            "permanent?"))
        perm = run("voltage-drop", jurisdiction="naperville", conduit="NM", nm_use="permanent")     # 480 V
        self.assertEqual(checks(perm, "Naperville")["Wiring method in Naperville"].state, "fail")
        # Permanent NM under 30 V can be a low-voltage lighting system (5-1F-4): a question, not a failure.
        low = run("voltage-drop", jurisdiction="naperville", conduit="NM", nm_use="permanent", system="1ph",
                  volts=24, amps=2, length_ft=20, size="12", power_factor=1)
        self.assertIn("low-voltage lighting", checks(low, "Naperville")["Wiring method in Naperville"].detail)
        self.assertEqual(checks(low, "Naperville")["Wiring method in Naperville"].state, "marginal")
        novolts = run("continuous-load", jurisdiction="naperville", wiring_method="NM", nm_use="permanent")
        self.assertTrue(checks(novolts, "Naperville")["Wiring method in Naperville"].detail.startswith(
            "MARGINAL. What voltage is this?"))
        temp = run("continuous-load", jurisdiction="naperville", wiring_method="NM", nm_use="temporary")
        tc = checks(temp, "Naperville")["Wiring method in Naperville"]
        self.assertEqual(tc.state, "pass")
        self.assertIn("Article 590", tc.detail)
        self.assertEqual(temp.inputs["nm_use"], "temporary")
        self.assertIn("read once", nm.answer["Naperville, how sure"])
        mc = run("continuous-load", jurisdiction="Naperville", wiring_method="MC")
        self.assertEqual(checks(mc, "Naperville")["Wiring method in Naperville"].state, "pass")
        self.assertNotIn("In Naperville", mc.answer)
        self.assertIn("2023 NEC", mc.answer["code used"])

    def test_lisle_mc_six_feet(self):
        # Lisle 330.10 as amended: MC in lengths of 6 ft or less, unless the AHJ approves otherwise. 5 ft passes;
        # 100 ft is MARGINAL on the approval question, not a pass and not a dead end.
        short = run("voltage-drop", jurisdiction="lisle", conduit="MC", length_ft=5)
        long_ = run("voltage-drop", jurisdiction="lisle", conduit="MC", length_ft=100)
        self.assertEqual(checks(short, "Lisle")["Wiring method in Lisle"].state, "pass")
        self.assertIn("within Lisle's 6 ft limit", checks(short, "Lisle")["Wiring method in Lisle"].detail)
        lc = checks(long_, "Lisle")["Wiring method in Lisle"]
        self.assertEqual(lc.state, "marginal")
        self.assertTrue(lc.detail.startswith("MARGINAL. Has the Authority Having Jurisdiction approved a longer run"))
        self.assertIn("100 ft, over Lisle's 6 ft", lc.detail)

    def test_lisle_limit_without_a_length_is_said_in_the_answer(self):
        r = run("conduit-fill", jurisdiction="lisle", conduit_type="PVC schedule 40")
        self.assertIn("Lisle wiring method, PVC", r.answer)
        self.assertIn("352.10", r.answer["Lisle wiring method, PVC"])
        self.assertFalse([c for c in all_checks(r, "Lisle") if c.state == "fail"])

    def test_darien_emt_not_for_services_and_flex_six_feet(self):
        e = example("fault-current")
        for sg in e["segments"]:
            sg["conduit"] = "EMT"
        r = ohmni_calc.run("fault-current", dict(e, jurisdiction="darien"))
        self.assertIn("not for electrical services", r.answer["Darien wiring method, EMT"])
        self.assertIn("EMT is not used for electrical services", r.answer["Darien services"])
        flex = run("voltage-drop", jurisdiction="darien", conduit="flex", length_ft=20)
        fc = checks(flex, "Darien")["Wiring method in Darien"]
        self.assertEqual(fc.state, "fail")
        self.assertIn("over the 6 ft limit", fc.detail)
        ok = run("voltage-drop", jurisdiction="darien", conduit="flex", length_ft=6)
        self.assertEqual(checks(ok, "Darien")["Wiring method in Darien"].state, "pass")

    def test_darien_cable_methods_fail_on_the_metal_conduit_rule(self):
        r = run("voltage-drop", jurisdiction="darien", conduit="cable tray", circuit_kind="power")
        self.assertEqual(checks(r, "Darien")["Wiring method in Darien"].state, "fail")
        self.assertIn("4-1-6-2(F)", checks(r, "Darien")["Wiring method in Darien"].detail)

    def test_addison_metal_raceway_six_foot_flex_copper(self):
        # Addison 6-805: FMC, LFMC, LFNC, MC and AC 6 ft at most; 6-804: copper. 40 ft of MC in aluminum fails twice.
        r = run("voltage-drop", jurisdiction="addison", conduit="MC", length_ft=40, material="al")
        c = checks(r, "Addison")
        self.assertEqual(c["Wiring method in Addison"].state, "fail")
        self.assertIn("40 ft, over the 6 ft limit", c["Wiring method in Addison"].detail)
        self.assertEqual(c["Aluminum in Addison"].state, "fail")     # 6-804(A): copper, no exception
        self.assertIn("6-804(A)", c["Aluminum in Addison"].detail)
        self.assertIn("6-102(J)", r.answer["code used"])
        ok = run("voltage-drop", jurisdiction="addison", conduit="rigid")
        self.assertEqual(checks(ok, "Addison")["Wiring method in Addison"].state, "pass")
        emt = run("voltage-drop", jurisdiction="addison", conduit="EMT")      # 6-805(A) names EMT
        self.assertEqual(checks(emt, "Addison")["Wiring method in Addison"].state, "pass")
        svc = run("load-study", jurisdiction="addison")
        self.assertIn("6-803", svc.answer["Addison services"])

    def test_clarendon_hills_unknown_marginal_leading_with_the_call(self):
        r = run("voltage-drop", jurisdiction="clarendon hills", conduit="MC")
        c = checks(r, "Clarendon Hills")["Local code in Clarendon Hills"]
        self.assertEqual(c.state, "marginal")
        self.assertTrue(c.detail.startswith("MARGINAL. Call the Clarendon Hills building department and ask: What "
                                            "amendments to the 2023 NEC apply to this work?"))
        self.assertNotIn("keyed in this pack", r.answer["code used"])
        self.assertIn("Code 22.3 and 22.4", r.answer["code used"])
        self.assertIn("manual review", r.answer["code used"])
        self.assertIn("six-foot limits", c.detail)
        self.assertIn("commercial #12 minimum", c.detail)
        self.assertTrue(r.answer["In Clarendon Hills"].startswith("MARGINAL"))
        self.assertIn("2023 NEC", r.answer["code used"])
        self.assertNotIn("without change", " ".join(r.answer.values()).lower())

    def test_carol_stream_copper_to_4_0_and_pvc_limited(self):
        # Carol Stream 310.3(B) as amended: 4/0 and smaller copper; 250 kcmil aluminum is not caught by it.
        r = run("voltage-drop", jurisdiction="carol stream", conduit="PVC", material="al", size="3/0")
        c = checks(r, "Carol Stream")
        self.assertEqual(c["Aluminum in Carol Stream"].state, "fail")
        # 352.10 as amended (struck "352.10(A) through (K)", kept "(B), (C), (E), and (H) only"): a limit, not unknown.
        self.assertNotIn("Local code in Carol Stream", c)
        self.assertIn("(B), (C), (E) and (H)", r.answer["Carol Stream wiring method, PVC"])
        self.assertIn("before the riser", r.answer["Carol Stream wiring method, PVC"])
        big = run("voltage-drop", jurisdiction="carol stream", conduit="EMT", material="al", size="250")
        self.assertNotIn("Aluminum in Carol Stream", checks(big, "Carol Stream"))
        self.assertIn("Carol Stream aluminum", big.answer)
        mc = run("voltage-drop", jurisdiction="carol stream", conduit="MC")
        self.assertEqual(checks(mc, "Carol Stream")["Wiring method in Carol Stream"].state, "fail")
        svc = run("load-study", jurisdiction="carol stream")
        self.assertNotIn("Local code in Carol Stream", checks(svc, "Carol Stream"))
        self.assertIn("no more than 5 ft from the meter", svc.answer["Carol Stream services"])
        self.assertIn("230.2 as amended", svc.answer["Carol Stream services"])

    # Rechecked against the published text, 2026-12-09.
    def test_oakbrook_terrace_all_wire_copper(self):
        # 158.03(R): "All wire used in the City of Oakbrook Terrace shall be copper type only."
        r = run("voltage-drop", jurisdiction="oakbrook terrace", conduit="RMC", material="al")
        c = checks(r, "Oakbrook Terrace")["Aluminum in Oakbrook Terrace"]
        self.assertEqual(c.state, "fail")
        self.assertIn("158.03(R)", c.detail)
        local_codes.begin("oakbrook terrace")
        try:
            self.assertEqual(local_codes.aluminum(use="feeder")[0], "not allowed")
        finally:
            local_codes.end()

    def test_oakbrook_terrace_twelve_minimum_on_commercial(self):
        # 158.03(K): #12 minimum on commercial and industrial wiring, except low voltage wiring.
        r = run("wire-derating", jurisdiction="oakbrook terrace", size="14", occupancy="commercial",
                circuit_kind="power")
        self.assertEqual(checks(r, "Oakbrook Terrace")["Wire size in Oakbrook Terrace"].state, "fail")
        ask = run("wire-derating", jurisdiction="oakbrook terrace", size="14", occupancy="commercial")
        self.assertIn("circuit_kind", checks(ask, "Oakbrook Terrace")["Wire size in Oakbrook Terrace"].detail)
        lv = run("wire-derating", jurisdiction="oakbrook terrace", size="14", occupancy="commercial",
                 circuit_kind="control, signal or communications")
        self.assertNotIn("Wire size in Oakbrook Terrace", checks(lv, "Oakbrook Terrace"))
        home = run("wire-derating", jurisdiction="oakbrook terrace", size="14", occupancy="residential")
        self.assertNotIn("Wire size in Oakbrook Terrace", checks(home, "Oakbrook Terrace"))

    def test_oakbrook_terrace_emt_and_services(self):
        local_codes.begin("oakbrook terrace")
        try:
            emt = local_codes.method("EMT")[2]
        finally:
            local_codes.end()
        self.assertIn("not outdoors", emt)
        self.assertIn("not for electrical services", emt)
        svc = run("load-study", jurisdiction="oakbrook terrace")
        self.assertIn("Schedule 80 PVC at 32 in.", svc.answer["Oakbrook Terrace services"])
        self.assertIn("158.03(N)", svc.answer["Oakbrook Terrace services"])

    def test_hanover_park_unlisted_methods_follow_the_nec(self):
        # 18-141 as amended by Ord. O-26-15 lists the prohibited articles; there is no all-metal-raceway rule.
        for kind in ("LFNC", "ENT", "LFMC", "RMC"):
            r = run("voltage-drop", jurisdiction="hanover park", conduit=kind)
            c = checks(r, "Hanover Park")["Wiring method in Hanover Park"]
            self.assertNotEqual(c.state, "fail", kind)
            self.assertNotIn("In Hanover Park", r.answer, kind)          # no FAILS or MARGINAL line
            self.assertIn("the NEC as the town adopted it", c.detail, kind)
        for kind in ("MC", "AC", "NM"):
            local_codes.begin("hanover park")
            try:
                self.assertEqual(local_codes.method(kind)[1], "not allowed", kind)
            finally:
                local_codes.end()
        local_codes.begin("hanover park")
        try:
            self.assertEqual(local_codes.method("LFNC")[1], "allowed")
            kind, status, text = local_codes.method("FMC")
            self.assertEqual(status, "ask")                       # equipment connections and vibration isolation
            self.assertIn("vibration isolation", text)
        finally:
            local_codes.end()

    def test_burr_ridge_nm_and_se_prohibited_tray_unkeyed(self):
        nm = run("voltage-drop", jurisdiction="burr ridge", conduit="NM")
        self.assertEqual(checks(nm, "Burr Ridge")["Wiring method in Burr Ridge"].state, "fail")
        self.assertIn("704.4", checks(nm, "Burr Ridge")["Wiring method in Burr Ridge"].detail)
        mc = run("voltage-drop", jurisdiction="burr ridge", conduit="MC")
        self.assertEqual(checks(mc, "Burr Ridge")["Wiring method in Burr Ridge"].state, "pass")
        tray = run("voltage-drop", jurisdiction="burr ridge", conduit="cable tray")
        self.assertFalse(all_checks(tray, "Burr Ridge"))
        self.assertTrue(any("Article 392" in w for w in tray.warnings))
        self.assertIn("2020 NEC", nm.answer["code used"])

    def test_warrenville_mc_six_feet_copper_and_twelve(self):
        # Warrenville 330.10(A) as amended: MC to lay-in and recessed fixtures, 6 ft at most.
        r = run("voltage-drop", jurisdiction="warrenville", conduit="MC", length_ft=40)
        self.assertEqual(checks(r, "Warrenville")["Wiring method in Warrenville"].state, "fail")
        al = run("voltage-drop", jurisdiction="warrenville", material="al")
        self.assertEqual(checks(al, "Warrenville")["Aluminum in Warrenville"].state, "fail")
        w = run("wire-derating", jurisdiction="warrenville", size="14", occupancy="commercial")
        c = [x for x in all_checks(w, "Warrenville") if x.name == "Wire size in Warrenville" and "#14 on" in x.detail]
        self.assertEqual(c[0].state, "marginal")        # the only exception, controls, is a question
        self.assertIn("circuit_kind", c[0].detail)          # the only exception, controls, is the asked fact

    def test_woodridge_five_percent_voltage_drop(self):
        # Woodridge 8-1E-6: 5 percent maximum, feeder and branch together. The example run is 1.71 percent;
        # with 3 percent upstream it is 4.71 (passes); with 3.5 upstream it is 5.21 (fails).
        alone = run("voltage-drop", jurisdiction="woodridge")
        c = checks(alone, "Woodridge")["Voltage drop in Woodridge"]
        self.assertEqual(c.state, "pass")
        self.assertIn("1.71 percent on this run alone", c.detail)
        self.assertIn("not checked", alone.answer["Woodridge voltage drop total"])
        ok = run("voltage-drop", jurisdiction="woodridge", upstream_drop_percent=3)
        self.assertIn("4.71 percent total", checks(ok, "Woodridge")["Voltage drop in Woodridge"].detail)
        over = run("voltage-drop", jurisdiction="woodridge", upstream_drop_percent=3.5)
        self.assertEqual(checks(over, "Woodridge")["Voltage drop in Woodridge"].state, "fail")
        self.assertIn("5.21 percent total", checks(over, "Woodridge")["Voltage drop in Woodridge"].detail)
        with self.assertRaises(ValueError):
            run("voltage-drop", jurisdiction="lisle", upstream_drop_percent=3)
        study = run("one-line-study", jurisdiction="woodridge")
        sc = checks(study, "Woodridge")["Voltage drop in Woodridge"]
        self.assertEqual(sc.state, "fail")
        self.assertIn("8-1E-6", sc.detail)
        plain = run("one-line-study", jurisdiction="lisle")
        self.assertNotIn("Voltage drop in Lisle", checks(plain, "Lisle"))

    def test_westmont_mc_question_is_named(self):
        r = run("voltage-drop", jurisdiction="westmont", conduit="MC")
        c = checks(r, "Westmont")["Local code in Westmont"]
        self.assertEqual(c.state, "marginal")
        self.assertIn("18-189(j)", c.detail)


class RuleTypes(unittest.TestCase):
    def test_aluminum_fails_in_every_calculator_that_takes_a_material(self):
        took = 0
        for name in REGISTRY:
            e = example(name)
            a = to_aluminum(e)
            if a == e:
                continue
            took += 1
            r = ohmni_calc.run(name, dict(a, jurisdiction="darien"))
            al = [c for c in r.checks if c.name == "Aluminum in Darien"]
            self.assertTrue(al and all(c.state == "fail" for c in al), name)
            self.assertIn("In Darien", r.answer, name)
        self.assertGreaterEqual(took, 10)

    def test_aluminum_by_size_wheaton(self):
        r = run("wire-derating", jurisdiction="wheaton", material="al", size="10")
        self.assertEqual(checks(r, "Wheaton")["Aluminum in Wheaton"].state, "fail")
        r = run("wire-derating", jurisdiction="wheaton", material="al", size="4/0")
        self.assertNotIn("Aluminum in Wheaton", checks(r, "Wheaton"))
        self.assertIn("Wheaton aluminum", r.answer)

    def test_aluminum_by_use_glendale_heights(self):
        r = run("grounding", jurisdiction="glendale heights", material="al")
        self.assertEqual(checks(r, "Glendale Heights")["Aluminum in Glendale Heights"].state, "fail")

    def test_aluminum_unknown_bartlett(self):
        r = run("voltage-drop", jurisdiction="bartlett", material="al")
        c = checks(r, "Bartlett")["Local code in Bartlett"]
        self.assertEqual(c.state, "marginal")
        self.assertIn("310.3(B)", c.detail)
        cu = run("voltage-drop", jurisdiction="bartlett", material="cu")
        self.assertNotIn("Local code in Bartlett", checks(cu, "Bartlett"))

    def test_minimum_wire_size_asks_then_decides(self):
        r = run("wire-derating", jurisdiction="lisle", size="14")
        c = checks(r, "Lisle")["Wire size in Lisle"]
        self.assertEqual(c.state, "marginal")
        self.assertTrue(c.detail.startswith("MARGINAL. Is this a dwelling or nonresidential work?"))
        r = run("wire-derating", jurisdiction="lisle", size="14", occupancy="commercial")
        self.assertEqual(checks(r, "Lisle")["Wire size in Lisle"].state, "fail")
        r = run("wire-derating", jurisdiction="lisle", size="14", occupancy="residential")
        self.assertEqual(checks(r, "Lisle")["Wire size in Lisle"].state, "pass")
        r = run("wire-derating", jurisdiction="lisle", size="12")
        self.assertEqual(checks(r, "Lisle")["Wire size in Lisle"].state, "pass")

    def test_services_sentences_where_a_calculator_touches_a_service(self):
        r = run("load-study", jurisdiction="hanover park")
        self.assertIn("230.13", r.answer["Hanover Park services"])
        self.assertNotIn("1-1/4 in.", r.answer["Hanover Park services"])   # not in 18-141 as amended by O-26-15
        r = run("load-study", jurisdiction="winfield")
        self.assertFalse(all_checks(r, "Winfield"))
        self.assertNotIn("Winfield services", r.answer)
        r = run("voltage-drop", jurisdiction="hanover park")
        self.assertNotIn("Hanover Park services", r.answer)

    def test_methods_in_a_bending_calculator(self):
        r = run("offset-bend", jurisdiction="itasca", conduit_type="PVC schedule 40")
        c = checks(r, "Itasca")["Wiring method in Itasca"]
        self.assertTrue(c.detail.startswith("MARGINAL. Has the Building Official approved it here in writing?"))
        r = run("offset-bend", jurisdiction="hinsdale", conduit_type="EMT")
        self.assertEqual(checks(r, "Hinsdale")["Wiring method in Hinsdale"].state, "pass")


class SecondRound(unittest.TestCase):
    def test_nm_use_exact_words_and_only_where_read(self):
        with self.assertRaises(ValueError):
            run("continuous-load", jurisdiction="naperville", wiring_method="NM", nm_use="temp")
        with self.assertRaises(ValueError):
            run("continuous-load", jurisdiction="naperville", wiring_method="MC", nm_use="temporary")
        with self.assertRaises(ValueError):
            run("continuous-load", wiring_method="MC", nm_use="temporary")
        for town, name in (("wheaton", "Wheaton"), ("oak brook", "Oak Brook")):
            r = run("continuous-load", jurisdiction=town, wiring_method="NM")
            self.assertEqual(checks(r, name)["Wiring method in " + name].state, "marginal", town)

    def test_bartlett_nm_stays_not_allowed(self):
        r = run("voltage-drop", jurisdiction="bartlett", conduit="NM")          # 480 V in the example
        self.assertEqual(checks(r, "Bartlett")["Wiring method in Bartlett"].state, "fail")
        q = run("continuous-load", jurisdiction="bartlett", wiring_method="NM")  # no voltage in this calculator
        c = checks(q, "Bartlett")["Wiring method in Bartlett"]
        self.assertTrue(c.detail.startswith("MARGINAL. What voltage is this?"))

    def test_bensenville_mc_conflict_by_occupancy(self):
        ask = run("continuous-load", jurisdiction="bensenville", wiring_method="MC")
        self.assertEqual(checks(ask, "Bensenville")["Local code in Bensenville"].state, "marginal")
        com = run("continuous-load", jurisdiction="bensenville", wiring_method="MC", occupancy="commercial")
        self.assertEqual(checks(com, "Bensenville")["Wiring method in Bensenville"].state, "fail")
        res = run("continuous-load", jurisdiction="bensenville", wiring_method="MC", occupancy="residential")
        d = checks(res, "Bensenville")["Local code in Bensenville"].detail
        self.assertIn("9-5-2", d)
        self.assertIn("230.43(13)", d)

    def test_lisle_se_conflict_names_both_sections(self):
        local_codes.begin("lisle")
        try:
            kind, status, text = local_codes.method("SER")
        finally:
            local_codes.end()
        self.assertEqual((kind, status), ("SE", "unknown"))
        self.assertIn("4-3-2", text)
        self.assertIn("110.5", text)

    def test_woodridge_emt_concrete_conflict_named(self):
        r = run("conduit-fill", jurisdiction="woodridge", conduit_type="EMT")
        c = checks(r, "Woodridge")["Wiring method in Woodridge"]
        self.assertEqual(c.state, "marginal")
        self.assertIn("358.12", c.detail)
        self.assertIn("8-1E-7(C)", c.detail)

    def test_picked_wire_checked_against_the_minimum(self):
        # 10 fixtures on a 15 A circuit: the calculator picks #14. Lisle wants #12 on nonresidential work.
        # The picked wire is raised in the answer to the town minimum, with the reason.
        com = run("continuous-load", jurisdiction="lisle", circuit_amps=15, count=10, occupancy="commercial")
        self.assertTrue(com.answer["wire"].startswith("#12 or larger in Lisle"))
        self.assertIn("The arithmetic alone gives #14", com.answer["wire"])
        ask = run("continuous-load", jurisdiction="lisle", circuit_amps=15, count=10)
        self.assertEqual(checks(ask, "Lisle")["Wire size in Lisle"].state, "marginal")
        home = run("continuous-load", jurisdiction="lisle", circuit_amps=15, count=10, occupancy="residential")
        self.assertNotIn("Wire size in Lisle", checks(home, "Lisle"))
        self.assertTrue(home.answer["wire"].startswith("#14"))

    def test_one_read_and_newer_ordinance_lines(self):
        r = run("power", jurisdiction="unincorporated dupage")
        self.assertNotIn("unincorporated DuPage County, how sure", r.answer)    # both codes read twice
        vp = run("power", jurisdiction="villa park")
        self.assertNotIn("Villa Park, how sure", vp.answer)
        w = run("power", jurisdiction="westmont")
        # 26-137 was read on 2026-12-09: building and fire only, so it is an edition note, not an unread ordinance.
        self.assertIn("26-137 (August 20, 2026)", w.answer["Westmont, edition note"])
        self.assertNotIn("Westmont, newer ordinance", w.answer)
        self.assertNotIn("Westmont, how sure", w.answer)
        hp = run("power", jurisdiction="hanover park")
        self.assertIn("2023 NEC", hp.answer["code used"])
        self.assertNotIn("Hanover Park, how sure", hp.answer)
        self.assertNotIn("Hanover Park, newer ordinance", hp.answer)          # O-26-15 is now read

    def test_corrected_service_sentences(self):
        dg = run("load-study", jurisdiction="downers grove")
        self.assertIn("up to two disconnects", dg.answer["Downers Grove services"])
        wh = run("load-study", jurisdiction="wheaton")
        self.assertIn("where the conductors pass through", wh.answer["Wheaton services"])
        wo = run("load-study", jurisdiction="woodridge")
        self.assertIn("2 in. at 200 A", wo.answer["Woodridge services"])

    def test_hinsdale_mc_falls_under_the_raceway_rule(self):
        r = run("voltage-drop", jurisdiction="hinsdale", conduit="MC")
        self.assertEqual(checks(r, "Hinsdale")["Wiring method in Hinsdale"].state, "fail")

    def test_glen_ellyn_mc_twenty_feet(self):
        r = run("voltage-drop", jurisdiction="glen ellyn", conduit="MC", length_ft=30)
        self.assertEqual(checks(r, "Glen Ellyn")["Wiring method in Glen Ellyn"].state, "fail")


V = dict(system="1ph", volts=120, amps=10, power_factor=1, length_ft=5, material="cu", size="12", conduit="steel",
         sets=1, target_percent=3)


def vd(**kw):
    return ohmni_calc.run("voltage-drop", dict(V, **kw))


class AstraBuildInputs(unittest.TestCase):
    """Every input in astra_build.md (round three), with the corrected outcome."""

    def test_carol_stream_tc_at_120_v_fails(self):
        r = vd(jurisdiction="Carol Stream", conduit="TC")
        c = checks(r, "Carol Stream")["Wiring method in Carol Stream"]
        self.assertEqual(c.state, "fail")
        self.assertIn("336.10", c.detail)

    def test_warrenville_recommendations_meet_the_minimum_and_copper(self):
        r = vd(jurisdiction="Warrenville", occupancy="commercial")
        self.assertTrue(r.answer["smallest copper for the drop alone"].startswith("#12 or larger in Warrenville"))
        self.assertTrue(r.answer["smallest aluminum for the drop alone"].startswith("not offered in Warrenville"))
        self.assertTrue(r.answer["smallest aluminum for the drop and the amps"].startswith("not offered"))

    def test_warrenville_48_v_number_14_is_checked(self):
        r = vd(jurisdiction="Warrenville", occupancy="commercial", volts=48, amps=1, size="14")
        c = [x for x in all_checks(r, "Warrenville") if x.name == "Wire size in Warrenville" and "#14 on" in x.detail]
        self.assertEqual(c[0].state, "marginal")
        self.assertIn("circuit_kind", c[0].detail)          # the only exception, controls, is the asked fact

    def test_woodridge_emt_in_concrete_is_marginal(self):
        r = vd(jurisdiction="Woodridge", conduit="EMT in concrete", upstream_drop_percent=0)
        c = checks(r, "Woodridge")["Wiring method in Woodridge"]
        self.assertEqual(c.state, "marginal")
        self.assertIn("8-1E-7(C)", c.detail)

    def test_warrenville_mc_asks_the_fixture_use(self):
        r = vd(jurisdiction="Warrenville", conduit="MC")
        c = checks(r, "Warrenville")["Wiring method in Warrenville"]
        self.assertTrue(c.detail.startswith("MARGINAL. Is this MC run to a lay-in or recessed fixture?"))
        self.assertEqual(checks(vd(jurisdiction="Warrenville", conduit="MC", length_ft=7),
                                "Warrenville")["Wiring method in Warrenville"].state, "fail")

    def test_oak_brook_temporary_nm_still_needs_special_permission(self):
        r = vd(jurisdiction="Oak Brook", conduit="NM", nm_use="temporary")
        c = checks(r, "Oak Brook")["Wiring method in Oak Brook"]
        self.assertEqual(c.state, "marginal")
        self.assertIn("special permission", c.detail)

    def test_conduit_fill_checks_every_conductor_against_the_minimum(self):
        r = ohmni_calc.run("conduit-fill", {"jurisdiction": "Warrenville", "occupancy": "commercial",
                                            "conduit_type": "EMT", "trade_size": "1/2", "nipple": False,
                                            "conductors": [{"size": "14", "count": 3, "insulation": "THHN"}]})
        c = checks(r, "Warrenville")["Wire size in Warrenville"]
        self.assertEqual(c.state, "marginal")
        self.assertIn("#14 on row 1", c.detail)
        self.assertTrue(r.answer["In Warrenville"].startswith("MARGINAL"))

    def test_continuous_load_aluminum_fails_where_the_size_is_banned(self):
        for town in ("Carol Stream", "Wheaton"):
            r = ohmni_calc.run("continuous-load", {"jurisdiction": town, "continuous_amps": 10,
                                                   "noncontinuous_amps": 0, "circuit_amps": 20, "material": "al",
                                                   "wiring_method": "raceway", "feeds": "more than one outlet"})
            c = checks(r, town)["Aluminum in " + town]
            self.assertEqual(c.state, "fail", town)
            self.assertIn("#10", c.detail)

    def test_voltage_lines_no_false_failures(self):
        ob = vd(jurisdiction="Oak Brook", conduit="ENT", volts=24, amps=1)
        self.assertFalse([c for c in all_checks(ob, "Oak Brook") if c.state == "fail"])
        hi = vd(jurisdiction="Hinsdale", conduit="MC", volts=24, amps=1)
        self.assertEqual(checks(hi, "Hinsdale")["Wiring method in Hinsdale"].state, "pass")
        ba = vd(jurisdiction="Bartlett", conduit="MC", volts=12, amps=1)
        self.assertEqual(checks(ba, "Bartlett")["Wiring method in Bartlett"].state, "pass")
        # and the same methods over the line still fail
        self.assertEqual(checks(vd(jurisdiction="Oak Brook", conduit="ENT"), "Oak Brook")
                         ["Wiring method in Oak Brook"].state, "fail")
        self.assertEqual(checks(vd(jurisdiction="Bartlett", conduit="MC", volts=24, amps=1), "Bartlett")
                         ["Wiring method in Bartlett"].state, "fail")

    def test_oakbrook_terrace_aluminum_equipment_ground_fails(self):
        # 158.03(R): all wire used in the city is copper, so the equipment ground is reached too.
        r = ohmni_calc.run("grounding", {"jurisdiction": "Oakbrook Terrace", "ocpd_amps": 20, "material": "al",
                                         "raceways": 1, "phases_upsized": "no"})
        self.assertEqual(checks(r, "Oakbrook Terrace")["Aluminum in Oakbrook Terrace"].state, "fail")
        self.assertIn("158.03(R)", checks(r, "Oakbrook Terrace")["Aluminum in Oakbrook Terrace"].detail)

    def test_clarendon_hills_every_run_is_marginal(self):
        for name in REGISTRY:
            r = run(name, jurisdiction="Clarendon Hills")
            c = checks(r, "Clarendon Hills")
            self.assertEqual(set(c), {"Local code in Clarendon Hills"}, name)
            self.assertIn("What amendments to the 2023 NEC apply to this work?",
                          c["Local code in Clarendon Hills"].detail, name)
        r = vd(jurisdiction="Clarendon Hills", length_ft=50)
        self.assertTrue(r.answer["In Clarendon Hills"].startswith("MARGINAL"))


class ByClass(unittest.TestCase):
    """One test per round-three class, on a second town."""

    def test_class1_voltage_line_on_westmont(self):
        hi = vd(jurisdiction="Westmont", conduit="cable tray", circuit_kind="power")   # power: metal conduit rule
        self.assertEqual(checks(hi, "Westmont")["Wiring method in Westmont"].state, "fail")
        lo = vd(jurisdiction="Westmont", conduit="cable tray", volts=24, amps=1)
        self.assertIn("low voltage", checks(lo, "Westmont")["Wiring method in Westmont"].detail)
        self.assertEqual(checks(lo, "Westmont")["Wiring method in Westmont"].state, "marginal")

    def test_class1_villa_park_minimum_needs_the_voltage(self):
        # Villa Park 310.3(A) as amended reaches only systems over 50 V; box-fill has no voltage, so it asks.
        r = run("box-fill", jurisdiction="Villa Park", occupancy="commercial", conductors=[{"size": "14", "count": 6}])
        c = checks(r, "Villa Park")["Wire size in Villa Park"]
        self.assertEqual(c.state, "marginal")
        self.assertTrue(c.detail.startswith("MARGINAL. What voltage is this?"))

    def test_elmhurst_2021_manual_section_6_conditions(self):
        town = local_codes.TOWNS["elmhurst"]
        self.assertEqual(town["confirmed"], "second read")
        self.assertIn("excluding the basement", town["services"][1])
        self.assertIn("existing closed", str(town["methods"]["FMC"]))
        self.assertIn("grounded rigid galvanized", str(town["methods"]["PVC"]))
        self.assertIn("grounding conductor", str(town["methods"]["UF"]))

    def test_class2_permission_on_elmhurst(self):
        r = vd(jurisdiction="Elmhurst", conduit="flex")
        c = checks(r, "Elmhurst")["Wiring method in Elmhurst"]
        self.assertTrue(c.detail.startswith("MARGINAL. Is this flex an inside Greenfield whip"))

    def test_class3_aluminum_offer_withheld_in_darien_and_size_raised_in_glen_ellyn(self):
        d = vd(jurisdiction="Darien")
        self.assertTrue(d.answer["smallest aluminum for the drop alone"].startswith("not offered in Darien"))
        g = vd(jurisdiction="Glen Ellyn", occupancy="commercial")
        self.assertTrue(g.answer["smallest copper for the drop alone"].startswith("#12 or larger in Glen Ellyn"))
        m = run("motor-circuit", jurisdiction="Glen Ellyn", occupancy="residential")
        self.assertNotIn("or larger in Glen Ellyn", m.answer.get("branch wire", ""))

    def test_class4_lombard_aluminum_by_use(self):
        e = example("fault-current")
        for sg in e["segments"]:
            sg["material"] = "al"
        r = ohmni_calc.run("fault-current", dict(e, jurisdiction="Lombard"))
        self.assertEqual(checks(r, "Lombard")["Aluminum in Lombard"].state, "fail")   # feeders, not the meter

    def test_class5_glendale_heights_rule_reaches_the_equipment_ground(self):
        r = ohmni_calc.run("grounding", {"jurisdiction": "Glendale Heights", "ocpd_amps": 20, "material": "al",
                                         "raceways": 1, "phases_upsized": "no"})
        self.assertEqual(checks(r, "Glendale Heights")["Aluminum in Glendale Heights"].state, "fail")

    def test_class6_manual_review_answer_never_says_keyed(self):
        for name in ("power", "load-study", "conduit-fill"):
            r = run(name, jurisdiction="Clarendon Hills")
            self.assertNotIn("keyed in this pack", r.answer["code used"], name)

    def test_class7_every_method_word_a_calculator_accepts_reaches_the_front_door(self):
        # Round seven: every calculator reads method words through ohmni_calc.methods, and the town check reads the
        # same kinds, so every phrase in that one vocabulary that names a keyed method reaches the town check.
        from ohmni_calc import methods
        generic = {"STEEL", "RACEWAY", "NONMETALLIC", "DUCTBANK", "ALCONDUIT", "BURIAL", "AIR", "OVERHEAD", "MWW",
                   "SMR", "WIREWAY"}
        missed = sorted(p for kind, ps in methods._PHRASES.items() if kind not in generic for p in ps
                        if local_codes._kind_of(p) != kind)
        self.assertEqual(missed, [])
        self.assertIsNone(local_codes._kind_of("Ufer"))
        # Table check round three: "MC/AC" names two cables the code treats differently (AC through thermal
        # insulation is held to 60 C, 320.80(A); MC is not), so the shared reader refuses it and no calculator
        # passes it on. The town check, which never refuses, reads no kind from it.
        self.assertIsNone(local_codes._kind_of("MC/AC"))
        with self.assertRaises(ValueError):
            methods.resolve("MC/AC")


ROUND4_C = dict(continuous_amps=10, noncontinuous_amps=0, circuit_amps=20, material="cu", wiring_method="raceway",
                feeds="more than one outlet")
ROUND4_W = dict(material="cu", size="12", insulation="THHN", ambient_c=30, ccc=3, continuous_amps=1,
                noncontinuous_amps=0, rooftop_in_sun="no", nipple="no", wet_location="no")
ROUND4_F = dict(conduit_type="EMT", trade_size="1/2", conductors=[dict(size="12", count=3, insulation="THHN")],
                nipple=False)
ROUND4_O = dict(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="1/2", conduit_type="EMT",
                stick_length="10 ft")
_SIZE = __import__("re").compile(r"(?<![\w/])(#\d{1,2}|[1-4]/0|\d{3,4} ?kcmil)(?![\w/])")
_SIZE_AL = __import__("re").compile(r"(?<![\w/])(#\d{1,2}|[1-4]/0|\d{3,4} ?kcmil)\s+(Al|aluminum)\b")


def _under(token, floor):
    from ohmni_calc import tables
    t = token.replace("#", "").replace("kcmil", "").strip()
    try:
        return tables.size_index(t) < tables.size_index(floor)
    except (ValueError, KeyError, IndexError):
        return False


def _set_pipe(name, d, word):
    """The example with its raceway word replaced, wherever this calculator keeps it."""
    if name == "trapeze-weight":
        for rw in d["raceways"]:
            rw["type"] = word
    else:
        d["conduit_type"] = word
    return d


class RoundFour(unittest.TestCase):
    """astra_build2.md, round four: each input with its corrected outcome, and the sweeps ROUND4.md asks for."""

    # item 1: every answer line that names a wire size or a material
    def test_recommendation_sweep_warrenville_and_wheaton(self):
        for town, extra, floor, al_banned in (("Warrenville", {"occupancy": "commercial"}, "12", None),
                                              ("Wheaton", {}, None, {"8", "10", "12"})):
            for name in REGISTRY:
                for use_al in (True, False):
                    e = example(name)
                    d = to_aluminum(e) if use_al else e
                    if use_al and d == e:
                        continue
                    r = ohmni_calc.run(name, dict(d, jurisdiction=town, **extra))
                    for k, v in r.answer.items():
                        if not isinstance(v, str) or town in v or k in getattr(r, "table_lines", ()):
                            continue                # round seven: a table value passed through is not judged
                        if floor:
                            low = [m.group(1) for m in _SIZE.finditer(v) if _under(m.group(1), floor)]
                            self.assertFalse(low, f"{town} {name} {k!r}: {v}")
                            self.assertIsNone(__import__("re").search(r"\b(Al|aluminum)\b", v),
                                              f"{town} {name} {k!r}: {v}")
                        if al_banned:
                            bad = [m.group(1) for m in _SIZE_AL.finditer(v)
                                   if m.group(1).replace("#", "") in al_banned]
                            self.assertFalse(bad, f"{town} {name} {k!r}: {v}")

    def test_minimum_device_wire_is_raised_and_banned_alternative_withheld(self):
        r = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction="Lisle", occupancy="commercial",
                                                   circuit_amps=15))
        for k, v in r.answer.items():
            if k.startswith("wire"):
                self.assertNotRegex(v, r"^#14")
        w = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction="Wheaton", material="al", circuit_amps=50,
                                                   feeds="one load"))
        self.assertTrue(w.answer["wire on the minimum device"].startswith("not offered in Wheaton"))
        self.assertNotIn("Aluminum in Wheaton", checks(w, "Wheaton"))        # the #4 Al main wire is allowed

    # item 2 and 3: Addison
    def test_addison_aluminum_fails_and_raceway_exceptions_sit_on_the_raceway_rule(self):
        al = ohmni_calc.run("wire-derating", dict(ROUND4_W, jurisdiction="Addison", material="al", size="6"))
        self.assertEqual(checks(al, "Addison")["Aluminum in Addison"].state, "fail")
        nm = vd(jurisdiction="Addison", conduit="NM", circuit_kind="power")
        self.assertEqual(checks(nm, "Addison")["Wiring method in Addison"].state, "fail")
        known = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction="Addison", wiring_method="NM"))
        self.assertEqual(checks(known, "Addison")["Wiring method in Addison"].state, "fail")   # a branch circuit
        self.assertIn("6-804(B)", checks(nm, "Addison")["Wiring method in Addison"].detail)
        low = vd(jurisdiction="Addison", conduit="NM", volts=24, amps=1)
        self.assertIn("low-voltage wiring", checks(low, "Addison")["Wiring method in Addison"].detail)
        uf = vd(jurisdiction="Addison", conduit="UF")
        self.assertIn("direct burial", checks(uf, "Addison")["Wiring method in Addison"].detail)

    def test_addison_plain_emt_is_clean(self):
        r = vd(jurisdiction="Addison", conduit="EMT", occupancy="commercial")
        self.assertEqual({c.state for c in all_checks(r, "Addison")}, {"pass"})
        self.assertNotIn("In Addison", r.answer)

    # item 4: known conductor use
    def test_known_branch_use_is_never_asked(self):
        lo = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction="Lombard", material="al"))
        c = checks(lo, "Lombard")["Aluminum in Lombard"]
        self.assertEqual(c.state, "fail")
        self.assertNotIn("meter", c.detail.split("Lombard says")[0])
        for town in ("Glendale Heights",):
            # Round five of the table check: "raceway" covers every raceway article, and neither town treats them
            # alike, so it asks which raceway. Said as EMT, nothing is asked: the branch use is known.
            r = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction=town, material="al",
                                                       occupancy="commercial", wiring_method="EMT"))
            self.assertFalse([x for x in all_checks(r, town) if x.state != "pass"], town)
            r = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction=town, material="al",
                                                       occupancy="commercial"))
            bad = [x for x in all_checks(r, town) if x.state != "pass"]
            self.assertEqual([(x.name, x.state) for x in bad], [(f"Wiring method in {town}", "marginal")], town)
            self.assertTrue(bad[0].detail.startswith("MARGINAL. Which raceway is it"), town)
        m = run("motor-circuit", jurisdiction="Lombard", material="al")
        self.assertEqual(checks(m, "Lombard")["Aluminum in Lombard"].state, "fail")
        ot = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction="Oakbrook Terrace", material="al",
                                                    occupancy="commercial", wiring_method="EMT"))
        self.assertEqual(checks(ot, "Oakbrook Terrace")["Aluminum in Oakbrook Terrace"].state, "fail")

    # item 5: every accepted spelling reaches the town rule through what the calculator resolved
    def test_spelling_sweep_through_resolved_pipe_kinds(self):
        # Table check round four: "plastic 40" and "galvanized" name a material, not a raceway (ENT is plastic,
        # EMT is galvanized), so every calculator refuses them with the question; they are no longer swept here.
        for word in ("plastic 40", "plastic 80", "galvanized", "galv"):
            for name in ("conduit-fill", "offset-bend", "pulling-tension", "trapeze-weight", "parallel-rack"):
                with self.assertRaises(ValueError, msg=(name, word)) as cm:
                    ohmni_calc.run(name, _set_pipe(name, example(name), word) | {"jurisdiction": "Itasca"})
                self.assertIn("material or a finish", str(cm.exception), (name, word))
        pvc = ("PVC 40", "PVC 80", "sch 40", "schedule 80 PVC", "PVC sch 40", "pvc-40", "Schedule 40")
        metal = ("rigid", "galvanized rigid", "GRC", "RGS", "heavywall", "thinwall", "electrical metallic tubing",
                 "EMT", "intermediate", "IMC", "RMC")
        for name in ("conduit-fill", "offset-bend", "pulling-tension", "trapeze-weight", "parallel-rack"):
            for word in pvc + metal:
                try:
                    r = ohmni_calc.run(name, _set_pipe(name, example(name), word) | {"jurisdiction": "Itasca"})
                except ValueError as err:            # a pipe this calculator does not bend or carry
                    self.assertNotIn("Itasca", str(err))
                    continue
                c = checks(r, "Itasca").get("Wiring method in Itasca")
                self.assertIsNotNone(c, (name, word))
                self.assertEqual(c.state, "marginal" if word in pvc else "pass", (name, word))
        f = ohmni_calc.run("conduit-fill", dict(ROUND4_F, jurisdiction="Itasca", conduit_type="PVC 40"))
        self.assertTrue(checks(f, "Itasca")["Wiring method in Itasca"].detail.startswith("MARGINAL. Has the "
                                                                                         "Building Official"))
        o = ohmni_calc.run("offset-bend", dict(ROUND4_O, jurisdiction="Hinsdale", conduit_type="PVC 40"))
        self.assertIn("Hinsdale wiring method, PVC", o.answer)
        cs = ohmni_calc.run("conduit-fill", dict(ROUND4_F, jurisdiction="Carol Stream", conduit_type="PVC 40"))
        self.assertIn("352.10", cs.answer["Carol Stream wiring method, PVC"])
        vpvc = vd(jurisdiction="Itasca", conduit="PVC")
        self.assertEqual(checks(vpvc, "Itasca")["Wiring method in Itasca"].state, "marginal")
        with self.assertRaises(ValueError):
            vd(jurisdiction="Itasca", conduit="plastic")

    # item 6: Wheaton UF reaches only UF inside a building
    def test_wheaton_uf_inside_only(self):
        inside = vd(jurisdiction="Wheaton", conduit="UF", nm_use="permanent")
        c = checks(inside, "Wheaton")["Wiring method in Wheaton"]
        self.assertTrue(c.detail.startswith("MARGINAL. Is the UF cable on this run inside the building?"))
        buried = vd(jurisdiction="Wheaton", conduit="UF direct burial", nm_use="permanent")
        self.assertEqual(checks(buried, "Wheaton")["Wiring method in Wheaton"].state, "pass")
        roof = ohmni_calc.run("wire-derating", dict(ROUND4_W, jurisdiction="Wheaton", insulation="UF-B",
                                                    rooftop_in_sun="yes", height_above_roof_in=12, nm_use="permanent"))
        self.assertEqual(checks(roof, "Wheaton")["Wiring method in Wheaton"].state, "pass")

    # item 7: USE and USE-2 where Article 338 is deleted
    def test_use_insulation_where_service_entrance_cable_is_deleted(self):
        for town in ("Burr Ridge", "Downers Grove", "Oakbrook Terrace"):
            for ins in ("USE", "USE-2"):
                d = dict(jurisdiction=town, conduit_type="EMT", trade_size="1", nipple=False,
                         conductors=[dict(size="4", count=1, insulation=ins, od_in=.35)])
                r = ohmni_calc.run("conduit-fill", d)
                c = [x for x in all_checks(r, town) if x.state == "marginal"]
                self.assertTrue(c and c[0].detail.startswith("MARGINAL. Is this wire also marked RHW-2 or XHHW-2"),
                                (town, ins))
                ok = ohmni_calc.run("conduit-fill", dict(d, use_insulation="dual-rated"))
                self.assertFalse([x for x in all_checks(ok, town) if x.state != "pass"], (town, ins))
                se = ohmni_calc.run("conduit-fill", dict(d, use_insulation="service-entrance cable"))
                self.assertEqual(checks(se, town)["Wiring method in " + town].state, "fail", (town, ins))
        d = dict(jurisdiction="Wood Dale", conduit_type="EMT", trade_size="1", nipple=False,
                 conductors=[dict(size="4", count=1, insulation="USE-2", od_in=.35)])
        self.assertFalse([x for x in all_checks(ohmni_calc.run("conduit-fill", d), "Wood Dale") if x.state != "pass"])
        with self.assertRaises(ValueError):
            ohmni_calc.run("conduit-fill", dict(d, use_insulation="dual-rated"))
        with self.assertRaises(ValueError):
            ohmni_calc.run("conduit-fill", dict(d, jurisdiction="Burr Ridge", use_insulation="dual rated wire"))

    # item 8 (round five, item 4): "low voltage" with no number printed: no voltage cutoff, the circuit decides
    def test_low_voltage_with_no_number(self):
        for volts in (51, 120, 277):
            w = vd(jurisdiction="Westmont", size="14", volts=volts, amps=1, occupancy="commercial")
            c = checks(w, "Westmont")["Wire size in Westmont"]
            self.assertEqual(c.state, "marginal", volts)
            self.assertIn("prints no voltage", c.detail)
        pw = vd(jurisdiction="Westmont", size="14", occupancy="commercial", circuit_kind="power")
        self.assertEqual(checks(pw, "Westmont")["Wire size in Westmont"].state, "fail")
        sig = vd(jurisdiction="Westmont", size="14", occupancy="commercial",
                 circuit_kind="control, signal or communications")
        self.assertNotIn("Wire size in Westmont", checks(sig, "Westmont"))
        for town in ("Darien", "Westmont"):
            low = vd(jurisdiction=town, conduit="cable tray", volts=100, amps=1)
            self.assertEqual(checks(low, town)["Wiring method in " + town].state, "marginal", town)
        # printed lines keep their number
        self.assertEqual(checks(vd(jurisdiction="Bartlett", conduit="NM", volts=24, amps=1), "Bartlett")
                         ["Wiring method in Bartlett"].state, "fail")
        self.assertEqual(checks(vd(jurisdiction="Bartlett", conduit="NM", volts=23, amps=1), "Bartlett")
                         ["Wiring method in Bartlett"].state, "pass")
        self.assertEqual(checks(vd(jurisdiction="Hinsdale", conduit="MC", volts=51, amps=1), "Hinsdale")
                         ["Wiring method in Hinsdale"].state, "fail")

    # item 9: a plain permitted job comes back clean
    def test_plain_copper_emt_job_is_clean_where_emt_is_allowed(self):
        jobs = [("voltage-drop", dict(V, conduit="EMT", amps=16, length_ft=50)),
                ("voltage-drop", dict(V, conduit="EMT", amps=16, length_ft=50, system="3ph", volts=480)),
                ("conduit-fill", ROUND4_F),
                ("continuous-load", dict(ROUND4_C, wiring_method="EMT"))]
        allowed = []
        for key in local_codes.TOWNS:
            local_codes.begin(key, occupancy="commercial")
            try:
                if local_codes.method("EMT", volts=120)[1] == "allowed":
                    allowed.append(key)
            finally:
                local_codes.end()
        self.assertGreaterEqual(len(allowed), 15)
        self.assertNotIn("woodridge", allowed)
        self.assertNotIn("clarendon hills", allowed)
        for key in allowed:
            name_ = local_codes.TOWNS[key]["name"]
            for calc, d in jobs:
                plain = ohmni_calc.run(calc, dict(d))
                r = ohmni_calc.run(calc, dict(d, jurisdiction=key, occupancy="commercial"))
                self.assertFalse([c for c in all_checks(r, name_) if c.state != "pass"], (key, calc))
                new_keys = set(r.answer) - set(plain.answer)
                ok = {"code used", "edition"} | {name_ + s for s in (", not checked", ", how sure",
                                                                     ", newer ordinance", ", edition note")}
                self.assertEqual(new_keys - ok, set(), (key, calc))


_PAIRS = (("NMW", "nonmetallic wireway"), ("NMX", "nonmetallic extensions"), ("NM", "nonmetallic-sheathed cable"),
          ("AC", "armored cable"), ("MC", "metal-clad cable"), ("SE", "service-entrance cable"), ("TC", "tray cable"),
          ("FMC", "flexible metal conduit"), ("LFMC", "liquidtight flexible metal conduit"),
          ("LFNC", "liquidtight flexible nonmetallic conduit"), ("FMT", "flexible metallic tubing"),
          ("EMT", "electrical metallic tubing"), ("ENT", "electrical nonmetallic tubing"),
          ("RMC", "rigid metal conduit"), ("RNC", "rigid nonmetallic conduit"), ("IMC", "intermediate metal conduit"),
          ("RTRC", "reinforced thermosetting resin conduit"), ("HDPE", "high density polyethylene conduit"),
          ("UF", "underground feeder cable"), ("SNR", "surface nonmetallic raceway"))


def _kinds_in(r, town):
    names = sorted(local_codes.KIND_NAMES.values(), key=len, reverse=True)
    found = set()
    for c in all_checks(r, town):
        if c.name.startswith("Wiring method"):
            for n in names:
                if n.lower() in c.detail.lower():
                    found.add(n.lower())
                    break
    return found


class RoundFive(unittest.TestCase):
    """astra_build3.md, round five."""

    # item 1: the transformer secondary is a known feeder conductor
    def test_transformer_secondary_use_is_known(self):
        d = dict(occupancy="commercial", bonding_for="transformer secondary", secondary_conductor_size="350",
                 secondary_sets=1, secondary_material="al", material="cu")
        r = ohmni_calc.run("grounding", dict(d, jurisdiction="Glendale Heights"))
        self.assertFalse([c for c in all_checks(r, "Glendale Heights") if c.state != "pass"])
        ot = ohmni_calc.run("grounding", dict(d, jurisdiction="Oakbrook Terrace"))
        c = checks(ot, "Oakbrook Terrace")["Aluminum in Oakbrook Terrace"]
        self.assertEqual(c.state, "fail")                     # 158.03(R) reaches the secondary too
        self.assertIn("transformer secondary", c.detail)
        lo = ohmni_calc.run("grounding", dict(d, jurisdiction="Lombard"))
        c = checks(lo, "Lombard")["Aluminum in Lombard"]
        self.assertEqual(c.state, "fail")
        self.assertIn("transformer secondary", c.detail)

    # item 2: aluminum rules reach only the conductors the code names
    def test_equipment_ground_in_every_town_with_an_aluminum_rule(self):
        expect = {"Lisle": "none", "Oakbrook Terrace": "fail", "Glendale Heights": "fail", "Darien": "fail",
                  "Wheaton": "fail", "Carol Stream": "fail", "Lombard": "marginal", "Hinsdale": "marginal",
                  "Itasca": "marginal", "Bartlett": "marginal"}
        for key, rec in local_codes.TOWNS.items():
            if rec["aluminum"] is None or rec.get("amendments_unkeyed"):
                continue
            town = rec["name"]
            r = ohmni_calc.run("grounding", {"jurisdiction": key, "occupancy": "commercial", "ocpd_amps": 20,
                                             "material": "al", "raceways": 1, "phases_upsized": "no"})
            states = {c.state for c in all_checks(r, town) if c.name in ("Aluminum in " + town, "Local code in " + town)}
            want = expect.get(town)
            if want is None:
                al = rec["aluminum"]
                reached = al.get("reaches", "all") == "all" or "egc" in al.get("reaches", ())
                want = "fail" if (al["status"] == "not allowed" and reached) else "none"
            if want == "none":
                self.assertNotIn("fail", states, town)
                self.assertNotIn("marginal", states, town)
            else:
                self.assertIn(want, states, town)
        lisle = ohmni_calc.run("grounding", {"jurisdiction": "Lisle", "occupancy": "commercial", "ocpd_amps": 20,
                                             "material": "al", "raceways": 1, "phases_upsized": "no"})
        self.assertIn("carry current", checks(lisle, "Lisle")["Aluminum in Lisle"].detail)
        lisle_branch = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction="Lisle", material="al"))
        self.assertEqual(checks(lisle_branch, "Lisle")["Aluminum in Lisle"].state, "fail")

    # item 3: no abbreviation changes the method, in any calculator that takes a method word
    def test_abbreviation_and_long_name_resolve_the_same(self):
        for a, b in _PAIRS:
            self.assertEqual(local_codes._kind_of(a), local_codes._kind_of(b), (a, b))
        jobs = (("voltage-drop", lambda w: dict(V, conduit=w)),
                ("continuous-load", lambda w: dict(ROUND4_C, wiring_method=w)),
                ("fault-current", lambda w: dict(example("fault-current"),
                                                 segments=[dict(s, conduit=w) for s in example("fault-current")
                                                           ["segments"]])),
                ("wire-derating", lambda w: dict(ROUND4_W, insulation=w)),
                ("conduit-fill", lambda w: dict(ROUND4_F, conduit_type=w)),
                ("offset-bend", lambda w: dict(ROUND4_O, conduit_type=w)))
        compared = {}
        for calc, make in jobs:
            for a, b in _PAIRS:
                got = []
                for w in (a, b):
                    try:
                        r = ohmni_calc.run(calc, dict(make(w), jurisdiction="Glendale Heights",
                                                      occupancy="commercial"))
                    except ValueError:
                        got.append(None)
                        continue
                    got.append(_kinds_in(r, "Glendale Heights"))
                if None not in got:
                    self.assertEqual(got[0], got[1], (calc, a, b))
                    compared[calc] = compared.get(calc, 0) + 1
        for calc in ("voltage-drop", "continuous-load", "fault-current", "conduit-fill", "offset-bend"):
            self.assertGreaterEqual(compared.get(calc, 0), 3, calc)
        c1 = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction="Woodridge", occupancy="commercial",
                                                    wiring_method="NMW"))
        c2 = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction="Woodridge", occupancy="commercial",
                                                    wiring_method="nonmetallic wireway"))
        self.assertEqual(_kinds_in(c1, "Woodridge"), {"nonmetallic wireway"})
        self.assertEqual(_kinds_in(c1, "Woodridge"), _kinds_in(c2, "Woodridge"))
        self.assertEqual(c1.answer.get("wire"), c2.answer.get("wire"))   # the calculator reads NMW as a raceway too

    # item 4: no voltage cutoff where the code prints none
    def test_circuit_kind_decides_unprinted_low_voltage(self):
        e = dict(V, conduit="ENT", amps=1)
        r = vd(**dict(e, jurisdiction="Wheaton"))
        c = checks(r, "Wheaton")["Wiring method in Wheaton"]
        self.assertTrue(c.detail.startswith("MARGINAL. Is this power wiring, or control, signal or communications "
                                            "wiring?"))
        self.assertIn("prints no voltage", c.detail)
        self.assertEqual(checks(vd(**dict(e, jurisdiction="Wheaton", circuit_kind="power")), "Wheaton")
                         ["Wiring method in Wheaton"].state, "fail")
        sig = checks(vd(**dict(e, jurisdiction="Wheaton", circuit_kind="control, signal or communications")),
                     "Wheaton")["Wiring method in Wheaton"]
        self.assertEqual(sig.state, "marginal")
        self.assertIn("Articles 335, 724, 725, 760, 770, 800, 810, 820, 830 and 840", sig.detail)
        known = ohmni_calc.run("continuous-load", dict(ROUND4_C, jurisdiction="Wheaton", wiring_method="ENT"))
        self.assertEqual(checks(known, "Wheaton")["Wiring method in Wheaton"].state, "fail")
        with self.assertRaises(ValueError):
            vd(**dict(e, jurisdiction="Wheaton", circuit_kind="signal"))
        with self.assertRaises(ValueError):            # nothing on this run reads it
            vd(jurisdiction="Wheaton", conduit="EMT", circuit_kind="power")
        cs = vd(**dict(e, jurisdiction="Carol Stream", circuit_kind="control, signal or communications"))
        self.assertIn("cable tray", checks(cs, "Carol Stream")["Wiring method in Carol Stream"].detail)

    # item 5: no requirement word the cited section does not print
    def test_lisle_approval_is_not_in_writing(self):
        r = vd(jurisdiction="Lisle", conduit="MC", length_ft=7)
        c = checks(r, "Lisle")["Wiring method in Lisle"]
        self.assertNotIn("in writing", c.detail)
        import pathlib
        text = pathlib.Path(local_codes.__file__).read_text(encoding="utf-8")
        self.assertEqual(text.count("in writing"), 3)   # Itasca 150.31 (twice) and West Chicago 4-5(c)(3) print it


R6_G = dict(occupancy="commercial", ocpd_amps=20, material="al", raceways=1, phases_upsized="no")
R6_B = dict(occupancy="commercial", bonding_for="transformer secondary", secondary_conductor_size="6",
            secondary_sets=1, secondary_material="cu", material="al")
R6_V = dict(system="1ph", volts=120, amps=1, power_factor=1, length_ft=5, material="cu", size="12", conduit="EMT",
            sets=1, target_percent=3)
R6_C = dict(continuous_amps=1, noncontinuous_amps=0, circuit_amps=20, material="cu", feeds="more than one outlet")
R6_W = dict(material="cu", size="12", ambient_c=30, ccc=3, continuous_amps=1, noncontinuous_amps=0,
            rooftop_in_sun="no", nipple="no", wet_location="no")
_CABLES = {"NM": "nonmetallic-sheathed", "NMX": "nonmetallic extension", "AC": "armored", "MC": "metal-clad",
           "UF": "underground feeder", "TC": "tray cable"}
_RACEWAYS = {"NMW": "nonmetallic wireway", "SNR": "surface nonmetallic raceway", "FMC": "flexible metal conduit",
             "LFMC": "liquidtight flexible metal conduit", "LFNC": "liquidtight flexible nonmetallic conduit",
             "FMT": "flexible metallic tubing", "EMT": "electrical metallic tubing",
             "ENT": "electrical nonmetallic tubing", "RMC": "rigid metal conduit", "RNC": "rigid nonmetallic conduit",
             "IMC": "intermediate metal conduit", "HDPE": "high density polyethylene conduit"}


def _variants(abbr, long_, cable):
    tail = " cable" if cable else " conduit"
    out = [abbr, long_, abbr + " cable", abbr + " conduit"]
    if not long_.endswith(("cable", "conduit")):
        out.append(long_ + tail)
    return out


def _verdict(r, town):
    return sorted((c.name, c.state) for c in all_checks(r, town) if c.name.startswith("Wiring method"))


class RoundSix(unittest.TestCase):
    """astra_build4.md, round six: one decision, one place."""

    # item 1: the answer's words come from the same verdict as the check
    def test_answer_never_says_not_allowed_without_a_failed_check(self):
        towns = [k for k, rec in local_codes.TOWNS.items()
                 if (rec["aluminum"] is not None or isinstance(rec["min_size"], dict))
                 and not rec.get("amendments_unkeyed")]
        for key in towns:
            name_ = local_codes.TOWNS[key]["name"]
            runs = []
            for calc in REGISTRY:
                e = example(calc)
                for d in (e, to_aluminum(e)):
                    runs.append((calc, d))
            runs += [("grounding", R6_G), ("grounding", R6_B)]
            for calc, d in runs:
                r = ohmni_calc.run(calc, dict(d, jurisdiction=key, occupancy="commercial"))
                states = {c.name: c.state for c in all_checks(r, name_)}
                # two checks may share a name (a failed phase wire and an asked ground): any failed one counts
                failed = {c.name for c in all_checks(r, name_) if c.state == "fail"}
                for k, v in r.answer.items():
                    if not isinstance(v, str) or v.startswith("not offered in"):
                        continue
                    if f"not allowed in {name_}" in v:
                        self.assertIn("Aluminum in " + name_, failed, (key, calc, k, v))
                    if f"under {local_codes._pos(name_)} minimum of" in v:
                        self.assertTrue(states.get("Wire size in " + name_) in ("fail", "marginal"),
                                        (key, calc, k, v))
        for town in ("Lisle", "Hinsdale", "Itasca"):
            for d in (R6_G, R6_B):
                r = ohmni_calc.run("grounding", dict(d, jurisdiction=town))
                self.assertFalse([v for v in r.answer.values() if "not allowed" in str(v)], town)

    # item 2: every conductor the calculator sizes reaches the check with its size
    def test_bonding_jumper_size_reaches_the_check(self):
        wh = ohmni_calc.run("grounding", dict(R6_B, jurisdiction="Wheaton"))
        self.assertFalse([c for c in all_checks(wh, "Wheaton") if "What size" in c.detail])
        self.assertFalse([c for c in all_checks(wh, "Wheaton") if c.state != "pass"])
        cs = ohmni_calc.run("grounding", dict(R6_B, jurisdiction="Carol Stream", secondary_conductor_size="250",
                                              secondary_material="al"))
        c = checks(cs, "Carol Stream")["Aluminum in Carol Stream"]
        self.assertEqual(c.state, "fail")
        self.assertIn("bonding jumper (#2)", c.detail)

    # item 3: one vocabulary, no location from a name
    def test_cable_name_is_never_a_location(self):
        for word in ("UF", "underground feeder cable", "underground feeder cable indoors"):
            r = vd(**dict(R6_V, jurisdiction="Wheaton", conduit=word, nm_use="permanent"))
            c = checks(r, "Wheaton")["Wiring method in Wheaton"]
            self.assertTrue(c.detail.startswith("MARGINAL. Is the UF cable on this run inside the building?"), word)
        buried = vd(**dict(R6_V, jurisdiction="Wheaton", conduit="UF direct burial", nm_use="permanent"))
        self.assertEqual(checks(buried, "Wheaton")["Wiring method in Wheaton"].state, "pass")
        for word in ("NMX", "NMX cable"):
            r = ohmni_calc.run("continuous-load", dict(R6_C, jurisdiction="Wheaton", wiring_method=word))
            self.assertEqual(_kinds_in(r, "Wheaton"), {"nonmetallic extensions"}, word)
        for town, word in (("Woodridge", "NMW"), ("Lisle", "LFNC")):
            vd(**dict(R6_V, jurisdiction=town, conduit=word))          # accepted, as the long names are

    def test_every_spelling_same_kind_same_verdict(self):
        calcs = (("voltage-drop", lambda w: dict(R6_V, conduit=w), True),
                 ("continuous-load", lambda w: dict(R6_C, wiring_method=w), True),
                 ("fault-current", lambda w: dict(example("fault-current"),
                                                  segments=[dict(sg, conduit=w)
                                                            for sg in example("fault-current")["segments"]]), True),
                 ("wire-derating", lambda w: dict(R6_W, insulation=w), False),
                 ("conduit-fill", lambda w: dict(ROUND4_F, conduit_type=w), False),
                 ("offset-bend", lambda w: dict(ROUND4_O, conduit_type=w), False))
        methods = [(a, l_, True) for a, l_ in _CABLES.items()] + [(a, l_, False) for a, l_ in _RACEWAYS.items()]
        for town in ("Glendale Heights", "Lisle"):
            for calc, make, must_accept in calcs:
                for abbr, long_, cable in methods:
                    outcomes = {}
                    for w in _variants(abbr, long_, cable):
                        try:
                            r = ohmni_calc.run(calc, dict(make(w), jurisdiction=town, occupancy="residential"))
                        except ValueError:
                            outcomes[w] = None
                            continue
                        outcomes[w] = (_kinds_in(r, town), tuple(_verdict(r, town)), next(iter(
                            v for k, v in r.answer.items() if not k.startswith(("In ", town)))))
                    got = [o for o in outcomes.values() if o is not None]
                    if must_accept and (outcomes.get(abbr) is not None or outcomes.get(long_) is not None):
                        self.assertFalse([w for w, o in outcomes.items() if o is None], (town, calc, abbr, outcomes))
                    for o in got[1:]:
                        self.assertEqual(o, got[0], (town, calc, abbr, outcomes))

    # item 4: USE follows the town's own words
    def test_use_only_where_the_town_reaches_article_338(self):
        for town in ("Lisle", "Naperville"):           # Type SE only
            for ins in ("USE", "USE-2"):
                r = ohmni_calc.run("wire-derating", dict(R6_W, jurisdiction=town, insulation=ins))
                self.assertFalse([c for c in all_checks(r, town) if c.state != "pass"], (town, ins))
        for town in ("Downers Grove", "Burr Ridge"):    # Article 338, or SE and USE by name
            r = ohmni_calc.run("wire-derating", dict(R6_W, jurisdiction=town, insulation="USE-2"))
            self.assertTrue([c for c in all_checks(r, town) if c.state == "marginal"], town)

    # item 5: an approval exception makes over-length a question; no exception, it fails
    def test_length_limits_follow_their_approval_words(self):
        r = vd(**dict(R6_V, jurisdiction="Lisle", occupancy="residential", length_ft=7,
                      conduit="liquidtight flexible nonmetallic conduit"))
        c = checks(r, "Lisle")["Wiring method in Lisle"]
        self.assertEqual(c.state, "marginal")
        self.assertIn("approved a longer run", c.detail)
        for key, rec in local_codes.TOWNS.items():
            for kind, rule in (rec["methods"] or {}).items():
                if rule.get("max_ft") is None:
                    continue
                approves = "approv" in rule["text"]
                self.assertEqual(bool(rule.get("over_max_ask")), approves, (key, kind))

    # item 6: Wheaton 362.10's whole list
    def test_wheaton_ent_list(self):
        r = vd(**dict(R6_V, jurisdiction="Wheaton", conduit="ENT", circuit_kind="control, signal or communications"))
        self.assertIn("Articles 335, 724, 725, 760, 770, 800, 810, 820, 830 and 840",
                      checks(r, "Wheaton")["Wiring method in Wheaton"].detail)


def _r7_jobs():
    from ohmni_calc import methods  # noqa: F401
    fc_ex = example("fault-current")
    ol_ex = example("one-line-study")

    def fc_job(w):
        return dict(fc_ex, segments=[dict(sg, conduit=w) for sg in fc_ex["segments"]])

    def ol_job(w):
        d = copy.deepcopy(ol_ex)
        d["buses"][0]["feeder"]["conduit"] = w
        return d

    def trap_job(w):
        d = example("trapeze-weight")
        for rw in d["raceways"]:
            rw["type"] = w
        return d
    return (("voltage-drop", lambda w: dict(R6_V, conduit=w, length_ft=100, amps=16),
             lambda r: r.answer["voltage drop"]),
            ("fault-current", fc_job, lambda r: tuple(v for k, v in r.answer.items() if k.startswith("fault current"))),
            ("one-line-study", ol_job, lambda r: tuple(v for k, v in r.answer.items() if "drop" in k)),
            ("continuous-load", lambda w: dict(R6_C, wiring_method=w),
             lambda r: (r.answer.get("wire"), r.answer.get("on a 20 A circuit"))),
            ("conduit-fill", lambda w: dict(ROUND4_F, conduit_type=w), lambda r: tuple(r.answer.items())),
            ("offset-bend", lambda w: dict(ROUND4_O, conduit_type=w), lambda r: tuple(r.answer.items())),
            ("pulling-tension", lambda w: dict(example("pulling-tension"), conduit_type=w),
             lambda r: tuple(r.answer.items())),
            ("trapeze-weight", trap_job, lambda r: tuple(r.answer.items())),
            ("parallel-rack", lambda w: dict(example("parallel-rack"), conduit_type=w),
             lambda r: tuple(r.answer.items())))


_PIPE_CALCS = ("conduit-fill", "offset-bend", "pulling-tension", "trapeze-weight", "parallel-rack")


class RoundSeven(unittest.TestCase):
    """astra_build5.md, round seven."""

    # item 1: a line carries only the verdict of the conductor it is
    def test_same_size_secondary_and_jumper_keep_their_own_verdicts(self):
        d = dict(occupancy="commercial", bonding_for="transformer secondary", secondary_conductor_size="6",
                 secondary_sets=1, secondary_material="al", material="al")
        for town in ("Lisle", "Hinsdale", "Itasca"):
            r = ohmni_calc.run("grounding", dict(d, jurisdiction=town))
            jumper = r.answer["supply-side bonding jumper"]
            self.assertNotIn("not allowed", jumper, town)
            self.assertIn("not allowed", r.answer["sized from"], town)     # the secondary's own verdict
            if town == "Lisle":
                self.assertNotIn("Lisle", jumper)
            else:
                self.assertIn("bonding jumper?", jumper, town)

    # item 2: only what is installed is judged
    def test_table_value_before_upsizing_is_not_judged(self):
        r = ohmni_calc.run("grounding", dict(jurisdiction="Wheaton", occupancy="commercial", ocpd_amps=60,
                                             material="al", raceways=1, phases_upsized="yes",
                                             original_phase_size="6", original_sets=1,
                                             installed_phase_size="4", installed_sets=1))
        # Table 8 areas: 16,510 x 41,740 / 26,240 = 26,262 cmil, over #6's 26,240, so #4 Al. The table's #8 Al,
        # which Wheaton limits, is not what is installed and is not judged.
        self.assertTrue(r.answer["equipment ground"].startswith("#4 Al"))
        self.assertFalse([c for c in all_checks(r, "Wheaton") if c.state != "pass"])
        self.assertNotIn("In Wheaton", r.answer)
        self.assertIn("from the table", r.table_lines)
        self.assertNotIn("Wheaton", r.answer["from the table"])

    # item 3: one resolver; every spelling gives the abbreviation's result; a made-up word is refused everywhere
    def test_one_resolver_every_spelling_every_calculator(self):
        from ohmni_calc import methods
        for calc, make, result in _r7_jobs():
            for kind, phrases in methods._PHRASES.items():
                spellings = list(phrases) + [w for w in (phrases[0] + " cable", phrases[0] + " conduit")
                                             if methods.try_kind(w) == kind]    # "tray cable" is TC, not TRAY
                if kind == "PVC" and calc in _PIPE_CALCS:        # the fill and bend tables need the schedule
                    spellings = [w + " schedule 40" for w in spellings]
                outcomes = {}
                for w in spellings:
                    try:
                        outcomes[w] = ("ok", result(ohmni_calc.run(calc, make(w))))
                    except ValueError as err:
                        outcomes[w] = ("refused", "not a raceway or cable word" in str(err))
                ref = outcomes[spellings[0]]
                for w, o in outcomes.items():
                    if ref[0] == "ok":
                        self.assertEqual(o, ref, (calc, kind, w))
                    else:
                        self.assertEqual(o[0], "refused", (calc, kind, w))
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run(calc, make("pvcx"))
            self.assertIn("not a raceway or cable word", str(cm.exception), calc)

    def test_no_calculator_keeps_its_own_word_matching(self):
        import pathlib
        import re as re_
        root = pathlib.Path(local_codes.__file__).parent
        for path in root.glob("calc_*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("tables.conduit_kind(", text, path.name)
            self.assertIsNone(re_.search(r"^(STEEL_WORDS|PVC_WORDS|_STEEL_WORDS|_PVC_WORDS|_OTHER_WORDS|_NM_TOKENS|"
                                         r"_RACEWAY|_CABLE60|_MORE_RACEWAY|COATED_WORDS)\s*=", text, re_.M),
                              path.name)

    def test_one_line_nmw_and_long_name_agree(self):
        d = dict(jurisdiction="Wheaton",
                 source=dict(name="T1", phase=3, transformer_kva=1500, secondary_volts=480, percent_impedance=5.75,
                             main_amps=2000, motor_load_amps=450),
                 buses=[dict(name="DP-1", interrupting_rating=42000, breaker_amps=800, phase=3, load_amps=480,
                             load_pf=0.85, feeder=dict(length_ft=650, material="cu", size="500", conduit="NMW",
                                                       sets=2))])
        a = ohmni_calc.run("one-line-study", d)
        d["buses"][0]["feeder"]["conduit"] = "nonmetallic wireway"
        b = ohmni_calc.run("one-line-study", d)
        self.assertEqual([(c.name, c.state) for c in a.checks if "drop" in c.name],
                         [(c.name, c.state) for c in b.checks if "drop" in c.name])
        self.assertEqual([c.name for c in a.checks if "drop" in c.name], ["DP-1 drop from the source: 2.45%"])

    def test_made_up_word_refused_in_continuous_load(self):
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("continuous-load", dict(R6_C, jurisdiction="Lisle", wiring_method="pvcx"))
        self.assertIn("EMT", str(cm.exception))


class RoundEight(unittest.TestCase):
    """astra_build6.md, round eight."""

    # item 1: every word accounted for; combinations are entries of their own; schedule is PVC's alone
    def test_generated_spellings_resolve_to_the_same_kind_and_schedule(self):
        from ohmni_calc import methods
        index = methods._INDEX
        for kind, phrases in methods._PHRASES.items():
            for ph in phrases:
                forms = {ph, ph.upper(), ph.title(), ph.replace(" ", "-"), ph.replace(" ", "/"),
                         ph.replace(" ", "")}
                for tail in (" conduit", " cable"):
                    if ph in methods.MATERIAL_WORDS or kind in ("RACEWAY", "WIREWAY"):
                        continue        # round nine: a bare material word takes no kind word of another sort
                    other = index.get((ph + tail).replace(" ", ""))
                    if other is None or other == ("kind", kind):
                        forms.add(ph + tail)
                for f in forms:
                    m = methods.resolve(f)
                    want = "RACEWAY" if kind == "WIREWAY" else kind      # "wireway" alone stays generic
                    self.assertEqual((m.kind, m.schedule), (want, 0), f)
                if kind == "PVC":
                    for sched in ("{p} 40", "{p}40", "{p}-40", "{p}/40", "{p} schedule 40", "{p} sch 40",
                                  "{p} sch40", "schedule 40 {p}", "{p} conduit schedule 40", "{P} SCH 40"):
                        f = sched.format(p=ph, P=ph.upper())
                        m = methods.resolve(f)
                        self.assertEqual((m.kind, m.schedule), ("PVC", 40), f)
        for bad in ("rigid plastic", "plastic rigid", "plastic", "galvanized", "galv", "steel conduit",
                    "galvanized conduit", "plastic conduit", "plastic pipe", "nonmetallic conduit", "nonmetallic",
                    "aluminum", "fiberglass", "metal"):
            with self.assertRaises(ValueError, msg=bad):        # round four: a material word is not a raceway
                methods.resolve(bad)
        for a, b in (("rigid", "pvc"), ("rigid", "nonmetallic"), ("rigid", "aluminum"), ("rigid", "steel")):
            want = methods.resolve(f"{a} {b}").kind
            self.assertEqual(methods.resolve(f"{b} {a}").kind, want, (a, b))
            self.assertEqual(methods.resolve(f"{b}-{a}").kind, want, (a, b))
        self.assertEqual(methods.resolve("PVC-coated rigid").kind, "RMC")
        self.assertTrue(methods.resolve("PVC-coated rigid").coated)
        self.assertEqual(methods.resolve("rigid").kind, "RMC")
        for bad in ("rigid 40", "rigid 80", "EMT 40", "pvcx", "steel EMT", "coated PVC", "PVC 40 80", "EMT PVC",
                    "MC NM", "rigid PVC steel", "EMT xyz", "aluminum PVC", "nonmetallic EMT", "40 rigid"):
            with self.assertRaises(ValueError, msg=bad):
                methods.resolve(bad)

    def test_astras_three_pvc_phrases(self):
        rows = [dict(size="6", count=7, insulation="THHN", compact="no")]
        for word in ("rigid PVC40", "rigid PVC 40", "nonmetallic rigid conduit schedule 40"):
            r = ohmni_calc.run("conduit-fill", dict(conduit_type=word, trade_size="1", conductors=rows))
            self.assertEqual(r.answer["fill"], "42.7%", word)
            self.assertEqual(r.answer["fits"], "no", word)
            self.assertEqual(r.answer["smallest pipe that works"], "1-1/4 inch PVC40", word)
            ref = vd(**dict(R6_V, conduit="PVC schedule 40", length_ft=100, amps=16))
            got = vd(**dict(R6_V, conduit=word, length_ft=100, amps=16))
            self.assertEqual(got.answer["voltage drop"], ref.answer["voltage drop"], word)
            self.assertEqual(local_codes._kind_of(word), "PVC", word)

    # item 2: the size they give is the one judged
    def test_supplied_size_is_judged_not_the_computed_minimum(self):
        g = ohmni_calc.run("grounding", dict(jurisdiction="Wheaton", occupancy="commercial", ocpd_amps=60,
                                             material="al", raceways=1, phases_upsized="no", ground_size="6"))
        self.assertFalse([c for c in all_checks(g, "Wheaton") if c.state != "pass"])
        self.assertIn("equipment ground", g.table_lines)
        self.assertNotIn("Wheaton", g.answer["equipment ground"])
        m = dict(example("motor-circuit"), material="al", hp=5, nameplate_fla=7.6, jurisdiction="Wheaton")
        picked = ohmni_calc.run("motor-circuit", m)                       # no wire given: #12 Al is the one pulled
        self.assertEqual(checks(picked, "Wheaton")["Aluminum in Wheaton"].state, "fail")
        given = ohmni_calc.run("motor-circuit", dict(m, conductor_size="6"))
        self.assertNotIn("Aluminum in Wheaton", checks(given, "Wheaton"))
        self.assertIn("branch wire", given.table_lines)
        w = dict(example("wire-derating"), material="al", size="6", jurisdiction="Wheaton")
        ok = ohmni_calc.run("wire-derating", w)
        self.assertNotIn("Aluminum in Wheaton", checks(ok, "Wheaton"))
        short = ohmni_calc.run("wire-derating", dict(w, size="12"))      # their #12 Al: judged, and banned
        self.assertEqual(checks(short, "Wheaton")["Aluminum in Wheaton"].state, "fail")
        self.assertTrue(short.answer["smallest wire for the load"].startswith("not offered in Wheaton"))
        t = dict(kva=3, primary_volts=480, secondary_volts=120, phase=1, material="al", jurisdiction="Wheaton")
        xf = ohmni_calc.run("transformer", dict(t, secondary_conductor_size="4"))
        self.assertIn("secondary wire", xf.table_lines)
        self.assertNotIn("Wheaton", xf.answer["secondary wire"])


class RoundNine(unittest.TestCase):
    """astra_build7.md, round nine."""

    KIND_WORDS = ("wireway", "raceway", "gutter", "trough", "tray", "duct", "extension", "molding", "busway", "cable",
                  "tubing", "conduit", "pipe")
    MATERIALS = ("plastic", "nonmetallic", "metal", "metallic", "steel", "aluminum", "pvc", "fiberglass")

    # item 1: no kind word is dropped
    def test_reordered_and_comma_forms(self):
        from ohmni_calc import methods
        import itertools
        index = methods._INDEX
        for kind, phrases in methods._PHRASES.items():
            for ph in phrases:
                words = ph.split()
                if not 2 <= len(words) <= 3:
                    continue
                for order in itertools.permutations(words):
                    for joint in (" ", ", ", ","):
                        f = joint.join(order)
                        entry = index.get("".join(order))
                        if entry is not None and entry != ("kind", kind):
                            continue            # a different phrase of its own ("tray cable", "cable tray")
                        try:
                            got = methods.resolve(f).kind
                        except ValueError:
                            continue
                        want = "RACEWAY" if kind == "WIREWAY" else kind
                        self.assertEqual(got, want, (ph, f))

    def test_kind_word_with_material_is_its_own_entry_or_refused(self):
        from ohmni_calc import methods
        for kw in self.KIND_WORDS:
            for mat_ in self.MATERIALS:
                for f in (f"{mat_} {kw}", f"{kw} {mat_}", f"{kw}, {mat_}"):
                    try:
                        m = methods.resolve(f)
                    except ValueError:
                        continue
                    entry = methods._INDEX.get(f.replace(",", "").replace(" ", ""))
                    # accepted only as an entry of its own for that pair, and read as that entry's kind
                    self.assertIsNotNone(entry, f)
                    self.assertEqual(m.kind, entry[1] if entry[1] != "WIREWAY" else "RACEWAY", f)

    def test_astras_wireway_phrases_fail_in_wood_dale(self):
        fc_ex = example("fault-current")
        ol_ex = example("one-line-study")
        for word in ("wireway, plastic", "wireway, nonmetallic", "nonmetallic wireway"):
            self.assertEqual(local_codes._kind_of(word), "NMW", word)
            runs = [
                ohmni_calc.run("voltage-drop", dict(R6_V, conduit=word, jurisdiction="Wood Dale",
                                                    occupancy="commercial")),
                ohmni_calc.run("fault-current", dict(fc_ex, jurisdiction="Wood Dale", occupancy="commercial",
                                                     segments=[dict(sg, conduit=word) for sg in fc_ex["segments"]])),
                ohmni_calc.run("continuous-load", dict(jurisdiction="Wood Dale", occupancy="commercial", count=42,
                                                       amps_each=.35, noncontinuous_amps=0, circuit_amps=20,
                                                       material="cu", wiring_method=word,
                                                       feeds="more than one outlet"))]
            ol = copy.deepcopy(ol_ex)
            ol["buses"][0]["feeder"]["conduit"] = word
            runs.append(ohmni_calc.run("one-line-study", dict(ol, jurisdiction="Wood Dale", occupancy="commercial")))
            for r in runs:
                c = checks(r, "Wood Dale")["Wiring method in Wood Dale"]
                self.assertEqual(c.state, "fail", (word, r.calc))
                self.assertIn("378", c.detail)

    # item 2: a size shown only for comparison says so where they read it, in the worksheet, and in the JSON
    def test_comparison_sizes_are_labelled(self):
        g = ohmni_calc.run("grounding", dict(jurisdiction="Wheaton", occupancy="commercial", ocpd_amps=60,
                                             material="al", raceways=1, phases_upsized="no", ground_size="6"))
        self.assertIn("shown for comparison only", g.answer["equipment ground"])
        self.assertIn("the #6 Al you gave is the size checked", g.answer["equipment ground"])
        self.assertIn("Shown for comparison only: equipment ground", g.worksheet())
        d = g.to_dict()
        self.assertIn("equipment ground", d["for_comparison_only"])
        self.assertIn("equipment ground", d["answer"]["for comparison only"])
        m = ohmni_calc.run("motor-circuit", dict(example("motor-circuit"), material="al", hp=5, nameplate_fla=7.6,
                                                 conductor_size="6"))
        self.assertIn("shown for comparison only", m.answer["branch wire"])
        w = ohmni_calc.run("wire-derating", dict(example("wire-derating"), material="al", size="6"))
        self.assertNotIn("smallest wire for the load", w.answer)   # their wire carries it: no other size is shown
        xf = ohmni_calc.run("transformer", dict(kva=3, primary_volts=480, secondary_volts=120, phase=1,
                                                material="al", secondary_conductor_size="4"))
        self.assertIn("shown for comparison only", xf.answer["secondary wire"])
        same = ohmni_calc.run("grounding", dict(ocpd_amps=20, material="cu", raceways=1, phases_upsized="no",
                                                ground_size="12"))
        self.assertNotIn("for comparison only", same.answer)       # their size is the table size: nothing to compare


class EditionAndLines(unittest.TestCase):
    def test_every_town_run_names_its_code_and_the_not_checked_line(self):
        for key, rec in local_codes.TOWNS.items():
            r = run("power", jurisdiction=key)
            self.assertIn(local_codes._cap(rec["name"]), r.answer["code used"], key)
            self.assertIn(f"{rec['name']}, not checked", r.answer, key)
            self.assertIn("on hold" if rec.get("amendments_unkeyed") else "Only",
                          r.answer[f"{rec['name']}, not checked"], key)
            self.assertEqual(r.inputs["jurisdiction"], rec["name"], key)

    def test_edition_line_only_off_the_keyed_editions(self):
        # Lisle enforces 2023 and Glen Ellyn 2017: each runs its own edition's tables, so neither gets the line.
        lisle = run("power", jurisdiction="lisle")
        self.assertNotIn("edition", lisle.answer)
        self.assertEqual(lisle.table_edition, 2023)
        self.assertIn("2023 NEC", lisle.answer["code used"])
        glen = run("power", jurisdiction="glen ellyn")
        self.assertNotIn("edition", glen.answer)
        self.assertEqual(glen.table_edition, 2017)
        self.assertIn("2017 NEC", glen.answer["code used"])
        # Oakbrook Terrace enforces 2020, which this pack does not key: the 2023 tables run and the line says so.
        obt = run("power", jurisdiction="oakbrook terrace")
        self.assertEqual(obt.table_edition, 2023)
        self.assertIn("differences between 2023 and 2020 have not been keyed yet", obt.answer["edition"])
        self.assertTrue(any("2023 NEC tables" in w for w in obt.warnings))

    def test_off_a_local_run_nothing_changes(self):
        for name in REGISTRY:
            plain = run(name)
            self.assertNotIn("code used", plain.answer, name)
            self.assertFalse([t for t in plain.tables_used if t.startswith("local_")], name)

    def test_chicago_run_has_no_town_lines(self):
        r = run("voltage-drop", jurisdiction="chicago", conduit="MC")
        self.assertEqual(r.answer["code used"], chicago.CODE_USED)
        self.assertNotIn("edition", r.answer)
        self.assertFalse([c for c in r.checks if c.name.startswith("Local code")])

    def test_picture_stamp_only_when_the_town_fails_or_doubts(self):
        ok = run("voltage-drop", jurisdiction="naperville")
        plain = run("voltage-drop")
        self.assertEqual(ok.figure_svg, plain.figure_svg)
        bad = run("voltage-drop", jurisdiction="darien", material="al")
        self.assertIn('viewBox="0 0 900 612"', bad.figure_svg)
        self.assertIn("FAILS IN DARIEN: aluminum", bad.figure_svg)


if __name__ == "__main__":
    unittest.main()


def test_oakbrook_terrace_does_not_infer_the_missing_area_boundary():
    record = local_codes.TOWNS["oakbrook terrace"]
    services = " ".join(record["services"])
    assert "Confirm exactly 2,000 sq ft" in services
    assert "conflicts" in services
    cable = record["methods"]["AC"]["text"]
    assert "separate ground" in cable and "nonhabitable" in cable
