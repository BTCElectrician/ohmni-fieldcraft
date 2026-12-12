# Workflow: start a job

## Purpose

Set up a private workspace the crew can keep using, outside the Fieldcraft
checkout.

## Bring

- a project name; and
- a destination folder you control (usually `Headquarters/Jobs/<job name>/`
  from [set up my shop](set-up-my-shop.md); otherwise a folder next to,
  not inside, this checkout).

Only ask for what cannot be resolved from context. Do not require a complete
administrative intake before useful work starts.

## Do it

1. Propose a destination outside the toolkit checkout, through your host's
   folder picker or a clear text proposal. If the user names a destination
   inside this checkout, explain the private-folder rule and propose a
   sibling location instead — do not write job data into the repository.
2. For a new workspace, use the shop's stated layout if it fits. Otherwise
   copy [templates/project-starter](../templates/project-starter/):
   `PROJECT.md`, `01-Inbox/`, `02-Project/`, `03-Work/`, `04-Learning/`,
   and `05-Exports/`. Record the actual paths in `PROJECT.md`. If they point
   you at a working folder with files, follow
   [organize a job folder](organize-files.md). If `PROJECT.md` already
   exists, read it and preserve its contents. Ask before changing the layout.
3. Fill in the project name, the workspace start date and the job details they
   already supplied. The workspace start date is separate from the permit
   or plan date. Keep the actual job location and confirmed facts about
   current wiring or project documents with the job. Ask a short question
   when a detail affects the next task. If the next task depends on code, read
   the permit header or application receipt first and confirm anything it
   leaves unclear. Save the issuer, date event and code source in the job
   record. See [the job code profile](../knowledge/calculations/job-code-profile.md).
   Leave missing details unknown.
4. Keep the job record in plain files. Skip Git and hidden state files.
5. Summarize what was created and point to `PROJECT.md`. Offer the next
   natural step — organizing existing files, or one of the walk/learn/panel
   workflows — instead of a long setup checklist.

`ohmni_fieldcraft.starter.organize.create_project_starter` performs the copy
programmatically (used by the worked example and its tests); a host with its
own file tools may perform the same copy directly instead. Either path must
refuse a destination inside the toolkit checkout and never overwrite an
existing file.

## Output

A `PROJECT.md` and the folders agreed for the job at the approved destination.

**No-claim:** this workspace is a plain-file convenience, not a database, and
does not imply local-only model processing by whichever AI host you use.
