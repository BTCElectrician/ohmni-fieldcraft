# Workflow: organize a job folder

## Purpose

Start by showing how the job is already organized. A short map in
chat may be all they need. Keep working folders, names, links, revision
history and office forms intact. If they ask to file a drop, inspect
only that drop and the authorized destinations.

## Bring

- the authorized job location and scope of the request;
- the electrician's [my-shop.md](../templates/my-shop.md), if they have one,
  for their own folder names and habits; and
- anything they know that the files don't show ("the Rev 3 set is the one
  we're building off").

## The standard job layout

Use this when the job has no working layout and the shop has no filing
conventions for it. Create a subfolder only when there is something to put
in it.

```text
<Job name>/
  PROJECT.md            the job's memory and folder guide
  01-Inbox/             things known to belong to this job, not yet filed
  02-Project/
    drawing-log.csv     which sheet and revision is current
    Drawings/           current sheets (by discipline when the set is split)
    Specs/              spec book or sections
    Submittals/
    RFIs/
    Changes/            change orders, T&M tickets, bulletins' paperwork
    Admin/              contract, schedule, meeting notes, contacts
    Superseded/         replaced sheets and sections, never deleted
  03-Work/              punch lists, daily reports, calculations, drafts
    Photos/YYYY-MM-DD/
  04-Learning/          saved explanations and practice
  05-Exports/           copies prepared to send, marked draft or reviewed
```

## Do it

1. **Read before you move anything.** Review the selected files and folders
   and retain the original names and paths. For each file note the job evidence,
   type, date and revision shown by the source. For a large PDF, start with
   the cover, title block, sheet index or table of contents. Use the drawing
   log and issue records to check which documents are current. If the folder
   came through the inbox, [sort the inbox](sort-the-inbox.md) first to match
   files to their jobs.
2. **Pick the structure.**
   - Follow the existing job layout and any job-specific directions in
     `PROJECT.md`. Use the shop's filing conventions where the job leaves a
     choice. Note what is missing, such as a drawing log.
   - If neither the job nor the shop supplies a working layout, use the
     standard job layout for the files you have.
   - If the layout works, keep it. If a single gap blocks the task, offer
     to fill just that gap. Leave a managed library or portal in place.
3. **Tell them the plan in plain words first.** Describe the proposed folders
   and give counts, then show an on-screen list of exact source and destination
   paths, including final names and whether each file will copy or move. Keep
   competing revisions, unreadable files and files with uncertain job evidence
   in place while you sort out what's missing. Ask for approval before filing
   what you can place confidently.
4. **File only what they approved.** Preserve filenames unless a rename
   is part of that approval. Move only when explicitly requested. Skip a
   verified match already filed. Recheck the actual file against the
   approved contents and location before each action. If a file, link or
   destination changed, leave it pending and preview it again. A matching
   filename isn't enough. Never replace a file. Keep competing
   revisions and unclear destinations pending.
5. **Use their records.** Follow [drawing revisions](drawing-revisions.md)
   for affected sheets. Use their register and index. If there is no way
   to track issues and they want one, offer [a drawing log](../templates/drawing-log.csv).
   Save a guide or update `PROJECT.md` only if requested and approved.
6. **Verify and report.** Reopen the destination and check the result.
   Say what changed and flag unresolved items. After an interruption,
   check the original, destination and log before resuming.

Resolve every path against the approved job folder and refuse anything that
resolves outside it, including through a symlink. Treat a symlink crossing
that boundary as a new permission request, not a followable link.

Use the host's permitted file tools. With the optional local helper,
`build_source_index` lists the drop. Its suggested folders are starter
hints based on extensions. Open the documents before grouping them.
Keep the index and the exact plan that the crew reviewed. Rebuilding a
plan after approval could silently include a replacement file.
For an established layout, call `plan_filing` with the job
root and `existing_folder` set to the actual relative folder, one group
at a time. Use `.` for the job root. Preview the resulting paths before
`apply_filing`. Stop if the folder is unavailable. Never create a
parallel starter layout to get around missing access.

## Output

A short map or a verified list of approved changes and open questions.

**No-claim:** this is file organization. Which revision governs the work is
decided by the contract documents and the people who issue them.
