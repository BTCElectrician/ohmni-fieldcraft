# Workflow: start a job

## Purpose

Help with the first task on this job. Use the crew's approved project
location, forms and naming rules. An existing job can be a portal, a
shared folder, a local directory or a set of files supplied in chat.

## Do it

1. Start where the crew already works. If the job exists, use its
   records in place. For a new job use the shop's normal process or
   copy the layout of an approved example without any of its job data.
   If the request is only to read the prints, [start there](receive-prints.md).
2. If there's no established place and one is needed, propose a single
   private job folder. If they want a complete starter layout, offer
   [the five-folder starter](../templates/project-starter/). Ask before
   writing. Keep job files outside Fieldcraft. Never apply the starter
   to an existing job or change a working layout without permission.
   For a requested cleanup, [organize the folder](organize-files.md).
3. When recording the job, use the agreed record. Fill in the project
   name, the workspace start date and the job details they
   already supplied. The workspace start date is separate from the permit
   or plan date. Keep the actual job location and confirmed facts about
   current wiring or project documents with the job. Ask a short question
   when a detail affects the next task. If the next task depends on code, read
   the permit header or application receipt first and confirm anything it
   leaves unclear. With permission, save the issuer, date event and code source in the job
   record. See [the job code profile](../knowledge/calculations/job-code-profile.md).
   Leave missing details unknown.
4. Keep existing records intact. With the optional starter, record the
   actual paths in `PROJECT.md`. Skip duplicate files and hidden state.
   Say what was created or changed, if anything.

`ohmni_fieldcraft.starter.organize.create_project_starter` performs the copy
programmatically (used by the worked example and its tests); a host with its
own file tools may perform the same copy directly instead. Either path must
refuse a destination inside the toolkit checkout and never overwrite an
existing file.

## Output

The requested work, plus only the records or folders they approved.

**No-claim:** this workspace is a plain-file convenience, not a database, and
does not imply local-only model processing by whichever AI host you use.
