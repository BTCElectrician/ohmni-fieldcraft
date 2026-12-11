# Compare an ordinary 2023 branch-circuit ampacity basis

> Start with [the engine](engine-calculations.md)'s `wire-derating` and `continuous-load`. Use this one only when the ampacity comes from somewhere other than the engine's NEC ampacity table (Table 310.16 in 2023, 310.15(B)(16) in 2017), for example an engineer's 310.14 figure. This study names NEC 2023.

Say “Help me check these branch-circuit ampacities.” The agent asks for missing
facts, confirms the sources and runs the study. It does not select a conductor
or approve an installation.

## Agent instructions

Read [the method and source boundaries](../knowledge/calculations/branch-ampacity-2023.md).
Confirm continuous and noncontinuous amperes, that their sum is the complete
maximum-load basis for the same branch-circuit line-current basis, and a
source/revision for the load. Do not add breaker ratings or assume an
unbalanced three-phase load is a balanced total; resolve load calculation
and special cases first. Confirm the continuous-load multiplier has not
already been included: some 2023 lighting unit loads already include it.
If the basis is unknown or already factored, do not apply it again; the tool
withholds these comparisons. Separately obtain and
confirm the candidate conductor's ampacity on the 310.14 basis and either its
ampacity after applicable 310.15 adjustments and corrections, or the appropriate
adjustment-base ampacity and the temperature and conductor-count factors. Use
the host to read an authorized private 2023 reference; identify the table,
row, column and footnotes, show the selected values and sources, and obtain
the electrician's confirmation. If any selected value is unavailable or
uncertain, ask rather than guessing. The two ampacity bases can differ and
must refer to the same identified candidate. The script multiplies explicitly
supplied factors without intermediate rounding; it does not look up factors,
verify their applicability, or address additional required corrections.
Confirm the supplied adjusted basis accounts for all corrections required by
the installation; otherwise the comparisons remain withheld.

Confirm the user wants the ordinary path without relying on the listed
100%-rated assembly or pressure-connector exceptions, and whether a special
load rule applies. If a special rule is unknown or present, or the user wants
to rely on either exception, the comparisons are withheld. Unknown eligibility
for an exception does not block a deliberately selected ordinary path. This is
a 2023 study even if the job's adopted edition is not yet known. Check the
actual jurisdiction's adopted edition and amendments before applying it to a
job; do not silently assume adoption. Terminal temperature, protection,
conductor suitability and all other provisions remain separate.

Use `fieldcraft tools branch-ampacity-2023` for the input schema and example;
run `fieldcraft calculate branch-ampacity-2023 --input <confirmed file> --json`.
Save the input, readable sheet and structured result together outside this
repository. Each what-if gets a separate saved result. If execution is
unavailable, report it; never replace the script with model arithmetic. A
completed calculation is not a compliance determination. Qualified technical
review and real-host acceptance are pending.
