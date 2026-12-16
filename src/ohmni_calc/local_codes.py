"""Local electrical codes: the one front door for the City of Chicago and the DuPage County jurisdictions.

Every town rule here is data. A calculator never asks which town it is in: it asks this module (is a local code
on, what does it say about this wiring method, this aluminum, this wire size) and tells it what the job uses with
`uses(...)`. On a Chicago run every answer comes from chicago.py exactly as before, and `uses` does nothing, because
the calculators already apply Chicago's rules themselves. On a DuPage run the core calls `finish(result)` after the
calculator, and that turns what the job uses into the town's checks, answer lines and warnings.

Source of every DuPage record: the DuPage research of 2026-11-20 (FINDINGS.md, kept with the review inputs), read
from the town's code host or its own site on that date. Each record names the FINDINGS section it came from, so a
correction is a one-line data edit. Nobody has checked these entries against the printed codes: every record is
flagged unverified, as are the pack's other non-NEC tables (only the 56 NEC tables are signed, in verified.json and
verified_2023.json).

Rules: a rule FINDINGS marks unread, conflicting, or "none seen" is not keyed as allowed. It is left "unknown", and an
unknown rule that touches the job gives MARGINAL on a check named "Local code in <Town>" that leads with the question
to ask the building department. Where a town's amendments were read, a method they do not mention is the NEC as the
town adopted it.
"""
from __future__ import annotations

import datetime
import re

from . import chicago, methods, tables
from .core import edge_pct

READ_ON = "2026-11-20"
RECHECKED_ON = "2026-12-09"
PACK_EDITION = 2017

ALLOWED, LIMITED, NOT_ALLOWED, UNKNOWN = "allowed", "limited", "not allowed", "unknown"

KIND_NAMES = {
    "NM": "NM cable", "MC": "MC cable", "AC": "AC cable (BX)", "SE": "SE cable", "UF": "UF cable",
    "ENT": "ENT (smurf tube)", "PVC": "PVC conduit", "EMT": "EMT", "FMC": "flexible metal conduit",
    "LFMC": "liquidtight flexible metal conduit", "LFNC": "liquidtight flexible nonmetallic conduit",
    "RTRC": "fiberglass conduit (RTRC)", "IMC": "IMC", "RMC": "rigid metal conduit", "TRAY": "cable tray",
    "SNR": "surface nonmetallic raceway", "NMW": "nonmetallic wireway", "NMX": "nonmetallic extensions",
    "TC": "tray cable (TC)", "HDPE": "HDPE conduit", "FMT": "flexible metallic tubing (FMT)",
}


def R(status, text, section, max_ft=None, temp_only=False, when_volts=None, below=None, ask=None,
      over_max_ask=None, temp_ask=None, perm_ask=None, inside_only=False, circuit_exc=None, not_roof=False):
    """One keyed rule.

    status, text, section: what the town says, in plain English, and where. max_ft: a run-length limit the code
    sets. temp_only: the town allows the method for temporary wiring only (asked as nm_use); temp_ask is a question
    that still stands when it is temporary (special permission), perm_ask one that can still save permanent wiring
    (a listed assembly). when_volts: (">", 50) and the like, the voltage line the rule reaches; below is what stands on
    the other side ({"status", "text", "ask"}; the NEC as adopted when left out). ask: the rule allows the method only
    for a named use or with the building official's permission, so the run is MARGINAL with this question.
    over_max_ask: the code lets the town approve a longer run, so over the length it is MARGINAL with this question.
    inside_only: the rule reaches the method only inside a building; where the calculator knows the run is
    underground or outdoors it does not apply, and otherwise the run is MARGINAL asking where it is. circuit_exc:
    the rule excepts a kind of circuit and prints no voltage (see CX). not_roof: the town does not allow the method on
    a roof; where the calculator knows the run is on a roof (location "rooftop") it fails."""
    rule = {"status": status, "text": text, "section": section, "max_ft": max_ft, "temp_only": temp_only,
            "when_volts": when_volts, "below": below, "ask": ask, "over_max_ask": over_max_ask,
            "temp_ask": temp_ask, "perm_ask": perm_ask, "inside_only": inside_only, "circuit_exc": circuit_exc}
    if not_roof:
        rule["not_roof"] = True
    return rule


# A rule whose exception is a kind of circuit, with no voltage printed ("except low voltage wiring", "only for listed
# low-energy or communications conductors"). No voltage line is invented (round-five ruling, item 4). Where the
# calculator knows the circuit is power wiring the rule applies; otherwise circuit_kind is asked, exact words only.
CIRCUIT_KINDS = ("power", "control, signal or communications")


def CX(words, permits=None):
    """The circuit exception: the section's own words, and, where the section names the circuits it permits, the
    question that stays open even for a control, signal or communications circuit."""
    return {"words": words, "permits": permits}


def _deleted(section):
    return R(NOT_ALLOWED, "not adopted: the article is deleted", section)


def _gone(kinds, section):
    return {k: _deleted(section) for k in kinds}


# ------------------------------------------------------------------------------------------------------------------
# The records. One per jurisdiction.
# "findings": the FINDINGS.md section the record was first keyed from; "astra": the outside check that corrected it.
# "confirmed": "second read" (the outside check opened the code and graded or supplied the rules), "one read" (the
#   outside check could not open the code; the first reading stands), or "none" (nobody has read the amendments).
# "methods": None means the town has no keyed amendment rules: every method is unknown.
# "default": what a method the record does not list gets (None: allowed, the NEC as the town adopted it).
# "default_section": the section cited for such a method, where the amendments were read again against the code.
# "rechecked": what was read against the published text on RECHECKED_ON, carried into the table's believed_to_match.
# "by_occupancy": a method whose rule differs for residential and nonresidential work.
# "unkeyed": methods the record deliberately says nothing about.
# "aluminum": status, text, section, and optional banned_sizes, except_methods, and "reaches": "all" or the conductor
#   uses the town's words reach ("branch", "feeder", "service", "egc", "gec", "bonding"), with "unclear" naming uses
#   the words may or may not reach (MARGINAL with the question).
# "min_size": the smallest wire by occupancy, or None when no rule was read, or UNKNOWN.
# "services": requirement sentences for a calculator that touches a service, or None, or UNKNOWN.
# "drop_total": a voltage-drop limit the town makes code, percent, feeder and branch circuit together.
# "use_cable": True where the town deletes or prohibits Article 338 as a whole, or names USE, so a USE or USE-2
#   conductor is asked whether it is service-entrance cable. Where the town names Type SE only, it is not.
# ------------------------------------------------------------------------------------------------------------------

_UNKNOWN_TOWN = dict(methods=None, default=None, aluminum=None, min_size=UNKNOWN, services=UNKNOWN)
_ALL_TO_4_0 = tuple(tables.AWG_SIZES)

# Adoption dates follow the event named by each jurisdiction. The ordinance passage date
# is separate from the first job date it governs.
CHICAGO_ADOPTION = dict(
    name="Chicago", date_event="the permit was applied for", date_label="permit application",
    undated_note="Chicago's current Title 14E uses NEC 2017. Confirm the permit application date for historical work.",
    codes=[dict(
        edition=2017, starts="2018-03-01", passed="2017-09-06", ordinance="SO2017-5529",
        adopted="Chicago Municipal Code Title 14E, §14E-1-010",
        url="https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2669485",
        timing_url="https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2660509",
        local_rules_keyed=True,
    )],
)

TOWNS = {
    "unincorporated dupage": dict(
        use_cable=True,
        name="unincorporated DuPage County", findings="FINDINGS section 3", astra="astra_1.md sections 1 and 2",
        confirmed="second read",
        codes=[
            dict(edition=2020, starts="2022-01-01", until="2026-12-31", confirmed="second read", local_rules_keyed=True,
                 passed="2021-10-26", ordinance="DC-O-0099-21",
                 adopted="DuPage County Code, Chapter 8, Article VI, section 8-600(A) (2020 NEC)",
                 url="https://library.municode.com/il/dupage_county/codes/code_of_ordinances?nodeId=CH8BUCO_ARTVINAELCO2020_8-600ADRE",
                 timing_url="https://dupage.legistar.com/View.ashx?GUID=80CA8B17-2737-4F8A-8ED0-F023AB803BB1&ID=12424304&M=F"),
            dict(edition=2023, starts="2027-01-01", confirmed="second read", local_rules_keyed=True,
                 passed="2026-10-13", ordinance="DC-O-0039-26",
                 adopted="DuPage County Building Code 2027, Article V (2023 NEC), Ordinance DC-O-0039-26 "
                         "adopted October 13, 2026, effective January 1, 2027",
                 url="https://www.dupagecounty.gov/Document_Center/Department/Building%20and%20Zoning/Building%20Code%20Approved%2010-13-26.pdf",
                 adoption_url="https://dupage.legistar.com/LegislationDetail.aspx?FullText=1&GUID=88863051-967F-4DCB-9B1C-BA3DA6FBB9C1&ID=8258614&Options=&Search=",
                 timing_url="https://www.dupagecounty.gov/government/departments/building_and_zoning/building_and_permits/building_code.php"),
        ],
        methods=dict(
            _gone(("AC", "MC", "NM", "SE", "ENT", "LFNC", "NMW", "NMX", "SNR"),
                  "8-600(B)(1): Articles 320, 330, 334, 338, 356, 362, 378, 382, 388 have not been adopted; the 2023 "
                  "code keeps the same list"),
            PVC=R(LIMITED, "underground, or as the county approves. The 2020 code deletes 352.10 (A), (C), (D), (E), "
                  "(F) and (H) and keeps (G) underground, (J) residential low voltage and (K) other uses as "
                  "approved; the 2023 code deletes (A), (C), (D), (E), (F) and (G) and keeps (H) underground and (K) "
                  "as approved", "352.10 as amended"),
            EMT=R(LIMITED, "not in contact with earth, and not within or under floor slabs", "358.12(7) as amended"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="copper only: conductors of any other material, aluminum included, "
                      "are not permitted", section="310.1 and 310.2(B) as amended", reaches="all"),
        min_size=None,
        services=["A one- or two-family service disconnect is at least 200 A, three wire, one service per dwelling "
                  "unit, unless the building official grants an exception (230.79(C) as amended; the 2023 code adds "
                  "that the disconnect is at the meter)",
                  "Conduits in concentric or eccentric knockouts get bonding-type locknuts with bonding jumpers: "
                  "conduits larger than 1 in. under the 2020 code, and conduits 1 in. and larger under the 2023 "
                  "code (250.92(B)(5) as amended)"],
        rechecked="2020 code read on Municode (8-600); 2023 code read in the county's Building Code 2027 PDF",
    ),
    "naperville": dict(
        name="Naperville", findings="FINDINGS section 4, Naperville", astra="astra_1.md section 3",
        confirmed="one read", date_event="the plans were submitted", date_label="plan-submission",
        require_date=True, local_rules_date_scoped=True,
        codes=[
            dict(edition=2017, starts="2019-03-01", until="2026-03-31", passed="2018-12-04",
                 ordinance="18-141", adopted="Naperville Code §5-1F-1 (Ord. 18-141)",
                 url="https://naperville.legistar.com/View.ashx?GUID=CCC017D8-A6BF-491F-896D-49E54812C8E9&ID=6780563&M=F",
                 passage_url="https://naperville.legistar.com/View.ashx?M=M&ID=639712&GUID=6FA64931-8AAF-455F-8D6E-137DFD86FA70",
                 timing_url="https://web.archive.org/web/20190421182922/https://www.naperville.il.us/projects-in-naperville/building-codes/"),
            dict(edition=2023, starts="2026-04-01", passed="2026-02-17", ordinance="26-010",
                 adopted="Naperville Code §5-1F-1 (Ord. 26-010)",
                 url="https://naperville.legistar.com/LegislationDetail.aspx?GUID=AF549833-B48C-42B9-9C5D-3AFBA7573304&ID=7878054&Options=&Search=",
                 timing_url="https://www.naperville.il.us/businesses/development-resources/building-permits/",
                 local_rules_keyed=True),
        ],
        methods=dict(
            NM=R(NOT_ALLOWED, "allowed only for temporary wiring under Article 590 and low-voltage lighting under "
                 "30 V", "5-1F-4", temp_only=True, when_volts=(">=", 30),
                 below=dict(status=LIMITED, text="allowed under 30 V only for a low-voltage lighting system",
                            ask="Is this NM part of a low-voltage lighting system under 30 V?")),
            SE=R(NOT_ALLOWED, "allowed only for temporary wiring", "5-1F-4", temp_only=True),
            MC=R(ALLOWED, "not restricted by the city's amendments", "5-1F"),
            AC=R(ALLOWED, "not restricted by the city's amendments", "5-1F"),
            ENT=R(ALLOWED, "not restricted by the city's amendments", "5-1F"),
            PVC=R(ALLOWED, "not restricted by the city's amendments", "5-1F"),
            FMC=R(ALLOWED, "not restricted by the city's amendments", "5-1F"),
            LFMC=R(ALLOWED, "not restricted by the city's amendments", "5-1F"),
        ),
        aluminum=dict(status=ALLOWED, text="not restricted by the city's amendments", section="5-1F"),
        min_size=None, services=None,
    ),
    "wheaton": dict(
        name="Wheaton", findings="FINDINGS section 4, Wheaton", astra="astra_1.md section 4",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Wheaton Code sec. 22-50 (Ord. O-2025-04, 2-3-25)",
                    url="https://wheaton.il.us/1211/2023-National-Electrical-Code-Amendments")],
        methods=dict(
            NM=R(NOT_ALLOWED, "allowed only for temporary wiring", "334.10 as amended", temp_only=True),
            UF=R(NOT_ALLOWED, "allowed inside a building only for temporary wiring", "340.10(3) as amended",
                 temp_only=True, inside_only=True),
            ENT=R(NOT_ALLOWED, "allowed only as a raceway for listed low-energy or communications conductors",
                  "362.10 as amended",
                  circuit_exc=CX("listed low-energy or communications conductors",
                                 permits="Are these conductors of one of the kinds Wheaton's 362.10 permits in ENT: "
                                         "those of Articles 335, 724, 725, 760, 770, 800, 810, 820, 830 and 840?")),
        ),
        aluminum=dict(status=LIMITED, text="#8, #10 and #12 aluminum and aluminum-clad copper are not permitted. "
                                           "Confirm the treatment of copper-clad aluminum with Wheaton",
                      section="310.3(B) as amended", banned_sizes=("8", "10", "12"), reaches="all"),
        min_size=None,
        services=["The service disconnect is outside and integral with the meter, with exceptions for an "
                  "electrical room in buildings other than one- and two-family dwellings (230.70(A)(1) as amended)",
                  "The disconnect for a building fed from another is outside the building, or where the conductors "
                  "pass through it (225.31(B) as amended)"],
    ),
    "downers grove": dict(
        use_cable=True,
        name="Downers Grove", findings="FINDINGS section 4, Downers Grove", astra="astra_1.md section 5",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Downers Grove Code Sec. 10.601, as amended by Ord. 6124 (passed June 10, "
                    "2025), with the local amendments in Sec. 10.603",
                    url="https://agendadocs.downers.us/public/docs/agendas/2025/06_10_2025/ORD_2025-10777.pdf")],
        edition_note="Downers Grove also adopts the 2023 NEC's Articles 625 and 750 and Sections 220.57 and 220.70 "
                     "(Ord. 6124, passed June 10, 2025). Those 2023 sections are not keyed here.",
        methods=dict(
            _gone(("AC", "MC", "NM", "SE", "ENT", "NMX", "SNR", "TC"),
                  "10.603: Articles 320, 330, 334, 336, 338, 362, 382, 388 deleted"),
            FMC=R(LIMITED, "in lengths of 6 ft or less", "348.10 as amended", max_ft=6.0),
            LFMC=R(LIMITED, "in lengths of 6 ft or less", "350.10 as amended", max_ft=6.0),
            FMT=R(LIMITED, "in lengths of 6 ft or less", "360.10 as amended", max_ft=6.0),
            PVC=R(LIMITED, "for service conductors, Schedule 80 outside the foundation walls only (230.43 as "
                  "amended); in concrete and underground, RMC, IMC or rigid nonmetallic conduit", "300.2(C) as "
                  "amended"),
            EMT=R(LIMITED, "not in concrete or underground, where the code names RMC, IMC or rigid nonmetallic "
                  "conduit (300.2(C) as amended), and not for service conductors (230.43 as amended)",
                  "300.2(C) and 230.43 as amended"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="all conductors shall be copper; aluminum wiring is not permitted",
                      section="300.2(D) as amended", reaches="all"),
        min_size=None,
        services=["Service conductors run in rigid metal conduit, or in Schedule 80 PVC outside the foundation walls "
                  "(230.43 as amended)",
                  "Service conductors are no smaller than #3 copper (230.31(B) as amended)",
                  "No live service-entrance conductor runs more than 5 ft inside the building (230.70(D) as "
                  "amended). One main, except single-family construction may have up to two disconnects (230.71 "
                  "as amended)",
                  "A new single-family panel is at least 200 A with 40 circuits, other occupancies at least 100 A "
                  "with 20 circuits; a home built before August 16, 2016 and under 1,500 sq ft may upgrade to a "
                  "100 A, 20 circuit panel (220.40 as amended)"],
    ),
    "elmhurst": dict(
        use_cable=True,
        name="Elmhurst", findings="FINDINGS section 4, Elmhurst", astra="astra_1.md section 6",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Elmhurst Code sec. 24.04 and the Code Amendment Manual 2021 in 24.05 "
                    "(Ord. MCO-04-2023, 3-20-2023)",
                    url="https://library.municode.com/il/elmhurst/codes/code_of_ordinances?nodeId=CH24BUCO")],
        default=R(NOT_ALLOWED, "not allowed: new interior work is piped in rigid or EMT, with Greenfield whips up to "
                  "6 ft", "Code Amendment Manual Section 6, item 15"),
        methods=dict(
            _gone(("AC", "MC", "NM", "SE", "LFNC", "ENT", "NMW", "NMX", "SNR"),
                  "Code Amendment Manual Section 6, item 4: Articles 320, 330, 334, 338, 356, 362, 378, 382, 388 "
                  "deleted; BX is not permitted (item 15)"),
            RMC=R(ALLOWED, "the interior method the city names (rigid); rigid galvanized outside above ground",
                  "Section 6, items 10 and 15"),
            EMT=R(LIMITED, "exterior above-ground conduit, and service-entrance conduit to the first disconnect, have "
                  "to be rigid galvanized", "Section 6, items 10 and 15"),
            IMC=R(UNKNOWN, "does Elmhurst count IMC as the 'rigid' it names in Section 6, items 10 and 15, or does it "
                  "want rigid galvanized steel only?", "Section 6, items 10 and 15"),
            FMC=R(LIMITED, "inside, 1/2 in. minimum Greenfield whips up to 6 ft in new work. In existing closed "
                  "walls or inaccessible ceilings, bond a grounding wire at both boxes when over 6 ft. The "
                  "outdoor exception names liquidtight metal flex.", "Section 6, items 10 and 15",
                  ask="Is this flex an inside Greenfield whip, 1/2 in. or larger, in new work or an existing "
                  "closed wall or inaccessible ceiling?"),
            LFMC=R(LIMITED, "outside at generators or air conditioning condensers. Include a grounding conductor "
                   "when over 6 ft", "Section 6, item 10",
                   ask="Is this liquidtight metal flex outside at a generator or AC condenser, and how long is it?"),
            PVC=R(LIMITED, "exterior underground with at least 18 in. cover, or under interior concrete slabs. "
                  "Use grounded rigid galvanized conduit for slab and foundation wall penetrations. Exterior "
                  "above-ground conduit must be rigid galvanized", "Section 6, items 10, 13, 14 and 15"),
            UF=R(LIMITED, "exterior underground with a grounding conductor and at least 24 in. cover",
                 "Section 6, item 14"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="aluminum conductors are not permitted; all electrical conductors "
                      "shall be copper", section="Section 6, item 5", reaches="all"),
        min_size=None,
        services=["All service-entrance conductor conduit to the first disconnect enclosure is rigid galvanized "
                  "(Section 6, item 10)",
                  "Minimum service is 100 A with 20 positions. A home over 1,500 sq ft excluding the basement "
                  "requires at least 200 A with 30 positions "
                  "(Section 6, item 11)"],
    ),
    "lombard": dict(
        use_cable=True,
        name="Lombard", findings="FINDINGS section 4, Lombard", astra="astra_1.md section 7",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Lombard Code 150.060 and 150.066 (Ord. 8313, passed 12-5-24; 150.066 "
                    "amended by Ord. 8411, passed 12-4-25)",
                    url="https://library.municode.com/il/lombard/codes/code_of_ordinances?nodeId=TITXVLAUS_CH150BUCO_ARTVIIINAELCO2023")],
        methods=dict(
            _gone(("AC", "NM", "SE", "ENT"), "150.066(B): Articles 320, 334, 338, 362 deleted"),
            MC=R(LIMITED, "deleted where it runs more than 20 ft per circuit, and not for service wiring",
                 "150.066(B), Article 330, and 230.43 as amended", max_ft=20.0),
            FMC=R(LIMITED, "not approved as a general wiring method, and not for service wiring",
                  "348 and 230.43 as amended", ask="Is this flex used for something other than a general wiring "
                  "method, and off the service?"),
            LFMC=R(LIMITED, "not approved as a general wiring method, and not for service wiring",
                   "350 and 230.43 as amended", ask="Is this liquidtight flex used for something other than a general "
                   "wiring method, and off the service?"),
            PVC=R(LIMITED, "exterior underground only, unless the village gives Special Expressed Written "
                  "Permission", "352 as amended"),
            EMT=R(LIMITED, "not for service wiring", "230.43 as amended"),
            UF=R(LIMITED, "exterior underground; all other uses require Special Expressed Written Permission",
                 "340 as amended"),
            LFNC=R(LIMITED, "not for service wiring", "230.43 as amended"),
            RTRC=R(LIMITED, "not for service wiring", "230.43 as amended"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="branch circuits are copper only (210.19), service and feeder "
                      "conductors are copper (230.1), and the grounding electrode conductor is copper (250.64); "
                      "aluminum is allowed only as AA-8000 series outside, to feed an electric meter",
                      section="210.19, 230.1, 230.41 Ex. (4) and 250.64 as amended",
                      except_ask="Is this AA-8000 series aluminum, outside, feeding the electric meter?",
                      except_uses=("service",), reaches=("branch", "feeder", "service", "gec"),
                      unclear=("egc", "bonding")),
        min_size=None,
        services=["Service wiring may not be EMT, ENT, SE, MC, MI, FMC, LFMC, LFNC, HDPE, NUCC or RTRC (230.43 as "
                  "amended)", "Service and feeder conductors are copper (230.1 as amended)",
                  "The service disconnect is within 5 ft of where the service conduit or conductors enter "
                  "(230.70(A)(1) as amended)",
                  "The grounding electrode conductor is copper, in raceway (250.64 as amended)",
                  "Where the NEC and Lombard's amendments conflict, the more restrictive governs (150.066(A))"],
        rechecked="150.066 read on Municode; its history now ends with Ord. 8411 (12-4-25), and the keyed values "
                  "still match",
    ),
    "carol stream": dict(
        use_cable=True,
        name="Carol Stream", findings="FINDINGS section 4, Carol Stream", astra="astra_1.md section 8",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Carol Stream Code sec. 6-2-1 (Ord. 25-09-38, September 2, 2025, "
                    "effective October 6, 2025)",
                    url="https://codelibrary.amlegal.com/codes/carolstream/latest/carolstream_il/0-0-0-1731",
                    amendments_url="https://www.carolstream.org/home/showpublisheddocument/8982/638953369794770000")],
        methods=dict(
            _gone(("AC", "MC", "NM", "SE", "LFNC"), "Articles 320, 330, 334, 338, 356 as amended: prohibited"),
            TC=R(NOT_ALLOWED, "allowed only at 50 V and under", "336.10 as amended", when_volts=(">", 50)),
            ENT=R(NOT_ALLOWED, "allowed only to encase fiber or low-voltage wiring in cable tray",
                  "362.10 as amended",
                  circuit_exc=CX("fiber or low-voltage wiring in cable tray",
                                 permits="Is this ENT encasing fiber or low-voltage wiring in cable tray, the use "
                                         "Carol Stream's 362.10 names?")),
            PVC=R(LIMITED, "only the uses in 352.10 (B), (C), (E) and (H); underground (H) is direct burial or "
                  "encased in concrete, with a ground conductor below grade, and below-grade nonmetallic conduit "
                  "changes to metal before the riser, which is metal", "352.10 and 300.5(A) as amended"),
        ),
        aluminum=dict(status=LIMITED, text="conductors 4/0 AWG and smaller shall be copper",
                      section="310.3(B) as amended", banned_sizes=_ALL_TO_4_0, reaches="all"),
        min_size=None,
        services=["The service disconnect is outside, or inside nearest the point of entrance, no more than 5 ft "
                  "from the meter and no more than 6 ft above grade or the finished floor (230.70(A)(1) as amended)",
                  "Buildings and structures accessory to one- and two-family dwellings, townhouses and duplexes "
                  "built to the International Residential Code are fed from the primary residence unless the "
                  "building official approves otherwise (230.2 as amended)"],
        rechecked="the village's 2023 NEC amendment PDF (dated 10/6/2025), strike-through read from the page's "
                  "drawn lines: in 352.10, \"352.10(A) through (K)\" is struck and \"352.10 (B), (C), (E), and (H) "
                  "only\" stands",
    ),
    "addison": dict(
        name="Addison", findings="FINDINGS section 5, Addison", astra="astra_1.md section 9",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Addison Code sec. 6-102(J) (Ord. 26-10), amendments in 6-801 to 6-805",
                    url="https://www.addisonadvantage.org/Documents/Village%20of%20Addison%20Code/Chapter%206%20Building%20Code%20thru%206.1.2026.pdf")],
        default=R(NOT_ALLOWED, "not allowed: new work is in raceway (6-804(B)), of the metal kinds 6-805 prescribes",
                  "6-804(B) and 6-805", circuit_exc=CX("low-voltage wiring")),
        methods=dict(
            RMC=R(ALLOWED, "a prescribed metal raceway, also named for earth, concrete and weather", "6-805"),
            IMC=R(ALLOWED, "a prescribed metal raceway, also named for earth, concrete and weather", "6-805"),
            EMT=R(ALLOWED, "named by 6-805(A); in earth, concrete and weather the village names RMC, IMC and "
                  "nonmetallic methods", "6-805(A)"),
            UF=R(LIMITED, "new work is in raceway, except direct burial", "6-804(B)",
                 ask="Is this UF direct burial, which 6-804(B) excepts from the raceway rule?"),
            **{k: R(LIMITED, "6 ft at most", "6-805", max_ft=6.0) for k in ("FMC", "LFMC", "LFNC", "FMT", "MC", "AC")},
            PVC=R(LIMITED, "Schedule 40 in corrosive areas, and the nonmetallic methods the village names for "
                  "earth, concrete and weather exposure", "6-805"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="conductors are copper", section="6-804(A)", reaches="all"),
        min_size=None,
        services=["A dwelling service is at least 100 A, and 200 A over 2,000 sq ft (6-801(B) and (C))",
                  "New services are underground, with rigid metal conduit from the meter to the main (6-803)"],
    ),
    "burr ridge": dict(
        use_cable=True,
        name="Burr Ridge", findings="FINDINGS section 5, Burr Ridge", astra="astra_3.md section 8",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Burr Ridge Building Ordinance, Article VII, sec. 701.1 (effective "
                    "January 1, 2025)",
                    url="https://cms5.revize.com/revize/burrridge/Document%20Center/Government/Department/Community%20Development/Building%20%26%20Permits/BUILDING%20ORDINANCE%201225%20eff.%201_1_25.pdf")],
        source_note="Sec. 704.4 also prints \"Article 392 - Concealed Knob-and Tube Wiring\". The number and the "
                    "title do not match, so it is recorded as printed and not keyed for cable tray.",
        methods=dict(
            NM=R(NOT_ALLOWED, "prohibited (NM and NMC)", "704.4"),
            SE=R(NOT_ALLOWED, "prohibited (SE and USE)", "704.4"),
        ),
        unkeyed=("TRAY",),
        aluminum=dict(status=ALLOWED, text="no copper-only rule in the village's amendments", section="704.4"),
        min_size=None, services=None,
    ),
    "clarendon hills": dict(
        name="Clarendon Hills", findings="FINDINGS section 5, Clarendon Hills", astra="astra_3.md section 7",
        confirmed="one read",
        codes=[dict(edition=2023, adopted="Clarendon Hills Code 22.3 and 22.4 (Ord. 25-12-42, adopted December 15, "
                    "2025), effective February 1, 2026",
                    url="https://clarendonhills.municipalcodeonline.com/book?type=ordinances#name=22.3:_NATIONAL_ELECTRICAL_CODE",
                    timing_url="https://www.clarendonhills.us/152/Building-Permits")],
        question="Chapter 22.3 and 22.4 require job-specific checks, including wiring method and location, "
                 "six-foot limits for specified methods, the commercial #12 minimum with its low-voltage "
                 "exception, and the service entrance and disconnect provisions",
        amendments_unkeyed=True,
        **_UNKNOWN_TOWN,
    ),
    "lisle": dict(
        name="Lisle", findings="FINDINGS section 5, Lisle", astra="astra_2.md, Lisle", confirmed="second read",
        codes=[dict(edition=2023, adopted="Lisle Code 4-3-1, amendments in 4-3-2 (Ord. 2021-4942, amended Ord. "
                    "2026-5206, 3-16-2026)",
                    url="https://codelibrary.amlegal.com/codes/lisleil/latest/lisle_il/0-0-0-16419")],
        methods=dict(
            _gone(("AC", "NM", "UF", "ENT", "RTRC", "NMX", "TC", "FMT"),
                  "4-3-2: Articles 320, 334, 336, 340, 355, 360, 362, 382 deleted"),
            SE=R(UNKNOWN, "Lisle's code conflicts on SE cable: 4-3-2 deletes Type SE, and 110.5 as amended lets "
                 "service cable be aluminum. Is SE cable allowed, and where?", "4-3-2 and 110.5 as amended"),
            MC=R(LIMITED, "in lengths of 6 ft or less, unless the Authority Having Jurisdiction approves otherwise",
                 "330.10 as amended", max_ft=6.0, over_max_ask="Has the Authority Having Jurisdiction approved a longer run?"),
            FMC=R(LIMITED, "in lengths of 6 ft or less, unless the Authority Having Jurisdiction approves otherwise",
                  "348.10 as amended", max_ft=6.0, over_max_ask="Has the Authority Having Jurisdiction approved a longer run?"),
            LFMC=R(LIMITED, "in lengths of 6 ft or less, unless the Authority Having Jurisdiction approves otherwise",
                   "350.10 as amended", max_ft=6.0, over_max_ask="Has the Authority Having Jurisdiction approved a longer run?"),
            LFNC=R(LIMITED, "residential only, in lengths of 6 ft or less, unless the Authority Having Jurisdiction "
                   "approves otherwise", "356.10 as amended", max_ft=6.0,
                   ask="Is this residential work, or has the Authority Having Jurisdiction approved it?",
                   over_max_ask="Has the Authority Having Jurisdiction approved a longer run?"),
            PVC=R(LIMITED, "not concealed (352.10(A)) and not exposed (352.10(F)) unless the Authority Having "
                  "Jurisdiction approves; underground and the other uses stand", "352.10 as amended"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="conductors normally used to carry current shall be copper; SE cable may be aluminum",
                      section="110.5 as amended", except_methods=("SE",), reaches=("branch", "feeder", "service")),
        min_size=dict(residential="14", nonresidential="12", section="210.19 as amended",
                      text="#14 copper minimum on residential work and #12 copper on nonresidential work"),
        services=None,
    ),
    "bloomingdale": dict(
        name="Bloomingdale", findings="FINDINGS section 5, Bloomingdale", astra="astra_2.md, Bloomingdale",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Bloomingdale Code 10-4-1 and 10-4-2 (Ord. 2025-49, 10-27-2025)",
                    url="https://codelibrary.amlegal.com/codes/bloomingdaleil/latest/bloomingdale_il/0-0-0-6561")],
        methods=dict(
            _gone(("AC", "MC", "NM", "ENT"), "10-4-2: Articles 320, 330, 334, 362, use not permitted"),
            UF=R(LIMITED, "not installed as nonmetallic-sheathed cable; the rest of 340.10 stands",
                 "10-4-2, 340.10(4)"),
        ),
        aluminum=dict(status=ALLOWED, text="no copper-only rule in the village's amendments", section="10-4-2"),
        min_size=None, services=None,
    ),
    "wayne": dict(
        name="Wayne", findings="FINDINGS section 5, Wayne", astra="astra_3.md section 9", confirmed="second read",
        codes=[dict(edition=2023, adopted="Wayne Code 8-1-4(A) (Ord. 25-02, 4-1-2025)",
                    url="https://codelibrary.amlegal.com/codes/wayneil/latest/wayne_il/0-0-0-18054")],
        methods=dict(
            _gone(("AC", "MC", "NM", "ENT"), "8-1-4(B): Articles 320, 330, 334, 362, use not permitted"),
            UF=R(LIMITED, "not installed as nonmetallic-sheathed cable; the rest of 340.10 stands",
                 "8-1-4(B), 340.10(4)"),
        ),
        aluminum=dict(status=ALLOWED, text="no copper-only rule in the village's amendments", section="8-1-4"),
        min_size=None, services=None,
    ),
    "bartlett": dict(
        name="Bartlett", findings="FINDINGS section 5, Bartlett", astra="astra_1.md section 12",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Bartlett Code 9-1-2(A)(1) (Ord. 2026-62, 6-16-2026), amendments in "
                    "9-9-1 to 9-9-4",
                    url="https://codelibrary.amlegal.com/codes/bartlettil/latest/bartlett_il/0-0-0-8153")],
        methods=dict(
            {k: R(NOT_ALLOWED, "not allowed: any voltage 24 V and over shall be in a conduit system", "9-9-1, added",
                  when_volts=(">=", 24))
             for k in ("NM", "MC", "AC", "SE", "UF", "TRAY", "TC")},
            PVC=R(LIMITED, "rigid nonmetallic conduit below grade only, for commercial and industrial work",
                  "9-9-3"),
            FMC=R(LIMITED, "6 ft at most, and no more than two extensions", "9-9-4(M)", max_ft=6.0),
        ),
        aluminum=dict(status=UNKNOWN, text="Bartlett's table deletes 310.3(B), the aluminum and copper-clad "
                      "conductor section. Does that mean copper only?", section="9-9-1, 310.3(B)"),
        min_size=dict(residential=None, nonresidential="12", section="9-9-4(F)",
                      text="#12 minimum on commercial and industrial work, except controls",
                      except_circuit="controls"),
        services=["Rigid metal conduit from the meter socket to the panel (9-9-3)",
                  "Residential service 100 A up to 1,199 sq ft, 200 A from 1,200 to 3,400 sq ft, 400 A from 3,401 sq "
                  "ft; commercial and industrial at least 200 A (9-9-3)",
                  "A shunt trip on non-dwelling services, and two 8 ft ground rods (9-9-3)"],
    ),
    "bensenville": dict(
        use_cable=True,
        name="Bensenville", findings="FINDINGS section 5, Bensenville", astra="astra_2.md, Bensenville",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Bensenville Code 9-5-1 and 9-5-2 (Ord. 11-2024, 3-26-2024)",
                    url="https://codelibrary.amlegal.com/codes/bensenvilleil/latest/bensenville_il/0-0-0-6615")],
        methods=dict(
            _gone(("NM", "SE", "ENT", "NMX", "SNR"), "9-5-2: Articles 334, 338, 362, 382, 388 deleted in their "
                  "entirety"),
            FMC=R(LIMITED, "not for service wiring", "230.43 as amended"),
            LFNC=R(LIMITED, "exterior applications only", "230.43(16) as amended"),
            EMT=R(LIMITED, "not in concrete", "358.12(3) as amended"),
            IMC=R(LIMITED, "not in concrete", "342.10(B) as amended"),
            RTRC=R(LIMITED, "not for service wiring", "230.43 as amended"),
        ),
        by_occupancy={
            k: {"nonresidential": R(NOT_ALLOWED, f"not allowed: Article {art} is deleted, and 230.43(13) allows "
                                    "Type MC-AC cable for residential applications only", f"9-5-2, Article {art}"),
                "residential": R(UNKNOWN, f"Bensenville's code conflicts on {k} cable in a dwelling: 9-5-2 deletes "
                                 f"Article {art}, and 230.43(13) allows Type MC-AC cable for residential "
                                 "applications only. Is it allowed here?", f"9-5-2, Article {art} and 230.43(13)"),
                "ask": R(UNKNOWN, f"is this residential work? Bensenville deletes Article {art} (9-5-2), so {k} cable "
                         "is not allowed on nonresidential work, and its code conflicts for dwellings, where "
                         "230.43(13) allows Type MC-AC cable. Give occupancy as residential or nonresidential.",
                         f"9-5-2, Article {art} and 230.43(13)")}
            for k, art in (("MC", "330"), ("AC", "320"))},
        aluminum=dict(status=ALLOWED, text="no copper-only rule in the village's amendments", section="9-5-2"),
        min_size=None,
        services=["Service wiring may not be FMC, cablebus, wireway, busway, auxiliary gutter, MI, SE, NUCC or RTRC "
                  "(230.43 as amended)", "No sequence switching on services (230.71(A) as amended)",
                  "Nonresidential breakers are bolt-on (408.2.1.1, added)"],
    ),
    "wood dale": dict(
        name="Wood Dale", findings="FINDINGS section 5, Wood Dale", astra="astra_2.md, Wood Dale",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Wood Dale Code sec. 12.301(I), amendments in 12.410 (Ord. O-26-01, "
                    "2-5-2026)",
                    url="https://codelibrary.amlegal.com/codes/wooddaleil/latest/wooddale_il/0-0-0-38254")],
        methods=dict(
            _gone(("NM", "ENT", "NMW", "NMX", "SNR"), "12.410: Articles 334, 362, 378, 382, 388 deleted"),
            MC=R(ALLOWED, "not deleted by the city's amendments", "12.410"),
            AC=R(ALLOWED, "not deleted by the city's amendments", "12.410"),
        ),
        aluminum=dict(status=ALLOWED, text="no copper-only rule in the city's amendments", section="12.410"),
        min_size=None, services=None,
    ),
    "willowbrook": dict(
        name="Willowbrook", findings="FINDINGS section 5, Willowbrook", astra="astra_3.md section 6",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Willowbrook Code 4-2-27(A) (Ord. 25-O-30, 12-15-2025)",
                    url="https://codelibrary.amlegal.com/codes/willowbrookil/latest/willowbrook_il/0-0-0-3114")],
        methods=dict(
            _gone(("NM", "ENT"), "4-2-27: Articles 334 and 362 deleted"),
            EMT=R(LIMITED, "not in poured concrete on or below grade (RMC or IMC there), and not under concrete floor "
                  "slabs, below grade or outdoors", "4-2-27"),
            PVC=R(LIMITED, "no PVC emerges from the ground, a slab or encasement: it converts to galvanized rigid or "
                  "IMC at the required cover depth; not for service entry or service laterals",
                  "4-2-27(C)(5) and (6)"),
            MC=R(ALLOWED, "kept by the village's amendments", "4-2-27"),
            AC=R(ALLOWED, "kept by the village's amendments", "4-2-27"),
        ),
        aluminum=dict(status=ALLOWED, text="no copper-only rule in the village's amendments", section="4-2-27"),
        min_size=None,
        services=["PVC is not for service entry or service laterals, and exposed exterior conduit is RMC or IMC "
                  "only (4-2-27(C)(6))",
                  "Every distribution panel and subpanel has a main disconnect (4-2-27(C)(10))"],
    ),
    "roselle": dict(
        use_cable=True,
        name="Roselle", findings="FINDINGS section 5, Roselle", astra="astra_2.md, Roselle",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Roselle Code 6-26(13) and 6-27(13) (Ord. 2025-4413, 9-22-25)",
                    url="https://library.municode.com/il/roselle/codes/code_of_ordinances?nodeId=COOR_CH6BU")],
        methods=dict(
            _gone(("AC", "MC", "NM", "SE", "FMC", "ENT", "NMX", "SNR"),
                  "6-27(13): Articles 320, 330, 334, 338, 348, 362, 382, 388 deleted"),
            LFMC=R(LIMITED, "not for service wiring", "230.43 as amended"),
            LFNC=R(LIMITED, "not for service wiring", "230.43 as amended"),
            EMT=R(LIMITED, "not for service-entrance conductors, which are in rigid galvanized or rigid aluminum "
                  "conduit", "800.52 as printed in 6-27(13)"),
            PVC=R(LIMITED, "not for service-entrance conductors, which are in rigid galvanized or rigid aluminum "
                  "conduit", "800.52 as printed in 6-27(13)"),
        ),
        aluminum=dict(status=ALLOWED, text="no copper-only rule in the village's amendments", section="6-27(13)"),
        min_size=None,
        services=["All service-entrance conductors are in rigid galvanized or rigid aluminum conduit to the point "
                  "of disconnect (printed as 800.52 in 6-27(13))",
                  "Every service has a main breaker, with no sequence switching (800.52(2) as printed)",
                  "The disconnect is within 5 ft (230.70(A)(1) as amended)",
                  "A single-family service is at least 100 A with 30 positions up to 1,500 sq ft, 200 A with 40 to "
                  "3,499 sq ft, 400 A with 80 at 3,500 sq ft and up (220.82 as amended)"],
    ),
    "hanover park": dict(
        use_cable=True,
        name="Hanover Park", findings="FINDINGS section 5, Hanover Park", astra="astra_3.md section 10",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Hanover Park Code sec. 18-140, amendments in 18-141 (Ord. O-23-08, "
                    "2-2-2023; Ord. O-26-15, 7-16-2026)",
                    url="https://library.municode.com/il/hanover_park/codes/code_of_ordinances?nodeId=CH18BUBURE_ARTXVELCO")],
        default_section="18-141 does not list it",
        methods=dict(
            _gone(("AC", "MC", "NM"), "18-141(10) to (19): Articles 320, 322, 324, 326, 330, 332, 334, 335 and 337 "
                  "not permitted"),
            SE=R(NOT_ALLOWED, "not allowed: Article 338 (SE and USE) is not permitted, and no service entrance cable "
                 "is allowed", "18-141(19) and 230.11 as amended"),
            EMT=R(LIMITED, "not for any service entrance", "230.11 as amended"),
            FMC=R(LIMITED, "only for equipment connections, vibration isolation, or other uses the code specifically "
                  "permits; not a substitute for the permanent wiring raceway system", "18-141(20), Article 348",
                  ask="Is this flex an equipment connection or vibration isolation, and not part of the permanent "
                      "raceway system?"),
            PVC=R(LIMITED, "below grade only, 18 in. down with a ground conductor, changing to metal pipe before the "
                  "elbow that turns up; plastic pipe and boxes above grade only in special locations the building "
                  "official approves", "352.12(F) as amended"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="copper only, except on the utility side", section="310.3(B) as "
                      "amended", reaches="all"),
        min_size=None,
        services=["No EMT and no service-entrance cable on any service entrance (230.11 as amended)",
                  "No no-thread connectors on the line side of the service or main breaker (230.13 as amended)"],
        rechecked="18-140 and 18-141 read on Municode as amended by Ord. O-26-15; the prohibited methods are the "
                  "articles 18-141 lists, and a method it does not name follows the 2023 NEC",
    ),
    "winfield": dict(
        name="Winfield", findings="FINDINGS section 5, Winfield", astra="astra_3.md section 3",
        confirmed="second read",
        codes=[dict(edition=2023, adopted="Winfield Code 9-1-1(F) (Ord. 2024-11-19, 11-21-2024); 9-1-2 has no "
                    "electrical amendments",
                    url="https://codelibrary.amlegal.com/codes/winfieldil/latest/winfield_il/0-0-0-5569")],
        methods={},
        aluminum=dict(status=ALLOWED, text="Winfield makes no electrical amendments", section="9-1-2"),
        min_size=None, services=None,
    ),
    "west chicago": dict(
        name="West Chicago", findings="FINDINGS section 5, West Chicago", astra="astra_1.md section 11",
        confirmed="one read",
        codes=[dict(edition=2020, adopted="West Chicago Code Sec. 4-5 (Ord. 23-O-0029 sec. 1(D), 8-21-2023)",
                    url="https://library.municode.com/il/west_chicago/codes/code_of_ordinances?nodeId=COOR_CH4BUBURE")],
        default=R(LIMITED, "only with the city's written approval: new work is installed in 'rigid metallic tubing' "
                  "or surface metal raceway", "4-5(c)(3)", ask="Has West Chicago approved this method in writing?"),
        methods=dict(
            EMT=R(ALLOWED, "the city's 'rigid metallic tubing'", "4-5(c)(3)"),
            RMC=R(ALLOWED, "the city's 'rigid metallic tubing'", "4-5(c)(3)"),
            IMC=R(ALLOWED, "the city's 'rigid metallic tubing'; also named for underground", "4-5(c)(3)"),
            PVC=R(LIMITED, "Schedule 40 for exterior underground commercial and industrial work; other uses only "
                  "with the city's written approval", "4-5(c)(3)"),
        ),
        aluminum=dict(status=ALLOWED, text="no copper-only rule in the city's amendments", section="4-5"),
        min_size=None,
        services=["Residential service 100 A with #3 AWG under 2,300 sq ft, 200 A with #3/0 AWG over (230.42(D) as "
                  "amended)", "For an inside disconnect where the raceway lacks suitable fireproofing, check the "
                  "5 ft limit from entry (230.70(D) as amended)"],
    ),
    "villa park": dict(
        use_cable=True,
        name="Villa Park", findings="FINDINGS section 5, Villa Park", astra="astra_2.md, Villa Park",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Villa Park Code 7-601 to 7-606 (Ord. 4346, amended Ord. 4431, 9-9-24)",
                    url="https://library.municode.com/il/villa_park/codes/code_of_ordinances?nodeId=MUCO_CH7BUBURE")],
        methods=dict(
            _gone(("MC", "NM", "SE", "UF", "ENT", "NMX", "SNR"),
                  "7-604: Articles 330, 334, 338, 340, 362, 382, 388 deleted"),
            AC=R(ALLOWED, "Article 320 is not on the village's deleted list", "7-604"),
            PVC=R(LIMITED, "in concrete and underground; on a service, underground only; outside wiring is RMC or "
                  "IMC", "300.5(C), 230.43 and 225.10 as amended"),
            EMT=R(LIMITED, "not in concrete or underground (RMC, IMC or PVC there), not for outside wiring (RMC or "
                  "IMC), and not for services; fittings set screw or compression only",
                  "300.5(C), 225.10, 230.43 and 358.42 as amended"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="all conductors 2000 kcmil and smaller shall be copper",
                      section="7-604, 310.3 as amended", reaches="all"),
        min_size=dict(residential=None, nonresidential="12", when_volts=(">", 50), section="310.3(A) as amended",
                      text="#12 or larger on systems over 50 V, except in residential uses"),
        services=["Service conductors run in RMC, IMC, or PVC underground only (230.43 as amended)",
                  "Service conductors are at least #8 copper (230.23(B) and 230.31(B) as amended); a 100 A service "
                  "is #3 copper and a 200 A service #3/0 copper"],
    ),
    "westmont": dict(
        name="Westmont", findings="FINDINGS section 5, Westmont", astra="astra_2.md, Westmont",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Westmont Code 18-188(a) and 18-189 (Ord. 22-153, 11-3-2022)",
                    url="https://westmont.illinois.gov/DocumentCenter/View/2888/2022-11-03---CDD---Model-Code-Adoption-Amendments-Ordinance")],
        edition_note="Westmont's Ordinance 26-137 (August 20, 2026) amends Chapter 18: building and fire sections only, read on 2026-12-09; nothing electrical changes.",
        default=R(NOT_ALLOWED, "not allowed: all wiring shall be in metal conduit, except low voltage wiring",
                  "18-189(j)", circuit_exc=CX("low voltage wiring")),
        methods=dict(
            MC=R(UNKNOWN, "18-189(j) says all wiring shall be in metal conduit, except low voltage. Does that rule out "
                 "MC cable?", "18-189(j)"),
            AC=R(UNKNOWN, "18-189(j) says all wiring shall be in metal conduit, except low voltage. Does that rule out "
                 "AC cable?", "18-189(j)"),
            EMT=R(LIMITED, "not in concrete, not outdoors, and not on a service", "18-189(b)(2) and (k)"),
            RMC=R(ALLOWED, "metal conduit", "18-189(j)"),
            IMC=R(ALLOWED, "metal conduit", "18-189(j)"),
            FMC=R(ALLOWED, "metal conduit", "18-189(j)"),
            LFMC=R(ALLOWED, "metal conduit", "18-189(j)"),
            PVC=R(LIMITED, "in poured concrete only RMC, IMC or PVC is used; PVC may not emerge from below grade; an "
                  "underground service is Schedule 80 at 32 in.", "18-189(b), (c) and (k)"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="only copper wire shall be permitted", section="18-189(i)", reaches="all"),
        min_size=dict(residential=None, nonresidential="12", section="18-189(k)(8)",
                      text="#12 minimum on all commercial and industrial wiring, except low voltage wiring",
                      except_circuit="low voltage wiring"),
        services=["Minimum service on a commercial building is 100 A, single or three phase (18-189(d))",
                  "A residential service is 100 A under 2,000 sq ft and 200 A above, not counting electric heat "
                  "(18-189(m))",
                  "No EMT on a service; an underground service is Schedule 80 PVC at 32 in. (18-189(k))",
                  "The grounding electrode conductor is copper (250.62 and 250.64 as amended)"],
    ),
    "woodridge": dict(
        use_cable=True,
        name="Woodridge", findings="FINDINGS section 5, Woodridge", astra="astra_2.md, Woodridge",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Woodridge Code 8-1E-1, amendments in 8-1E-2 to 8-1E-12 (Ord. 2023-36, "
                    "11-2-2023)",
                    url="https://codelibrary.amlegal.com/codes/woodridgeil/latest/woodridge_il/0-0-0-7624")],
        default=R(NOT_ALLOWED, "not allowed: new work is in metal raceways", "8-1E-7"),
        methods=dict(
            _gone(("AC", "MC", "NM", "SE", "ENT", "NMX", "SNR", "TC"),
                  "8-1E-2: Articles 320, 330, 334, 336, 338, 362, 382, 388 deleted"),
            RMC=R(ALLOWED, "a metal raceway", "8-1E-7"),
            IMC=R(ALLOWED, "a metal raceway", "8-1E-7"),
            FMC=R(LIMITED, "with a ground wire", "8-1E-7"),
            LFMC=R(LIMITED, "with a ground wire", "8-1E-7"),
            PVC=R(LIMITED, "exterior underground, or approved locations with severe corrosive influences; never a "
                  "service entrance; RMC or IMC where less than 18 in. below grade", "352.10 as amended"),
            LFNC=R(LIMITED, "only with the building official's review and approval", "356.10 as amended",
                   ask="Has the building official reviewed and approved this LFNC?"),
            NMW=R(NOT_ALLOWED, "allowed for low voltage only", "378 as amended",
                  circuit_exc=CX("low voltage wiring")),
            UF=R(LIMITED, "340.10 (3), (4) and (6) are deleted", "340.10 as amended"),
            EMT=R(LIMITED, "not in wet or damp locations or in earth (358.12 as amended); in concrete Woodridge's "
                  "own sections conflict: 358.12 as amended in 8-1E-2 bans it, and 8-1E-7(C) allows EMT above grade "
                  "with a separate ground wire", "358.12 as amended and 8-1E-7(C)",
                  ask="Is any of this EMT in concrete, and if so which section does the building department "
                      "enforce: 358.12 as amended in 8-1E-2, or 8-1E-7(C)?"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="conductors shall be copper unless otherwise specified",
                      section="310.3(B) as amended", reaches="all"),
        min_size=dict(residential="14", nonresidential="12", section="8-1E-6",
                      text="#14 copper minimum on residential work and #12 on commercial and industrial work, except "
                           "lighting whips and controls",
                      except_circuit="controls", power_ask="Is this a lighting whip? The #12 minimum excepts lighting "
                                                             "whips."),
        drop_total=dict(percent=5.0, section="8-1E-6",
                        text="a maximum 5 percent voltage drop, feeder and branch circuit together"),
        services=["A new residential service is at least 200 A, 30 circuits, #3/0 (8-1E-12)",
                  "Service raceways are IMC or RMC, at least 1-1/4 in. at 100 A and 2 in. at 200 A (8-1E-12)",
                  "PVC is never a service entrance (352.10 as amended)",
                  "The grounding electrode conductor is copper, in RMC, IMC, EMT or approved cable armor (250.64(B) "
                  "as amended)"],
    ),
    "darien": dict(
        use_cable=True,
        name="Darien", findings="FINDINGS section 5, Darien", astra="astra_2.md, Darien", confirmed="second read",
        codes=[dict(edition=2020, adopted="Darien Code 4-1-6-1 and 4-1-6-2 (Ord. O-08-25, 2-18-2025)",
                    url="https://codelibrary.amlegal.com/codes/darienil/latest/darien_il/0-0-0-2120")],
        default=R(NOT_ALLOWED, "not allowed: all wiring is in metal conduit, EMT, IMC or RMC only, except low "
                  "voltage", "4-1-6-2(F)", circuit_exc=CX("low voltage wiring")),
        methods=dict(
            _gone(("AC", "NM", "SE", "UF", "ENT", "NMX"),
                  "4-1-6-2: Articles 320, 334, 338, 340, 362, 382 deleted"),
            MC=R(LIMITED, "concealed work in dry locations where conduit is not practical; exposed, no longer than "
                 "3 ft before converting to conduit", "4-1-6-2(Q), 330.10(A) as amended",
                 ask="Is this MC concealed in a dry location where conduit is not practical, with any exposed part 3 "
                     "ft or less?"),
            EMT=R(LIMITED, "not for electrical services, which are in rigid metal or intermediate metal conduit",
                  "4-1-6-2(B)"),
            RMC=R(ALLOWED, "named by 4-1-6-2(F)", "4-1-6-2(F)"),
            IMC=R(ALLOWED, "named by 4-1-6-2(F)", "4-1-6-2(F)"),
            FMC=R(LIMITED, "with an equipment grounding conductor inside, and no longer than 6 ft",
                  "4-1-6-2(BB)", max_ft=6.0),
            LFMC=R(LIMITED, "with an equipment grounding conductor inside, and no longer than 6 ft",
                   "4-1-6-2(BB)", max_ft=6.0),
            PVC=R(LIMITED, "in wet or corrosive areas, underground services and poured concrete; it transitions to "
                  "metal before it emerges; 352.10 (A), (C), (E), (F) and (H) are deleted, and (D) needs the "
                  "village's review", "4-1-6-2(C) to (F) and (U), 352.10 as amended"),
            RTRC=R(LIMITED, "355.10 (A), (C), (E) and (F) are deleted", "4-1-6-2(V)"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="all conductors shall be copper", section="4-1-6-2(A)", reaches="all"),
        min_size=None,
        services=["All services are in rigid metal or intermediate metal conduit; EMT is not used for electrical "
                  "services; rigid aluminum service conduit is above ground only (4-1-6-2(B))",
                  "Underground services may use RMC, IMC or PVC, and PVC transitions to metal before it emerges "
                  "(4-1-6-2(C) to (E))"],
    ),
    "hinsdale": dict(
        use_cable=True,
        name="Hinsdale", findings="FINDINGS section 5, Hinsdale", astra="astra_2.md, Hinsdale",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Hinsdale Code 9-6-1 to 9-6-8 (Ord. O2024-35, 12-17-2024)",
                    url="https://codelibrary.amlegal.com/codes/hinsdaleil/latest/hinsdale_il/0-0-0-7024")],
        default=R(NOT_ALLOWED, "not allowed: all work over 50 V is installed in RMC, IMC or EMT; MC is not on the "
                  "deleted list but that gives it no exception", "9-6-5", when_volts=(">", 50)),
        methods=dict(
            _gone(("AC", "NM", "SE", "ENT"), "9-6-4: Articles 320, 334, 338, 362 deleted"),
            RMC=R(ALLOWED, "named by 9-6-5", "9-6-5"),
            IMC=R(ALLOWED, "named by 9-6-5", "9-6-5"),
            EMT=R(ALLOWED, "named by 9-6-5", "9-6-5"),
            FMC=R(LIMITED, "as extensions not more than 6 ft long, with a separate equipment grounding conductor",
                  "9-6-5", max_ft=6.0),
            LFMC=R(UNKNOWN, "9-6-5 allows 6 ft extensions of flexible metal conduit. Does that include liquidtight "
                   "flexible metal conduit?", "9-6-5"),
            PVC=R(LIMITED, "not for above ground applications", "9-6-4"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="aluminum and copper-clad aluminum conductors are deleted from "
                      "Article 310", section="9-6-4", reaches=("branch", "feeder", "service"), unclear=("egc", "gec", "bonding")),
        min_size=None,
        services=["A residential service is at least 100 A with 20 spaces, unspliced THWN copper, in at least "
                  "1-1/4 in. threaded galvanized RMC or IMC (9-6-3)"],
    ),
    "glendale heights": dict(
        use_cable=True,
        name="Glendale Heights", findings="FINDINGS section 5, Glendale Heights", astra="astra_1.md section 10",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Glendale Heights Code 10-4-1 and 10-4-2 (Ord. 2025-53, 12-11-2025)",
                    url="https://codelibrary.amlegal.com/codes/glendalehtsil/latest/glendalehts_il/0-0-0-9144")],
        methods=dict(
            _gone(("NM", "SE", "UF", "LFNC", "ENT", "NMW", "NMX", "SNR", "RTRC", "TC", "HDPE"),
                  "10-4-2: Articles 334, 336, 338, 340, 353, 355, 356, 362, 378, 382, 388 deleted"),
            MC=R(LIMITED, "with a dedicated grounding conductor sized per Table 250.122", "330.108 as amended"),
            AC=R(LIMITED, "with a dedicated grounding conductor sized per Table 250.122", "320.108 as amended"),
            PVC=R(LIMITED, "only the uses in 352.10 (B) and (G) remain; it ends in rigid metal, is metallic through "
                  "the first bend, and carries a #12 minimum ground wire", "352.10 and 352.70 as amended"),
        ),
        aluminum=dict(status=LIMITED, text="all grounding conductors are copper (250-4(C)), and service conductors "
                      "are copper (230.23(B))", section="250-4(C) and 230.23(B) as amended",
                      reaches=("egc", "gec", "service")),
        min_size=None,
        services=["Service conductors are at least #3 copper, overhead and underground, in at least 1-1/4 in. rigid "
                  "heavy wall galvanized steel, IMC, or aluminum heavy wall conduit (230.23(B) and 230.31(B) as "
                  "amended); a new single-family detached service is at least 3/0 copper in 2 in. conduit",
                  "A new dwelling service is at least 100 A attached and 200 A detached (220-40 and 230-79(C) as "
                  "amended)",
                  "Only one conductor per breaker terminal; parallel sets each land on their own lug (240-84 as "
                  "amended), and the neutral is full size (240-23(a) as amended)"],
    ),
    "oak brook": dict(
        name="Oak Brook", findings="FINDINGS section 5, Oak Brook", astra="astra_3.md section 4",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Oak Brook Code 10-1-1(E), amendments in 10-1-2(E) (Ord. G-1219, "
                    "11-10-2022)",
                    url="https://codelibrary.amlegal.com/codes/oakbrookil/latest/oakbrook_il/0-0-0-6449")],
        methods=dict(
            NM=R(NOT_ALLOWED, "allowed only as temporary wiring by special permission of the authority having "
                 "jurisdiction, or where a listed assembly would lose its listing", "334.10 as amended",
                 temp_only=True,
                 temp_ask="Has the authority having jurisdiction given special permission for this temporary NM?",
                 perm_ask="Is this NM part of a listed assembly whose listing replacing it would void, terminated at "
                          "the closest reasonable point?"),
            ENT=R(NOT_ALLOWED, "not allowed where the voltage is over 50 V", "362.12(9) as amended",
                  when_volts=(">", 50),
                  below=dict(status=LIMITED, text="allowed at 50 V and under, within 362.12's other location limits")),
        ),
        aluminum=dict(status=ALLOWED, text="no copper-only rule in the village's amendments", section="10-1-2(E)"),
        min_size=None, services=None,
    ),
    "oakbrook terrace": dict(
        use_cable=True,
        name="Oakbrook Terrace", findings="FINDINGS section 5, Oakbrook Terrace", astra="astra_3.md section 5",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Oakbrook Terrace Code Chapter 158 (Ord. 24-46, 12-10-24, effective "
                    "January 15, 2025)",
                    url="https://library.municode.com/il/oakbrook_terrace/codes/code_of_ordinances?nodeId=TITXVLAUS_CH158ELCO")],
        methods=dict(
            _gone(("MC", "NM", "SE", "LFNC", "ENT", "NMX", "SNR", "TC"),
                  "158.02(Z): Articles 330, 334, 336, 338, 356, 362, 382, 388 deleted"),
            AC=R(LIMITED, "check concealed dry uses. Exposed only at terminations needing flexibility up to 24 in. "
                 "with a separate ground, or in accessible nonhabitable attic or roof spaces",
                 "320 as amended"),
            EMT=R(LIMITED, "not in concrete (only RMC, IMC or PVC there), not outdoors, and not for electrical "
                  "services", "158.03(B)(2) and (M)"),
            PVC=R(LIMITED, "may not emerge from below grade, a concrete slab or encasement: it converts to galvanized "
                  "rigid conduit first. Confirm conflicting service provisions with the city.", "158.03(B), (C) and (N)"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="all wire used in the city shall be copper type only",
                      section="158.03(R), and 250.62 as amended for the grounding electrode conductor",
                      reaches="all"),
        min_size=dict(residential=None, nonresidential="12", section="158.03(K)",
                      text="#12 minimum on all commercial and industrial wiring, except low voltage wiring",
                      except_circuit="low voltage wiring"),
        services=["Single-family living space excluding electric heat load, 100 A minimum under 2,000 sq ft, "
                  "200 A over. Confirm exactly 2,000 sq ft with the city (220.82 as amended). A commercial building is at "
                  "least 100 A, single or three phase (158.03(D))",
                  "No EMT on a service (158.03(M)). Confirm underground service requirements. Schedule 80 PVC at 32 in. "
                  "below grade (158.03(N)) conflicts with the additional rigid galvanized and IMC options in "
                  "(158.03(B)(3))",
                  "All wire is copper, the grounding electrode conductor included (158.03(R) and 250.62 as "
                  "amended). Rods alone do not suffice when utility water is available"],
        rechecked="158.02 and 158.03 read on Municode",
    ),
    "glen ellyn": dict(
        use_cable=True,
        name="Glen Ellyn", findings="FINDINGS section 5, Glen Ellyn", astra="astra_2.md, Glen Ellyn",
        confirmed="second read",
        codes=[dict(edition=2017, adopted="Glen Ellyn Code 4-2-4 (Ord. 6488, amended Ord. 6976, 8-22-2022)",
                    url="https://www.glenellyn.org/DocumentCenter/View/3469/Combined-Board-Approved-Version---082222---Clean")],
        methods=dict(
            _gone(("AC", "NM", "SE", "UF", "LFNC", "ENT", "NMW", "SNR"),
                  "4-2-4: Articles 320, 334, 338, 340, 356, 362, 378, 388 deleted"),
            MC=R(LIMITED, "Article 330 is not deleted; MC extends 20 ft at most", "330.12(3) as amended",
                 max_ft=20.0),
            PVC=R(LIMITED, "not for outdoor exposed work, and not on rooftops", "4-2-4", not_roof=True),
            EMT=R(LIMITED, "not on rooftops: rooftop conduit is rigid heavy wall galvanized RMC or IMC, supported "
                  "every 7 ft", "4-2-4", not_roof=True),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="all electrical conductors shall be copper, except the utility's "
                      "conductors", section="310.1(A) and 310.3 as amended", reaches="all"),
        min_size=dict(residential="14", nonresidential="12", section="310.3 as amended",
                      text="#14 minimum on residential work and #12 on commercial work, except remote control, low "
                           "energy power and signal circuits",
                      except_circuit="remote control, low energy power and signal circuits"),
        services=["An underground one-family service is at least 200 A, an overhead one 100 A (230.79(C) as "
                  "amended); a single-family home over 5,000 sq ft of occupiable area, not counting garages, gets "
                  "a 400 A service (230.23(D) as amended)",
                  "Service conductors run no more than 5 ft inside without overcurrent protection outside "
                  "(230.70(A)(4) as amended)",
                  "Grounding and bonding conductors are copper, and grounding electrode conductors run in raceway "
                  "(250.64(A) and (B) as amended)"],
    ),
    "itasca": dict(
        use_cable=True,
        name="Itasca", findings="FINDINGS section 5, Itasca", astra="astra_3.md section 2", confirmed="second read",
        codes=[dict(edition=2017, adopted="Itasca Code 150.05, revisions in 150.31",
                    url="https://codelibrary.amlegal.com/codes/itasca/latest/itasca_il/0-0-0-6344")],
        methods=dict(
            {k: R(LIMITED, "only if the Building Official approves it in writing", "150.31(C)",
                  ask="Has the Building Official approved it here in writing?")
             for k in ("AC", "MC", "NM", "SE", "PVC", "ENT", "NMW", "NMX", "SNR", "TC", "HDPE")},
            LFMC=R(LIMITED, "outside, only at the end of runs, 6 ft at most; outside wiring is RMC, IMC or EMT",
                   "225.10 as amended"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="aluminum is deleted from 110.5 and 310.106(B)",
                      section="110.5 and 310.106(B) as amended", reaches=("branch", "feeder", "service"), unclear=("egc", "gec", "bonding")),
        min_size=None,
        services=["All new services are underground, with one disconnect within the first 5 ft inside and no "
                  "sequence switching (150.31)",
                  "When several tenant spaces become one occupancy, their services are consolidated, unless the "
                  "special-condition exception applies (230.2(F) as amended)"],
    ),
    "warrenville": dict(
        name="Warrenville", findings="FINDINGS section 8, summary table only", astra="astra_3.md section 1",
        confirmed="second read",
        codes=[dict(edition=2020, adopted="Warrenville Code 8-8-1, amendments in 8-8-2 (O2023-01)",
                    url="https://codelibrary.amlegal.com/codes/warrenvilleil/latest/warrenville_il/0-0-0-6253")],
        methods=dict(
            _gone(("AC", "NM", "SE", "ENT", "LFNC"), "8-8-2: Articles 320, 334, 338, 362, 356 deleted"),
            MC=R(LIMITED, "only to lay-in and recessed fixtures, 6 ft at most", "330.10(A) as amended", max_ft=6.0,
                 ask="Is this MC run to a lay-in or recessed fixture?"),
            FMC=R(LIMITED, "not outdoors; in residential cavities, short approved lengths only",
                  "348.12 and 110.12(D) as amended"),
            PVC=R(LIMITED, "where it emerges, rigid metal extends 18 in. above and below grade; on a service, "
                  "underground only", "352.10(G) and 230.43 as amended"),
            EMT=R(LIMITED, "not in concrete, in direct contact with earth, or in exterior installations",
                  "358.12(7) as amended"),
        ),
        aluminum=dict(status=NOT_ALLOWED, text="conductors are copper only", section="310.3 as amended", reaches="all"),
        min_size=dict(residential=None, nonresidential="12", section="310.3 as amended",
                      text="#12 minimum on commercial and industrial wiring, except controls",
                      except_circuit="controls"),
        services=["Service conductors run in RMC or IMC, or PVC underground (230.43 as amended)"],
    ),
}

# Plain names an electrician says for a jurisdiction, past the town's own name.
ALIASES = {
    "unincorporated dupage county": "unincorporated dupage", "dupage county unincorporated": "unincorporated dupage",
}

for _key, _rec in TOWNS.items():
    tables.TABLES.setdefault("local_" + _key.replace(" ", "_"), {
        "basis": "rule",
        "believed_to_match": (f"{_rec['name']}: " + ("; ".join(c["adopted"] for c in _rec["codes"]) or
                                                     "no adopting section found")
                              + (". Local amendments reviewed for source guidance; automated checks remain open"
                                 if _rec.get("amendments_unkeyed") else
                                 f". Keyed from {_rec['findings']} (read {READ_ON}), corrected by the outside check in "
                                 f"{_rec['astra']}; confirmed: {_rec['confirmed']}")
                              + (f". Rechecked against the published text on {RECHECKED_ON}: {_rec['rechecked']}"
                                 if _rec.get("rechecked") else "")),
        "values": {"wiring methods": {k: f"{v['status']}: {v['text']} ({v['section']})"
                                      for k, v in (_rec["methods"] or {}).items()},
                   "aluminum": (_rec["aluminum"] or {}).get("text", UNKNOWN),
                   "minimum size": (_rec["min_size"] or {}).get("text", None) if isinstance(_rec["min_size"], dict)
                   else _rec["min_size"],
                   "services": _rec["services"],
                   "voltage drop": (_rec.get("drop_total") or {}).get("text"),
                   "confirmed": _rec["confirmed"]},
    })


# ------------------------------------------------------------------------------------------------------------------
# The run's state. The core sets it for one run and clears it after.
# ------------------------------------------------------------------------------------------------------------------
_STATE = {"town": None, "permit_date": None, "occupancy": None, "nm_use": None, "use_insulation": None,
          "circuit_kind": None, "circuit_read": False, "facts": []}
NM_USES = ("temporary", "permanent")
USE_ANSWERS = ("dual-rated", "service-entrance cable")
USE_ASK = ("Is this wire also marked RHW-2 or XHHW-2 (dual-rated building wire), or is it service-entrance cable? "
           "Give use_insulation as dual-rated or service-entrance cable.")

_OCC = {"residential": "residential", "dwelling": "residential", "home": "residential", "house": "residential",
        "single family": "residential", "multifamily": "residential", "apartment": "residential",
        "commercial": "nonresidential", "nonresidential": "nonresidential", "non residential": "nonresidential",
        "industrial": "nonresidential", "office": "nonresidential", "retail": "nonresidential",
        "institutional": "nonresidential", "school": "nonresidential"}


def _clean(value) -> str:
    text = re.sub(r"[.]", "", str(value).strip().lower())
    text = re.sub(r"\s+", " ", text.replace("du page", "dupage"))
    return text


def read(value):
    """'chicago', a DuPage key, or None for the plain NEC (2023 by default, or 2017). A name it does not know is refused by name, with the
    list of names it does know. It never picks a near match."""
    if value is None:
        return None
    text = _clean(value)
    if text in chicago._NAMES:
        return "chicago"
    if text in chicago._NEC:
        return None
    town = re.sub(r",?\s*(il|ill|illinois)$", "", text).strip()
    town = re.sub(r"^(the )?(village|city|town) of ", "", town).strip()
    if town in chicago._NAMES:
        return "chicago"
    town = ALIASES.get(town, town)
    if town in TOWNS:
        return town
    known = ", ".join(sorted(TOWNS))
    raise ValueError(f"jurisdiction is {value!r}. This pack recognizes Chicago and these DuPage County "
                     f"jurisdictions: {known}. Confirm the job's jurisdiction. For a separate national "
                     "study, omit the jurisdiction and give the intended nec_edition.")


def named_edition(value) -> int | None:
    """2017 or 2023 where the jurisdiction input names a plain NEC edition instead of a place, else None."""
    text = None if value is None else _clean(value)
    for edition in (2017, 2023):
        if text in {f"{edition}", f"nec {edition}", f"{edition} nec"}:
            return edition
    return None


def is_named_edition(value) -> bool:
    return named_edition(value) is not None


def read_permit_date(raw, rec) -> datetime.date | None:
    if raw in (None, ""):
        return None
    if not any(c.get("starts") or c.get("until") for c in rec["codes"]):
        raise ValueError(f"Input 'permit_date' is read only where a dated adoption is keyed. "
                         f"{rec['name']} has no dated adoption keyed here. Confirm the edition for this job "
                         "with the local building department before using a national study for comparison.")
    try:
        text = str(raw).strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            raise ValueError
        return datetime.date.fromisoformat(text)
    except ValueError:
        event = rec.get("date_event", "the permit was applied for")
        raise ValueError(f"Input 'permit_date' is {raw!r}. Give the date {event} as "
                         "year-month-day, like 2026-11-20. Ask the user.") from None


def begin(town, permit_date=None, occupancy=None, nm_use=None, use_insulation=None, circuit_kind=None) -> None:
    """Start a DuPage run. Off a town run, permit_date, occupancy and nm_use are refused by the core."""
    when = read_permit_date(permit_date, TOWNS[town])
    occ = None
    if occupancy not in (None, ""):
        occ = _OCC.get(re.sub(r"[-_]", " ", _clean(occupancy)))
        if occ is None:
            raise ValueError(f"Input 'occupancy' is {occupancy!r}. Give residential (a dwelling) or nonresidential "
                             "(commercial, industrial, office). Ask the user.")
    nm = None
    if nm_use not in (None, ""):
        nm = str(nm_use).strip().lower()
        if nm not in NM_USES:
            raise ValueError(f"Input 'nm_use' is {nm_use!r}. Give exactly \"temporary\" or \"permanent\": is the NM "
                             "cable temporary wiring, or the building's permanent wiring? Ask the user.")
    ui = None
    if use_insulation not in (None, ""):
        ui = str(use_insulation).strip().lower()
        if ui not in USE_ANSWERS:
            raise ValueError(f"Input 'use_insulation' is {use_insulation!r}. Give exactly \"dual-rated\" (the USE wire is "
                             "also marked RHW-2 or XHHW-2) or \"service-entrance cable\". Ask the user.")
    ck = None
    if circuit_kind not in (None, ""):
        ck = re.sub(r"\s+", " ", str(circuit_kind).strip().lower())
        if ck not in CIRCUIT_KINDS:
            raise ValueError(f"Input 'circuit_kind' is {circuit_kind!r}. Give exactly \"power\" or \"control, signal or "
                             "communications\". Ask the user what the circuit is.")
    _STATE.update(town=town, permit_date=when, occupancy=occ, nm_use=nm, use_insulation=ui, circuit_kind=ck,
                  circuit_read=False, facts=[])


def end() -> None:
    _STATE.update(town=None, permit_date=None, occupancy=None, nm_use=None, use_insulation=None, circuit_kind=None,
                  circuit_read=False, facts=[], table_lines=[])


# ------------------------------------------------------------------------------------------------------------------
# The front door.
# ------------------------------------------------------------------------------------------------------------------
def on() -> bool:
    """Is any local code on for this run: the City of Chicago or a DuPage jurisdiction?"""
    return chicago.on() or _STATE["town"] is not None


def town_on() -> bool:
    return _STATE["town"] is not None


def _rec():
    rec = TOWNS.get(_STATE["town"])
    if rec and not _keyed_rules_for_run(rec):
        return None
    return rec


def name() -> str:
    if chicago.on():
        return "Chicago"
    rec = _rec()
    return rec["name"] if rec else ""


def method(word, volts=None):
    """What the local code does with a wiring method named in words: (kind, status, text). Status is "allowed",
    "limited", "not allowed", "unknown" (a DuPage rule nobody has read, or one the town's own code contradicts), or
    "ask" (the rule turns on something the calculator cannot see: a voltage it was not given, a named use, a
    permission); (None, None, "") when the word names no method this pack keys, or off a local run. On a Chicago run
    this is chicago.method, word for word."""
    if chicago.on():
        return chicago.method(word)
    rec = _rec()
    if rec is None or word is None:
        return None, None, ""
    kind = _kind_of(word)
    if kind is None:
        return None, None, ""
    rule = _rule(rec, kind)
    if rule is None:
        return kind, None, rec.get("source_note", "")
    rule, vq = _at_volts(rule, volts)
    said = f"{rule['text']} ({rule['section']})"
    if vq:
        return kind, "ask", vq + " " + said
    if rule.get("ask") or rule.get("temp_only"):
        return kind, "ask", (rule.get("ask") or "Is this temporary wiring?") + " " + said
    return kind, rule["status"], said


# Words the calculators accept for a method that chicago._KINDS does not name. Checked first, so tray cable is not
# read as cable tray. Chicago's own reader is not changed.
# Words that cover more than one article (round five): the kinds each could mean. "rigid nonmetallic" (the older
# RNC) is PVC, HDPE or RTRC; "steel" pipe is EMT, IMC or rigid; "raceway", "conduit", "pipe" are any raceway.
GENERIC_KINDS = {"STEEL": ("EMT", "IMC", "RMC"), "NONMETALLIC": ("PVC", "HDPE", "RTRC"),
                 "RACEWAY": ("EMT", "IMC", "RMC", "PVC", "ENT", "HDPE", "RTRC", "FMC", "LFMC", "LFNC", "FMT")}


def _kind_of(word):
    """The method a word names, read by the pack's one reader (methods.resolve), the same reading every calculator
    makes. A generic word (steel, raceway, direct burial) names no method a town keys, and a word the reader does
    not know names none: the calculator has already refused it."""
    kind = methods.try_kind(word)
    return kind if kind in KIND_NAMES else None


def _rule(rec, kind):
    """The town's rule for a kind of method; None for a method the record deliberately says nothing about."""
    if kind in rec.get("unkeyed", ()):
        return None
    if kind in rec.get("by_occupancy", {}):
        by = rec["by_occupancy"][kind]
        return by.get(_STATE["occupancy"] or "ask")
    if rec["methods"] is None:
        return R(UNKNOWN, f"is {KIND_NAMES.get(kind, kind)} allowed, and with what limits?", rec["findings"])
    if kind in rec["methods"]:
        return rec["methods"][kind]
    if rec.get("default"):
        return rec["default"]
    return R(ALLOWED, f"{_pos(rec['name'])} amendments as read do not change it; the NEC as the town adopted it",
             rec.get("default_section", rec["findings"]))


_OPS = {">": (lambda v, x: v > x, "over"), ">=": (lambda v, x: v >= x, "at or over"),
        "<": (lambda v, x: v < x, "under"), "<=": (lambda v, x: v <= x, "at or under")}


def _volts_words(cond) -> str:
    op, x = cond
    return f"{_OPS[op][1]} {_fmt_ft(x)} V"


def _at_volts(rule, volts):
    """(the rule as it stands at this voltage, a question when the voltage decides it and is not known). A rule
    with a voltage line applies only on its side of the line; on the other side it is rule["below"], which is the NEC
    as adopted unless the record says otherwise."""
    cond = rule.get("when_volts")
    if not cond:
        return rule, ""
    if volts is None:
        return rule, (f"What voltage is this? The rule reaches only work {_volts_words(cond)}."
                      )
    if _OPS[cond[0]][0](float(volts), cond[1]):
        return rule, ""
    below = dict(rule.get("below") or {})
    out = R(below.get("status", ALLOWED),
            below.get("text", f"the rule reaches only work {_volts_words(cond)}, and this is {_fmt_ft(volts)} V; "
                              "the NEC as the town adopted it applies"),
            rule["section"], ask=below.get("ask"))
    return out, ""


def aluminum(use=None, size=None, method_word=None, volts=None):
    """(status, text) for aluminum conductors here. Status is "allowed", "limited" (a limit that does not reach this
    size or use), "not allowed", "unknown", or "ask" (an exception or a size the calculator cannot see decides it).
    `use` is "egc", "gec", "bonding", "service", "feeder" or "branch"; `size` a wire size; `method_word` the wiring
    method. Off a local run, and on a Chicago run, this is ("allowed", "")."""
    rec = _rec()
    if rec is None:
        return ALLOWED, ""
    al = rec["aluminum"]
    if al is None:
        return UNKNOWN, "are aluminum conductors allowed?"
    said = f"{al['text']} ({al['section']})"
    if method_word is not None and _kind_of(method_word) in al.get("except_methods", ()):
        return ALLOWED, said
    status = al["status"]
    if status == UNKNOWN:
        return UNKNOWN, said
    if al.get("banned_sizes"):
        if size is None:
            return "ask", f"What size is the aluminum? {_cap(said)}."
        status = NOT_ALLOWED if str(size) in al["banned_sizes"] else LIMITED
    reaches, unclear = al.get("reaches", "all"), tuple(al.get("unclear", ()))
    if reaches != "all":
        if use is None:
            if status == LIMITED:          # a rule only on some conductors, and this one is not named
                return "ask", f"Is this {_uses_words(reaches)}? {_cap(said)}."
        elif use == "current":             # a conductor with a load: not a ground, but which kind is not said
            named = [u for u in ("branch", "feeder", "service") if u in reaches]
            if len(named) == 3:
                status = NOT_ALLOWED
            elif named:
                return "ask", f"Is this {_uses_words(named)}? {_cap(said)}."
            else:
                return (LIMITED if status == LIMITED else ALLOWED), (
                    f"{said}; the words do not reach a current-carrying conductor")
        elif use in reaches:
            status = NOT_ALLOWED
        elif use in unclear:
            return "ask", (f"Do {_pos(rec['name'])} words reach {_uses_words((use,))}? {_cap(said)}. They name "
                           f"{_uses_words(reaches).replace(' or ', ' and ')}.")
        else:
            return (LIMITED if status == LIMITED else ALLOWED), (
                f"{said}; the words do not reach {_uses_words((use,))}")
    if status == NOT_ALLOWED and al.get("except_ask"):
        if use is not None and use != "current" and al.get("except_uses") and use not in al["except_uses"]:
            return NOT_ALLOWED, said
        return "ask", f"{al['except_ask']} {_cap(said)}."
    return status, said


_USE_WORDS = {"egc": "equipment grounding conductor", "gec": "grounding electrode conductor",
              "service": "service conductor", "bonding": "bonding jumper", "feeder": "feeder", "branch": "branch circuit"}


def _uses_words(uses) -> str:
    words = [_USE_WORDS.get(u, u) for u in uses]
    words = [("an " if w[0] in "aeiou" else "a ") + w for w in words]
    return ", ".join(words[:-1]) + (" or " if len(words) > 1 else "") + words[-1]


CIRCUIT_ASK = ("Is this power wiring, or control, signal or communications wiring? Give circuit_kind as power or "
               "control, signal or communications.")


def _circuit(circuit=None):
    """The circuit kind: what the calculator knows, else what the user gave as circuit_kind, else None."""
    if circuit is not None:
        return circuit
    _STATE["circuit_read"] = True
    return _STATE["circuit_kind"]


def min_size(occupancy=None, volts=None, circuit=None):
    """(smallest size or None, text, status, question). Status: "allowed" when the rule is settled by what is known,
    "ask" when something unseen decides it (the occupancy, the voltage, a named exception; the question says what),
    "unknown" when nobody has read the rule, None when no local rule reaches this work."""
    rec = _rec()
    if rec is None or rec["min_size"] is None:
        return None, "", None, ""
    ms = rec["min_size"]
    if ms == UNKNOWN:
        return None, "what is the smallest wire allowed on this work?", UNKNOWN, ""
    said = f"{ms['text']} ({ms['section']})"
    occ = occupancy or _STATE["occupancy"]
    floor = ms.get(occ) if occ else ms.get("nonresidential")
    qs = []
    if occ is None and ms.get("residential") != ms.get("nonresidential"):
        qs.append("Is this a dwelling or nonresidential work? Give occupancy as residential or nonresidential.")
    cond = ms.get("when_volts")
    if cond:
        if volts is None:
            qs.append(f"What voltage is this? The minimum reaches only work {_volts_words(cond)}.")
        elif not _OPS[cond[0]][0](float(volts), cond[1]):
            if ms.get("below_ask"):
                qs.append(ms["below_ask"])
            else:
                return None, said, None, ""
    if ms.get("except_circuit"):
        ck = _circuit(circuit)
        if ck is None:
            qs.append(f"{CIRCUIT_ASK} The minimum excepts {ms['except_circuit']}, and {ms['section']} prints no "
                      "voltage for it.")
        elif ck != "power":
            return None, said, None, ""
        elif ms.get("power_ask"):
            qs.append(ms["power_ask"])
    if floor is None and not qs:
        return None, said, None, ""
    return floor, said, ("ask" if qs else ALLOWED), " ".join(qs)


def drop_limit():
    """A voltage-drop limit the town makes code, as {"percent", "section", "text"}, or None. Chicago's limits stay in
    chicago.py, read by the calculators as before, so this is None on a Chicago run."""
    rec = _rec()
    if rec is None:
        return None
    return rec.get("drop_total")


def services():
    """The town's sentences about services, a list (empty when none are keyed), or UNKNOWN."""
    rec = _rec()
    if rec is None:
        return []
    return UNKNOWN if rec["services"] == UNKNOWN else list(rec["services"] or [])


def not_checked() -> str:
    """The "not checked" line for this run."""
    if chicago.on():
        return chicago.NOT_CHECKED
    rec = _rec()
    if rec is None:
        return ""
    if rec.get("amendments_unkeyed"):
        return (f"{_pos(_cap(rec['name']))} local checks are on hold. Verify wiring methods, conductor material "
                "and size, and service requirements for this job, along with the adopted edition and any table differences.")
    return (f"Only {_pos(rec['name'])} amendments that reach this pack's arithmetic and wiring-method words are applied: "
            "wiring methods and their length limits, aluminum, the smallest wire size, and the service sentences. "
            "Not checked: anything else the town amends (AFCI and GFCI, receptacles, boxes, grounding electrodes, "
            "low-voltage wiring, fire alarm, dwellings, permits and licensing), and any differences between the "
            f"{tables.active_edition()} NEC tables used here and the edition the town enforces.")


_PIPE_WORDS = {"EMT": "EMT", "IMC": "IMC", "RMC": "rigid metal conduit", "PVC40": "PVC schedule 40",
               "PVC80": "PVC schedule 80", "PVC": "PVC"}


def pipe_word(kind) -> str:
    """The front door's word for a pipe kind as tables.conduit_kind resolved it ("PVC40" is PVC schedule 40)."""
    return _PIPE_WORDS.get(str(kind), str(kind)) if kind not in (None, "") else None


def table_value(r, answer_key, what, checked) -> None:
    """A calculator marks an answer line that shows a size only for comparison: a table value it passed through, or a
    computed minimum beside the size the user gave. It is not a conductor on the job, so it gets no town verdict (rounds
    seven and eight), and the answer says so where the user reads it (round nine): the line itself says what the size is
    and which size is the one checked, the worksheet carries a step, and the JSON carries "for comparison only" in
    the answer and `for_comparison_only` at the top. This runs on every run, with or without a town."""
    lines = getattr(r, "table_lines", None)
    if lines is None:
        lines = r.table_lines = []
    if answer_key in lines:
        return
    lines.append(answer_key)
    if isinstance(r.answer.get(answer_key), str):
        r.answer[answer_key] = f"{r.answer[answer_key]} ({what}, shown for comparison only; {checked})"
    r.step(f"Shown for comparison only: {answer_key}", what, "", checked)
    r.answer["for comparison only"] = ", ".join(lines)


def uses(*, method=None, material=None, size=None, length_ft=None, use=None, volts=None, services=False,
         where="", picked=False, offer=False, answer_key=None, drop_pct=None, upstream_pct=None,
         drop_scope="run", resolved=None, location=None, insulation=None, circuit=None, maybe=None,
         maybe_all=False) -> None:
    """A calculator tells the front door what this job uses. On a DuPage run the core turns these into the town's
    checks after the calculator returns. Off a DuPage run, Chicago included, this does nothing.

    answer_key: the answer line, or lines, that ARE this conductor, tagged where the calculator writes them; only
    those lines carry this conductor's town words. Only conductors installed on the job are reported: a table value
    passed through on the way (a size before upsizing, a trial size) is not.
    picked: the size is one the calculator chose for the job, in the material the user gave; it is checked for aluminum
    and, below the town's minimum, raised in its answer line. offer: a size and material the answer only
    suggests (an aluminum alternative); the answer line is changed when the town does not allow it, and no check is
    made. drop_pct: (low, high) percent drop, high None when there is no top end; drop_scope "run" for one run
    (upstream_pct is the drop the user gave for the run ahead of or after it) or "feeders" for the feeders from the source.
    resolved: the method as the calculator resolved the word (its pipe kind), so a spelling the front door does not
    read still reaches the town rule. location: "underground", "outdoors" or "rooftop" where the calculator knows it;
    "rooftop" is outdoors, and also reaches a town rule that names roofs.
    insulation: the conductor insulation as given, so USE and USE-2 reach a town's Article 338 rule.
    circuit: "power" where the calculator knows the conductor is power wiring (a branch circuit or feeder with a
    load, a motor circuit, a transformer winding, a service), so a rule that excepts low-voltage or signal circuits
    applies without asking.
    maybe: the alternatives the user gave when they were not sure ("NMC or THWN-2"). A method that is only one of them is
    judged as that method, and anything short of a clean pass is MARGINAL, asking which it is (round five)."""
    if _STATE["town"] is None:
        return
    fact = dict(method=None if method in (None, "") else str(method), material=material,
                size=None if size in (None, "") else str(size), length_ft=length_ft, use=use, volts=volts,
                services=bool(services), where=str(where or ""), picked=bool(picked), offer=bool(offer),
                answer_key=(answer_key,) if isinstance(answer_key, str) else tuple(answer_key or ()),
                drop_pct=None if drop_pct is None else tuple(drop_pct),
                upstream_pct=upstream_pct, drop_scope=drop_scope,
                resolved=None if resolved in (None, "") else str(resolved), location=location,
                insulation=None if insulation in (None, "") else str(insulation), circuit=circuit,
                maybe=None if maybe in (None, "") else str(maybe), maybe_all=bool(maybe_all))
    if fact not in _STATE["facts"]:
        _STATE["facts"].append(fact)


# ------------------------------------------------------------------------------------------------------------------
# After the calculator: the town's verdicts.
# ------------------------------------------------------------------------------------------------------------------
def _codes_for_run(rec):
    return _codes_on_date(rec["codes"], _STATE["permit_date"])


def permit_date_for_run() -> datetime.date | None:
    return _STATE["permit_date"]


def _codes_on_date(codes, when):
    # A successor's start ends an open adoption. Explicitly overlapping or equally dated
    # records stay ambiguous. Leave the source records unchanged.
    starts = sorted({record["starts"] for record in codes if record.get("starts")})
    spans = []
    for record in codes:
        if when is not None and not (record.get("starts") or record.get("until")):
            # A newly added successor cannot establish when an undated predecessor began.
            continue
        successor = next((day for day in starts if day > record.get("starts", "")), None)
        if successor and not record.get("until"):
            end = datetime.date.fromisoformat(successor) - datetime.timedelta(days=1)
            record = dict(record, until=end.isoformat())
        spans.append(record)
    if when is None:
        return spans
    day = when.isoformat()
    return [
        record for record in spans
        if record.get("starts", "") <= day <= record.get("until", "9999-12-31")
    ]


def _keyed_rules_for_run(rec) -> bool:
    if _STATE["permit_date"] is None:
        return True
    codes = _codes_for_run(rec)
    return len(codes) == 1 and record_has_local_rules(rec, codes[0])


def record_has_local_rules(rec, code) -> bool:
    """Dated ordinances opt in to the town's keyed amendments for that adoption."""
    return code.get("local_rules_keyed", not (code.get("starts") or rec.get("local_rules_date_scoped")
                                               or rec.get("amendments_unkeyed")))


def adoption_for_run(rec=None, when=None) -> tuple[int | None, list[dict], str | None]:
    """Return the applicable base edition, its docket, and any unresolved timing for a town run."""
    if rec is None:
        rec, when = TOWNS[_STATE["town"]], _STATE["permit_date"]
    codes = _codes_on_date(rec["codes"], when)
    label = rec.get("date_label", "permit application")
    if when is None and (len(codes) > 1 or rec.get("require_date")):
        return None, codes, f"Give the {rec['name']} {label} date as permit_date to resolve the adopted edition."
    if len(codes) == 1:
        return codes[0]["edition"], codes, None
    return None, codes, f"Confirm the adopted edition for the {rec['name']} {label} date with the local building department."


def _size_below(have, floor) -> bool:
    try:
        return tables.size_index(have) < tables.size_index(floor)
    except (ValueError, KeyError, IndexError):
        return False


def _sz(size) -> str:
    size = str(size)
    if size in tables.KCMIL_SIZES:
        return f"{size} kcmil"
    return size if "/" in size else f"#{size}"


def _fmt_ft(x) -> str:
    return f"{x:.0f}" if abs(x - round(x)) < 1e-9 else f"{x:.1f}"


def _is_al(material) -> bool:
    return material is not None and str(material).strip().lower() in ("al", "aluminum", "aluminium")


def _method_verdict(rule, f, town, kname):
    """(state, detail) for one wiring-method fact: pass, fail, marginal, limit (said in the answer), or unknown."""
    where = f" on {f['where']}" if f["where"] else ""
    subject = _cap(f["where"] or "this run")
    said0 = f"{rule['text']} ({rule['section']})"
    if rule.get("not_roof") and f.get("location") == "rooftop":
        return "fail", f"In {town}, {kname}{where} is {said0}, and this run is on a roof."
    if rule.get("inside_only"):
        if f.get("location") in ("underground", "outdoors", "rooftop"):
            return "pass", _cap(f"{kname}{where}, {f['location']}: the rule reaches {kname} only inside a building "
                                f"({rule['section']}).")
        use_ = _STATE["nm_use"]
        if use_ == "temporary":
            return "pass", _cap(f"{kname}{where}, temporary wiring: {said0}.")
        return "marginal", (f"MARGINAL. Is the {kname}{where} inside the building? In {town}, {kname} is {said0}. "
                            + ("Outside or underground the rule does not reach it." if use_ == "permanent" else
                               "If it is inside, give nm_use as temporary or permanent."))
    if rule.get("temp_only"):
        use_ = _STATE["nm_use"]
        if use_ is None:
            return "marginal", (f"MARGINAL. Is the {kname}{where} temporary wiring or permanent? In {town}, {kname} "
                                f"is {said0}. Give nm_use as temporary or permanent.")
        if use_ == "temporary":
            if rule.get("temp_ask"):
                return "marginal", f"MARGINAL. {rule['temp_ask']} In {town}, {kname} is {said0}."
            return "pass", _cap(f"{kname}{where}, temporary wiring: {said0}.")
        if rule.get("perm_ask"):
            return "marginal", (f"MARGINAL. {rule['perm_ask']} If not, permanent {kname} fails: in {town}, {kname} is "
                                f"{said0}.")
    rule, vq = _at_volts(rule, f["volts"])
    said = f"{rule['text']} ({rule['section']})"
    if vq:
        return "marginal", f"MARGINAL. {vq} In {town}, {kname}{where} is {said}."
    cx = rule.get("circuit_exc")
    if cx and rule["status"] != ALLOWED:
        ck = _circuit(f.get("circuit"))
        if ck is None:
            return "marginal", (f"MARGINAL. {CIRCUIT_ASK} In {town}, {kname}{where} is {said}; {rule['section']} "
                                f"excepts {cx['words']}, and prints no voltage for it.")
        if ck != "power":
            if cx.get("permits"):
                return "marginal", (f"MARGINAL. {cx['permits']} In {town}, {kname}{where} is {said}.")
            return "pass", _cap(f"{kname}{where}, {ck} wiring: {rule['section']} excepts {cx['words']}.")
    if rule.get("temp_only"):
        return "fail", (f"In {town}, {kname}{where} is {said}, and this is permanent wiring"
                        + (f" at {_fmt_ft(f['volts'])} V" if rule.get("when_volts") and f["volts"] is not None else "")
                        + ". Run it in a method the town allows.")
    status = rule["status"]
    if status == UNKNOWN:
        return "unknown", rule["text"]
    if status == NOT_ALLOWED:
        return "fail", f"In {town}, {kname}{where} is {said}."
    if status == LIMITED:
        mx, length = rule.get("max_ft"), f["length_ft"]
        if mx is not None and length is not None and length > mx + 1e-9:
            if rule.get("over_max_ask"):
                return "marginal", (f"MARGINAL. {rule['over_max_ask']} {subject} is {_fmt_ft(length)} ft, over "
                                    f"{_pos(town)} {_fmt_ft(mx)} ft: {said}.")
            return "fail", (f"In {town}, {kname} is limited: {said}. {subject} is {_fmt_ft(length)} ft, over the "
                            f"{_fmt_ft(mx)} ft limit. Run it in a raceway {town} allows.")
        if rule.get("ask"):
            return "marginal", f"MARGINAL. {rule['ask']} In {town}, {kname}{where} is limited: {said}."
        if mx is not None and length is not None:
            return "pass", _cap(f"{kname}{where}, {_fmt_ft(length)} ft, within {_pos(town)} {_fmt_ft(mx)} ft limit: "
                                f"{said}.")
        return "limit", said
    return "pass", _cap(f"{kname}{where}: {said}.")


def finish(result, *, method_edition=None, edition_aware=False, table_edition=None) -> None:
    """Turn what the job uses into the town's checks, answer lines and warnings, and say which code was used."""
    rec = TOWNS.get(_STATE["town"])
    if rec is None:
        return
    town = rec["name"]
    r = result
    facts = _STATE["facts"]
    if r.calc == "commercial-service-study" and _STATE["occupancy"] == "residential":
        raise ValueError("The supplied occupancy is residential. This commercial service study covers "
                         "ordinary nondwelling services only. Confirm the job scope before running it.")
    extra = {"jurisdiction": town}
    if _STATE["permit_date"] is not None:
        extra["permit_date"] = _STATE["permit_date"].isoformat()
    for key in ("occupancy", "nm_use", "use_insulation", "circuit_kind"):
        if _STATE[key] is not None:
            extra[key] = _STATE[key]
    if edition_aware:
        r.use_table("local_" + _STATE["town"].replace(" ", "_"))
    if (edition_aware and method_edition is None) or not _keyed_rules_for_run(rec):
        if not edition_aware and _codes_for_run(rec) and (facts or method_edition is not None):
            r.use_table("local_" + _STATE["town"].replace(" ", "_"))
        _code_lines(r, rec, method_edition=method_edition, edition_aware=edition_aware, table_edition=table_edition)
        r.inputs = dict(r.inputs, **extra)
        return
    if facts or method_edition is not None:
        r.use_table("local_" + _STATE["town"].replace(" ", "_"))
    fails, asks, limits, asked, nm_seen = [], [], {}, [], []
    unkeyed = bool(rec.get("amendments_unkeyed"))

    # wiring methods. Round seven: every verdict a conductor or method can draw here (its method, a generic word,
    # USE judged as service-entrance cable) is first collected per fact, then recorded through one place. Facts
    # that are alternatives the user gave ("USE-2 or THWN-2") are combined there: all clean is clean; FAIL only when
    # every alternative fails; anything between is MARGINAL, asking which it is and saying what each would mean.
    passed, groups = {}, {}
    use_seen = False
    se_rule = _rule(rec, "SE")
    # a limit is allowed, with its conditions said in the answer: the same as a pass for the combined verdict
    RANK_V = {"pass": 0, "limit": 0, "marginal": 1, "unknown": 1, "fail": 2}

    def method_verdicts(f):
        if f["method"] is None and f["resolved"] is None:
            return []
        kind = (_kind_of(f["method"]) if f["method"] is not None else None) or (
            _kind_of(f["resolved"]) if f["resolved"] is not None else None)
        if kind is None:
            # Round five: a generic word ("steel", "rigid nonmetallic", "raceway") covers more than one article. It
            # is clean only where every one it could mean is allowed outright here; otherwise MARGINAL, asking.
            gk = next((g for g in (methods.try_kind(f["method"]) if f["method"] is not None else None,
                                   f["resolved"]) if g in GENERIC_KINDS), None)
            if gk is None:
                return []
            verdicts = []
            for k in GENERIC_KINDS[gk]:
                rk = _rule(rec, k)
                verdicts.append((k, "pass", "") if rk is None else
                                (k,) + _method_verdict(rk, f, town, KIND_NAMES.get(k, k)))
            short = [(k, st, d) for k, st, d in verdicts if st != "pass"]
            where = f" on {f['where']}" if f["where"] else ""
            if not short:
                return [("pass", gk, _cap(f"{f['method'] or gk}{where}: every raceway it could be "
                                          f"({', '.join(KIND_NAMES.get(k, k) for k in GENERIC_KINDS[gk])}) is "
                                          f"allowed in {town}."), None)]
            return [("marginal", gk, f"MARGINAL. Which raceway is it{where}: "
                     f"{', '.join(KIND_NAMES.get(k, k) for k in GENERIC_KINDS[gk])}? "
                     f"\"{f['method'] or gk}\" could be any of them, and {town} does not treat them alike: "
                     + " ".join(f"{KIND_NAMES.get(k, k)}: {d.replace('MARGINAL. ', '')}" if d else
                                f"{KIND_NAMES.get(k, k)}: limited." for k, st, d in short), None)]
        rule = _rule(rec, kind)
        kname = KIND_NAMES.get(kind, kind)
        if rule is None:
            if rec.get("source_note"):
                r.warn(f"{kname} in {town}: {rec['source_note']} Check it with the building department.")
            return []
        if rule.get("temp_only"):
            nm_seen.append(kind)
        state, detail = _method_verdict(rule, f, town, kname)
        return [(state, kname, detail, kind)]

    def use_verdicts(f):
        """USE and USE-2: service-entrance cable unless the wire is also building wire (Article 338)."""
        nonlocal use_seen
        if f["insulation"] is None or not re.search(r"(?i)\buse(-?2)?\b", f["insulation"]):
            return []
        if not rec.get("use_cable") or se_rule is None or (
                se_rule["status"] == ALLOWED and not se_rule.get("temp_only") and not se_rule.get("when_volts")):
            return []
        use_seen = True
        where = f" on {f['where']}" if f["where"] else ""
        said = f"{se_rule['text']} ({se_rule['section']})"
        ans = _STATE["use_insulation"]
        if ans is None:
            return [("marginal", "SE cable", f"MARGINAL. {USE_ASK} The wire{where} is {f['insulation']}, and in "
                     f"{town} SE and USE service-entrance cable is {said}.", None)]
        if ans == "dual-rated":
            return [("pass", "SE cable", _cap(f"{f['insulation']}{where}, dual-rated building wire: {town}'s "
                                              f"service-entrance cable rule ({se_rule['section']}) does not reach "
                                              "it."), None)]
        state, detail = _method_verdict(se_rule, dict(f, method="SE"), town, "SE cable")
        return [(state, "SE cable", detail, "SE")]

    def record(state, kname, detail, lkind, where):
        if state == "unknown":
            asks.append(detail)
        elif state == "fail":
            fails.append(("Wiring method in " + town, detail))
        elif state == "marginal":
            asked.append(("Wiring method in " + town, detail))
        elif state == "limit":
            limits.setdefault(lkind or kname, (kname, detail, []))[2].append(where)
        else:
            passed.setdefault(detail, None)

    for f in facts:
        vs = method_verdicts(f) + use_verdicts(f)
        if f.get("maybe"):
            label = f["method"] or f["insulation"] or "this"
            groups.setdefault((f["maybe"], f["where"]), []).append((label, vs))
            continue
        for st, kname, detail, lkind in vs:
            record(st, kname, detail, lkind, f["where"])
    for (maybe, wh), alts in groups.items():
        states = [max((RANK_V[st] for st, *_ in vs), default=0) for _, vs in alts]
        if all(x == 0 for x in states):
            for _, vs in alts:
                for st, kname, d, lkind in vs:
                    record(st, kname, d, lkind, wh)
            continue
        said = []
        for (label, vs), x in zip(alts, states):
            lim = [f"{k} is limited in {town}: {d}." for st, k, d, _ in vs if st == "limit"]
            if x == 0 and lim:
                said.append(f"If it is {label}: " + " ".join(lim))
            elif x == 0:
                said.append(f"If it is {label}: nothing in {town}'s wiring methods restricts it.")
            else:
                said.append(f"If it is {label}: " + " ".join(
                    (d if st != "limit" else f"{k} is limited in {town}: {d}.").replace("MARGINAL. ", "")
                    for st, k, d, _ in vs if st != "pass"))
        where = f" on {wh}" if wh else ""
        if all(x == 2 for x in states):
            fails.append(("Wiring method in " + town, f"Whichever it is{where} ({maybe}), {town} does not allow it. "
                          + " ".join(said)))
        else:
            asked.append(("Wiring method in " + town, f"MARGINAL. Which is it{where}: {maybe}? " + " ".join(said)))
    if _STATE["use_insulation"] is not None and not use_seen:
        raise ValueError(f"Input 'use_insulation' is read only when a USE or USE-2 wire is in a town that deletes or "
                         f"limits service-entrance cable, and this {town} run has none. Take it out.")
    for detail in passed:
        r.check("Wiring method in " + town, True, detail)

    # One decision per conductor. Every conductor the answer names is a fact: the ones the calculator reported, and
    # any other size the answer names, taken as an offer. Each fact is judged once, here; its checks and its answer
    # words both come from that one verdict. (Round-six ruling, item 1.)
    for f in facts:
        f["al_v"] = (aluminum(use=f["use"], size=f["size"], method_word=f["method"], volts=f["volts"])
                     if _is_al(f["material"]) else None)
        f["sz_v"] = min_size(volts=f["volts"], circuit=f["circuit"]) if f["size"] is not None else None

    # aluminum checks: what the job uses, and what the calculator picks for it
    al_facts = [f for f in facts if f["al_v"] is not None and not f["offer"]]
    al_groups = {}
    for f in al_facts:
        if f["size"] is None and any(g["size"] is not None and g["where"] == f["where"] for g in al_facts):
            continue        # the same conductor, named with its size by the calculator
        if f["size"] is None and f["al_v"][0] == "ask" and "What size" in f["al_v"][1] and any(
                g["size"] is not None for g in al_facts):
            continue        # a sized fact for the job's aluminum settles it
        status, said = f["al_v"]
        al_groups.setdefault((status, said), []).append(
            (f["where"] + (f" ({_sz(f['size'])})" if f["size"] and f["picked"] else "")) if f["where"] else "")
    for (status, said), wheres in al_groups.items():
        on_ = list(dict.fromkeys(w for w in wheres if w))
        where = f" on {', '.join(on_)}" if on_ else ""
        if status == UNKNOWN:
            asks.append(said)
        elif status == "ask":
            asked.append(("Aluminum in " + town, f"MARGINAL. {said}"))
        elif status == NOT_ALLOWED:
            fails.append(("Aluminum in " + town, f"Aluminum{where}: {town} says {said}. Run it in copper."))
        elif status == LIMITED:
            limits.setdefault("aluminum", ("aluminum", said, []))[2].extend(wheres)
        else:
            r.check("Aluminum in " + town, True, f"Aluminum{where}: {said}.")

    # smallest wire checks: what the user gave is checked; what the calculator picks is raised in its answer line below
    size_ok, size_done = {}, set()
    for f in facts:
        if f["sz_v"] is None:
            continue
        floor, said, status, q = f["sz_v"]
        key = (f["size"], f["where"], f["picked"], f["offer"], f["answer_key"])
        if status is None or key in size_done:
            continue
        size_done.add(key)
        wire = _sz(f["size"])
        where = f" on {f['where']}" if f["where"] else ""
        below = floor is not None and _size_below(f["size"], floor)
        f["sz_state"] = None
        if status == UNKNOWN:
            if _size_below(f["size"], "12") and not (f["picked"] or f["offer"]):
                asks.append(said)
            continue
        if f["picked"] or f["offer"]:
            if below and q and not f["offer"]:
                asked.append(("Wire size in " + town, f"MARGINAL. {q} The answer raises {wire} to {_sz(floor)} "
                              f"for {f['where'] or 'this work'}: {said}."))
            continue
        if below and status == "ask":
            f["sz_state"] = "marginal"
            asked.append(("Wire size in " + town, f"MARGINAL. {q} {wire}{where} is under {_pos(town)} minimum of "
                          f"{_sz(floor)}: {said}."))
        elif below:
            f["sz_state"] = "fail"
            fails.append(("Wire size in " + town, f"{wire}{where} is under {_pos(town)} minimum: {said}."))
        elif floor is not None:
            size_ok.setdefault(said, []).append(wire + where)
    for said, items in size_ok.items():
        r.check("Wire size in " + town, True, "Meets " + f"{_pos(town)} minimum: " + "; ".join(dict.fromkeys(items))
                + f". {_cap(said)}.")

    # services
    if any(f["services"] for f in facts):
        sv = services()
        if sv == UNKNOWN:
            asks.append(f"what does {town} require of a service: the raceway, the conductors, and the minimum size?")
        elif sv:
            r.answer[f"{town} services"] = ". ".join(sv) + "."
            r.warn(f"{_pos(town)} service rules, which this calculator cannot see on the job: " + ". ".join(sv) + ".")

    # a voltage-drop limit the town makes code
    lim = drop_limit()
    for f in facts:
        if lim is None or f["drop_pct"] is None:
            continue
        pct, cite = lim["percent"], f"{lim['text']}, {lim['section']}"
        lo, hi = f["drop_pct"]
        name_ = "Voltage drop in " + town
        if f["drop_scope"] == "feeders":
            if lo > pct + 1e-9:
                fails.append((name_, f"{edge_pct(lo, (pct,), 2)} percent from the source on the feeders, over {_pos(town)} {_fmt_ft(pct)} "
                              f"percent ({cite}). Upsize the worst feeder on the path, add a set, or move the load."))
            elif hi is not None and hi <= pct + 1e-9:
                r.check(name_, True, f"{edge_pct(hi, (pct,), 2)} percent from the source on the feeders, at or under {_pos(town)} "
                        f"{_fmt_ft(pct)} percent ({cite}); the branch circuits count against the same "
                        f"{_fmt_ft(pct)} percent.")
            else:
                asked.append((name_, f"MARGINAL. {edge_pct(lo, (pct,), 2)} percent to " + (f"{edge_pct(hi, (pct,), 2)}" if hi is not None else
                              "no top end") + f" percent from the source, against {_pos(town)} {_fmt_ft(pct)} percent "
                              f"({cite}). Give the power factor so the top end can be worked."))
            continue
        up = f["upstream_pct"]
        t_lo = lo + (up or 0.0)
        t_hi = None if hi is None else hi + (up or 0.0)
        what = "total, this run and the one the user gave ahead of or after it" if up is not None else "on this run alone"
        if t_lo > pct + 1e-9:
            fails.append((name_, f"{edge_pct(t_lo, (pct,), 2)} percent {what}, over {_pos(town)} {_fmt_ft(pct)} percent ({cite}). Go up a "
                          "size, or shorten the run."))
        elif t_hi is not None and t_hi <= pct + 1e-9:
            r.check(name_, True, f"{edge_pct(t_hi, (pct,), 2)} percent {what}, at or under {_pos(town)} {_fmt_ft(pct)} percent ({cite})."
                    + ("" if up is not None else " The total with the feeder or branch circuit is not checked: "
                       "give upstream_drop_percent."))
            if up is None:
                r.answer[f"{town} voltage drop total"] = (f"not checked. {town} holds the feeder and branch circuit "
                                                          f"together to {_fmt_ft(pct)} percent ({cite}). Give "
                                                          "upstream_drop_percent: the drop on the run ahead of this "
                                                          "one, or after it.")
        else:
            asked.append((name_, f"MARGINAL. {edge_pct(t_lo, (pct,), 2)} to " + (f"{edge_pct(t_hi, (pct,), 2)}" if t_hi is not None else "no top end")
                          + f" percent {what}, against {_pos(town)} {_fmt_ft(pct)} percent ({cite}). Give the power "
                          "factor so the top end can be worked."))

    if _STATE["nm_use"] is not None and not nm_seen:
        raise ValueError(f"Input 'nm_use' is read only when the job uses a cable that {town} allows for temporary "
                         "wiring only (NM, and in some towns UF or SE), and this run does not. Take it out.")

    if _STATE["circuit_kind"] is not None and not _STATE["circuit_read"]:
        raise ValueError(f"Input 'circuit_kind' is read only where a {town} rule excepts control, signal or "
                         "communications wiring and the calculator cannot tell what the circuit is, and this run has "
                         "no such rule. Take it out.")

    # Preserve manual verification of the local amendments on every calculator run.
    if unkeyed:
        fails, asked, limits = [], [], {}
        r.checks = [c for c in r.checks if not c.name.endswith(" in " + town)]
        asks = [f"what amendments to the {rec['codes'][0]['edition']} NEC apply to this work?" if rec["codes"] else
                f"which NEC edition does {town} enforce, and what amendments apply to this work?"]

    for name_, detail in fails:
        r.check(name_, False, detail)
    for name_, detail in asked:
        r.check(name_, True, detail)
    if asks:
        seen, qs = set(), []
        for q in asks:
            if q not in seen:
                seen.add(q)
                qs.append(q[0].upper() + q[1:])
        why = f" Why it is open: {rec['question']}." if rec.get("question") else ""
        r.check("Local code in " + town, True, f"MARGINAL. Call the {town} building department and ask: "
                + " ".join(qs) + f" Until they answer, the {town} rule for this is unknown here." + why)

    for kind, (kname, said, wheres) in limits.items():
        on_ = list(dict.fromkeys(w for w in wheres if w))
        where = f" on {', '.join(on_)}" if on_ else ""
        if kind == "aluminum":
            r.answer[f"{town} aluminum"] = f"Limited in {town}: {said}."
            r.warn(f"Aluminum{where} in {town} is limited: {said}. Check that this use is not one of them.")
        else:
            r.answer[f"{town} wiring method, {kind}"] = f"{kname}{where} is limited: {said}."
            r.warn(f"{kname}{where} in {town} is limited: {said}. The calculator cannot see the run, so check that "
                   f"the use is one {town} allows.")

    if not unkeyed:
        _annotate_answer(r, rec, facts)
    r.table_lines = list(getattr(r, "table_lines", []))
    _code_lines(r, rec, method_edition=method_edition, edition_aware=edition_aware, table_edition=table_edition)
    _front(r, town)
    _stamp(r, town)
    r.inputs = dict(r.inputs, **extra)




def _norm_size(token: str) -> str:
    return token.replace("#", "").replace("kcmil", "").strip()



def _annotate_answer(r, rec, facts) -> None:
    """The town's words in the answer, from each conductor's one verdict, on the lines the calculator tagged as that
    conductor when it wrote them (uses(answer_key=...)). A line is never matched to a conductor by the size or metal
    it prints. A size the calculator picks or offers under the minimum is raised; aluminum it offers where the town
    does not allow it is not offered; a conductor whose check failed or asked carries that check's words; one whose
    check passed carries nothing against it. (Round-seven ruling, item 1.)"""
    town = rec["name"]
    for f in facts:
        for k in f["answer_key"] or ():
            if k not in r.answer or not isinstance(r.answer[k], str):
                continue
            v = r.answer[k]
            al = f["al_v"]
            if f["offer"]:
                if al is not None and al[0] == NOT_ALLOWED:
                    r.answer[k] = f"not offered in {town}: {al[1]}"
                    continue
                if al is not None and al[0] in (UNKNOWN, "ask"):
                    v = r.answer[k] = f"{v}; before using aluminum in {town}, ask the building department: {al[1]}"
            notes = []
            if not f["offer"] and al is not None:
                if al[0] == NOT_ALLOWED:
                    notes.append(f"{(_sz(f['size']) + ' Al') if f['size'] else 'aluminum'} is not allowed in {town} "
                                 f"({al[1]})")
                elif al[0] == "ask":
                    notes.append(f"aluminum here waits on a question: {al[1]}")
            if f["sz_v"] is not None:
                floor, said, status, q = f["sz_v"]
                below = status in (ALLOWED, "ask") and floor is not None and _size_below(f["size"], floor)
                if below and (f["picked"] or f["offer"]):
                    v = r.answer[k] = (f"{_sz(floor)} or larger in {town}: {said}. The arithmetic alone gives {v}"
                                       + (f". Smaller is allowed only if the answer settles it: {q}" if q else ""))
                elif f.get("sz_state") in ("fail", "marginal"):
                    notes.append(f"{_sz(f['size'])} is under {_pos(town)} minimum of {_sz(floor)} ({said})"
                                 + (f"; it stands only if: {q}" if f["sz_state"] == "marginal" and q else ""))
            if notes:
                r.answer[k] = v + ". In " + town + ": " + "; ".join(dict.fromkeys(notes)) + "."


def _pos(name: str) -> str:
    """The possessive: Lisle's, Clarendon Hills'."""
    return name + ("'" if name.endswith("s") else "'s")


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _code_lines(r, rec, *, method_edition=None, edition_aware=False, table_edition=None) -> None:
    town = rec["name"]
    Town = _cap(town)
    codes = _codes_for_run(rec)
    _, _, timing_question = adoption_for_run()
    if timing_question and _STATE["permit_date"] is not None:
        r.answer["code used"] = f"{Town}: the adopted edition for this job is unknown. {timing_question}"
    elif timing_question and rec.get("date_label"):
        editions = ", ".join(f"the {c['edition']} NEC" for c in codes)
        r.answer["code used"] = f"{Town} has dated adoption records for {editions}. {timing_question}"
    elif not _keyed_rules_for_run(rec):
        c = codes[0]
        r.answer["code used"] = (f"{Town}: the {c['edition']} NEC, adopted by {c['adopted']}. "
                                 "Local amendments for this adoption still need verification.")
    elif rec.get("amendments_unkeyed"):
        c = codes[0]
        r.answer["code used"] = (f"{Town}: the {c['edition']} NEC ({c['adopted']}). "
                                 "Local amendments require manual review for this job.")
    elif len(codes) == 1:
        c = codes[0]
        amendments = (f"with the {town} amendments keyed in this pack" if method_edition is None
                      else f"with {town} amendments to verify for this method")
        r.answer["code used"] = (f"{Town}: the {c['edition']} NEC, adopted by {c['adopted']}, {amendments} "
                                 f"(read {READ_ON}, {rec['findings']}, checked in "
                                 f"{rec['astra']}).")
    else:
        parts = []
        for c in codes:
            span = f"from {_long_date(c['starts'])}" if c.get("starts") else ""
            if c.get("until"):
                span = (f"{span} through {_long_date(c['until'])}" if span else
                        f"for permits applied for before {_long_date(c['until'], plus_one=True)}")
            parts.append(f"the {c['edition']} NEC {span} ({c['adopted']})")
        r.answer["code used"] = (f"{Town}: " + ", and ".join(parts) + ". No permit_date was given, so both are "
                                 f"named. The amendments keyed here are the same in both except where the text says "
                                 f"(read {READ_ON}, {rec['findings']}).")
    tables_ed = table_edition or tables.active_edition()
    comparison_edition = method_edition if edition_aware else method_edition or tables_ed
    report_comparison = comparison_edition is not None and not (timing_question and rec.get("date_label"))
    editions = sorted({c["edition"] for c in codes if c["edition"] != comparison_edition}) if report_comparison else []
    all_editions = sorted({c["edition"] for c in codes})
    if len(editions) == 1 and len(all_editions) > 1 and method_edition is None:
        line = (f"The arithmetic uses the pack's {tables_ed} NEC tables. {Town} enforces the "
                + " or the ".join(str(e) for e in all_editions) + " NEC, by the permit date (give permit_date), "
                f"and the differences between {tables_ed} and {editions[0]} have not been keyed yet.")
    elif len(editions) == 1:
        ed = editions[0]
        if method_edition is None:
            line = (f"The arithmetic uses the pack's {tables_ed} NEC tables. {Town} has adopted the {ed} NEC, and the "
                    f"differences between {tables_ed} and {ed} have not been keyed yet.")
        else:
            line = (f"The arithmetic uses NEC {method_edition}. {Town} has adopted NEC {ed}. "
                    "Check the applicable edition before relying on this study.")
    elif editions:
        line = (f"The arithmetic uses the pack's {tables_ed} NEC tables. {Town} enforces the "
                + " or the ".join(str(e) for e in editions) + " NEC, by the permit date, and the differences "
                f"between {tables_ed} and either one have not been keyed yet.")
    if editions:
        r.answer["edition"] = line
        r.warn(line + " Where a number here comes from an NEC table, check it against the edition the town "
               "enforces.")
    if rec.get("edition_note"):
        r.warn(rec["edition_note"])
        r.answer[f"{town}, newer ordinance" if "not yet read" in rec["edition_note"] or "not been read" in
                 rec["edition_note"] else f"{town}, edition note"] = rec["edition_note"]
    once = [
        c for c in codes if c.get("confirmed", rec["confirmed"]) == "one read"
        and c.get("local_rules_keyed", not (rec.get("local_rules_date_scoped") or rec.get("amendments_unkeyed")))
    ]
    if once and len(rec["codes"]) > 1:
        r.answer[f"{town}, how sure"] = ("The amendments in " + " and ".join(f"the {c['edition']} code" for c in once)
                                         + f" ({once[0]['adopted']}) were read once, and a second reader could not "
                                         "open that code.")
    elif once or (not codes and rec["confirmed"] == "one read"):
        r.answer[f"{town}, how sure"] = (f"{_pos(Town)} amendment was read once, and a second reader could not open "
                                         "the code.")
    if _keyed_rules_for_run(rec) and method_edition is None and not edition_aware:
        r.answer[f"{town}, not checked"] = not_checked()
    else:
        r.answer[f"{town}, not checked"] = "This calculation does not resolve local amendments for this job."


def _long_date(iso, plus_one=False) -> str:
    d = datetime.date.fromisoformat(iso)
    if plus_one:
        d = d + datetime.timedelta(days=1)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def _front(r, town) -> None:
    """A local failure or doubt leads the answer, so no answer reads as a pass while the town's check fails."""
    fails = [c for c in r.checks if c.state == "fail" and c.name.endswith(" in " + town)]
    margs = [c for c in r.checks if c.state == "marginal" and c.name.endswith(" in " + town)]
    if fails:
        head = f"FAILS on {_pos(town)} code: " + "; ".join(c.detail for c in fails)
    elif margs:
        head = f"MARGINAL on {_pos(town)} code: " + " ".join(c.detail[len("MARGINAL. "):] for c in margs)
    else:
        return
    r.answer = dict([(f"In {town}", head)] + [(k, v) for k, v in r.answer.items() if k != f"In {town}"])


def _stamp(r, town) -> None:
    """Put the town's verdict on the picture in a band below it, so the picture never shows a pass alone."""
    from . import svg
    fails = [c for c in r.checks if c.state == "fail" and c.name.endswith(" in " + town)]
    margs = [c for c in r.checks if c.state == "marginal" and c.name.endswith(" in " + town)]
    pic = getattr(r, "figure_svg", "") or ""
    if not (fails or margs) or not pic.startswith("<svg"):
        return
    m = re.match(r'<svg[^>]*viewBox="0 0 ([\d.]+) ([\d.]+)"[^>]*>', pic)
    if not m:
        return
    w, h = float(m.group(1)), float(m.group(2))
    band = 52.0
    nh = h + band
    head = m.group(0)
    new_head = head.replace(f'viewBox="0 0 {m.group(1)} {m.group(2)}"', f'viewBox="0 0 {m.group(1)} {_fmt_ft(nh)}"')
    new_head = re.sub(r'height="[\d.]+"', f'height="{_fmt_ft(nh)}"', new_head, count=1)
    if fails:
        labels = dict.fromkeys(c.name[:-len(" in " + town)].lower() for c in fails)
        words = f"FAILS IN {town.upper()}: " + ", ".join(labels) + ". See the worksheet."
        fill, stroke, ink = svg.RISK_TINT, svg.RISK, svg.RISK
    else:
        words = f"MARGINAL IN {town.upper()}: call the building department. See the worksheet."
        fill, stroke, ink = svg.ACCENT_TINT, svg.INK, svg.INK
    limit = int((w - 80) / 8)
    if len(words) > limit:
        words = words[:limit - 3].rstrip() + "..."
    from xml.sax.saxutils import escape
    add = (f'<rect x="0" y="{_fmt_ft(h)}" width="{_fmt_ft(w)}" height="{_fmt_ft(band)}" fill="{svg.WHITE}"/>'
           f'<rect x="28" y="{_fmt_ft(h + 6)}" width="{_fmt_ft(w - 56)}" height="38" rx="4" fill="{fill}" '
           f'stroke="{stroke}" stroke-width="1.5"/>'
           f'<text x="44" y="{_fmt_ft(h + 30)}" font-family="{svg.FONT}" font-size="14" font-weight="700" '
           f'fill="{ink}">{escape(words)}</text>')
    body = pic[len(head):]
    idx = body.rfind("</svg>")
    if idx < 0:
        return
    r.figure_svg = new_head + body[:idx] + add + body[idx:]
