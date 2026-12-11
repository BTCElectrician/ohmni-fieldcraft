# Compare supplied service protection

Read the character and agent guide first. Work in the electrician's job folder.
Keep the original input and each correction with its paired result and sheet.
Start with the current drawing log, service one-line, schedules, equipment
records and any existing fault or load studies. Name the source and revision
for each fact and ask only about gaps or conflicts that affect the comparison.
This tool has no source-conflict field. Keep disputed alternatives in the job
notes and leave their confirmations unset so affected comparisons are withheld;
do not present a what-if assumption as a resolved source or verdict.

1. Establish the actual single-phase or three-phase service and each ungrounded
   conductor. Obtain an independently checked service-specific device minimum
   for each phase; a feeder floor or office load result alone is insufficient.
   Preserve the upstream saved calculation and exact unrounded requirements.
   This tool's single-phase path requires two ungrounded conductors, L1 and L2;
   a two-wire service with only one ungrounded conductor needs another method.
2. Read the actual conductor/termination/adjustment evidence and independently
   establish its applicable base and adjusted ampacities for each phase. Do
   not substitute feeder conductors or infer ampacity from equipment rating.
3. Identify the actual fixed-trip breaker or fuse and its rating, voltage,
   poles, listing and standard-rating applicability. Independently establish
   the equipment's maximum protective rating from applicable rules/listing/
   instructions. A disconnect or bus capacity is not the device rating.
4. Confirm the original 2023 direct service-protection rule applies without
   exceptions; review location, series placement on every ungrounded phase,
   accessibility, instructions and applicable installation constraints. Hold
   special loads, multiple disconnects, parallel conductors, exceptions,
   adjustable settings, series-rating and current-limiting credit. Do not
   silently bypass an applicable ground-fault protection requirement.
5. When available, obtain a complete confirmed available-fault-current study at
   the actual device and equipment line terminals, actual-voltage interrupting
   rating and actual-configuration equipment SCCR with separate sources. A
   transformer-only estimate or bus ampere rating is not this evidence.
   Fault input fields use amperes. When a source uses kiloamperes, use the
   `unit-convert` calculator and read back both the original and converted
   values before comparing; retain each source and unit.
   Identify whose interrupting rating the source actually describes. A panel
   schedule's AIC label does not, by itself, identify the selected upstream
   device or establish the equipment SCCR. Keep those ratings separate.
6. Run the registered `service-protection-2023` calculator with the typed input
   and save through the normal paired-output path. Explain the current-envelope
   result separately from the interrupting and equipment fault comparisons.
   An unknown fault comparison stays unknown; no installation is approved.
7. Preserve the source notes, adoption state, original inputs, method identity
   and limitations. A correction creates a new input/result pair. Qualified
   technical review, actual host conversation and field acceptance remain open.

Source context: [method notes](../knowledge/calculations/service-protection.md).
No paid provider call or outside communication is needed for this workflow.
