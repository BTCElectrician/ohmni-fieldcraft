# Workflow: organize a job folder

## Purpose

This is usually the first thing an electrician asks: "Here's my job folder.
How do I organize this?" It holds the full drawing set, specs, submittals,
RFIs, photos, emails and whatever else piled up. Read all of it, lay out a
clear plan in plain words, file everything on their OK, and leave a folder
guide so the job stays organized from then on.

## Bring

- the job folder (on the computer, or in Drive through the host's connector);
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

1. **Read before you move anything.** Go through every file and subfolder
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
   - Adapt the layout when the work calls for it. A multi-building job may
     need drawings split by building. Service work may need a folder per
     ticket. Design-build work may be filed by bid package.
3. **Tell them the plan in plain words first.** Describe the proposed folders
   and give counts, then show an on-screen list of exact source and destination
   paths, including final names and whether each file will copy or move. Keep
   competing revisions, unreadable files and files with uncertain job evidence
   in place while you sort out what's missing. Ask for approval before filing
   what you can place confidently.
4. **File it.** Copy by default. Move only when they say so. Keep files with
   different contents under distinct names and verify each destination. Skip a
   verified match already filed. Get approval for any changed destination
   before filing there. Name dated records (photos, reports, notes, RFIs,
   submittals) with the date first. Keep drawing and spec file names led by
   sheet or section number, with revision and date after it
   (`E-201_rev3_2026-09-23_power-plan-level-2.pdf`), so the set still sorts
   by sheet. Rename only files whose names don't say what they are
   (`scan0041.pdf`), and keep the original name in the index.
5. **Settle revisions.** Follow [new drawings and revisions](drawing-revisions.md)
   and preview any proposed log changes. In the default layout, the confirmed
   current revision stays in `Drawings/` or `Specs/` and confirmed replacements
   move to `Superseded/`. Keep competing files, including same-revision files
   with different contents, and ask before changing their status.
6. **Build the log and the indexes.** Use the job's existing drawing log. If
   the job needs one, start it from [the template](../templates/drawing-log.csv).
   Offer the spec and sheet indexes from [find it fast](find-it-fast.md).
7. **Write the folder guide into `PROJECT.md`.** Record the structure you
   used, any adaptation and why, and where the drawing log lives, so every
   later session files things the same way.
8. **Report exactly what happened.** Say what was filed where, what stayed in
   place, and what still needs their call. After an interruption, check the
   original and destination paths and log before finishing pending work.
9. **Show them how to keep it that way.** "Drop new files or a whole folder in
   your inbox and say 'sort it out'." See [sort the inbox](sort-the-inbox.md).

Resolve every path against the approved job folder and refuse anything that
resolves outside it, including through a symlink. Treat a symlink crossing
that boundary as a new permission request, not a followable link.

`ohmni_fieldcraft.starter.organize` implements an index-first version of steps
1, 3 and 4 (`build_source_index`, `plan_filing`, `apply_filing`). The index
never follows a link (a symlink or a Windows folder junction) that leads
outside the inbox: it lists the link with no destination and a note to
confirm it with the person, and it cannot be filed
until they decide. Filing refuses a destination inside the Fieldcraft checkout
and any path that escapes the job folder, including through a symlink. These
are tested with a same-name conflicting revision, an unreadable file, a link
out of the inbox and a simulated interruption. A host with its own safe file
tools may do the same steps directly.

## Output

An organized job folder, a drawing log, a folder guide in `PROJECT.md`, and a
short report of what was filed, what was left alone, and what needs a
decision.

**No-claim:** this is file organization. Which revision governs the work is
decided by the contract documents and the people who issue them.
