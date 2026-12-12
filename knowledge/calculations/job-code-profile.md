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
