"""Fresh-wheel proof using only the installed console entrypoint and packaged resources."""

import json
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_TOOLS = {"commercial-service-study", "arc-flash-prep", "box-fill", "conduit-fill", "continuous-load", "ev-branch-circuit", "ev-fleet-demand", "ev-service-capacity", "existing-plus-new-load", "fault-current", "grounding", "hvac-equipment",
                "lighting-layout", "load-study", "matching-bend", "motor-circuit", "motor-feeder", "offset-bend", "one-line-study", "panel-schedule-loads", "parallel-rack",
                "power", "power-factor-harmonics", "pull-box", "pulling-tension", "transformer", "trapeze-weight",
                "voltage-drop", "wire-derating",
                "ess-backup", "ess-interconnection"}
ENGINE_TOOLS |= {"pv-string-voltage", "pv-circuit", "pv-interconnection"}  # solar


def command(args: list[str], cwd: Path, expected: int = 0) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=False, encoding="utf-8")
    if result.returncode != expected:
        raise SystemExit(f"wheel smoke failed {args}: {result.stderr}\n{result.stdout}")
    return result


def json_command(args: list[str], cwd: Path, expected: int = 0) -> dict:
    return json.loads(command(args, cwd, expected).stdout)


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value), encoding="utf-8")


def completed(response: dict, action: str) -> dict:
    if response.get("status") != "completed":
        raise SystemExit(f"wheel {action} did not complete: {response}")
    return response["data"]


def starter_smoke(python: Path, root: Path) -> None:
    """Prove create_project_starter works from the installed wheel alone — this venv has no
    source checkout at all, so this only passes if templates/project-starter is genuinely
    reachable through the packaged wheel resource, not the checkout-relative dev path."""
    destination = root / "starter-smoke-job"
    script = (
        "from ohmni_fieldcraft.starter.organize import create_project_starter\n"
        f"create_project_starter({str(destination)!r}, 'Wheel Smoke Test')\n"
    )
    command([str(python), "-c", script], root)
    if not (destination / "PROJECT.md").is_file():
        raise SystemExit("wheel-installed create_project_starter did not produce PROJECT.md")
    for folder in ("01-Inbox", "02-Project", "03-Work", "04-Learning", "05-Exports"):
        if not (destination / folder / ".gitkeep").is_file():
            raise SystemExit(f"wheel-installed create_project_starter did not produce {folder}/.gitkeep")


def electrical_smoke(cli: Path, python: Path, root: Path) -> None:
    """Run the new draft operations and load their skill assets without a checkout."""
    request = root / "transformer input.json"
    write_json(request, {
        "mode": "check_nameplate", "system": "balanced_three_phase",
        "voltage_basis": "line_to_line", "primary_voltage_v": "480",
        "secondary_voltage_v": "208", "rated_kva": "75",
        "scenario_id": "wheel-fictional", "source_refs": ["fictional nameplate"],
    })
    result = completed(json_command([str(cli), "calculate", "transformer-capacity", "--input", str(request)], root), "transformer")
    if abs(float(result["values"]["rated_primary_current_a"]) - 90.210979560879) > 1e-9:
        raise SystemExit("wheel transformer rated-current mismatch")
    sheet = command([str(cli), "calculate", "transformer-capacity", "--input", str(request), "--format", "markdown"], root).stdout
    if sheet.rstrip() != result["markdown"].rstrip() or result["record"]["engineering_use_approved"]:
        raise SystemExit("wheel transformer report drift or incorrect approval")
    write_json(request, {"system": "single_phase", "voltage_basis": "across_single_phase_load",
                         "voltage_v": "240", "basis": "real_power_kw", "value": "40",
                         "power_factor": "0.8", "scenario_id": "wheel-fictional", "source_refs": ["fictional load"]})
    power = completed(json_command([str(cli), "calculate", "electrical-power", "--input", str(request)], root), "power")
    if power["values"]["apparent_power_kva"] != "50":
        raise SystemExit("wheel power conversion mismatch")
    script = r"""from importlib.resources import files
import re
r=files('ohmni_fieldcraft.resources')
assert r.joinpath('references/electrical-v1.json').is_file()
base=r.joinpath('toolkit')
for path in base.rglob('*.md'):
 text=path.read_text(encoding='utf-8')
 for target in re.findall(r'\[[^]]+\]\(([^)]+)\)',text)+re.findall(r'<img[^>]*\bsrc="([^"]+)"',text):
  if not target.startswith(('https://','http://')):
   assert (path.parent/target.split('#')[0]).exists(),(path,target)
assert base.joinpath('skills/fieldcraft-transformer/SKILL.md').is_file()
assert base.joinpath('examples/calculations/transformer-capacity.json').is_file()
"""
    command([str(python), "-c", script], root)


def visual_smoke(cli: Path, python: Path, root: Path) -> None:
    """Prove visual math, local product records and packaged sheets from a fresh wheel."""
    request = root / "visual input.json"
    conduit = {"scenario_id": "wheel-visual", "raceway_label": "fictional raceway",
               "raceway_inner_diameter_in": "0.824", "raceway_source_ref": "fictional ID",
               "groups": [{"label": "Belden 2412", "count": 6, "diameter_in": "0.224",
                           "source_ref": "fictional supplied diameter"}]}
    write_json(request, conduit)
    result = completed(json_command([str(cli), "calculate", "conduit-fill-picture", "--input", str(request)], root), "conduit visual")
    if result["values"]["fill_percent"] != "44.339712" or result["evidence"]["engineering_use_approved"]:
        raise SystemExit("wheel conduit geometry or review state mismatch")
    if "<svg" not in result["svg"] or "No fill limit has been checked" not in result["svg"]:
        raise SystemExit("wheel conduit print sheet missing")
    # The packaged product record must either resolve to the same diameter or, once its
    # review date has passed, be refused; check whichever side of that date today is on.
    product_id = "belden-2412-0061000-rev-0.790"
    catalog = json.loads((ROOT / "src/ohmni_fieldcraft/resources/references/visual-cables-v1.json").read_text(encoding="utf-8"))
    review_due = next(item["review_due"] for item in catalog["products"] if item["id"] == product_id)
    conduit["groups"] = [{"label": "Belden 2412", "count": 6, "product_id": product_id}]
    write_json(request, conduit)
    if review_due < datetime.now(UTC).date().isoformat():
        stale = json_command([str(cli), "calculate", "conduit-fill-picture", "--input", str(request)], root, 2)
        if "review due" not in stale["errors"][0]["message"]:
            raise SystemExit(f"wheel stale product record was not refused: {stale}")
    else:
        product = completed(json_command([str(cli), "calculate", "conduit-fill-picture", "--input", str(request)], root), "conduit product")
        if product["values"]["fill_percent"] != "44.339712":
            raise SystemExit("wheel product record geometry mismatch")
    write_json(request, {"scenario_id": "wheel-offset", "rise_in": "3", "lateral_in": "4",
                         "bend_angle_deg": 30, "dimension_source_ref": "fictional dimensions"})
    saved = json_command([str(cli), "calculate", "rolling-offset", "--input", str(request),
                          "--output-directory", str(root / "visual packet")], root)
    if saved["status"] != "completed" or not all(Path(path).is_file() for path in saved["artifact_refs"]):
        raise SystemExit("wheel rolling packet incomplete")
    if saved["data"]["values"]["centerline_travel_in"] != "10.000000":
        raise SystemExit("wheel rolling geometry mismatch")
    script = r"""from importlib.resources import files
r=files('ohmni_fieldcraft.resources')
assert r.joinpath('references/visual-cables-v1.json').is_file()
assert r.joinpath('toolkit/skills/fieldcraft-visuals/SKILL.md').is_file()
assert r.joinpath('toolkit/calculators/steps/visual-toolkit.md').is_file()
assert r.joinpath('toolkit/examples/visuals/PRACTICE.md').is_file()
assert r.joinpath('toolkit/examples/visuals/building-wire.svg').is_file()
assert r.joinpath('toolkit/examples/visuals/building-wire.md').is_file()
"""
    command([str(python), "-c", script], root)


def engine_smoke(cli: Path, python: Path, root: Path) -> None:
    """Prove the installed calc engine runs on its own and through the Fieldcraft CLI, outside the checkout."""
    listed = command([str(python), "-m", "ohmni_calc", "list"], root).stdout
    if {line.split()[0] for line in listed.splitlines() if line.strip()} != ENGINE_TOOLS:
        raise SystemExit(f"wheel engine listing mismatch: {listed}")
    example = command([str(python), "-m", "ohmni_calc", "example", "voltage-drop"], root).stdout
    request = root / "engine voltage-drop.json"
    request.write_text(example, encoding="utf-8")
    worksheet = command([str(python), "-m", "ohmni_calc", "run", "voltage-drop", str(request),
                         "--out", str(root / "engine out")], root).stdout
    # Every table voltage drop reads is signed in verified_2023.json (the 2023 default): the installed wheel must
    # find that file.
    signed_line = "Checked against the printed 2023 NEC on 2026-12-10: "
    if "8.19 V (1.71%)" not in worksheet or signed_line not in worksheet or "What to confirm on this job" in worksheet:
        raise SystemExit("wheel engine voltage-drop worksheet mismatch")
    if not (root / "engine out" / "voltage-drop.svg").is_file():
        raise SystemExit("wheel engine picture missing")
    for edition in ("2023", "2017"):
        lines = command([str(python), "-m", "ohmni_calc", "tables", edition], root).stdout.splitlines()
        signed = [line for line in lines if f"checked against the printed {edition} NEC on 2026-" in line]
        if (len(lines) != 170 or len(signed) != 56
                or any("unverified" not in line for line in lines if line not in signed)):
            raise SystemExit(f"wheel engine {edition} table status mismatch")
    for name in sorted(ENGINE_TOOLS):
        described = json_command([str(cli), "tools", name], root)
        skill = Path(described["ask_from"])
        if not skill.is_file() or ROOT in skill.resolve().parents:
            raise SystemExit(f"wheel engine skill for {name} missing or inside the checkout: {skill}")
        request = root / f"engine {name}.json"
        write_json(request, described["example"])
        result = json_command([str(cli), "calculate", name, "--input", str(request),
                               "--output-directory", str(root / "engine packets")], root)
        data = completed(result, f"engine {name}")
        if data["unverified_tables"] and "What to confirm on this job" not in data["worksheet"]:
            raise SystemExit(f"wheel engine {name} lost the unchecked-table warning")
        paths = {Path(path).name for path in result["artifact_refs"]}
        expected = {"input.json", "result.json", "sheet.md"} | ({"sheet.svg"} if data["svg"] else set())
        if paths != expected or "c40c6b1" not in data["record"]["engine_source"]:
            raise SystemExit(f"wheel engine {name} saved output incomplete: {paths}")
    request = root / "engine naperville.json"
    drop = json_command([str(cli), "tools", "voltage-drop"], root)["example"]
    write_json(request, dict(drop, jurisdiction="naperville", permit_date="2026-04-01"))
    town = completed(json_command([str(cli), "calculate", "voltage-drop", "--input", str(request)], root), "engine town")
    if (town["edition_basis"]["adopted_edition"] != 2023 or town["edition_basis"]["state"] != "hold"
            or town["edition_basis"]["table_edition"] != 2023
            or town["edition_table_evidence"]["ampacity_cu"]["edition"] != 2023
            or "printed 2023 NEC" not in town["machine_checked_tables"]["ampacity_cu"]
            or any(check["passed"] for check in town["checks"])):
        raise SystemExit(f"wheel engine DuPage town run mismatch: {town['code_basis']}")
    write_json(request, dict(drop, jurisdiction="naperville", permit_date="2026-03-31"))
    before = completed(json_command([str(cli), "calculate", "voltage-drop", "--input", str(request)], root),
                       "engine town before April 2026")
    if before["edition_basis"]["table_edition"] != 2017 or "printed 2017 NEC" not in before["worksheet"]:
        raise SystemExit("wheel engine Naperville 2017 run mismatch")
    study = json_command([str(cli), "tools", "commercial-service-study"], root)["example"]
    del study["nec_edition"]
    write_json(request, dict(study, jurisdiction="naperville", permit_date="2026-04-01"))
    commercial = completed(json_command([str(cli), "calculate", "commercial-service-study", "--input", str(request)],
                                        root), "engine commercial town")
    if (commercial["edition_basis"]["state"] != "hold" or commercial["edition_basis"]["calculation_edition"] != 2023
            or commercial["edition_table_evidence"]["ampacity_cu"]["status"] != "verified"
            or "250.24(D)(1)" not in commercial["edition_rule_evidence"]["Neutral sizing"]["sections"]
            or commercial["edition_table_evidence"]["local_naperville"]["status"] != "unverified"
            or any(check["passed"] for check in commercial["checks"])):
        raise SystemExit("wheel engine commercial study lost edition or local evidence")
    locate_example = ("from importlib.resources import files; "
                      "print(files('ohmni_fieldcraft.resources').joinpath("
                      "'toolkit/examples/calculations/naperville-commercial-service-study.json'))")
    packaged_example = command([str(python), "-c", locate_example], root)
    naperville = completed(json_command([str(cli), "calculate", "commercial-service-study",
                                         "--input", packaged_example.stdout.strip()], root), "documented DPU-E service")
    if (naperville["edition_basis"]["state"] != "edition_matched"
            or naperville["edition_table_evidence"]["local_naperville"]["status"] != "verified"
            or not all(check["passed"] for check in naperville["checks"])):
        raise SystemExit("wheel did not reproduce the documented Naperville comparison")
    request = root / "engine chicago commercial.json"
    write_json(request, dict(study, jurisdiction="chicago", permit_date="2026-11-23",
                             load_basis_edition=2017, load_basis="Fictional NEC 2017 demand schedule L-01"))
    chicago = completed(json_command([str(cli), "calculate", "commercial-service-study", "--input", str(request)],
                                     root), "engine commercial Chicago")
    if (chicago["edition_basis"]["state"] != "hold" or chicago["edition_basis"]["calculation_edition"] != 2017
            or "250.24(C)(1)" not in chicago["edition_rule_evidence"]["Neutral sizing"]["sections"]
            or "local_chicago" not in chicago["unverified_tables"]
            or chicago["edition_table_evidence"]["chicago_bundling"]["status"] != "verified"
            or any(check["passed"] for check in chicago["checks"])):
        raise SystemExit("wheel engine Chicago commercial study lost edition or local hold")
    script = r"""from importlib.resources import files
r=files('ohmni_fieldcraft.resources')
assert r.joinpath('toolkit/calculators/steps/engine-calculations.md').is_file()
assert r.joinpath('toolkit/src/ohmni_calc/skills/ohmni-field-engineer/SKILL.md').is_file()
e=files('ohmni_calc')
assert e.joinpath('skills/voltage-drop/SKILL.md').is_file() and e.joinpath('SOURCE.md').is_file()
assert e.joinpath('verified.json').is_file() and e.joinpath('verified_2023.json').is_file()
"""
    command([str(python), "-c", script], root)


def check_public_files(names: list[str]) -> None:
    for name in names:
        if ".maintainer" in Path(name).parts:
            raise SystemExit("private maintainer material found in a distribution")


def main() -> None:
    wheel = max((ROOT / "dist").glob("ohmni_fieldcraft-*.whl"), key=lambda path: path.stat().st_mtime)
    with zipfile.ZipFile(wheel) as package:
        check_public_files(package.namelist())
    source = wheel.with_name(wheel.name.rsplit("-", 3)[0] + ".tar.gz")
    if source.is_file():
        with tarfile.open(source) as archive:
            check_public_files(archive.getnames())
    with tempfile.TemporaryDirectory(prefix="fieldcraft wheel ") as temporary:
        root = Path(temporary)
        venv = root / "venv"
        python = venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        cli = venv / ("Scripts/fieldcraft.exe" if sys.platform == "win32" else "bin/fieldcraft")
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        subprocess.run([str(python), "-m", "pip", "install", str(wheel)], check=True)
        listing = json_command([str(cli), "tools"], root)
        fieldcraft_tools = {"electrical-power", "transformer-capacity", "unit-convert", "concrete-volume",
                            "conduit-fill-picture", "rolling-offset", "voltage-drop-given-impedance",
                            "conductor-options", "load-schedule", "cable-pull", "cable-sidewall", "cable-bend",
                            "cable-incline", "cable-route", "motor-start", "branch-ampacity-2023", "feeder-ampacity",
                            "conduit-fill-2023", "lighting-load-2023", "receptacle-demand-2023",
                            "commercial-feeder-2023", "commercial-service-2023", "feeder-protection-2023",
                            "commercial-unbalanced-2023", "service-protection-2023", "commercial-addition",
                            "oracle-panel-rows", "count-gap", "reading-check", "circuit-crosscheck", "match-line-count", "panel-directory", "panel-reconciliation"}
        if {item["name"] for item in listing} != fieldcraft_tools | ENGINE_TOOLS:
            raise SystemExit(f"wheel calculator listing mismatch: {listing}")
        for name in ("count-gap", "reading-check", "circuit-crosscheck", "match-line-count", "panel-directory", "panel-reconciliation", "voltage-drop-given-impedance", "conductor-options", "load-schedule", "cable-pull", "cable-sidewall", "cable-bend", "cable-incline", "cable-route", "motor-start", "branch-ampacity-2023", "feeder-ampacity", "conduit-fill-2023", "lighting-load-2023", "receptacle-demand-2023", "commercial-feeder-2023", "commercial-service-2023", "feeder-protection-2023", "commercial-unbalanced-2023", "service-protection-2023", "commercial-addition"):
            request = root / f"{name}.json"
            write_json(request, json_command([str(cli), "tools", name], root)["example"])
            result = json_command([str(cli), "calculate", name, "--input", str(request),
                                   "--output-directory", str(root / "packets")], root)
            completed(result, name)
            paths = {Path(path).name for path in result["artifact_refs"]}
            if paths != {"input.json", "result.json", "sheet.md"}:
                raise SystemExit(f"wheel {name} paired output incomplete: {paths}")
        mixed_conduit = ROOT / "examples/calculations/conduit-fill-mixed-study.json"
        mixed_result = completed(json_command([str(cli), "calculate", "conduit-fill-2023", "--input", str(mixed_conduit)], root), "mixed conduit")
        if mixed_result["values"]["fill_percent"] != "11.000000":
            raise SystemExit(f"wheel mixed conduit fixture mismatch: {mixed_result}")
        office_example = ROOT / "examples/calculations/office-receptacle-demand.json"
        office_result = completed(json_command([str(cli), "calculate", "receptacle-demand-2023", "--input", str(office_example)], root), "office receptacle")
        if office_result["values"]["demand_component_va"] != "8500" or office_result["values"]["office_controlling_basis"] != "area_floor":
            raise SystemExit(f"wheel office receptacle fixture mismatch: {office_result}")
        for name, filename in (("commercial-feeder-2023", "commercial-feeder-three-phase.json"),
                               ("commercial-service-2023", "commercial-service-three-phase.json")):
            example = ROOT / "examples/calculations" / filename
            values = completed(json_command([str(cli), "calculate", name, "--input", str(example)], root), name)["values"]
            if (values.get("handoff_system", values.get("system")) != "balanced_three_phase"
                    or values.get("disposition") not in {"ordinary_feeder_consumer_exercised", "ordinary_service_capacity_study_only"}):
                raise SystemExit(f"wheel balanced three-phase {name} was held: {values}")
        addition_description = json_command([str(cli), "tools", "commercial-addition"], root)
        addition_input = root / "addition.json"
        write_json(addition_input, addition_description["example"])
        addition = completed(json_command([str(cli), "calculate", "commercial-addition", "--input", str(addition_input)], root), "commercial addition")
        if (addition["values"]["alternatives"][0]["boundaries"][0]["motor_group"]["delta_required_a"] != "32.5"
                or addition["record"]["method_id"] != "commercial-addition.incremental.v4"):
            raise SystemExit("wheel commercial motor-group change mismatch")
        conflicted = json.loads(json.dumps(addition_description["example"]))
        conflicted["source_conflicts"] = ["Authored conflicting demand baselines; neither selected"]
        conflicted["alternatives"][0]["boundaries"][0]["capacity_limit_va"] = "85000"
        write_json(addition_input, conflicted)
        conflicted_values = completed(json_command([str(cli), "calculate", "commercial-addition", "--input", str(addition_input)], root), "conflicted addition")["values"]
        held_demand = conflicted_values["alternatives"][0]["boundaries"][0]
        if (held_demand["demand_after_or_sensitivity_va"] != "82516.660498395405"
                or held_demand["exceeds_established_demand_capacity"] is not None
                or conflicted_values["separate_comparisons_conditional_on_recorded_conflicts"] is not True
                or addition["values"]["separate_comparisons_conditional_on_recorded_conflicts"] is not False):
            raise SystemExit("wheel did not retain sensitivity and hold conflicted demand capacity")
        supplied = addition_description["example"]
        supplied_boundary = supplied["alternatives"][0]["boundaries"][0]
        supplied_boundary.pop("motor_group")
        supplied_boundary.update(delta_method="supplied", supplied_demand_delta_va="4000",
                                 demand_delta_source_ref="Authored unbalanced sensitivity",
                                 demand_delta_applicability_confirmed=True)
        write_json(addition_input, supplied)
        supplied_result = completed(json_command([str(cli), "calculate", "commercial-addition", "--input", str(addition_input)], root), "supplied addition")
        if supplied_result["values"]["alternatives"][0]["boundaries"][0]["balanced_addition_equivalent_line_current_a"] is not None:
            raise SystemExit("wheel inferred balanced addition current without confirmation")
        supplied["branch"] = {"source_ref": "Authored equipment rating", "available_fault_a": "5000",
                              "candidate_interrupting_a": "10000", "fault_ratings_source_ref": "Authored rating only",
                              "same_location_voltage_and_rating_applicability_confirmed": True}
        write_json(addition_input, supplied)
        unconfirmed_fault = completed(json_command([str(cli), "calculate", "commercial-addition", "--input", str(addition_input)], root), "unconfirmed fault")["values"]
        if unconfirmed_fault["interrupting_rating_meets_supplied_fault"] is not None:
            raise SystemExit("wheel accepted available fault without its own source")
        supplied["branch"].update(available_fault_source_ref="Authored fault study",
                                  available_fault_at_relevant_terminals_confirmed=True,
                                  candidate_interrupting_source_ref="Authored device rating",
                                  candidate_interrupting_at_actual_voltage_confirmed=True)
        write_json(addition_input, supplied)
        incomplete_addition_fault = completed(json_command([str(cli), "calculate", "commercial-addition", "--input", str(addition_input)], root), "incomplete addition fault study")["values"]
        if incomplete_addition_fault["interrupting_rating_meets_supplied_fault"] is not None:
            raise SystemExit("wheel accepted addition fault input without complete-study confirmation")
        supplied["branch"]["available_fault_complete_maximum_study_confirmed"] = True
        write_json(addition_input, supplied)
        confirmed_addition_fault = completed(json_command([str(cli), "calculate", "commercial-addition", "--input", str(addition_input)], root), "confirmed addition fault study")["values"]
        if confirmed_addition_fault["interrupting_rating_meets_supplied_fault"] is not True:
            raise SystemExit("wheel did not compare independently confirmed fault evidence")
        unbalanced_example = ROOT / "examples/calculations/commercial-unbalanced.json"
        unbalanced = completed(json_command([str(cli), "calculate", "commercial-unbalanced-2023", "--input", str(unbalanced_example)], root), "unbalanced commercial")
        phase_floors = unbalanced["values"]["phase_conservative_feeder_floor_a"]
        if (phase_floors != {"A": "85", "B": "32.5", "C": "22.5"}
                or unbalanced["record"]["method_id"] != "UC01.unbalanced-wye-fundamental.v2"):
            raise SystemExit(f"wheel nonoffice phase-floor mismatch: {phase_floors}")
        unknown_pf = json.loads(unbalanced_example.read_text(encoding="utf-8"))
        unknown_pf["phase_sequence"] = None
        unknown_pf["loads"][0].update(category="unknown", apparent_va=None, demand_basis_source_ref=None,
                                       power_factor=None, reactive_direction=None)
        unknown_path = root / "unbalanced-unknown-pf.json"
        write_json(unknown_path, unknown_pf)
        held = completed(json_command([str(cli), "calculate", "commercial-unbalanced-2023", "--input", str(unknown_path)], root), "unknown PF")
        if held["values"]["disposition"] != "withheld_scope_or_source" or held["values"]["line_current_a"]:
            raise SystemExit("wheel unbalanced unknown PF did not withhold phasors")
        invalid_factor = json.loads(unbalanced_example.read_text(encoding="utf-8"))
        invalid_factor["neutral_candidate"]["conductor_count_factor"] = "80"
        factor_path = root / "unbalanced-percent-factor.json"
        write_json(factor_path, invalid_factor)
        if json_command([str(cli), "calculate", "commercial-unbalanced-2023", "--input", str(factor_path)], root, 2)["status"] != "invalid_input":
            raise SystemExit("wheel accepted a conductor-count percentage as a multiplier")
        conflict = json.loads(unbalanced_example.read_text(encoding="utf-8"))
        phase_load = conflict["loads"][1]
        phase_load.update(apparent_va="12000", power_factor="1", reactive_direction="unity", classification="noncontinuous")
        conflict["loads"] = [dict(phase_load, label=phase, connection=f"{phase}-N") for phase in "ABC"]
        neutral = conflict["neutral_candidate"]
        neutral.update(code_minimum_required_a="0", harmonic_allowance_a="0", base_ampacity_a="1",
                       adjustment_base_ampacity_a="1", temperature_factor="1", conductor_count_factor="1")
        neutral["separately_confirmed_22061b2_reduction"] = {
            "article_22061a_established_load_a": "0", "eligible_portion_above_200_a": "0",
            "source_ref": "Authored zero baseline", "established_neutral_load_and_eligible_portion_confirmed": True,
            "prohibited_portions_and_all_22061c_exclusions_verified": True,
        }
        conflict_path = root / "unbalanced-neutral-conflict.json"
        write_json(conflict_path, conflict)
        conflict_values = completed(json_command([str(cli), "calculate", "commercial-unbalanced-2023", "--input", str(conflict_path)], root), "neutral conflict")["values"]
        if conflict_values["neutral_unreduced_ln_load_bound_a"] != "100" or conflict_values["neutral_comparison_required_a"] is not None:
            raise SystemExit("wheel did not hold the conflicting neutral baseline")
        service_input = json.loads((ROOT / "examples/calculations/service-protection.json").read_text(encoding="utf-8"))
        service_input["candidate_rating_a"] = "90"
        service_input["equipment_maximum_ocpd_a"] = "125"
        for phase, label in zip(service_input["phase_conductors"], "ABC", strict=True):
            phase["required_device_minimum_a"] = str(max(Decimal(phase_floors[label]), Decimal(60)))
            phase["service_requirement_source_ref"] = "Invented source-confirmed service minimum and wheel load output"
            phase["conductor_adjusted_ampacity_a"] = "100"
        handoff_path = root / "nonoffice-service-handoff.json"
        write_json(handoff_path, service_input)
        service_result = completed(json_command([str(cli), "calculate", "service-protection-2023", "--input", str(handoff_path)], root), "nonoffice service protection")
        service_values = service_result["values"]
        if service_values["candidate_within_direct_current_envelope"] is not True or service_values["interrupting_rating_not_below_available_fault"] is not True:
            raise SystemExit(f"wheel nonoffice service handoff failed: {service_values}")
        if service_result["record"]["method_id"] != "SP01.direct-service-protection.nec-2023.v2":
            raise SystemExit("wheel service protection method identity is stale")
        service_input["available_fault_source_ref"] = "Authored transformer-only estimate"
        service_input["available_fault_complete_maximum_study_confirmed"] = None
        write_json(handoff_path, service_input)
        incomplete_fault = completed(json_command([str(cli), "calculate", "service-protection-2023", "--input", str(handoff_path)], root), "incomplete fault study")["values"]
        if incomplete_fault["candidate_within_direct_current_envelope"] is not True or incomplete_fault["interrupting_rating_not_below_available_fault"] is not None:
            raise SystemExit("wheel treated a transformer-only estimate as a complete fault study")
        current_path = root / "fault-current-units.json"
        write_json(current_path, {"value": "65", "source_unit": "kA", "target_unit": "A"})
        rating = completed(json_command([str(cli), "calculate", "unit-convert", "--input", str(current_path)], root), "fault rating conversion")
        if Decimal(rating["value"]) != 65000:
            raise SystemExit("wheel kiloampere conversion mismatch")
        service_input.update(available_fault_current_a="100000", interrupting_rating_a=rating["value"],
                             available_fault_source_ref="Authored complete fault study", available_fault_complete_maximum_study_confirmed=True)
        write_json(handoff_path, service_input)
        fault_values = completed(json_command([str(cli), "calculate", "service-protection-2023", "--input", str(handoff_path)], root), "fault rating consumer")["values"]
        if fault_values["interrupting_rating_not_below_available_fault"] is not False:
            raise SystemExit("wheel did not reject the undersized interrupting rating")
        context_script = r"""from copy import deepcopy
from decimal import Inexact, Rounded, ROUND_DOWN, localcontext
from ohmni_fieldcraft.services.tools import TOOLS, run
for name in ('transformer-capacity', 'motor-start', 'load-schedule'):
    request = deepcopy(TOOLS[name].example)
    if name == 'motor-start':
        request.update(locked_rotor_current_a='100', transformer_secondary_rated_current_a='3')
    if name == 'load-schedule':
        request['entries'][0]['connected_va'] = '100000'
    expected = run(name, request)
    with localcontext() as context:
        context.prec = 4
        context.Emin, context.Emax = -4, 4
        context.rounding = ROUND_DOWN
        context.traps[Inexact] = context.traps[Rounded] = True
        actual = run(name, request)
    assert expected.status == actual.status == 'completed', name
    assert expected.data == actual.data, name
"""
        command([str(python), "-c", context_script], root)
        concrete = root / "concrete input.json"
        write_json(concrete, json_command([str(cli), "tools", "concrete-volume"], root)["example"])
        if completed(json_command([str(cli), "calculate", "concrete-volume", "--input", str(concrete)], root), "concrete")["total_yd3"] != "22.00":
            raise SystemExit("wheel concrete fixture mismatch")
        write_json(concrete, {"width_ft": 1})
        rejected = json_command([str(cli), "calculate", "concrete-volume", "--input", str(concrete)], root, 2)
        if rejected["status"] != "invalid_input" or not rejected.get("questions"):
            raise SystemExit("wheel invalid-input response lacks questions")
        starter_smoke(python, root)
        electrical_smoke(cli, python, root)
        visual_smoke(cli, python, root)
        engine_smoke(cli, python, root)
        guide = command([str(cli), "agent-guide"], root).stdout
        soul = (ROOT / "SOUL.md").read_text(encoding="utf-8").strip()
        agent_guide = (ROOT / "AGENT_GUIDE.md").read_text(encoding="utf-8").strip()
        if not guide.startswith(soul) or not guide.strip().endswith(agent_guide):
            raise SystemExit("wheel agent-guide must print SOUL.md first, then the canonical agent guide")
        # Follow the printed locations as a host agent would, from a fresh wheel
        # and a working directory outside the checkout.
        locations = {}
        for label in ("Agent guide file", "Workflows", "Calculators", "Calculation examples"):
            matches = [line[len(label) + 2:] for line in guide.splitlines() if line.startswith(label + ": ")]
            if len(matches) != 1:
                raise SystemExit(f"wheel agent-guide missing unique {label}")
            locations[label] = Path(matches[0])
        toolkit = locations["Workflows"].parent
        workflow = locations["Calculators"] / "steps/commercial-addition.md"
        practice = toolkit / "examples/print-review"
        for source in (ROOT / "skills").glob("fieldcraft-*/SKILL.md"):
            installed = toolkit / source.relative_to(ROOT)
            if not installed.is_file() or installed.read_bytes() != source.read_bytes():
                raise SystemExit(f"wheel missing or stale skill: {source.parent.name}")
        for asset in ("AGENTS.md", "CLAUDE.md", "docs/setup/codex.md", "docs/setup/claude-code.md",
                      "skills/README.md", "calculators/README.md", "calculators/steps/concrete-volume.md", "START-HERE.md",
                      "workflows/before-commitment.md", "workflows/drawing-revisions.md",
                      "workflows/review-print-set.md", "workflows/print-checks.md", "workflows/job-questions.md",
                      "workflows/receive-prints.md", "examples/print-review/public-bids.md",
                      "examples/print-review/fan-order.pdf", "examples/print-review/H3-marks.pdf", "docs/assets/h3-sweeps.pdf",
                      "examples/print-review/coordination.md", "examples/print-review/baymist-coordination.pdf",
                      "docs/setup/connections.md",
                      "skills/fieldcraft-print-review/SKILL.md", "examples/print-review/README.md",
                      "skills/fieldcraft-second-opinion/SKILL.md", "workflows/second-opinion.md",
                      "examples/print-review/before-you-order.pdf", "examples/print-review/pedestal-check.json", "templates/drawing-log.csv",
                      "examples/print-review/challenge.pdf", "examples/print-review/marked-answer.pdf"):
            if not (toolkit / asset).is_file():
                raise SystemExit(f"wheel print-review asset missing: {asset}")
        if len(list((practice / "Prints").glob("*.pdf"))) != 4:
            raise SystemExit("wheel practice drawing set incomplete")
        inbox = root / "Job inbox"
        inbox.mkdir()
        intake = [str(cli), "receive-prints", "--from", "email", "--inbox", str(inbox),
                  "--file", str(practice / "before-you-order.pdf")]
        plan = json_command(intake, root)
        assert plan["status"] == "preview" and not list(inbox.iterdir())
        saved = json_command([*intake, "--approve", plan["approval"]], root)
        assert saved["status"] == "saved"
        check = json_command([str(cli), "receive-prints", "--check", saved["destination"]], root)
        assert check["status"] == "checked" and check["selection"] == plan["selection"]
        reviewed = json_command([str(cli), "review", "--input", str(practice / "checks.json"),
                                 "--output-directory", str(root / "practice job")], root, 1)
        if ([row["status"] for row in reviewed["checks"]] != ["failed", "completed", "conflict", "incomplete"]
                or reviewed["release_authorized"] or not all(Path(p).is_file() for p in reviewed["artifact_refs"])):
            raise SystemExit("wheel print review lost a finding or failed to save the packet")
        second = practice / "second-opinion.json"
        check = json_command([str(cli), "review", "--input", str(second)], root, 1)
        if not check["checks"][0]["result"]["data"]["values"]["exceeds_supplied_limit"]:
            raise SystemExit("wheel missed the supplied limit on the current print")
        wrong = json.loads(second.read_text(encoding="utf-8"))
        wrong["checks"][0]["inputs"]["one_way_length_ft"] = "240"
        altered = root / "stale-footage.json"
        write_json(altered, wrong)
        conflict = json_command([str(cli), "review", "--input", str(altered)], root, 4)
        row = conflict["checks"][0]
        if row["status"] != "conflict" or row["result"] is not None or conflict["release_authorized"]:
            raise SystemExit("wheel calculated using superseded footage despite a conflicting second reading")
        service_skill = toolkit / "skills/fieldcraft-commercial-service/SKILL.md"
        if not service_skill.is_file():
            raise SystemExit("wheel commercial-service skill missing")
        skill_text = service_skill.read_text(encoding="utf-8")
        skill_links = re.findall(r"\]\(([^)]+)\)", skill_text)
        required_links = {"../../calculators/steps/commercial-addition.md", "../../calculators/steps/commercial-unbalanced.md",
                          "../../calculators/steps/commercial-service.md", "../../calculators/steps/service-protection.md",
                          "practice/exercise.md", "practice/worked-answer.md"}
        if ("fieldcraft-commercial-service" not in skill_text or not required_links.issubset(skill_links)
                or any(not (service_skill.parent / link).is_file() for link in skill_links)):
            raise SystemExit("wheel commercial-service skill or linked workflows missing")
        practice_input = service_skill.parent / "practice/fixtures/drive-power.json"
        if not practice_input.is_file():
            raise SystemExit("wheel practice input missing")
        practice_run = json_command([str(cli), "calculate", "electrical-power", "--input", str(practice_input),
                                     "--output-directory", str(root / "practice-packet")], root)
        practice_data = completed(practice_run, "packaged practice calculation")
        if abs(float(practice_data["values"]["apparent_power_kva"]) - 11.639381) > 0.00001:
            raise SystemExit("wheel practice calculation mismatch")
        if (locations["Agent guide file"].read_text(encoding="utf-8").strip() != agent_guide
                or not workflow.is_file() or "commercial-addition" not in workflow.read_text(encoding="utf-8")
                or not locations["Calculation examples"].is_dir()
                or not (locations["Workflows"] / "organize-files.md").is_file()
                or {p.name for p in locations["Workflows"].glob("*.md")}
                != {p.name for p in (ROOT / "workflows").glob("*.md")}
                or {p.relative_to(locations["Calculators"]) for p in locations["Calculators"].rglob("*.md")}
                != {p.relative_to(ROOT / "calculators") for p in (ROOT / "calculators").rglob("*.md")}
                or "Fieldcraft workflows are included here." not in guide
                or ROOT in workflow.resolve().parents):
            raise SystemExit("wheel agent-guide locations or checkout boundary are wrong")
        guide_input = root / "guide-discovered-input.json"
        write_json(guide_input, json_command([str(cli), "tools", "commercial-addition"], root)["example"])
        guide_run = json_command([str(cli), "calculate", "commercial-addition", "--input", str(guide_input),
                                  "--output-directory", str(root / "guide-discovered-packet")], root)
        guide_data = completed(guide_run, "guide-discovered commercial addition")
        guide_files = {Path(path).name: Path(path) for path in guide_run["artifact_refs"]}
        if (guide_data["values"]["alternatives"][0]["boundaries"][0]["motor_group"]["delta_required_a"] != "32.5"
                or set(guide_files) != {"input.json", "result.json", "sheet.md"}
                or json.loads(guide_files["result.json"].read_text(encoding="utf-8")) != guide_data
                or json.loads(guide_files["input.json"].read_text(encoding="utf-8")) != guide_data["record"]["input_snapshot"]
                or guide_files["sheet.md"].read_text(encoding="utf-8") != guide_data["markdown"]):
            raise SystemExit("wheel guide-discovered calculation or saved packet mismatch")
        script = r"""from importlib.resources import files
import re
r=files('ohmni_fieldcraft.resources').joinpath('toolkit')
for name in ('SOUL.md','AGENT_GUIDE.md'):
 for target in re.findall(r'\[[^]]+\]\(([^)]+)\)',r.joinpath(name).read_text(encoding='utf-8')):
  if name=='SOUL.md' and not target.startswith(('https://','http://')):
   assert r.joinpath(target.split('#')[0]).is_file(),(name,target)
assert 'SOUL.md' in r.joinpath('AGENT_GUIDE.md').read_text(encoding='utf-8')
"""
        command([str(python), "-c", script], root)
        licenses = command([str(python), "-c", "from importlib.metadata import files; print('\\n'.join(str(f) for f in files('ohmni-fieldcraft')))"], root).stdout
        if not all(name in licenses for name in ("LICENSE", "NOTICE", "LICENSING.md", "CC-BY-4.0.txt")):
            raise SystemExit("wheel is missing license files")


if __name__ == "__main__":
    main()
