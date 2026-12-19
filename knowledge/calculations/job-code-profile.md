# Record the code that applies to a job

Find the office issuing the permit and the dated event the adoption rule
uses. A mailing city or ZIP code can cover property served by another
authority. Check the permit or application receipt for the actual project.
Keep a reference to the permit record and the official adoption provision
in the job folder. If the job changes or the permit is refiled, confirm
which authority, date and scope apply before reusing a profile.

With the electrician's OK, keep a reusable copy of the adoption record and
notes about unresolved amendments in the shop's existing reference folder.
Keep permit facts with each job. On reopen, read `PROJECT.md` and its linked
sources before asking for any details it already answers. When starting
another job, compare the new permit to the reusable record before using it.

## Save the basis with the calculation

For an engine calculation under a local profile, include `job_code` in
the calculation input. An empty `job_code` saves a local HOLD when the permit
and adoption evidence are still missing. Enter the fields you can source.
Use the following structure for authorities outside the built-in Chicago
and DuPage routes.

| Field | What to record |
| --- | --- |
| `job_code.postal_city` | Optional mailing city for context. |
| `job_code.permit.authority` | Issuing authority for this job, including state if needed. |
| `job_code.permit.date_event` | The event confirmed in this job's record, such as `permit_application` or `plans_submitted`. |
| `job_code.permit.date` | The date for that event as `YYYY-MM-DD`. |
| `job_code.permit.source_ref` | A reference to this job's application, permit, or authoritative confirmation. |
| `job_code.profile.authority` | The same issuing authority as named in its adoption source. |
| `job_code.profile.date_event` | The event that the adoption source uses. Use the same spelling as in the permit facts. |
| `job_code.profile.first_date` | The first included date, accounting for wording such as “after.” |
| `job_code.profile.reviewed_through` | The last date the source review covers, inclusive. |
| `job_code.profile.edition` | The NEC edition adopted for that date range, as a four-digit number. |
| `job_code.profile.official_source` | The HTTPS link to the authority's publication. |
| `job_code.profile.source_locator` | The specific provision or notice that establishes the edition and date. |

Use the authority name consistently across the permit and profile. Read the
official publication before recording its fields. Fieldcraft checks the
supplied authority, date event and covered dates for agreement. The agent
and electrician verify the source itself. Fieldcraft can use a matching
record to select its bundled 2017 or 2023 tables for comparison. Edition evidence, any
provisional comparison and open local questions stay visible. The profile
contains source references and facts. Only built-in reviewed checks can
evaluate amendments. Keep utility requirements and outstanding local
rules in the job records for review.

## Worked example from Commerce City, Colorado

The city states that its 2023 NEC adoption applies to permits applied for
after August 1, 2023. Use a date of August 2 or later for the reviewed
profile. Fieldcraft's `commerce-city-co-2023-v1` profile covers applications
through December 31, 2025 for this example. That last day bounds the
profile's review. Confirm later permit dates directly with the city.
On December 18, 2026 the city's page still named the 2023 edition, while
Colorado's electrical board had adopted the 2026 NEC effective
August 1, 2026 ([state notice](https://content.govdelivery.com/accounts/CODORA/bulletins/42d1c89)).
Don't extend this profile past its last day without the city's answer.
[Commerce City adoption and Appendix K amendments](https://www.c3gov.com/Business-Development/Building-Permits-Inspections/Step-1-Project-Design/2023-National-Electrical-Code)

The [fictional conduit-fill input](../../examples/calculations/commerce-city-underground-fill.json)
shows the named profile, independently recorded permit facts, and the
optional `underground_inspection` evidence. Supply that evidence only for
the underground segment examined by the calculation. Locate the trench
walk, observation or inspection record. Confirm each stage fact separately:
`bedding_complete`, `raceway_installed`, `conductors_installed` and
`backfill_in_place`. Leave any fact the record does not confirm blank,
even when other work is complete. A conduit-fill conductor list does not
establish that the conductors have been installed. Check whether damaging
rubble or corrosive conditions are present. Where protection is required, describe the
measure and cite the field evidence for it. The worksheet reports the
inspection stage and protection observations separately from fill arithmetic.
City acceptance and the installation's other requirements still need review.

If the issuer differs, the date event or effective period is unresolved, or
the field record is for a different segment, leave the affected finding on
HOLD. Use the authority's record for the actual job. A mailbox in Commerce
City can serve a site under a different permit office. [Commerce City permit portal FAQ](https://www.c3gov.com/Business-Development/eTRAKiT-Portal/eTRAKiT-FAQs)

## Utility and fire code for EV, solar and battery work

EV charging, solar and battery jobs depend on more than the NEC edition.
The serving utility and the fire code decide much of the work. Follow
[the local rules check](../../workflows/check-local-rules-new-tech.md) to
find these facts. With the electrician's OK, record them in the same
reusable reference record as the adoption fields above, so the next job in
that area starts from them.

Keep these fields **out of the calculation's `job_code` input**. The engine
reads only the fields in the table above and refuses unknown ones. These are
reference facts for the agent and the electrician. No calculator checks them.

Give every field four parts: what the source says in your own words, the
HTTPS link, the date you read it, and a status of `confirmed`, `unconfirmed`
or `conflicting`. Leave a field blank and `unconfirmed` rather than fill it
from memory, from a neighboring town or from another utility.

| Field | What to record |
| --- | --- |
| `new_tech.local_amendments` | Local changes to the EV, solar, battery and interconnection articles (625, 690, 705, 706, 480), with the ordinance and section, or a note that none were found in the named source. |
| `new_tech.other_local_rules` | EV-ready parking or solar-ready rules in the local building or energy code, and any instant or online solar permit path, each only if the authority names it. |
| `utility.name` | The utility that actually serves the site, and how that was confirmed: the utility's service area lookup, a current bill, or the utility itself. |
| `utility.interconnection_document` | The title of the utility's interconnection rules or handbook for solar and batteries. |
| `utility.interconnection_version` | The version number or date printed on that document. |
| `utility.interconnection_link` | The HTTPS link to that document or its official page. |
| `utility.size_tiers` | The size tiers and review levels as the document states them, with its units (for example, kW ac of inverter nameplate). |
| `utility.export_rules` | Net metering, net billing, non-export or export limits, whether battery energy may be exported, and whether the utility accepts a power control system to limit export. |
| `utility.external_disconnect` | Whether the utility requires an outside disconnect, and its stated location, visible-break, lockable and labeling rules. Record "not required" only when a source says so. |
| `utility.permission_to_operate` | What the utility requires before the system may operate, and who receives the approval. |
| `utility.service_upgrade` | The utility's process for new or larger service for EV charging: the request page, what they ask for (load letter, one-line, charger specs), and whether they accept load management instead of an upgrade. |
| `utility.programs` | Make-ready, EV rate or incentive program pages, link and date only. No amounts. |
| `fire.code_and_edition` | The fire code and edition the authority enforces (for example, a state fire code or an International Fire Code edition), and the residential code edition for homes. |
| `fire.nfpa_855` | Whether NFPA 855 is adopted or referenced, and its edition. |
| `fire.battery_rules` | The section numbers for battery location, size limits, separation, detection and vehicle impact protection. Record section numbers and your own summary only. |
| `fire.marshal_contact_page` | The fire marshal or fire prevention office page for battery and solar review, and whether a separate fire permit is required. |
| `reviewed_on` | The date this utility and fire record was last checked. Recheck it when a new edition or utility document is announced, or before relying on a record more than a year old. |

Keep job-specific facts, such as the utility's application number,
approval letter or load letter, with the job, not in the reusable record.
