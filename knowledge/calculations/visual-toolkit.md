# Visual toolkit method and source scope (pilot)

Checked 2026-09-22. This record covers **teaching arithmetic**, not a code
edition or jurisdiction. Version `V01/V02/V03 1.0.0`; output snapshots and
reference digests pin the data used for each generated sheet. An agent should
retrieve only the source needed for a missing product, material discrepancy,
withdrawal, or due review. A new verified record gets a new catalog version;
old worksheets retain their original snapshot and digest.

## V01 conduit area

For circular nominal or supplied outside diameters `dᵢ` and supplied raceway
**inner** diameter `D`, occupied area is `Σ nᵢ π dᵢ²/4`, inner area is
`π D²/4`, and the ratio is `100 Σ nᵢ dᵢ² / D²` percent. Decimal arithmetic
retains six places in the structured result. A user-supplied limit is compared
numerically only when accompanied by its rule source. The tool does not select
an allowable percentage, conduit dimension, construction, or code edition.

The bundled local records are small factual excerpts, not copies of product
sheets:

- Belden part `2412 0061000`, 2412 Cat 6+ U/UTP CMR 4-pair, blue reel.
  [Belden 2412 Technical Data Sheet](https://catalog.belden.com/techdata/EN/2412_techdata.pdf),
  revision **0.790**, dated **2026-02-20**, page 1 Overall Cable Diameter
  and page 3 Variants, nominal **0.224 in (5.69 mm)**. Page 3 says data may
  change and availability is not guaranteed. Local review due 2027-09-22.
- Southwire sales part `22968278`, 12 AWG 19-strand green THHN/THWN/MTW/AWM.
  Its [part listing](https://www.southwire.com/wire-cable/building-wire/thhn-thwn-copper-silicone-free/p/22968278)
  identifies the exact 20,000 ft item. The [official SPEC 10003 PDF](https://cabletechsupport.southwire.com/en/cablespec/download_cable/?cable=50024&country=US),
  revision **1.000.041**, updated **2026-05-22**, page 2 Table 1 gives
  approximate OD **0.132 in** for 12 AWG 19-strand green; page 3 maps
  this construction/color to base stock code `229682`. Both PDF tables
  were visually checked. Local review due 2027-09-22. Approximate OD is
  not a guaranteed maximum.

The example raceway ID `0.824 in` is **fictional training input** and must not
be mistaken for a verified trade size. No protected NEC table or installation
rule is bundled. The NFPA publisher's accessible [development page](https://www.nfpa.org/codes-and-standards/nfpa-70-standard-development/70)
did not establish the adopted edition, amendments, applicable provision or
permitted fill for any job. That remains a concrete source/applicability
blocker for compliance conclusions, including communications cable rules.

## V02 box allowance (retired)

Retired on 2026-11-20. The calc engine's `box-fill` replaced it. The method
remains in git history at commit `fa0f8ab`.

## V03 rolling-offset geometry

For perpendicular centerline rise `r` and lateral `l`, true offset is
`√(r²+l²)`. For ideal equal bend angle θ, the sloped centerline segment is
`true offset/sin θ`. The four supported angles are 15°, 22.5°, 30°, 45°;
Python stores high-precision sine constants and rounds the result to six
places. For a 3–4–5 triangle and 30°, true offset is 5 in and travel is 10
in. The [Klein conduit-bending guide](https://data.kleintools.com/sites/all/product_assets/documents/instructions/klein/ConduitBenderGuide.pdf)
and [Greenlee bender manual](https://cdn.greenlee.com/resources/media?countryCode=US&key=ecb9fe70-3148-4581-ab7a-8ad45d4cae36&languageCode=en&type=document)
show offset bend angles/multipliers for specific benders; they support the
basic 30° multiplier of 2 but **do not make this geometry a device-specific
marking instruction**. Radius, take-up, springback, field straight lengths
and obstruction clearance are outside this method. The drawing is schematic.

## Independent checks and visual review

The original numerical answer key was derived from area ratios, direct
addition, and the Pythagorean theorem before comparison with the implementation.
The visible practice index now keeps questions separate from generated worked
answers in the adjacent lesson files. Acceptance tests compare the independent expressions,
scaling, boundary withholding, invalid/unknown products, and XML validity.
Four sample SVGs were rendered at 840 × 1188 with macOS native conversion and
visually inspected on 2026-09-22. The box and bend label collisions found in
the first pass were fixed and re-inspected. The optional HTML viewer has eight
precomputed camera frames and no external script, download, telemetry or
calculation in JavaScript. Live browser interaction was **not** verified:
the available browser surface rejected the local `file:` URL by its policy.
The printed SVG requires no browser, Manim, or machine inspection.

Qualified technical review and fresh-session host discovery remain pending.
No installation, rendered video, Three.js/Manim runtime, paid source, or local
machine resource probe was used. A short clip adds little to these first
bounded examples compared with the printable steps and rotatable offset;
revisit animation only for a demonstrated teaching gap.
