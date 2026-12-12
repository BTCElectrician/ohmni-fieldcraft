"""Job evidence for a local code study, independent of the legacy town rules."""

from datetime import date
from urllib.parse import urlsplit

_ADOPTION_FIELDS = ("authority", "date_event", "first_date", "reviewed_through", "edition",
                    "official_source", "source_locator")
COMMERCE_CITY_PROFILE = "commerce-city-co-2023-v1"
COMMERCE_CITY_SOURCE = (
    "https://www.c3gov.com/Business-Development/Building-Permits-Inspections"
    "/Step-1-Project-Design/2023-National-Electrical-Code"
)
_COMMERCE_CITY_ADOPTION = {
    "authority": "City of Commerce City, Colorado",
    "date_event": "permit_application",
    "first_date": "2023-08-02",
    "reviewed_through": "2025-12-31",
    "edition": 2023,
    "official_source": COMMERCE_CITY_SOURCE,
    "source_locator": "2023 National Electrical Code, opening adoption notice and Appendix K § K111.1",
}


def _fields(value, path: str, allowed) -> dict:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(f"'{path}' must be an object with named facts.")
    unknown = value.keys() - set(allowed)
    if unknown:
        raise ValueError(f"'{path}' does not read: {', '.join(sorted(unknown))}.")
    return value


def _text(value) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


def _date(value) -> date | None:
    if isinstance(value, str):
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            return None
        if parsed.isoformat() == value:
            return parsed
    return None


def _source(value) -> bool:
    try:
        url = urlsplit(_text(value))
        return url.scheme == "https" and bool(url.hostname) and url.username is None and url.password is None
    except ValueError:
        return False


def resolve(raw) -> dict:
    """Compare a reusable adoption record to independent, job-specific permit facts."""
    job = _fields(raw, "job_code", ("postal_city", "permit", "profile", "underground_inspection"))
    permit = _fields(job.get("permit"), "job_code.permit", ("authority", "date_event", "date", "source_ref"))
    profile = job.get("profile")
    commerce_city = profile == COMMERCE_CITY_PROFILE
    if isinstance(profile, str) and not commerce_city:
        raise ValueError(f"No job code profile named {profile!r}. Supply a sourced adoption record.")
    adoption = dict(_COMMERCE_CITY_ADOPTION) if commerce_city else dict(
        _fields(profile, "job_code.profile", _ADOPTION_FIELDS)
    )
    reasons = []
    authority, profile_authority = _text(permit.get("authority")), _text(adoption.get("authority"))
    if not authority or not _text(permit.get("source_ref")):
        reasons.append("Confirm the issuing authority and date from this job's permit or application record.")
    elif profile_authority and authority.casefold() != profile_authority.casefold():
        reasons.append(f"The job's permit authority ({authority}) differs from the profile authority "
                       f"({profile_authority}). Supply the issuing authority's own adoption record.")
    if not profile_authority or not _source(adoption.get("official_source")) or not _text(adoption.get("source_locator")):
        reasons.append("Supply the issuing authority's official adoption source and the exact provision or notice.")
    event, profile_event = _text(permit.get("date_event")), _text(adoption.get("date_event"))
    when = _date(permit.get("date"))
    if not when or not event or not profile_event or event.casefold() != profile_event.casefold():
        reasons.append(f"Confirm the date the adoption rule uses ({profile_event or 'date event unresolved'}).")
    starts, through = _date(adoption.get("first_date")), _date(adoption.get("reviewed_through"))
    if not starts or not through or starts > through:
        reasons.append("Supply the first applicable date and the last date covered by the adoption record review.")
    elif when and not starts <= when <= through:
        reasons.append(f"The permit date {when} is outside the profile's reviewed dates ({starts} through {through}).")
    edition = adoption.get("edition")
    if type(edition) is not int or not 1000 <= edition <= 9999:
        reasons.append("Enter the four-digit NEC edition year named in the issuing authority's adoption record.")
    return {
        "permit": permit,
        "postal_city": job.get("postal_city"),
        "profile_id": COMMERCE_CITY_PROFILE if commerce_city else None,
        "adoption": adoption,
        "adopted_edition": edition if not reasons else None,
        "adoption_reasons": reasons,
    }


def apply_observation(context: dict, name: str, raw) -> None:
    """Evaluate only the reviewed K106.2 observation, scoped to the same underground installation."""
    job = raw or {}
    fields = ("installation_ref", "source_ref", "same_underground_installation_confirmed",
              "bedding_complete", "raceway_installed", "conductors_installed", "backfill_in_place",
              "damaging_debris_or_corrosion",
              "protection_provided", "protection_ref")
    observed = _fields(job.get("underground_inspection"), "job_code.underground_inspection", fields)
    if context["profile_id"] != COMMERCE_CITY_PROFILE or name != "conduit-fill":
        if observed:
            context["observation_note"] = (
                "The supplied underground evidence needs local review. "
                "The built-in K106.2 observation is scoped to Commerce City conduit-fill studies."
            )
        return
    observation = {
        "source": COMMERCE_CITY_SOURCE,
        "locator": "Appendix K § K106.2 Underground",
        "scope": "City-permitted underground electrical work on the same installation as this fill study.",
        "installation_ref": observed.get("installation_ref"),
        "field_source": observed.get("source_ref"),
        "checks": [],
    }
    context["observation"] = observation
    if context["adopted_edition"] is None:
        observation["checks"].append(_check("Local inspection applicability", "hold",
                                             "Resolve the permit authority, adoption source and date first."))
        return
    if (observed.get("same_underground_installation_confirmed") is not True
            or not _text(observed.get("installation_ref")) or not _text(observed.get("source_ref"))):
        observation["checks"].append(_check("Local inspection scope", "hold",
                                             "Identify the same underground segment and its job evidence."))
        return
    hazard = observed.get("damaging_debris_or_corrosion")
    protected = observed.get("protection_provided")
    if hazard is False:
        protection = _check("Protection from debris or corrosion", "not_triggered",
                            "The job evidence reports neither damaging debris nor corrosive conditions.")
    elif hazard is not True:
        protection = _check("Protection from debris or corrosion", "hold",
                            "Confirm whether damaged raceway or conductors could result from debris or corrosive conditions.")
    elif protected is True and _text(observed.get("protection_ref")):
        protection = _check("Protection from debris or corrosion", "met",
                            f"The job evidence identifies this measure: {_text(observed['protection_ref'])}.")
    elif protected is False:
        protection = _check("Protection from debris or corrosion", "fail",
                            "The job evidence reports damaging debris or corrosive conditions with protection absent.")
    else:
        protection = _check("Protection from debris or corrosion", "hold",
                            "Identify the protective measure and the evidence for it.")
    observation["checks"] = [_inspection_stage(observed), protection]


def _inspection_stage(observed: dict) -> dict[str, str]:
    requirements = (
        ("bedding_complete", True, "whether bedding is complete"),
        ("raceway_installed", True, "whether the raceway is installed"),
        ("conductors_installed", True, "whether the conductors are installed"),
        ("backfill_in_place", False, "whether backfill is in place"),
    )
    if any(observed.get(field) is not expected for field, expected, _ in requirements
           if type(observed.get(field)) is bool):
        return _check("Inspection stage", "fail",
                      "The documented stage misses the window after bedding, raceway and conductor installation "
                      "and before backfill.")
    missing = [label for field, _, label in requirements if type(observed.get(field)) is not bool]
    if missing:
        return _check("Inspection stage", "hold", f"Confirm {' and '.join(missing)} for this segment.")
    return _check("Inspection stage", "met",
                  "Records show bedding is complete, the raceway and conductors are installed, and backfill is still out.")


def _check(name: str, state: str, detail: str) -> dict[str, str]:
    return {"name": name, "state": state, "detail": detail}


def worksheet(context: dict) -> list[str]:
    """Show the job basis and scoped evidence separately from NEC arithmetic."""
    permit, adoption = context["permit"], context["adoption"]
    out = ["Local job code basis",
           f"  Permit authority: {_text(permit.get('authority')) or 'unconfirmed'}",
           f"  Permit date and event: {permit.get('date') or 'unconfirmed'} ({permit.get('date_event') or 'unconfirmed'})",
           f"  Permit evidence: {_text(permit.get('source_ref')) or 'missing'}"]
    if adoption:
        out += [f"  Profile authority: {_text(adoption.get('authority')) or 'unconfirmed'}",
                f"  Adoption source: {adoption.get('official_source') or 'missing'}",
                f"  Source location: {adoption.get('source_locator') or 'missing'}",
                f"  Profile dates reviewed: {adoption.get('first_date') or 'unconfirmed'} through "
                f"{adoption.get('reviewed_through') or 'unconfirmed'}"]
    if context.get("observation_note"):
        out += ["", f"  [HOLD] {context['observation_note']}"]
    observation = context.get("observation")
    if observation:
        out += ["", "Local underground inspection evidence",
                f"  {observation['locator']}. {observation['source']}",
                f"  Scope: {observation['scope']}"]
        if observation["installation_ref"] and observation["field_source"]:
            out.append(f"  Installation and evidence: {observation['installation_ref']}. {observation['field_source']}")
        out.extend(f"  [{row['state'].replace('_', ' ').upper()}] {row['name']}. {row['detail']}"
                   for row in observation["checks"])
    return out + [""]
