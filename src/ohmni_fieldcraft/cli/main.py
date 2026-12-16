"""Command-line adapter for single calculations and grouped print checks."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from pydantic import ValidationError

from ohmni_calc.json_input import convert_number_tokens, load_json, read_number_tokens
from ohmni_calc.meter_csv import MeterCsvCapture
from ohmni_fieldcraft.cli import receive_prints
from ohmni_fieldcraft.contracts.results import error_result
from ohmni_fieldcraft.documents.print_checks import review_files
from ohmni_fieldcraft.services.print_checks import PrintReview, run_review
from ohmni_fieldcraft.services.tools import TOOLS, run
from ohmni_fieldcraft.toolkit_paths import (
    CHECKOUT_ROOT,
    InsideCheckout,
    is_toolkit_checkout,
    reject_inside_checkout,
    toolkit_file,
)

EXIT_CODES = {"completed": 0, "invalid_input": 2, "incomplete": 3, "unsupported": 3, "conflict": 4, "failed": 5}
VISUALS = {"conduit-fill-picture", "rolling-offset"}



def emit(value):
    print(json.dumps(value, indent=2, allow_nan=False))


def finish(result):
    emit(result.model_dump(mode="json"))
    return EXIT_CODES[result.status]


class Parser(argparse.ArgumentParser):
    def error(self, message):
        finish(error_result("invalid_input", "command", message, "Use --help for the supported command arguments."))
        raise SystemExit(2)


def parser():
    root = Parser(prog="fieldcraft")
    commands = root.add_subparsers(dest="command", required=True)
    receive_prints.register(commands)
    commands.add_parser("agent-guide", help="Print Ohmni's SOUL.md, then the agent guide.")
    tools = commands.add_parser("tools", help="List calculators, or show one calculator's input schema and example.")
    tools.add_argument("name", nargs="?", choices=sorted(TOOLS))
    tools.add_argument("--json", action="store_true", help="Accepted for compatibility; output is always JSON.")
    calculate = commands.add_parser("calculate", help="Run a calculator on a JSON input file.")
    calculate.add_argument("name", choices=sorted(TOOLS))
    calculate.add_argument("--input", required=True)
    calculate.add_argument("--format", choices=("json", "markdown", "svg"), default="json")
    calculate.add_argument("--json", action="store_true", help="Same as --format json.")
    calculate.add_argument("--output-directory", help="Save a new result folder outside the toolkit checkout.")
    review = commands.add_parser("review", help="Run the agent's sourced checks for a set of prints.")
    review.add_argument("--input", required=True, help="Job checks in JSON, prepared from the reviewed sheets.")
    review.add_argument("--output-directory", help="Keep a new review folder with inputs, findings and worksheets.")
    return root


def publish_packet(output_directory, folder_name, files_to_write):
    """Reserve a new folder and create each file exclusively; preserve partial output."""
    root = Path(output_directory).expanduser().resolve()
    reject_inside_checkout(root)
    root.mkdir(parents=True, exist_ok=True)
    destination = root / folder_name
    destination.mkdir(exist_ok=False)
    try:
        for name, content in files_to_write.items():
            path = destination / name
            if isinstance(content, bytes):
                flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
                descriptor = os.open(path, flags, 0o600)
                with os.fdopen(descriptor, "wb") as handle:
                    handle.write(content)
                continue
            with path.open("x", encoding="utf-8") as handle:
                handle.write(content)
    except OSError as error:
        raise RuntimeError(f"Result folder is incomplete at {destination}; inspect and preserve its contents.") from error
    return [str(destination / name) for name in files_to_write]


def save_visual(result, output_directory, kind):
    """Name the folder by its evidence so no earlier result is overwritten."""
    evidence = json.dumps(result.data["evidence"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    digest = hashlib.sha256(evidence.encode()).hexdigest()
    files_to_write = {
        "result.json": json.dumps(result.data, indent=2, ensure_ascii=True, allow_nan=False) + "\n",
        "sheet.svg": result.data["svg"],
        "sheet.md": result.data["markdown"],
    }
    if result.data.get("viewer_html"):
        files_to_write["rotate.html"] = result.data["viewer_html"]
    return publish_packet(output_directory, f"visual-{kind}-{digest}", files_to_write)


def save_calculation(result, output_directory, kind, *, meter_csv: MeterCsvCapture | None = None):
    """Keep the sheet, complete result and validated input together without replacing files."""
    evidence = result.data.get("record") or result.data["receipt"]
    inputs = dict(evidence["input_snapshot"])
    if "receipt" in result.data:
        inputs.update(scenario_id=evidence["scenario_id"], source_refs=evidence["source_refs"])
    identity = {key: value for key, value in evidence.items() if key != "calculation_id"}
    if kind == "commercial-service-study":
        # The same job can acquire a revised method, adoption record or table review.
        # Save the new result beside the original and keep exact duplicates exclusive.
        identity["study_result"] = result.data["result"]
    serialized = json.dumps(identity, sort_keys=True, separators=(",", ":"), allow_nan=False)
    digest = hashlib.sha256(serialized.encode()).hexdigest()
    files_to_write = {
        "result.json": json.dumps(result.data, indent=2, ensure_ascii=True, allow_nan=False) + "\n",
        "sheet.md": result.data["markdown"],
        "input.json": json.dumps(inputs, indent=2, ensure_ascii=True,
                                 allow_nan=False) + "\n",
    }
    if result.data.get("svg"):
        files_to_write["sheet.svg"] = result.data["svg"]
    if meter_csv is not None and meter_csv.data is not None:
        files_to_write[meter_csv.filename] = meter_csv.data
    return publish_packet(output_directory, f"calculation-{kind}-{digest}", files_to_write)


def review_prints(args):
    original = Path(args.input).read_bytes()
    tokens = read_number_tokens(original.decode("utf-8"))
    # Resolve exact service quantities only inside a runnable service study.
    # Other checks (including their nested arrays) retain ordinary JSON types.
    if isinstance(tokens, dict) and isinstance(tokens.get("checks"), list):
        for row in tokens["checks"]:
            if (isinstance(row, dict) and row.get("basis") in ("confirmed", "printed")
                    and row.get("calculator") == "commercial-service-study" and "inputs" in row):
                row["inputs"] = convert_number_tokens(row["inputs"], row["calculator"])
    review = PrintReview.model_validate(convert_number_tokens(tokens))
    result = run_review(review)
    if args.output_directory:
        files = review_files(original, result)
        digest = hashlib.sha256(files["checks.json"]).hexdigest()
        try:
            result["artifact_refs"] = publish_packet(args.output_directory, f"review-{digest}", files)
        except FileExistsError:
            return finish(error_result("conflict", "output_directory", "These checks already have a review folder.",
                                       "Keep the earlier review and use a new destination or revised inputs.", "conflict"))
        except InsideCheckout as error:
            return finish(error_result("invalid_input", "output_directory", str(error),
                                       "Save the review in the job folder outside the Fieldcraft checkout."))
        except (RuntimeError, OSError) as error:
            return finish(error_result("operation_failed", "output_directory", str(error),
                                       "Inspect the destination before retrying.", "failed"))
    emit(result)
    if result["status"] == "failed" and all(
        (row["result"] or {}).get("status") != "failed" for row in result["checks"]
    ):
        return 1  # The review ran and found an out-of-limit comparison.
    return EXIT_CODES[result["status"]]


def dispatch(args):
    if args.command == "receive-prints":
        return receive_prints.run(args)
    if args.command == "review":
        return review_prints(args)
    if args.command == "agent-guide":
        soul_file, guide_file = (toolkit_file(name, f"toolkit/{name}") for name in ("SOUL.md", "AGENT_GUIDE.md"))
        soul, guide = (path.read_text(encoding="utf-8") for path in (soul_file, guide_file))
        workflows = toolkit_file("workflows", "toolkit/workflows")
        knowledge = toolkit_file("knowledge/calculations", "toolkit/knowledge/calculations")
        examples = toolkit_file("examples/calculations", "toolkit/examples/calculations")
        scope = ("General workflows are available in this checkout." if is_toolkit_checkout(CHECKOUT_ROOT)
                 else "Fieldcraft workflows are included here. For host discovery, open the full checkout.")
        locations = (f"Agent guide file: {guide_file}\nCalculation workflows: {workflows}\n"
                     f"Calculation references: {knowledge}\nCalculation examples: {examples}\n{scope}")
        print(soul.rstrip() + "\n\n---\n\n" + locations + "\n\n---\n\n" + guide)
        return 0
    if args.command == "tools":
        if args.name:
            emit(TOOLS[args.name].describe(args.name))
        else:
            emit([{"name": name, "summary": tool.summary} for name, tool in TOOLS.items()])
        return 0
    chosen = "json" if args.json else args.format
    paired_save = TOOLS[args.name].supports_paired_save
    if args.output_directory and args.name not in VISUALS and not paired_save:
        return finish(error_result("invalid_input", "output_directory", "This calculator does not save result folders.",
                                   "Remove --output-directory or choose a picture or electrical calculator."))
    request = load_json(args.input, args.name)
    meter_csv = MeterCsvCapture.for_request(args.input, request) if args.name == "load-study" else None
    result = run(args.name, request, meter_csv=meter_csv)
    if result.status == "completed" and meter_csv is not None and meter_csv.data is not None:
        digest = meter_csv.expected_digest
        if args.output_directory and digest is None:
            digest = hashlib.sha256(meter_csv.data).hexdigest()
        if digest is not None:
            result.data["record"]["input_snapshot"][meter_csv.digest_key] = digest
    if result.status == "completed" and chosen != "json" and not result.data.get(chosen):
        return finish(error_result("invalid_input", "format", f"{args.name} has no {chosen} output.",
                                   "Use --format json for this calculator."))
    if result.status == "completed" and args.output_directory:
        try:
            if paired_save:
                result.artifact_refs = save_calculation(result, args.output_directory, args.name, meter_csv=meter_csv)
            else:
                result.artifact_refs = save_visual(result, args.output_directory, args.name)
        except FileExistsError:
            return finish(error_result("conflict", "output_directory", "A result with this evidence already exists.",
                                       "Keep the existing folder or change an input.", "conflict"))
        except InsideCheckout as error:
            return finish(error_result("invalid_input", "output_directory", str(error),
                                       "Save results in the job's own folder, outside the Fieldcraft checkout."))
        except (RuntimeError, OSError) as error:
            return finish(error_result("operation_failed", "output_directory", str(error),
                                       "Inspect the partial folder before retrying.", "failed"))
    if chosen != "json" and result.status == "completed":
        print(result.data[chosen])
        return 0
    return finish(result)


def main():
    # CLI output is a UTF-8 protocol even when Windows redirects a legacy-codepage stream.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', newline='\n')
    args = parser().parse_args()
    try:
        code = dispatch(args)
    except (ValueError, OSError, ValidationError) as error:
        code = finish(error_result("invalid_input", "request", str(error), "Correct the command or UTF-8 JSON file and retry."))
    except (RuntimeError, TypeError, AttributeError):
        code = finish(error_result("operation_failed", "runtime", "The toolkit could not complete this operation.", "Report the toolkit version and failing command.", "failed"))
    raise SystemExit(code)


if __name__ == "__main__":
    main()
