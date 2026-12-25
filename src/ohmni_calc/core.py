"""Ohmni calc core: one result shape, one registry, one command line.

Every calculator is a plain function that takes a dict of inputs and returns a
Result. The Result carries the answer, every step with the formula and the
numbers put into it, any checks, any warnings, the tables it used, and an SVG
picture. Nothing here calls a model. The math is Python, every time.
"""
from __future__ import annotations

import copy
import json
import math
import re
from dataclasses import dataclass, field, asdict
from fractions import Fraction
from threading import RLock
from typing import Any, Callable

from .meter_csv import MeterCsvCapture

REGISTRY: dict[str, dict[str, Any]] = {}
_JOB_LOCK = RLock()


def worksheet_line(value: str) -> str:
    """A job label must stay on its own line, never introduce a check or heading."""
    return re.sub(r"[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]+", " ", value)


@dataclass
class Step:
    """One line of the worksheet: what, the formula, the numbers, the result."""
    label: str
    formula: str = ""
    substitution: str = ""
    result: str = ""


@dataclass
class Check:
    """A comparison with a pass, marginal, fail, or hold state."""
    name: str
    passed: bool
    detail: str = ""
    state: str = ""

    def __post_init__(self):
        if self.state == "hold":
            self.passed = False
        if not self.state:
            self.state = ("fail" if not self.passed else
                          "marginal" if str(self.detail).startswith("MARGINAL") else "pass")


@dataclass
class Result:
    calc: str
    title: str
    inputs: dict
    answer: dict
    steps: list = field(default_factory=list)
    checks: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    tables_used: list = field(default_factory=list)
    figure_svg: str = ""
    code_basis: dict = field(default_factory=dict)
    edition_table_evidence: dict = field(default_factory=dict)
    edition_rule_evidence: dict = field(default_factory=dict)
    table_edition: int | None = None

    def step(self, label, formula="", substitution="", result=""):
        self.steps.append(Step(label, formula, substitution, str(result)))

    def check(self, name, passed, detail="", *, state=""):
        self.checks.append(Check(name, bool(passed), detail, state))

    def warn(self, text):
        self.warnings.append(text)

    def use_table(self, name, *, edition=None):
        if name not in self.tables_used:
            self.tables_used.append(name)
        if edition is not None:
            self._table_editions = getattr(self, "_table_editions", {})
            self._table_editions[name] = edition

    def to_dict(self):
        d = asdict(self)
        from . import tables
        d["table_status"] = {
            t: self.edition_table_evidence[t]["status"] if t in self.edition_table_evidence
            else tables.status(t, self.table_edition)
            for t in self.tables_used
        }
        d["for_comparison_only"] = list(getattr(self, "table_lines", []))
        return d

    @staticmethod
    def _check_lines(heading: str, checks: list[Check]) -> list[str]:
        if not checks:
            return []
        return [heading, *(f"  [{c.state.upper()}] {c.name}. {c.detail}".rstrip() for c in checks), ""]

    def worksheet(self) -> str:
        """Plain-text worksheet a foreman can read and check by hand."""
        from . import job_code, tables, worksheet_sources
        out = [self.title, "=" * len(self.title), ""]
        local_job = self.code_basis.get("job_code")
        if self.calc == "commercial-service-study":
            failures = [check.name for check in self.checks if check.state == "fail"]
            if failures:
                out += ["FAILED COMPARISONS: " + ", ".join(failures), ""]
            if self.code_basis.get("jurisdiction") is None and local_job is None:
                out += ["National study. A local service decision requires the job jurisdiction.", ""]

        basis_held = self.code_basis.get("state") == "hold"
        independent_holds = basis_held and "open_checks" in self.code_basis
        failed = []
        held = []
        remaining = []
        for check in self.checks:
            if check.state == "fail":
                failed.append(check)
            elif check.state == "hold" and not check.detail.startswith("Provisional comparison"):
                held.append(check)
            else:
                remaining.append(check)
        if independent_holds:
            outstanding = f"{len(held)} {'check still needs' if len(held) == 1 else 'checks still need'} evidence"
            out += ["OVERALL CONCLUSION OPEN. This is not an overall approval.",
                    f"  Why: {outstanding}.",
                    "  The study edition and its reference evidence are in place (records below).", ""]
            out += self._check_lines("Still open, and what each needs:", held)
            out += self._check_lines("Failed (stands even while other checks are open):", failed)
        else:
            if basis_held:
                out += ["CODE CHECK ON HOLD. The numbers below are provisional."]
                out += [f"  - {reason}" for reason in self.code_basis["reasons"]]
                out.append("")
            out += self._check_lines("Checks that need attention", failed + held)

        edition = self.table_edition or tables.active_edition()
        unchecked, references = self._table_references(edition)
        if unchecked:
            out += ["Review the job data and assumptions below before using this result.", ""]
        out.append("The answer")
        for k, v in self.answer.items():
            if k not in ("method_id", "commercial_service_study_input"):
                # None is an answer the code-basis hold withdrew (conduit-fill's "fits"): never print "None".
                out.append(f"  {k}: {'withheld while the code check is on hold' if v is None else v}")
        out.append("")
        out += worksheet_sources.unchecked_lines(unchecked, edition, self.edition_table_evidence)
        heading = "Established, each on the evidence stated with it:" if independent_holds else "Checks"
        out += self._check_lines(heading, remaining)
        if self.warnings:
            out += ["Watch for"]
            out += [f"  - {w}" for w in self.warnings]
            out.append("")

        if local_job is not None:
            out += job_code.worksheet(local_job)
        if self.calc == "commercial-service-study":
            for record in self.code_basis.get("adoption_source", []):
                out.append(f"Adoption record for NEC {record['edition']}: {record['authority']}")
                for label, key in (("Effective from", "effective_from"), ("Effective through", "effective_until"),
                                   ("Adoption source", "url"), ("Passage source", "passage_url"),
                                   ("Timing source", "timing_url")):
                    if record.get(key):
                        out.append(f"  {label}: {record[key]}")
                out.append("")
        for name, record in self.edition_rule_evidence.items():
            authority = record.get("authority", f"NEC {record['edition']}")
            out += [f"{authority} {name} ({record['sections']}): {record['status']}",
                    f"  {record['locator']}. {record['source']}", f"  {record['scope']}"]
            if record.get("errata"):
                out.append(f"  NFPA errata: {record['errata']}")
            out.append("")
        out += references
        for key in ("method_id", "commercial_service_study_input"):
            if key in self.answer:
                out += [f"{key}: {self.answer[key]}", ""]
        out.append("What you gave me")
        for k, v in self.inputs.items():
            if k != "job_code":
                out.append(f"  {k}: {v}")
        out += ["", "The work"]
        for i, s in enumerate(self.steps, 1):
            out.append(f"  {i}. {s.label}")
            if s.formula:
                out.append(f"     {s.formula}")
            if s.substitution:
                out.append(f"     {s.substitution}")
            if s.result:
                out.append(f"     = {s.result}")
        out += ["", "This is an electrician's study. It is not a stamped design, and the",
                "inspector and the engineer of record still decide."]
        return "\n".join(worksheet_line(line) for line in out)

    def _table_references(self, ed: int) -> tuple[list[str], list[str]]:
        """Keep the applicable table comparisons and identify unresolved references."""
        from . import tables

        out = []
        if self.code_basis.get("table_edition_reason"):
            out += [f"Code edition: {self.code_basis['table_edition_reason']}", ""]
        edition_checked = {
            name: record for name, record in self.edition_table_evidence.items() if record["status"] == "verified"
        }
        unverified = []
        signed = {}
        wrong_edition = {}
        for t in self.tables_used:
            if t in edition_checked:
                evidence = edition_checked[t]
                authority = evidence.get("authority", f"NEC {evidence['edition']}")
                out.append(f"Selected {authority} reference for {t}: {evidence['source']}")
                for key in ("scope", "verification"):
                    if evidence.get(key):
                        out.append(f"  {evidence[key]}")
                out.append("")
                continue
            status = self.edition_table_evidence.get(t, {}).get("status")
            e = None if status in ("missing", "unverified") else tables.signed_entry(t, ed)
            if status in ("wrong_edition", "missing", "unverified") or not e:
                unverified.append(t)
            if e and status == "wrong_edition":
                wrong_edition.setdefault(e.get("date", ""), []).append(t)
            elif e and status not in ("missing", "unverified"):
                signed.setdefault(e.get("date", ""), []).append(t)
        for date, names in signed.items():
            out += [f"Checked against the printed {ed} NEC on {date}: " + ", ".join(names), ""]
        for date, names in wrong_edition.items():
            out += [f"Checked against the printed {ed} NEC only, on {date}: " + ", ".join(names), ""]
        return unverified, out


LIMIT_LINES = (80.0, 85.0, 100.0, 125.0)


def edge_pct(pct: float, lines=LIMIT_LINES, places: int = 0) -> str:
    """A percent printed so it never lands on a pass or fail line it is not on (round six): `places` decimals when
    far from every line, else at least one more until the figure is on its true side: 762.6 A of 760 A is 100.3,
    not 100; 99.96 is 99.96, not 100.0; a 3.004 percent drop against 3 is 3.004, not 3.00."""
    for line in lines:
        if 1e-9 < abs(pct - line) < 0.5:
            d = max(places, 1)
            while round(pct, d) == line and d < 6:
                d += 1
            return f"{pct:.{d}f}"
    return f"{pct:.{places}f}"


def register(name: str, summary: str, example: dict, talk: list | None = None, contract: bool = False, *,
             method_edition: int | None = None, supported_editions: tuple[int, ...] = (),
             independent_checks: bool = False):
    """Decorator. `example` must run as is. `talk` lists what to ask the user.

    `contract=True` marks a calculator built from a written input contract (BUILD_SPEC rule 27). It reads
    no note, comment, or underscore keys: a fact parked in a note is a fact the answer never saw.

    `independent_checks=True` declares that every check states its own evidence and that a check whose
    prerequisite is open holds itself. An open check then keeps the overall conclusion on hold without
    withdrawing the other checks. A code-basis hold (edition, table or local evidence) still withdraws them all."""
    def deco(fn: Callable[[dict], Result]):
        REGISTRY[name] = {"fn": fn, "summary": summary, "example": example, "talk": talk or [],
                          "contract": bool(contract), "method_edition": method_edition,
                          "supported_editions": supported_editions,
                          "independent_checks": bool(independent_checks)}
        return fn
    return deco


IGNORED_KEYS = ("note", "notes", "comment", "comments")   # anyone can annotate a job file with these


class Tracked(dict):
    """A dict that remembers which keys were read.

    An input the calculator never looked at is almost always a misspelled key,
    and a misspelled key means the calculator ran on a default instead of the user's
    number. So an unread key stops the run instead of passing quietly.
    """

    def __init__(self, data=()):
        super().__init__()
        self._read = set()
        for k, v in dict(data).items():
            dict.__setitem__(self, k, _wrap(v))

    def __getitem__(self, k):
        self._read.add(k)
        return dict.__getitem__(self, k)

    def get(self, k, default=None):
        if dict.__contains__(self, k):
            self._read.add(k)
            return dict.__getitem__(self, k)
        return default

    def pop(self, k, *default):
        self._read.add(k)
        return dict.pop(self, k, *default)

    def setdefault(self, k, default=None):
        self._read.add(k)
        return dict.setdefault(self, k, default)

    def items(self):
        self._read.update(dict.keys(self))
        return dict.items(self)

    def values(self):
        self._read.update(dict.keys(self))
        return dict.values(self)

    def copy(self):
        self._read.update(dict.keys(self))
        return dict(dict.items(self))


def _wrap(v):
    if isinstance(v, Tracked):
        return v
    if isinstance(v, dict):
        return Tracked(v)
    if isinstance(v, list):
        return [_wrap(x) for x in v]
    return v


def _note_keys(obj, path="") -> list:
    """Every note, comment, or underscore key anywhere in the input, as a path."""
    found = []
    if isinstance(obj, dict):
        for k, v in dict.items(obj):
            where = f"{path}.{k}" if path else str(k)
            if str(k).startswith("_") or str(k).lower() in IGNORED_KEYS:
                found.append(where)
            else:
                found += _note_keys(v, where)
    elif isinstance(obj, list):
        for i, x in enumerate(obj):
            found += _note_keys(x, f"{path}[{i}]")
    return found


def _example_keys(obj) -> set:
    """Every key name a calculator's own example uses. Those are real inputs, never misspellings."""
    names = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            names.add(str(k))
            names |= _example_keys(v)
    elif isinstance(obj, list):
        for x in obj:
            names |= _example_keys(x)
    return names


def _unread(obj, path="") -> list:
    """Every key nobody read, as a path like segments[2].lenght_ft."""
    found = []
    if isinstance(obj, Tracked):
        for k in dict.keys(obj):
            where = f"{path}.{k}" if path else str(k)
            if str(k).startswith("_") or str(k).lower() in IGNORED_KEYS:
                continue
            if k not in obj._read:
                found.append(where)
            else:
                found += _unread(dict.__getitem__(obj, k), where)
    elif isinstance(obj, list):
        for i, x in enumerate(obj):
            found += _unread(x, f"{path}[{i}]")
    return found


# Inputs that may honestly be below zero. Everything else that is negative is a typo.
# Exact input names only: a name that merely contains one of these (temp_rise_c) does not get through.
MAY_BE_NEGATIVE = {"ambient_c", "ambient_f", "slope_deg", "rise_ft", "position_in", "readings"}
# Inputs that can never be zero, whatever calculator they show up in. A net under each calculator's own checks.
# Only names a calculator really reads, and only where zero can never be the truth. A count of zero grounds,
# a round fixture with no length, and a transformer with no load yet are all real, so those are not here.
NEVER_ZERO = {"volts", "system_volts", "primary_volts", "secondary_volts", "kva", "transformer_kva", "sets",
              "poles", "raceways", "ocpd_amps", "breaker_amps", "device_amps", "circuit_amps", "rating_amps",
              "nameplate_fla", "service_factor", "target_percent", "box_length_in", "box_width_in",
              "bolted_fault_amps", "hp", "hanger_spacing_ft", "rods_per_hanger", "pipes",
              "mounting_height_ft", "target_fc", "percent_impedance", "interrupting_rating", "terminals_rating"}


def _number_in_text(text: str):
    """The number a string holds when it is nothing but a number, else None. '12' and '1,200' yes, '1/0' no."""
    t = text.strip().replace(",", "")
    if not t:
        return None
    try:
        return float(t)
    except ValueError:
        return None


def _check_numbers(obj, path="inputs", key=""):
    """Stop numbers a job cannot have: NaN, infinity, a negative length, a zero voltage.

    JSON lets all of these in, and a calculator that runs on one gives a wrong
    answer that looks exact. `key` is the name the number sits under.
    """
    if isinstance(obj, bool):
        return
    num = None
    if isinstance(obj, (int, float)):
        num = obj
    elif isinstance(obj, str):
        num = _number_in_text(obj)   # "-4", "1,200", "nan": a number typed as text gets the same checks
    if num is not None:
        low = key.lower()
        try:
            finite = math.isfinite(num)
        except OverflowError:
            finite = False
        if not finite:
            shown = obj if isinstance(obj, str) or abs(num) < 1e30 else "a number too large to be real"
            raise ValueError(f"Input '{path}' is not a real number ({shown}). Ask for the real value.")
        if abs(num) > 1e9:
            raise ValueError(f"Input '{path}' is {obj}, far too large to be real. Read it back and ask.")
        if num < 0 and low not in MAY_BE_NEGATIVE:
            raise ValueError(f"Input '{path}' is negative ({obj}). Read it back and ask for the real value.")
        if num == 0 and low in NEVER_ZERO:
            raise ValueError(f"Input '{path}' is zero, which cannot be right. Read it back and ask for the real value.")
    elif isinstance(obj, dict):
        for k, v in dict.items(obj):
            _check_numbers(v, f"{path}.{k}" if path != "inputs" else str(k), str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _check_numbers(v, f"{path}[{i}]", key)


def _spelling_hint(message: str, tracked, real_names=()) -> str:
    """When a must-have is reported missing and an unread input is spelled almost like it, say so.
    A name the calculator's own example uses is a real input that had not been read yet, never a misspelling."""
    import difflib
    m = re.match(r"Missing input: ([A-Za-z_][A-Za-z0-9_]*)", message)
    if not m:
        return ""
    try:
        unread = _unread(tracked)
    except RecursionError:
        return ""
    leaves = {path.split(".")[-1].split("[")[0]: path for path in unread}
    leaves = {leaf: path for leaf, path in leaves.items() if leaf not in real_names}
    close = difflib.get_close_matches(m.group(1), list(leaves), n=1, cutoff=0.75)
    if not close or close[0] == m.group(1):
        return ""
    return (f"You gave '{leaves[close[0]]}', which nothing reads. If that was meant to be '{m.group(1)}', "
            "fix the spelling.")


def _normalize_names(obj, key=""):
    """Wire sizes and pipe trade sizes in the pack's own spelling, wherever they sit in the input.
    '#12', '12 AWG', '500 MCM' and '000' are sizes the user really says, and a miss here used to read as 1/0."""
    from . import tables
    if isinstance(obj, dict):
        return {k: _normalize_names(v, str(k)) for k, v in dict.items(obj)}
    if isinstance(obj, list):
        return [_normalize_names(v, key) for v in obj]
    low = key.lower()
    if isinstance(obj, (str, int, float)) and not isinstance(obj, bool):
        if low == "trade_size" or low.endswith("_trade_size"):
            return tables.norm_trade_size(obj)
        if (low == "size" or low.endswith("_size") or low == "largest_conductor") and low not in ("rod_size",
                                                                                                 "box_size"):
            return tables.norm_wire_size(obj)
    return obj


def _plain(obj):
    if isinstance(obj, dict):
        return {k: _plain(v) for k, v in dict.items(obj)}
    if isinstance(obj, list):
        return [_plain(v) for v in obj]
    return obj


def run(name: str, inputs: dict, *, meter_csv: MeterCsvCapture | None = None) -> Result:
    """Run one calculator. Bad input comes back as a ValueError written for a person, never a traceback.

    "jurisdiction": "chicago" on any calculator's inputs makes it a City of Chicago run: the calculators that
    Chicago's amendments reach apply them, and every answer says which code was used. The NEC tables are the 2023
    ones by default and the 2017 ones where the job's city is still on 2017 (edition_policy.table_edition).
    A DuPage County jurisdiction ("naperville", "unincorporated dupage", ...) makes it a town run: local_codes
    turns what the calculator says the job uses into the town's checks. The optional permit_date is the date
    specified by the adoption rule. Town runs may also read
    occupancy (residential or not),
    nm_use (temporary or permanent, where a town allows NM for temporary wiring only), and use_insulation
    (dual-rated or service-entrance cable, for a USE wire in a town that deletes Article 338), and circuit_kind
    (power, or control, signal or communications, where a town excepts such wiring and prints no voltage).
    Edition-aware methods select the adopted edition and gate conclusions that depend on unavailable evidence."""
    # The existing Chicago and DuPage helpers keep scratch state during the calculation.
    # Serialize public runs so concurrent requests cannot share a town or its reported wiring facts.
    with _JOB_LOCK:
        return _run_job(name, inputs, meter_csv=meter_csv)


def _run_job(name: str, inputs: dict, *, meter_csv: MeterCsvCapture | None = None) -> Result:
    from . import chicago, edition_policy, job_code, local_codes, nec2023, tables
    place, local, edition = None, {}, None
    local_job = None
    job_code_input = None
    local_keys = ("permit_date", "occupancy", "nm_use", "use_insulation", "circuit_kind")
    if isinstance(inputs, dict):
        supplied = {}
        calculator_inputs = {}
        for key, value in dict.items(inputs):
            normalized = str(key).strip().lower()
            if normalized in (*local_keys, "jurisdiction", "nec_edition", "job_code"):
                if normalized in supplied:
                    raise ValueError(f"Give {normalized!r} only once.")
                supplied[normalized] = value
            else:
                calculator_inputs[key] = value
        place = supplied.get("jurisdiction")
        edition = supplied.get("nec_edition")
        local = {key: supplied[key] for key in local_keys if key in supplied}
        inputs = calculator_inputs
        if "job_code" in supplied:
            if place is not None or local:
                raise ValueError("Give either 'job_code' or the built-in 'jurisdiction' and town inputs. "
                                 "Record permit details inside 'job_code' for a job profile.")
            job_code_input = copy.deepcopy(supplied["job_code"])
            local_job = job_code.resolve(job_code_input)
    requested = edition_policy.read_edition(edition, allow_chicago=name == "box-fill")
    where = local_codes.read(place)
    named = local_codes.named_edition(place)
    if named is not None:
        if requested is not None and requested != named:
            raise ValueError("The 'jurisdiction' and 'nec_edition' inputs name different NEC editions.")
        requested = named
    is_chicago = where == "chicago"
    town = where if where not in (None, "chicago") else None
    invalid_local = sorted(key for key, value in local.items()
                           if value not in (None, "") and (not is_chicago or key != "permit_date"))
    if town is None and invalid_local:
        raise ValueError("Inputs " + " and ".join(invalid_local) + " are read only on a DuPage County town run "
                         "(give jurisdiction as the town). Take them out, or ask which city or town the job is in.")
    registration = REGISTRY.get(name, {})
    method_edition = registration.get("method_edition")
    supported_editions = registration.get("supported_editions", ())
    local_service_facts = {}
    review_local_service = None
    if name == "commercial-service-study" and where in ("chicago", "naperville"):
        from . import commercial_chicago, commercial_naperville
        review_local_service = commercial_chicago.apply if is_chicago else commercial_naperville.apply
        service_key = f"{where}_service"
        if service_key in inputs:
            local_service_facts[service_key] = inputs.pop(service_key)
    edition_token = None
    try:
        if town is not None:
            local_codes.begin(town, **local)
        basis = edition_policy.resolve(where, requested, method_edition, permit_date=local.get("permit_date"))
        if local_job is not None:
            basis["job_code"] = local_job
            basis["adopted_edition"] = local_job["adopted_edition"]
            basis["reasons"].extend(local_job["adoption_reasons"])
        if named is not None and edition is None:
            basis["edition_named_in"] = "jurisdiction"
        chicago_rules = is_chicago and basis["adopted_edition"] == local_codes.PACK_EDITION and basis["local_rules_keyed"]
        chicago.set_on(chicago_rules)
        if supported_editions:
            _select_calculation_edition(name, basis, supported_editions, method_edition)
        table_edition = edition_policy.table_edition(basis, compare_both=not supported_editions)
        edition_token = tables.use_edition(table_edition)   # this run's context only
        if not supported_editions:
            basis["calculation_edition"] = table_edition
        if name == "box-fill":
            if local_job is not None:
                inputs["nec_edition"] = table_edition
            elif requested is not None:
                inputs["nec_edition"] = requested
            elif basis["adopted_edition"] is not None and not is_chicago:
                inputs["nec_edition"] = basis["adopted_edition"]
            elif where is None:
                inputs["nec_edition"] = table_edition
        held = basis.get("edition_held") and not supported_editions
        other_inputs = copy.deepcopy(inputs) if held else None
        try:
            result = _run(name, inputs, edition=basis["calculation_edition"], meter_csv=meter_csv)
        except ValueError as exc:
            if table_edition == 2023:
                raise ValueError(nec2023.cite(str(exc))) from None
            raise
        result.table_edition = table_edition
        own_answer = copy.deepcopy(result.answer) if held else None   # before the town's words are added
        if supported_editions and where is None and requested is None and local_job is None:
            result.warn(f"National study using the original NEC {method_edition} default. "
                        "Supply the job jurisdiction and applicable date for a local code check.")
        if town is not None:
            local_codes.finish(result, method_edition=basis["calculation_edition"] if supported_editions else method_edition,
                               edition_aware=bool(supported_editions), table_edition=table_edition)
        if table_edition == 2023:
            _recite(result)
        if held:
            _stricter_of_both(result, name, other_inputs, table_edition, own_answer, meter_csv)
    finally:
        chicago.set_on(False)
        local_codes.end()
        if edition_token is not None:
            tables.reset_edition(edition_token)
    if is_chicago:
        if chicago_rules:
            result.answer["code used"] = chicago.CODE_USED
            result.answer["Chicago, not checked"] = chicago.NOT_CHECKED
            if supported_editions:
                result.answer["Chicago"] = "Verify the local commercial service requirements before using this comparison."
            elif method_edition is not None and method_edition != basis["adopted_edition"]:
                result.answer["Chicago"] = f"This method uses NEC {method_edition} for comparison. Chicago uses Title 14E."
            elif not any(str(t).startswith("chicago_") for t in result.tables_used):
                result.answer["Chicago"] = chicago.NO_CHANGE
        else:
            adoption = basis["adoption_source"]
            result.answer["code used"] = (f"Chicago: NEC {basis['adopted_edition']} under {adoption[0]['authority']}."
                                           if basis["adopted_edition"] is not None else
                                           "Chicago: the adopted edition for this job date is unresolved.")
        if supported_editions:
            result.use_table("local_chicago")
        result.inputs = dict(result.inputs, jurisdiction="chicago")
        if basis["permit_date"] is not None:
            result.inputs["permit_date"] = basis["permit_date"]
    if edition is not None:
        result.inputs["nec_edition"] = edition
    if where is None and place is not None:
        # A national jurisdiction alias can itself specify an edition on replay.
        result.inputs["jurisdiction"] = place
    if review_local_service is not None:
        result.inputs.update(local_service_facts)
        review_local_service(result, basis)
    if local_job is not None:
        result.inputs["job_code"] = job_code_input
        job_code.apply_observation(local_job, name, job_code_input)
    edition_policy.apply(result, basis, method_edition=method_edition,
                         explicit=where is not None or requested is not None or local_job is not None,
                         independent_checks=registration.get("independent_checks", False))
    return result


_STRICT = {"pass": 0, "marginal": 1, "hold": 1, "fail": 2}


def _stricter_of_both(result: Result, name: str, inputs: dict, edition: int, own_answer: dict, meter_csv) -> None:
    """The job's edition is not keyed or not settled (edition_policy.table_edition, review finding 5, 2026-12-10).
    Work the same job on the other keyed edition's tables and keep the stricter outcome of each check: a check the
    other edition fails fails here, one it leaves MARGINAL is MARGINAL, and any answer that comes out different is
    named, with both values, on a MARGINAL check. The more permissive edition's result is never shown alone."""
    from . import chicago, local_codes, nec2023, tables
    other = 2017 if edition == 2023 else 2023
    saved = copy.deepcopy(local_codes._STATE)
    was_on = chicago.on()
    try:
        with tables.in_edition(other):
            alt = _run(name, inputs, edition=None, meter_csv=meter_csv)
        alt_error = None
    except ValueError as exc:
        alt, alt_error = None, str(exc)
    finally:
        local_codes._STATE.clear()
        local_codes._STATE.update(saved)
        chicago.set_on(was_on)
    label = f"On the NEC {other} tables"
    here = (lambda text: nec2023.cite_all(text)) if other == 2017 else (lambda text: text)
    differences, stricter_there = [], alt_error is not None
    if alt_error is not None:
        differences.append(f"{label} this job is refused: {alt_error}")
    else:
        mine = {c.name: c for c in result.checks}
        for c in alt.checks:
            match = mine.get(here(c.name))
            if match is None:
                if c.state != "pass":
                    result.check(c.name, c.passed, f"{label}: {c.detail}", state=c.state)
                    differences.append(f"{label}, {c.name}: {c.state.upper()}")
                    stricter_there = True
                continue
            if _STRICT.get(c.state, 0) > _STRICT.get(match.state, 0):
                differences.append(f"{label}, {c.name}: {c.state.upper()} (NEC {edition}: {match.state.upper()})")
                match.passed, match.state = c.passed, c.state
                match.detail = f"{label}: {c.detail} The NEC {edition} tables give: {match.detail}".rstrip()
                stricter_there = True
        # The FAILED line names the failed checks: rebuilt from the merged checks, so a check only the other edition
        # fails is named there too. Every calculator with a FAILED line writes it as the names joined by "; ".
        if "FAILED" in own_answer or "FAILED" in alt.answer:
            failed = [c.name for c in result.checks if not c.passed]
            if failed:
                result.answer["FAILED"] = "; ".join(failed)
        # Answers are compared as the calculator gave them, both in 2017 section numbers, before the town's words.
        for key, value in alt.answer.items():
            if key == "FAILED":
                continue
            if key == "MARGINAL" and key not in own_answer:
                # only the other edition leaves a check MARGINAL: its line, with its reasons, is the line here
                result.answer[key] = f"{label}: {value}"
                continue
            if key not in own_answer or value == own_answer[key]:
                continue
            differences.append(f"{key}: NEC {edition} gives {here(own_answer[key])}; NEC {other} gives {value}")
            shown = result.answer.get(key)
            if isinstance(shown, str) and isinstance(value, (str, int, float)):
                # The stricter edition's answer leads: where a check says which, or, for a maximum, the lower.
                lead_other = stricter_there or _lower_maximum(value, shown)
                result.answer[key] = (f"{label}: {value}. On the NEC {edition} tables: {shown}" if lead_other
                                      else f"{shown} ({label}: {value})")
    if differences:
        result.answer = {"NEC edition": (f"Not settled for this job, and the NEC 2017 and 2023 tables do not agree "
                                         "on it (see \"NEC 2017 and 2023 differ on this job\"). Hold to the "
                                         "stricter until the building department confirms the edition."),
                         **result.answer}
        result.check("NEC 2017 and 2023 differ on this job", True,
                     "MARGINAL. The job's edition is not keyed here, and the two keyed editions do not agree: "
                     + "; ".join(differences) + (". The stricter is shown." if stricter_there else
                                                 ". Both are shown; hold to the stricter.")
                     + " Confirm the edition with the building department.")
    result.warn("The job's NEC edition is not one this pack keys, or is not settled, so it was worked on both the "
                "NEC 2017 and the NEC 2023 tables. "
                + ("They agree on this job." if not differences else
                   ("Where they differ, the stricter result is shown and the difference is named." if stricter_there
                    else "Where they differ, both are shown and the difference is named.")))


def _lower_maximum(other, own) -> bool:
    """Both answers are a device maximum ("45 A maximum ...") and the other edition's is the lower, so the stricter."""
    # The first figure is the one compared: "601 A fuse or 700 A breaker maximum" reads as 601 A.
    pat = re.compile(r"^(\d[\d,]*(?:\.\d+)?) A (?:[\w ]+? )?maximum")
    a, b = pat.match(str(other)), pat.match(str(own))
    return bool(a and b) and float(a.group(1).replace(",", "")) < float(b.group(1).replace(",", ""))


def _recite(result: Result) -> None:
    """A 2023 run prints 2023 section numbers: the calculators' words carry the 2017 numbers (nec2023.cite)."""
    from . import nec2023
    for step in result.steps:
        for attr in ("label", "formula", "substitution", "result"):
            setattr(step, attr, nec2023.cite(getattr(step, attr)))
    for check in result.checks:
        check.name, check.detail = nec2023.cite(check.name), nec2023.cite(check.detail)
    result.warnings = [nec2023.cite(w) for w in result.warnings]
    # The panel method already selects edition-specific citations. The nested
    # handoff contains machine quantities and literal source identifiers.
    result.answer = {key: value if key == "commercial_service_study_input" else nec2023.cite_all(value)
                     for key, value in result.answer.items()}


def _select_calculation_edition(name: str, basis: dict, supported: tuple[int, ...], default: int) -> None:
    wanted = basis["adopted_edition"]
    if basis["jurisdiction"] is None and (basis.get("job_code") is None or wanted is None):
        wanted = basis["requested_edition"] or default
    basis["calculation_edition"] = wanted if wanted in supported else None
    if wanted is not None and wanted not in supported:
        basis["reasons"].append(f"'{name}' has no reviewed NEC {wanted} calculation method.")


def _run(name: str, inputs: dict, *, edition: int | None = None,
         meter_csv: MeterCsvCapture | None = None) -> Result:
    """One calculator, one set of inputs, with the jurisdiction already taken off."""
    if name not in REGISTRY:
        raise KeyError(f"No calculator named '{name}'. Try: {', '.join(sorted(REGISTRY))}")
    if not isinstance(inputs, dict):
        raise ValueError(f"The input for '{name}' has to be a set of named values. See: python3 -m ohmni_calc example {name}")
    try:
        _check_numbers(inputs)
    except RecursionError:
        raise ValueError("The input is nested too deep to be a real job. Check how it was built.")
    if True:  # every calculator: a fact parked in a note is a fact the answer never saw (outside review, 2026-11-20)
        try:
            parked = _note_keys(inputs)
        except RecursionError:
            raise ValueError("The input is nested too deep to be a real job. Check how it was built.")
        if parked:
            raise ValueError(f"'{name}' reads no notes or comments, and these were given: " + ", ".join(parked)
                             + ". Nothing was calculated. If what the note says changes the answer, it has to go "
                             "in as one of the calculator's own inputs. If there is no input for it, tell the "
                             "user this calculator does not count it.")
    try:
        inputs = _normalize_names(inputs)
        tracked = Tracked(inputs)
    except RecursionError:
        raise ValueError("The input is nested too deep to be a real job. Check how it was built.")
    try:
        registration = REGISTRY[name]
        fn = registration["fn"]
        kwargs = {"edition": edition} if registration.get("supported_editions") else {}
        if name == "load-study" and meter_csv is not None:
            kwargs["meter_csv"] = meter_csv
        result = fn(tracked, **kwargs)
    except ValueError as exc:
        text = str(exc)
        hint = _spelling_hint(text, tracked, _example_keys(REGISTRY[name]["example"]))
        if hint:
            raise ValueError(text + " " + hint)
        if any(raw in text for raw in ("invalid literal", "could not convert", "is not in list", "math domain",
                                       "not enough values", "too many values")):
            raise ValueError(f"One of the inputs is not written in a form '{name}' can read ({text}). Give plain "
                             f"numbers, and compare the names and shapes to: python3 -m ohmni_calc example {name}")
        raise
    except RecursionError:
        raise ValueError("The input chains too deep to be a real job (a board fed from a board, hundreds of "
                         "times). Check for a loop in what feeds what.")
    except OverflowError:
        raise ValueError("One of the inputs makes a number too large to be real, or asks for something that "
                         "cannot physically fit. Read the inputs back and ask for the real values.")
    except ZeroDivisionError:
        raise ValueError("One of the inputs is zero where zero makes no sense (a rating, a length, a voltage, "
                         "a count). Read the inputs back and ask for the real value.")
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError(f"The input is not shaped the way '{name}' expects ({type(exc).__name__}: {exc}). "
                         f"Compare it to: python3 -m ohmni_calc example {name}")
    try:
        unused = _unread(tracked)
    except RecursionError:
        raise ValueError("The input is nested too deep to be a real job. Check how it was built.")
    if unused:
        raise ValueError("These inputs were never used, so they are probably misspelled or do not belong here: "
                         + ", ".join(unused) + f". Nothing was calculated. Check the names against: "
                         f"python3 -m ohmni_calc example {name}")
    result.inputs = _plain(inputs)
    return result


# ---------- helpers every calculator can use ----------

_UNIT_WORDS = {
    "amps": ("a", "amp", "amps", "ampere", "amperes"), "kva": ("kva",), "kw": ("kw",), "kvar": ("kvar",),
    "volts": ("v", "volt", "volts"), "ft": ("ft", "feet", "foot", "'"), "in": ("in", "inch", "inches", '"'),
    "percent": ("%", "percent", "pct"), "lb": ("lb", "lbs", "pound", "pounds"), "hp": ("hp", "horse", "horsepower"),
    "deg": ("deg", "degree", "degrees"), "fc": ("fc", "footcandle", "footcandles"), "kwh": ("kwh",),
    "minutes": ("min", "mins", "minute", "minutes"), "cuin": ("cu in", "cuin", "cubic inches", "cubic in"),
    "lm": ("lm", "lumens", "lumen"),
}


def _key_unit(key: str):
    """The unit an input's own name promises: length_ft is feet, device_amps is amps. Inches only from the name's
    end: the 'in' of modules_in_series or building_in_use is the word, and a count is never read as a length."""
    low = key.lower()
    for unit in ("kwh", "kvar", "kva", "kw", "amps", "volts", "percent", "deg", "ft", "in", "lb", "hp", "fc",
                 "minutes", "cuin", "lm"):
        if low == unit or low.endswith("_" + unit):
            return unit
        if unit != "in" and (("_" + unit + "_") in low or low.startswith(unit + "_")):
            return unit
    return None


def _fraction(text: str):
    """'3/4', '1-1/2', '1 1/2' as a number, else None."""
    m = re.fullmatch(r"(?:(\d+)[\s-]+)?(\d+)\s*/\s*(\d+)", text.strip())
    if not m or int(m.group(3)) == 0:
        return None
    return (int(m.group(1)) if m.group(1) else 0) + int(m.group(2)) / int(m.group(3))


_LENGTH_WORDS = (("ft", ("ft", "feet", "foot", "'")), ("in", ("in", "inch", "inches", '"')))


def _plain_number(t: str):
    """A plain number, with commas only where thousands separators go. '1,5' is not fifteen."""
    if "," in t:
        if not re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?", t):
            return None
        t = t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def number_from_text(text: str, key: str = ""):
    """A number from the way an electrician writes one, else None: '22,000', '1-1/2', '4 ft 6', "4'-6", '102 in' on a
    feet input, '90 A' on an amps input, '480Y/277' on a volts input. A unit that does not belong to the input
    (kA on an amps input) is never accepted, and a comma that is not a thousands separator is refused."""
    t = text.strip()
    for uni, plain in (("\u00bd", " 1/2"), ("\u00bc", " 1/4"), ("\u00be", " 3/4"), ("\u00b0", " deg")):
        t = t.replace(uni, plain)
    t = t.strip()
    plain = _plain_number(t)
    if plain is not None:
        return plain
    if "," in t and not re.search(r"\d,\d{3}", t):
        return None
    t = t.replace(",", "")
    unit = _key_unit(key)
    low = t.lower()
    if unit == "volts" and "/" in low:
        return None      # 480Y/277 or 120/240 is two voltages. Which one a circuit sits on is the user's to say, never ours.
    if unit in ("in", "ft", None):
        frac = _fraction(t)
        if frac is not None:
            return frac
    if unit in ("in", "ft"):
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:ft|feet|foot|')\s*-?\s*(\d+(?:\.\d+)?(?:[\s-]+\d+/\d+)?|\d+/\d+)?"
                         r"\s*(?:in|inch|inches|\")?", low)
        if m and ("'" in low or "f" in low):
            inches = 0.0
            if m.group(2):
                inches = _fraction(m.group(2)) if "/" in m.group(2) else float(m.group(2))
            total_in = float(m.group(1)) * 12 + inches
            return total_in if unit == "in" else total_in / 12
        # a length with the other unit said out loud is converted here, exactly, so nobody converts in their head
        for said, words in _LENGTH_WORDS:
            for word in sorted(words, key=len, reverse=True):
                if low.endswith(word):
                    head = low[: -len(word)].strip()
                    value = _plain_number(head)
                    if value is None:
                        value = _fraction(head)
                    if value is not None:
                        if said == unit:
                            return value
                        return value * 12 if unit == "in" else value / 12
    if unit:
        for word in sorted(_UNIT_WORDS[unit], key=len, reverse=True):
            if low.endswith(word):
                head = low[: -len(word)].strip()
                value = _plain_number(head)
                if value is None and unit in ("in", "ft"):
                    value = _fraction(head)
                if value is not None:
                    return value
    return None


_PHASE_WORDS = {1: ("1", "1ph", "1phase", "single", "singlephase", "one", "onephase", "1o", "1\u00f8"),
                3: ("3", "3ph", "3phase", "three", "threephase", "3o", "3\u00f8", "poly", "polyphase")}


def phase_of(value, key: str = "phase") -> int:
    """1 or 3 from however the user said it: 3, "3", "three-phase", "3ph", "single phase". Anything else is refused."""
    if isinstance(value, bool):
        raise ValueError(f"Input '{key}' should be single-phase or three-phase, got {value!r}. Ask the user.")
    if isinstance(value, (int, float)) and float(value) in (1.0, 3.0):
        return int(value)
    word = str(value).strip().lower()
    for ch in " -_.":
        word = word.replace(ch, "")
    for n, words in _PHASE_WORDS.items():
        if word in words:
            return n
    raise ValueError(f"Input '{key}' should be single-phase or three-phase (1 or 3), got {value!r}. Ask the user.")


def yes_no(value, key: str = "this input") -> bool:
    """True or false from a real yes or no. A number, or any other word, is refused: it was meant for a different
    input, and reading it as yes has turned failures into passes."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        word = value.strip().lower()
        if word in ("yes", "y", "true", "t"):
            return True
        if word in ("no", "n", "false", "f"):
            return False
    raise ValueError(f"Input '{key}' is a yes or no, got {value!r}. Ask the user.")


_LINE_TO_NEUTRAL = {120: 208, 127: 220, 277: 480, 347: 600}


def line_to_line(volts: float, phase, key: str = "volts") -> float:
    """Volts for a three-phase calculation, refused when it is plainly a line-to-neutral figure. 277 on a
    three-phase system is the neutral voltage of 480Y/277, and running it sizes everything 1.73 times off."""
    try:
        three = int(float(str(phase).strip().split()[0].replace("-", ""))) == 3
    except (ValueError, IndexError):
        three = "3" in str(phase) or "three" in str(phase).lower()
    v = round(float(volts))
    if three and v in _LINE_TO_NEUTRAL:
        raise ValueError(f"Input '{key}' is {v} V on a three-phase system. That is the line-to-neutral voltage. "
                         f"Three-phase work uses line to line: {_LINE_TO_NEUTRAL[v]} V. Ask the user which "
                         "system it is.")
    return float(volts)


def need(inputs: dict, key: str, kind: Callable[[Any], Any] = float, default: Any = None, *,
         minimum: Any = None, maximum: Any = None, positive: bool = False) -> Any:
    """Read one input. A missing must-have raises a clear error to ask the user.

    Numbers may come as "22,000". A unit on the end is refused. `minimum`, `maximum`
    and `positive` turn a typo like 4800 volts into a question instead of an answer.
    """
    if key not in inputs or inputs[key] in ("", None):
        if default is not None:
            return default
        raise ValueError(f"Missing input: {key}. Ask the user for it. Do not guess.")
    raw = inputs[key]
    if kind in (float, int):
        if isinstance(raw, bool):
            raise ValueError(f"Input '{key}' should be a number, got {raw!r}.")
        if isinstance(raw, str):
            parsed = number_from_text(raw, key)
            if parsed is None:
                unit = _key_unit(key)
                if unit == "amps":
                    tail = "Leave the unit off, and write kA as amps: 22 kA is 22000."
                elif unit in ("in", "ft"):
                    tail = "Give it in feet or inches the way the user said it, like 8.5, 8 ft 6, or 102 in."
                elif unit:
                    tail = f"This input is in {unit}. Give the number in that unit."
                elif kind is int:
                    tail = "Give it as a plain whole number, like 10."
                else:
                    tail = "Give the plain number."
                if re.search(r"\d\s*ka\b", str(raw).lower()) and unit != "amps":
                    tail = "Leave the unit off, and write kA as amps: 22 kA is 22000."
                if unit == "volts" and "/" in str(raw):
                    tail = ("That is two voltages. Give the one this circuit or load is connected at: the larger "
                            "is line to line, the smaller is line to neutral. Ask the user which.")
                if "," in str(raw) and not re.search(r"\d,\d{3}", str(raw)):
                    tail += " A comma only goes between thousands. If it is a decimal, write a point."
                raise ValueError(f"Input '{key}' is not a number I can read: {inputs[key]!r}. {tail}")
            raw = parsed
        try:
            value = kind(raw)
        except (TypeError, ValueError):
            raise ValueError(f"Input '{key}' should be a number, got {inputs[key]!r}.")
        if kind is int and float(raw) != value:
            raise ValueError(f"Input '{key}' should be a whole number, got {inputs[key]!r}.")
        if not math.isfinite(value):
            raise ValueError(f"Input '{key}' is not a real number. Ask for the real value.")
        if minimum is not None and value < minimum:
            raise ValueError(f"Input '{key}' is {value}, which is under {minimum}. Read it back and ask.")
        if maximum is not None and value > maximum:
            raise ValueError(f"Input '{key}' is {value}, which is over {maximum}. Read it back and ask.")
        if positive and value <= 0:
            raise ValueError(f"Input '{key}' has to be more than zero, got {inputs[key]!r}.")
        return value + 0      # "-0" or -0.0 is zero, and never prints as -0
    try:
        return kind(raw)
    except (TypeError, ValueError):
        raise ValueError(f"Input '{key}' should be a {getattr(kind, '__name__', 'value')}, got {inputs[key]!r}.")


def fmt(x: float, places: int = 2) -> str:
    """A number with commas and sensible decimals."""
    if abs(x) >= 1000:
        return f"{x:,.0f}"
    return f"{x:,.{places}f}".rstrip("0").rstrip(".") if places else f"{x:,.0f}"


def article(said, cap: bool = False) -> str:
    """The words with 'a' or 'an' in front, by how a figure is read aloud: an 8, an 11, an 18, an 80, an 800,
    an 8,000, an 11,000, an 8-1/2"; a 1/0, a 0.8, a #8, a 110. Words only: what follows is unchanged."""
    words = str(said)
    lead = re.match(r"\d[\d,]*", words)
    an = False
    if lead:
        digits = lead.group(0)
        groups = digits.split(",") if "," in digits else [digits[:len(digits) % 3 or 3]]
        an = groups[0].startswith("8") or groups[0] in ("11", "18")
    word = "an" if an else "a"
    return f"{word.capitalize() if cap else word} {words}"


def inches(x: float, denom: int = 16) -> str:
    """Inches as a tape reads: 20.536 -> 20-9/16\"."""
    sign = "-" if x < 0 else ""
    x = abs(x)
    whole = int(x)
    frac = Fraction(round((x - whole) * denom), denom)
    if frac == 1:
        whole, frac = whole + 1, Fraction(0)
    if frac == 0:
        return f'{sign if whole else ""}{whole}"'     # -0.01 in reads 0", never -0"
    if whole == 0:
        return f'{sign}{frac.numerator}/{frac.denominator}"'
    return f'{sign}{whole}-{frac.numerator}/{frac.denominator}"'


def feet_inches(total_inches: float, denom: int = 16) -> str:
    ft = int(total_inches // 12)
    rest = total_inches - ft * 12
    if round(rest * denom) >= 12 * denom:     # 11.99 in reads 12" on the tape: that is the next foot, not 3'-12"
        ft, rest = ft + 1, 0.0
    return f"{ft}'-{inches(rest, denom)}" if ft else inches(rest, denom)


SQRT3 = math.sqrt(3)


def name_text(value, key: str):
    """A row's name as given, refused when it is a list or a set of values: that was meant for another input, and
    printed it reads as [None] or {'a': 1} on the worksheet (fuzzing, 2026-12-18)."""
    if isinstance(value, (dict, list)):
        raise ValueError(f"Input '{key}' is a name, written as text, got {value!r}. Ask the user what it is called.")
    return value


def to_json(result: Result) -> str:
    return json.dumps(result.to_dict(), indent=2, default=str)
