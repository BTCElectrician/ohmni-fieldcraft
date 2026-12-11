# Visual toolkit: conduit and rolling offset

> Start with [the engine](engine-calculations.md)'s `conduit-fill`. The engine's `conduit-fill` and `box-fill` draw their own pictures. Use the conduit picture here for a raceway or cable the engine does not list, or a cable drawn as one round object. The box picture was retired: the engine's `box-fill` replaced it.

This workflow is for the agent. Start with the electrician's spoken request,
photo, cable label, or sketch. Make one useful result, then offer a
picture, comparison, saved print sheet, or practice problem when wanted. The
host handles voice/dictation; Fieldcraft does not record audio.
Read the [method and source scope](../knowledge/calculations/visual-toolkit.md)
before describing a real application.

## Choose the supported lesson

- **Conduit area:** gather the exact cable/conductor product or a stated OD
  with its source, quantity, raceway *inner* diameter with source, and a fill
  limit only when its edition, source and study applicability are known. A
  named-edition study can run before job adoption is known; verify adoption and
  local amendments before treating the limit as governing an installation.
  For Belden 2412 blue part `2412 0061000` and Southwire green part `22968278`,
  use the bundled versioned record. A Cat 6 or THHN category alone is not an OD.
  The local record is checked annually; if due, conflicting, withdrawn, or a
  different part, retrieve only the needed manufacturer's current sheet and
  verify it before adding a new record. Never use a similar part silently.
  For a code-based limit, use the host to inspect an authorized private copy
  of the relevant edition. Identify the table, conductor/cable count, selected
  value and applicable notes, show those findings for electrician confirmation,
  then supply the confirmed limit and citation to the script. If access or
  applicability is unresolved, withhold the limit rather than guessing it.
- **Rolling offset:** ask for perpendicular rise and sideways offset, units,
  and intended 15°, 22.5°, 30° or 45° bend angle. Confirm these are centerline
  dimensions. The ideal geometry gives true offset and sloped centerline travel;
  it does not give marks, take-up, clearance, or a field bend procedure.

When input/source or adopted rule is unknown, say what remains unresolved.
Do not invent an edition, fill percentage, or conduit ID. A
supplied rule citation remains supplied evidence, not independently validated
by the calculator. Both outputs are teaching drafts pending qualified
technical review.

## Run and explain

Use `fieldcraft tools conduit-fill-picture` (or `rolling-offset`) to see
the input schema and an example. Prepare one JSON request from the conversation
outside the repository and run `fieldcraft calculate conduit-fill-picture --input
request.json` (or `rolling-offset`). Use the returned
values, evidence, SVG, and Markdown together; do not recompute in chat or JS.
For a job result, save the SVG and Markdown beside a JSON evidence receipt with
an unused versioned name containing the method and evidence hash. Never
replace an earlier receipt, the supplied photo/drawing, or an edited export.
Confirm the actual saved paths. Do not send files without authorization.

- **See it:** show the SVG inline when the host supports it, or show the printed
  sheet. Point to one label and its source. The raceway area chart and three offset views are teaching diagrams, not installation layouts.
- **Explore it:** change one supplied input, run Python again, and compare the
  two results side by side. For conduit, try a count or verified raceway ID;
  for rolling offset, compare the three
  views or a supported bend angle. The rolling result also includes an optional
  self-contained browser viewer with eight rotatable camera views. Its script
  changes only the view; it does no calculation. No viewer calculates independently.
- **Keep it:** provide the white printable SVG plus the result/evidence sheet.
  The electrician may ask the agent to print or file them where authorized.
- **Practice it:** use the bounded fictional problems and separate checked
  worked lessons in `examples/visuals/PRACTICE.md`. Let the electrician answer
  first; reveal the checked steps only when requested. Never turn a job-specific
  unknown into a made-up exercise answer.

## Make a practice set when asked

If the electrician says “make 10 more like that,” treat the current lesson as
the pattern, not as numbers to copy. Ask only whether they want raceway area,
rolling offsets, or a mix, and whether they want one problem at a
time or a printable set. Default to one at a time with the answer hidden.
Generate the requested number of **distinct fictional input sets** within the
calculator's supported ranges; vary the relevant quantities enough to
exercise the method, including at least one straightforward and one boundary
case when useful. State the given values, units, and what the learner must find.
For cable area, keep an exact checked product or explicitly supplied OD with a
source; do not turn “Cat 6” or “12 AWG” into a guessed outside diameter. For rolling offsets, use perpendicular
centerline rise/lateral and a supported angle.

Run **each** proposed input through its Fieldcraft calculator before
presenting a checked answer. Reject an invalid case instead of silently
changing a problem after the electrician sees it. Keep the problem statement
and tool result paired; never solve it from model memory or reuse an answer
after changing the numbers. When the electrician answers, show the formula,
substitution with units, checked result, one reasonableness check, and what the
result does not establish for a real installation. Offer a hint before revealing
the answer. If execution is unavailable, say the set cannot be checked yet;
do not fabricate an answer key. For a printable set, put questions before a
separate answer section and label every problem with the same number there.

If the Python bridge or SVG display is unavailable, explain the missing
capability and keep the source question open. Do not substitute model arithmetic
or promise live voice, local renderer, browser 3D, or code approval.
