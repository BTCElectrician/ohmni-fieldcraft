# Workflow: walk notes into a punch list

## Purpose

Turn dictated or typed walk notes into an editable punch list without losing
identity, corrections, or uncertainty along the way.

## Bring

- supplied voice transcription, dictation, typed notes, or an audio file only
  when your host actually supports transcription. Fieldcraft does not record
  audio or promise mobile voice capture on every host — it works from
  whatever text your host's dictation feature (or you) supplies.

## Do it

1. Split the notes into individual, actionable observations. Preserve
   location, quoted technical identifiers, and any stated uncertainty exactly.
   Date every item with the day it was observed (`date_found`); a correction
   or repeat sighting sets `last_updated`. Use the walk date, not today's date,
   when they differ, and leave the date blank if nobody knows it.
2. A suggested trade or responsible party is not an assigned owner; leave
   `owner` blank until someone has actually assigned it. A note that
   something "looks done" is not verified completion — leave `status` as
   `open` unless the user states otherwise.
3. Use the job's punch list or tracking app, retaining its columns,
   status names and IDs. Preview edits and get approval before writing.
   If read-only, return proposed rows in chat. Only start from the
   [CSV template](../templates/punch-list.csv) if they need a new list.
4. When a new observation repeats one already on the list (same location and
   wording), do not add a duplicate row — attach the new source reference to
   the existing item instead. If the wording is only *similar*, not the same
   (a reworded repeat), the automatic merge below will not catch it — read
   back the two observations and decide with the user whether to merge them
   yourself before adding a second row.
5. When a new observation corrects a specific existing item, update that
   item in place and keep its `item_id`; never lose the original identity by
   deleting and re-adding. Note the current implementation replaces the
   corrected field's text rather than keeping a history of the prior
   wording — the original text remains recoverable from the source
   transcript named in `source_ref`, but not from the punch-list row itself.
6. Read back anything ambiguous that would change the work before finalizing.
7. Never silently overwrite an existing, possibly user-edited `punch-list.csv`
   export. Get approval before replacing one, or write a new dated file.

`ohmni_fieldcraft.starter.punchlist` implements steps 4–5 and the
non-overwrite guarantee in step 7 (`merge_items`, `write_new_punch_list`),
tested with a repeated observation and an explicit correction. It matches on
exact (normalized) location and wording only — it does not fuzzy-match a
reworded repeat, per the limitation in step 4. A host with its own
equivalent logic may perform the same merge directly instead. An edited
export whose header no longer starts with `item_id` is rejected by
`parse_punch_list` rather than silently read back as empty.

## Output

Use the crew’s format first. The optional `punch-list.csv` uses columns
(`item_id`, `date_found`, `location`,
`observation`, `proposed_action`, `owner`, `status`, `last_updated`,
`source_ref`, `open_question`) plus a
concise Markdown view for reading with the crew
(`ohmni_fieldcraft.starter.punchlist.render_markdown`). Fieldcraft does not
render documents; for an Excel or PDF copy, use your own document tools on the
reviewed CSV and save a new file. `render_punch_list`/`write_new_punch_list`
already escape formula-like text before it reaches a spreadsheet cell — do the
same if you export by another route.

**No-claim:** items reflect what was dictated or typed; Fieldcraft does not
verify completion, assign responsibility, or record safety status.
