# Fictional source index — Warehouse Phase 1

Produced by running `ohmni_fieldcraft.starter.organize.build_source_index`
against [inbox/](inbox/) (index-first: nothing below was moved, renamed, or
copied), then showing paths relative to this folder for readability — the
function itself returns absolute paths. See
`tests/integration/test_starter_worked_example.py` for a test that keeps
this file honest against the live function output.

| Original file | Type | Proposed destination | Uncertainty |
| --- | --- | --- | --- |
| inbox/A1.0.txt | note | 02-Project | same filename as another file with different content; both preserved pending human confirmation |
| inbox/superseded/A1.0.txt | note | 02-Project | same filename as another file with different content; both preserved pending human confirmation |
| inbox/delivery-ticket-7781.txt | note | 02-Project |  |
| inbox/nameplate-mock.txt | note | 02-Project |  |
| inbox/unclear-file.dat | unknown | unresolved — needs human confirmation | unrecognized file type .dat; confirm type and destination |

**Conflicting filenames needing human confirmation:** A1.0.txt
