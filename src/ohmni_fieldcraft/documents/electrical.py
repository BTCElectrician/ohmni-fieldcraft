"""Readable calculation sheet rendered from the same typed result as JSON."""

import html
from decimal import Decimal, localcontext
from urllib.parse import quote, urlsplit

from ohmni_fieldcraft.contracts.electrical import (
    CalculationRecord,
    PowerValues,
    TransformerValues,
    calculation_context,
)

# How the code values are used, shown on every 2023 code-based study sheet. The owner decided on 2026-12-01 that the
# values and citations are facts used for education, so the earlier "distribution clearance not verified" warning
# no longer applies (recorded in the maintainers' public release plan). The hashed reference records keep their original `rights`
# provenance unchanged so saved results still name the exact reference they used.
CODE_VALUES_USE = ("Code values and section citations are used as facts for an educational study; no NFPA prose, "
                   "notes, source PDFs or page images are shipped. Confirm the edition and local amendments that "
                   "apply to the job.")


def literal(value: str) -> str:
    text = html.escape(value, quote=True).replace("&#x27;", "'")
    for character in "\\`*_{}[]()#+-.!|~":
        text = text.replace(character, "\\" + character)
    return text.replace("\r", " ").replace("\n", " ")


def amount(value: str) -> str:
    """Round for a human page; exact decimal values stay in the paired result."""
    number = Decimal(value)
    if number == 0:
        return "0"
    with localcontext(calculation_context()):
        shown = format(number, ".2f")
        return shown.rstrip("0").rstrip(".") if shown != "0.00" else format(number, "g")


def source_reference(value: str) -> str:
    """Make an ordinary HTTPS citation clickable without trusting supplied markup."""
    raw_url, separator, note = value.partition(" # ")
    try:
        parsed = urlsplit(raw_url)
    except ValueError:
        return literal(value)
    if (parsed.scheme == "https" and parsed.hostname and not parsed.username
            and not any(character.isspace() or character in '<>"' for character in raw_url)):
        safe_url = quote(raw_url, safe=":/?&=#%+@;,$-_.!~*'")
        suffix = f" — {literal(note)}" if separator else ""
        return f"[Reference document]({safe_url}){suffix}"
    return literal(value)


def render(values: PowerValues | TransformerValues, record: CalculationRecord) -> str:
    supplied = record.input_snapshot
    transformer = isinstance(values, TransformerValues)
    title = "Transformer capacity and current" if transformer else "Electrical load and current"
    rows = [f"# {title}", "", "**Study sheet. Confirm the job values before using this calculation.**",
            "", "## Calculated result", ""]
    if transformer:
        if values.load:
            rows.append(f"- Load: **{amount(values.load.apparent_power_kva)} kVA** at the stated voltage.")
        if values.required_capacity_kva is not None:
            rows.append(f"- Load plus requested spare capacity: **{amount(values.required_capacity_kva)} kVA**.")
        if values.candidate_kva is not None:
            rows.append(f"- Next size in the supplied transformer ratings: **{amount(values.candidate_kva)} kVA**.")
        if values.rated_kva is not None:
            rows.append(f"- Transformer rating used: **{amount(values.rated_kva)} kVA**.")
        if values.rated_primary_current_a is not None:
            rows.append(f"- Calculated primary line current at full rating: **{amount(values.rated_primary_current_a)} A**.")
        if values.rated_secondary_current_a is not None:
            rows.append(f"- Calculated secondary line current at full rating: **{amount(values.rated_secondary_current_a)} A**.")
        if values.loading_percent is not None:
            rows.append(f"- Stated load as a share of transformer kVA: **{amount(values.loading_percent)}%**.")
        if values.capacity_exceeded:
            rows.append("- The stated load exceeds the transformer kVA rating.")
        if values.disposition == "withheld":
            if values.rated_kva is not None:
                rows.append("- Loading comparison withheld. Full-rating currents are nameplate arithmetic only.")
            else:
                rows.append("- No transformer rating selected; the items below need to be checked first.")
    else:
        rows += [f"- Apparent power: **{amount(values.apparent_power_kva)} kVA**.",
                 f"- Line current: **{amount(values.current_a)} A**."]
        if values.real_power_kw is not None:
            rows.append(f"- Real power: **{amount(values.real_power_kw)} kW**.")
    labels = {"unbalanced_load": "whether the load is unbalanced",
              "motor_starting": "motor starting current",
              "nonlinear_load": "nonlinear loads",
              "special_requirements": "special job requirements"}
    if transformer and values.reasons:
        rows += ["", "## Check before choosing a transformer", ""]
        for reason in values.reasons:
            key, _, status = reason.partition(": ")
            if key in labels:
                detail = "has not been confirmed" if status == "unknown" else "needs a separate check"
                rows.append(f"- {labels[key].capitalize()} {detail}.")
            else:
                rows.append(f"- {literal(reason)}.")
    rows += ["", "## Job values used", "",
             f'- Scenario: {literal(supplied["scenario_id"])}.',
             f'- System: {"balanced three-phase" if supplied["system"] == "balanced_three_phase" else "single-phase"}.',
             f'- Voltage basis: {"line-to-line RMS" if supplied["voltage_basis"] == "line_to_line" else "RMS across the single-phase load"}.']
    if transformer:
        mode = "capacity from load" if supplied["mode"] == "size_from_load" else "nameplate current and loading"
        rows += [f'- Calculation: {mode}.',
                 f'- Primary voltage: {literal(supplied["primary_voltage_v"])} V.',
                 f'- Secondary voltage: {literal(supplied["secondary_voltage_v"])} V.']
        if supplied.get("rated_kva") is not None:
            rows.append(f'- Transformer rating: {literal(supplied["rated_kva"])} kVA.')
        if supplied.get("reserve_fraction") is not None:
            rows.append(f'- Requested spare capacity fraction: {literal(supplied["reserve_fraction"])} '
                        '(relative to load kVA; not a code factor).')
        load = supplied.get("load")
    else:
        load = supplied
    if load:
        basis = {"current_a": "RMS line current", "apparent_power_kva": "total apparent power",
                 "real_power_kw": "electrical input real power"}[load["basis"]]
        unit = {"current_a": "A", "apparent_power_kva": "kVA", "real_power_kw": "kW"}[load["basis"]]
        rows += [f'- Load basis: {basis}.',
                 f'- Stated load: {literal(load["value"])} {unit}.',
                 f'- Load voltage: {literal(load["voltage_v"])} V.',
                 f'- Supplied power factor: {literal(load["power_factor"]) if load.get("power_factor") is not None else "unknown (not assumed)"}.']
    else:
        rows.append('- Load: not supplied; load power, current, and loading are unknown.')
    rows += ["", "## Calculation path", ""]
    factor = "√3" if supplied["system"] == "balanced_three_phase" else "1"
    if load and (not transformer or values.load is not None):
        value, voltage = literal(load["value"]), literal(load["voltage_v"])
        if load["basis"] == "current_a":
            rows.append(f'- Apparent power = {factor} × {voltage} V × {value} A ÷ 1000 = {power_value(values, transformer).apparent_power_kva} kVA.')
        elif load["basis"] == "real_power_kw":
            rows.append(f'- Apparent power = {value} kW ÷ power factor {literal(load["power_factor"])} = {power_value(values, transformer).apparent_power_kva} kVA.')
        else:
            rows.append(f'- Apparent power is the supplied {value} kVA.')
        rows.append(f'- Line current = {power_value(values, transformer).apparent_power_kva} kVA × 1000 ÷ ({factor} × {voltage} V) = {power_value(values, transformer).current_a} A (using unrounded intermediate kVA).')
    if transformer and values.required_capacity_kva is not None:
        rows.append(f'- Capacity before candidate comparison = load kVA × (1 + supplied spare fraction {literal(supplied["reserve_fraction"])}) = {values.required_capacity_kva} kVA.')
    if transformer and values.rated_kva is not None:
        rows.append(f'- Rated line current on each side = {values.rated_kva} kVA × 1000 ÷ ({factor} × that side’s voltage in V).')
    if transformer:
        candidates = supplied.get("candidates")
        if candidates:
            rows += [f'- Candidate manufacturer: {literal(candidates["manufacturer"])}.',
                     f'- Candidate product family: {literal(candidates["product_family"])}.',
                     '- Supplied candidate ratings: ' + ', '.join(literal(value) for value in candidates["ratings_kva"]) + ' kVA.',
                     f'- Candidate rating source: {source_reference(candidates["source_ref"])}']
        elif supplied["mode"] == "size_from_load":
            rows.append('- Manufacturer candidate ratings and source: not supplied.')
        rows += ["", "### Application answers supplied", ""]
        for key, label in labels.items():
            answer = supplied["application"][key]
            state = "unknown" if answer is None else "present" if answer else "reported absent"
            rows.append(f'- {label.capitalize()}: {state}.')
    rows += ["", "## Reported quantities", "",
             "These are the exact decimal strings in the paired structured result. They are rounded arithmetic outputs, not measurement accuracy.", ""]
    power = values.load if transformer else values
    if power:
        rows += [f'- Load apparent power: {power.apparent_power_kva} kVA.',
                 f'- Load line current: {power.current_a} A.',
                 f'- Load real power: {power.real_power_kw + " kW" if power.real_power_kw is not None else "unknown (power factor not supplied)"}.']
    if transformer:
        for field, label, unit in [
            ("required_capacity_kva", "Load plus requested spare capacity", "kVA"),
            ("candidate_kva", "Capacity candidate", "kVA"),
            ("rated_kva", "Nameplate rating", "kVA"),
            ("rated_primary_current_a", "Rated primary line current", "A"),
            ("rated_secondary_current_a", "Rated secondary line current", "A"),
            ("loading_percent", "Loading by kVA", "%"),
        ]:
            value = getattr(values, field)
            if value is not None:
                rows.append(f'- {label}: {value} {unit}.')
        if values.capacity_exceeded is not None:
            rows.append(f'- Stated load exceeds nameplate kVA: {"yes" if values.capacity_exceeded else "no"}.')
        if values.disposition == "capacity_candidate_only":
            rows.append('- Disposition: capacity candidate only; equipment selection is not approved.')
        elif values.disposition == "nameplate_arithmetic_only":
            rows.append('- Disposition: nameplate arithmetic only; no sizing approval.')
        else:
            rows.append('- Disposition: transformer capacity selection withheld.')
    rows += ["", "## Information to verify", ""]
    rows += [f"- {source_reference(source)}" for source in record.source_refs]
    rows += ["", "## Method and precision", "",
             f'- Method: {literal(record.method_id)}.',
             f'- Reference version: {literal(record.reference_version)}.',
             f'- Reference SHA-256: {record.reference_sha256}; input SHA-256: {record.input_sha256}.',
             f'- {literal(record.precision)}',
             '- Headline quantities are shortened to two decimal places; use the reported quantities above for the full returned precision.',
             '- Method sources:']
    rows += [f"  - {source_reference(source)}" for source in record.method_sources]
    rows += ["", "## Assumptions", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions]
    rows += ["", "## Review state and limits", "",
             "**Implementation tested; qualified technical review pending. Engineering use is not approved.**"]
    rows += [f"- {literal(item)}" for item in record.limitations]
    rows += ["", "Check the actual equipment, load, and project requirements. These numbers do not select conductors, overcurrent protection, grounding, or installation details.", ""]
    return "\n".join(rows)


def power_value(values: PowerValues | TransformerValues, transformer: bool) -> PowerValues:
    """Select the already-computed load quantities for the displayed math."""
    if transformer:
        assert isinstance(values, TransformerValues) and values.load is not None
        return values.load
    assert isinstance(values, PowerValues)
    return values
