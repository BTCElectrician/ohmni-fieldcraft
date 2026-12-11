"""One registered service path for Python values, evidence and printable SVG."""

import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from importlib.resources import files

from ohmni_fieldcraft.calculations.visual import conduit_values, rolling_values
from ohmni_fieldcraft.contracts.visual import (
    ConduitVisualInput,
    RollingVisualInput,
    VisualEvidence,
    VisualOutput,
)
from ohmni_fieldcraft.documents.visual import conduit_svg, rolling_svg, sheet
from ohmni_fieldcraft.documents.visual_viewer import rolling_viewer


def today() -> str:
    """Today's UTC date as ISO text; the one clock read, so tests can pin it."""
    return datetime.now(UTC).date().isoformat()


def cable_catalog() -> tuple[dict, str]:
    raw = files("ohmni_fieldcraft.resources").joinpath("references/visual-cables-v1.json").read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def evidence(request, method: str, sources: list[str], limits: list[str],
             refs: dict[str, str] | None = None) -> VisualEvidence:
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return VisualEvidence(method_id=method, method_version="1.1.0", reference_versions=refs or {},
                          input_sha256=hashlib.sha256(encoded).hexdigest(), input_snapshot=snapshot,
                          source_refs=sources, limitations=limits)


def conduit_visual(request: ConduitVisualInput) -> VisualOutput:
    catalog, digest = cable_catalog()
    products = {entry["id"]: entry for entry in catalog["products"]}
    groups = []
    sources = [request.raceway_source_ref]
    refs = {}
    for group in request.groups:
        if group.product_id:
            if group.product_id not in products:
                raise ValueError(f"unknown exact product: {group.product_id}; verify a local record or retrieve the manufacturer sheet")
            product = products[group.product_id]
            if product["review_due"] < today():
                raise ValueError(f"local product review due: {group.product_id}; verify the current manufacturer source before use")
            diameter = product["diameter_in"]
            sources.append(product["source_url"] + " # " + product["source_location"])
            refs[group.product_id] = (f'{catalog["catalog_version"]}/{product["source_revision"]}'
                                      f'/{digest}')
        else:
            diameter = group.diameter_in
            sources.append(group.source_ref)
        groups.append((group.label, group.count, diameter))
    if request.rule_source_ref:
        sources.append(request.rule_source_ref)
    values = conduit_values(Decimal(request.raceway_inner_diameter_in),
                            [(count, Decimal(diameter)) for _, count, diameter in groups],
                            Decimal(request.allowed_fill_percent) if request.allowed_fill_percent else None)
    limits = ["Area ratio uses supplied raceway inner diameter and supplied or exact-product nominal outer diameters.",
              "A manufacturer nominal diameter is not a measured maximum; verify product and raceway data.",
              "Circles are schematic; no packing, pull tension, bend count, raceway material, or installation approval.",
              "Governing edition, amendments, fill allowance and communications-cable rules require job-specific review."]
    if request.allowed_fill_percent is None:
        limits.append("No allowed fill percent was supplied; compliance comparison withheld.")
    proof = evidence(request, "V01.conduit-area", sources, limits, refs)
    return VisualOutput(values=values, evidence=proof,
                        svg=conduit_svg(request.raceway_label, request.raceway_inner_diameter_in, groups, values),
                        markdown=sheet("Raceway area", values, proof, resolved_groups=groups))


def rolling_visual(request: RollingVisualInput) -> VisualOutput:
    values = rolling_values(request)
    proof = evidence(request, "V03.rolling-offset-geometry", [request.dimension_source_ref],
                     ["Orthogonal rise and lateral are supplied centerline offsets; bend angles are ideal.",
                      "Ideal diagonal centerline travel is true offset divided by sin(bend angle); it is not a device-specific bend mark.",
                      "Views are schematic and not dimensioned bend marks or proof of a field route.",
                      "Bender radius, take-up, springback, available straight length and obstruction clearance are not calculated."])
    return VisualOutput(values=values, evidence=proof, svg=rolling_svg(values),
                        markdown=sheet("Rolling offset geometry", values, proof),
                        viewer_html=rolling_viewer(values))
