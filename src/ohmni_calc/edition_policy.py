"""Resolve the job's adopted NEC edition and gate code-dependent conclusions."""
from __future__ import annotations

import re

from . import local_codes, svg, tables

# The edition a run uses when nothing about the job says otherwise. local_codes.PACK_EDITION (2017) is the edition
# the Chicago and DuPage amendments in this pack are keyed against, which is not the same thing.
BUNDLED_EDITION = tables.DEFAULT_EDITION


def read_edition(raw, *, allow_chicago=False) -> int | None:
    if raw in (None, ""):
        return None
    text = str(raw).strip().lower()
    if text == "chicago" and allow_chicago:
        return local_codes.CHICAGO_ADOPTION["codes"][0]["edition"]
    match = re.fullmatch(r"(?:nec\s*)?'?(20)?(17|20|23|26)(?:\.0)?(?:\s*nec)?", text)
    if match:
        return 2000 + int(match[2])
    raise ValueError(f"Input 'nec_edition' is {raw!r}. Give 2017, 2020, 2023, or 2026.")


def resolve(jurisdiction, requested, method_edition, *, permit_date=None) -> dict:
    adopted, records, unresolved = None, [], None
    when = None
    if jurisdiction == "chicago":
        place = local_codes.CHICAGO_ADOPTION
        when = local_codes.read_permit_date(permit_date, place)
        adopted, records, unresolved = local_codes.adoption_for_run(place, when)
    elif jurisdiction is not None:
        place = local_codes.TOWNS[jurisdiction]
        adopted, records, unresolved = local_codes.adoption_for_run()
        when = local_codes.permit_date_for_run()

    return {
        "jurisdiction": jurisdiction,
        "permit_date": when.isoformat() if when else None,
        "requested_edition": requested,
        "adopted_edition": adopted,
        "calculation_edition": method_edition,
        "local_rules_keyed": adopted is not None and local_codes.record_has_local_rules(place, records[0]),
        "adoption_source": [
            {"edition": record["edition"], "authority": record["adopted"],
             "url": record.get("adoption_url", record.get("url")),
             "effective_from": record.get("starts"), "effective_until": record.get("until"),
             "ordinance": record.get("ordinance"), "passed_on": record.get("passed"),
             "timing_url": record.get("timing_url"), "passage_url": record.get("passage_url")}
            for record in records
        ],
        "state": "study",
        "reasons": [unresolved] if unresolved else [],
    }


def _place_name(jurisdiction) -> str:
    if jurisdiction == "chicago":
        return "the City of Chicago"
    name = local_codes.TOWNS[jurisdiction]["name"]
    return name[:1].upper() + name[1:]


_OTHER = {2017: 2023, 2023: 2017}


def table_edition(basis: dict, *, compare_both: bool = True) -> int:
    """Pick the NEC edition whose tables a run uses, and say why on the basis (table_edition, table_edition_reason).
    NEC 2023 by default; NEC 2017 where the job's jurisdiction enforces 2017 on the job's date (Chicago, Naperville
    before April 1, 2026, Glen Ellyn, Itasca). An edition this pack has no tables for (2020, 2026) runs on the 2023
    tables, and edition_policy.apply holds the code check because the tables do not match the job's edition."""
    keyed = tables.EDITIONS
    jurisdiction, adopted = basis["jurisdiction"], basis["adopted_edition"]
    requested, calculation = basis["requested_edition"], basis["calculation_edition"]
    others = f"this pack keys NEC {' and '.join(map(str, keyed))} tables only, so the {BUNDLED_EDITION} tables are used"
    held = False
    if "job_code" in basis:
        edition = next((choice for choice in (calculation, adopted, requested) if choice in keyed), BUNDLED_EDITION)
        if adopted == edition and calculation in (None, edition):
            authority = basis["job_code"]["adoption"]["authority"]
            why = f"NEC {edition}: the supplied adoption record for {authority} matches the job's permit evidence."
        else:
            held = adopted not in keyed or calculation not in (None, adopted)
            job_edition = (f"The supplied adoption record lists NEC {adopted} for this job" if adopted is not None
                           else "The job's edition is unresolved")
            why = f"{job_edition}. NEC {edition} tables are shown for provisional comparison."
    elif calculation in keyed:
        edition, why = calculation, f"NEC {calculation}, the edition this study uses for the job."
    elif jurisdiction is None:
        if requested is None:
            edition, why = BUNDLED_EDITION, f"NEC {BUNDLED_EDITION}, the default: no jurisdiction was given."
        elif requested in keyed:
            how = "as named in jurisdiction" if basis.get("edition_named_in") == "jurisdiction" else \
                "as asked (nec_edition)"
            edition, why = requested, f"NEC {requested}, {how}."
        else:
            edition, why = BUNDLED_EDITION, f"NEC {requested} was asked; {others}, and the code check holds."
            held = True
    else:
        place = _place_name(jurisdiction)
        dated = f" for the permit date {basis['permit_date']}" if basis.get("permit_date") else ""
        candidates = {record["edition"] for record in basis["adoption_source"]}
        if adopted in keyed:
            edition, why = adopted, f"NEC {adopted}: {place} enforces it{dated}."
        elif adopted is not None:
            edition, why = BUNDLED_EDITION, f"{place} enforces NEC {adopted}{dated}; {others}, and the code check holds."
            held = True
        elif len(candidates) == 1 and next(iter(candidates)) in keyed:
            edition = next(iter(candidates))
            why = f"NEC {edition}: the only edition {place} has on record, still to be confirmed for this job."
        else:
            edition = BUNDLED_EDITION
            why = (f"{place}: the adopted edition is not settled for this job (give permit_date), so the "
                   f"{BUNDLED_EDITION} tables are used until it is.")
            held = True
    if held and not compare_both and calculation is None:
        why = "No supported calculation edition selected. The code check is on hold."
    if held and compare_both:
        # Review finding 5 (2026-12-10): the job's edition is not one this pack keys, or is not settled. The
        # items that changed between 2017 and 2023 (a 10 A device, NMC in a wet location, EMT and IMC 5 and 6 in,
        # aluminum equipment grounds at 5000 and 6000 A, the rooftop line) are worked on both, and the stricter
        # result is shown (core._run_job), never the more permissive one.
        why += (f" Every item is also worked on the NEC {_OTHER[edition]} tables; where the two editions differ, "
                "the stricter result is shown (or, where it cannot be told, both) and the difference is named.")
    basis["table_edition"] = edition
    basis["table_edition_reason"] = why
    if held:
        basis["edition_held"] = True
    basis.pop("edition_named_in", None)
    return edition


def _table_evidence(result, name, expected, declared, edition):
    """Use scoped calculator evidence or report what the bundled table actually supplies."""
    trusted = result.edition_table_evidence.get(name, {})
    if (isinstance(trusted, dict) and trusted.get("edition") in (2017, 2020, 2023, 2026)
            and trusted.get("status") == "verified"
            and isinstance(trusted.get("source"), str) and trusted["source"].strip()):
        required = declared if declared is not None and trusted["edition"] != declared else expected
        if required is None or trusted["edition"] == required:
            return trusted
        return dict(trusted, status="wrong_edition", expected_edition=required)
    if name in result.edition_table_evidence:
        return {"edition": None, "status": "unverified", "expected_edition": declared or expected}

    if name not in tables.TABLES:
        return {"edition": None, "status": "missing", "expected_edition": declared or expected}
    if name.startswith("local_"):
        return {"edition": expected, "status": "unverified"}
    required = declared if declared not in (None, edition) else expected
    signed = tables.signed_entry(name, edition)
    evidence = {"edition": edition, "status": "machine_checked" if signed else "unverified"}
    if signed:
        evidence.update(source=signed.get("nec"), date=signed.get("date"), hash=signed.get("hash"))
    if required not in (None, edition):
        evidence.update(status="wrong_edition", expected_edition=required)
    return evidence


def apply(result, basis: dict, *, method_edition: int | None, explicit: bool,
          independent_checks: bool = False) -> None:
    adopted = basis["adopted_edition"]
    local_job = basis.get("job_code")
    requested = basis["requested_edition"]
    calculation = basis["calculation_edition"]
    edition = basis.get("table_edition") or tables.active_edition()
    if (method_edition is not None and basis["jurisdiction"] == "chicago" and adopted == local_codes.PACK_EDITION
            and basis["permit_date"] is None):
        result.warn(local_codes.CHICAGO_ADOPTION["undated_note"])
    expected = adopted or requested or (calculation if method_edition is not None else None)
    candidates = {record["edition"] for record in basis["adoption_source"]}
    if expected is None and len(candidates) == 1:
        expected = next(iter(candidates))
    if expected is None and basis["jurisdiction"] is None:
        expected = edition

    table_editions = getattr(result, "_table_editions", {})
    code_tables = [name for name in result.tables_used
                   if name in table_editions or name in result.edition_table_evidence
                   or name not in tables.TABLES or tables.TABLES[name].get("basis") == "rule"]
    if basis["jurisdiction"] and code_tables and not basis["local_rules_keyed"]:
        local_table = "local_" + basis["jurisdiction"].replace(" ", "_")
        if local_table not in code_tables and (adopted is not None or basis["jurisdiction"] == "chicago"):
            result.use_table(local_table)
            code_tables.append(local_table)
    if not code_tables and method_edition is None:
        basis.update(state="edition_independent", calculation_edition=None)
        if local_job is None:
            basis["reasons"] = []
    else:
        result.edition_table_evidence = {
            name: _table_evidence(result, name, expected, table_editions.get(name), edition) for name in code_tables
        }
    if (code_tables and explicit) or method_edition is not None or local_job is not None:
        reasons = basis["reasons"]
        if adopted is not None and requested is not None and adopted != requested:
            if local_job is not None:
                reasons.append(f"NEC {requested} was requested, but the supplied job adoption record lists NEC {adopted}.")
            else:
                reasons.append(f"NEC {requested} was requested, but this jurisdiction uses NEC {adopted} for this job.")
        if expected is not None and calculation is not None and calculation != expected and result.calc != "box-fill":
            pending_date = adopted is None and basis["jurisdiction"] is not None and expected in candidates
            reference = (f"NEC {expected} applies if the relevant date is confirmed" if pending_date
                         else f"The job basis is NEC {expected}")
            reasons.append(f"The calculator uses NEC {calculation}. {reference}.")
        if local_job is not None:
            if adopted is not None and adopted not in tables.EDITIONS:
                reasons.append(f"Fieldcraft has no bundled NEC {adopted} tables for this local study.")
            reasons.append("Overall local code review is open. Review the remaining local requirements with the authority.")
        for name, evidence in result.edition_table_evidence.items():
            status = evidence["status"]
            if status == "wrong_edition":
                # A study may use IEEE limits, equipment data or internal assumptions.
                # The selected edition does not establish the source of an input.
                reasons.append(f"{name} was used in the {evidence['edition']} study. "
                               f"Applicability to the NEC {evidence['expected_edition']} job is unverified.")
            elif status in ("missing", "unverified"):
                reason = ("Verified local Chicago rules are missing for this calculation." if name == "local_chicago"
                          else f"Verified evidence is missing for {name}.")
                reasons.append(reason)
        code_basis_resolved = not reasons
        open_checks = [check.name for check in result.checks if check.state == "hold"]
        if open_checks:
            reasons.append("The calculator identified an unresolved prerequisite. See the checks.")
        if reasons:
            if independent_checks and code_basis_resolved:
                _keep_open(result, open_checks)
                basis["open_checks"] = open_checks
            else:
                _hold(result)
                if local_job is not None:
                    _flag_provisional_job_answer(result)
            basis["state"] = "hold"
        elif adopted is not None:
            basis["state"] = "edition_matched"
    result.code_basis = basis


def _keep_open(result, open_checks: list) -> None:
    """The code basis is resolved and only specific checks are open: keep the overall conclusion open while each
    other check stands on the evidence stated with it."""
    result.answer = {
        "code decision": ("Open. This is not an overall approval. Still open: " + ", ".join(open_checks) + ". "
                          "Each other check relies only on the evidence stated with it."),
        **result.answer,
    }


def _hold(result) -> None:
    """Keep the arithmetic visible while withholding the prior code conclusions."""
    for check in result.checks:
        if check.passed:
            check.passed = False
            check.state = "hold"
            check.detail = f"Provisional comparison: {check.detail}" if check.detail else "Provisional comparison."
    if not result.checks:
        result.check("Code basis", False, "Verify the applicable references before using this result.", state="hold")
    result.answer = {
        "code decision": "On hold. Arithmetic and conclusions below are provisional.",
        **result.answer,
    }
    if result.calc == "pulling-tension":
        for key in ("verdict", "pull from"):
            if key in result.answer:
                result.answer[key] = f"On hold. Provisional comparison only. {result.answer[key]}"
    if result.calc == "wire-derating":
        for key in ("the load", "the device", "largest device", "smallest wire for the load"):
            if key in result.answer:
                result.answer[key] = f"Provisional comparison: {result.answer[key]}"
    if result.calc in ("pull-box", "power-factor-harmonics"):
        for key in ("box", "code minimum", "capacitor wire"):
            if key in result.answer:
                result.answer[key] = f"Provisional comparison: {result.answer[key]}"
    if result.calc == "conduit-fill":
        if result.answer.get("fits") in (True, "yes"):
            result.answer["fits"] = None
            result.answer["fit comparison"] = "Fits on the provisional calculation."
        if "smallest pipe that works" in result.answer:
            size = result.answer["smallest pipe that works"]
            result.answer["smallest pipe that works"] = f"Provisional comparison: {size}"
    for key in ("big enough", "Chicago voltage drop limit", "Wiring method in Chicago"):
        if result.answer.get(key) == "yes":
            result.answer[key] = "On hold. The provisional comparison passed."
    if result.figure_svg:
        canvas = svg.Canvas(900, 135, result.title, "Code check on hold")
        canvas.text(32, 96, "See the worksheet for provisional calculations and missing code evidence.")
        result.figure_svg = canvas.render()


def _flag_provisional_job_answer(result) -> None:
    result.answer["code decision"] = "Overall local code review is on hold."
