"""Run one calc-engine calculator through Fieldcraft's shared tool path.

The engine does all of the arithmetic and owns its tables; this module only shapes its result
into Fieldcraft's output contract so the CLI can print and save it like any other calculator.
"""

import json
from pathlib import Path

import ohmni_calc
from ohmni_calc import tables
from ohmni_calc.core import to_json
from ohmni_calc.meter_csv import MeterCsvCapture
from ohmni_fieldcraft.contracts.engine import EngineRequest
from ohmni_fieldcraft.documents.engine import render

ENGINE_SOURCE = "ohmni-hq c40c6b1bf6fb4b5d5d5d9796d8a5062891680fe0 base with Fieldcraft updates, see src/ohmni_calc/SOURCE.md"


def engine_names() -> list[str]:
    return sorted(ohmni_calc.REGISTRY)


def engine_summary(name: str) -> str:
    return ohmni_calc.REGISTRY[name]["summary"]


def engine_example(name: str) -> dict:
    return json.loads(json.dumps(ohmni_calc.REGISTRY[name]["example"]))


def engine_skill(name: str) -> Path:
    """The engine's own SKILL.md for this calculator: what to ask and how to read the answer back."""
    return Path(ohmni_calc.__file__).resolve().parent / "skills" / name / "SKILL.md"


def engine_handler(name: str):
    def handle(request: EngineRequest, *, meter_csv: MeterCsvCapture | None = None) -> dict:
        facts = request.root
        result = ohmni_calc.run(name, facts, meter_csv=meter_csv)  # bad input raises ValueError written for a person
        full = json.loads(to_json(result))
        evidence = full.get("edition_table_evidence", {})
        unverified, checked = [], {}
        for table in result.tables_used:
            item = evidence.get(table)
            status = item["status"] if item else tables.status(table, result.table_edition)
            if status in ("verified", "machine_checked"):
                checked[table] = (item or {}).get("verification") or tables.checked_words(table, result.table_edition)
            else:
                unverified.append(table)
        edition_basis = full.get("code_basis", {})
        calculated_edition = edition_basis.get("calculation_edition")
        basis = result.answer.get("code used")
        if edition_basis.get("state") == "edition_independent":
            basis = "Edition-independent calculation"
        elif not basis:
            if calculated_edition is not None:
                basis = f"NEC {calculated_edition}"
            else:
                basis = "No supported NEC calculation edition selected"
        if edition_basis.get("job_code") is not None:
            basis = f"{basis}. Overall local code review on hold."
        worksheet = result.worksheet()
        return {
            "calculator": name, "title": result.title, "code_basis": str(basis),
            "answer": full["answer"], "checks": full["checks"], "warnings": full["warnings"],
            "tables_used": full["tables_used"], "unverified_tables": unverified,
            "machine_checked_tables": checked,
            "edition_basis": edition_basis, "edition_table_evidence": evidence,
            "edition_rule_evidence": full["edition_rule_evidence"],
            "worksheet": worksheet, "markdown": render(worksheet, result.answer),
            "svg": result.figure_svg or "", "result": full,
            "record": {"engine": "ohmni_calc", "engine_source": ENGINE_SOURCE, "calculator": name,
                       "input_snapshot": facts},
        }
    return handle
