# Direct service protection study

Compare one supplied fixed-trip breaker or fuse rating against independently
established service phase requirements, actual conductor ampacities and a
separately sourced equipment protective limit. This bounded method handles
single-phase or three-phase service inputs; three-phase requirements may differ
by phase. It does not calculate loads or approve protection.
The supported single-phase input has two ungrounded conductors, L1 and L2;
a two-wire service with one ungrounded conductor is outside this tool's scope.

The lower bound is the largest independently established service-specific device
minimum. The conductor upper bound is the smallest applicable base/terminal or
adjusted ampacity across the actual ungrounded conductors. The candidate must
fit both that envelope and the separately established equipment maximum
protective rating. A bus rating does not establish a protective-device rating.

Separately, an independently confirmed complete applicable maximum fault study
at the actual device and equipment line terminals can be compared with the
actual-voltage interrupting rating and equipment short-circuit current rating
(SCCR). An idealized transformer-only estimate is not that study. These source
confirmations are supplied assertions; the calculator does not verify the study.
Missing fault data leaves those
comparisons unresolved even when the current envelope matches. Coordination,
clearing time and the rest of the installation remain separate.

The packaged source record is `references/service-protection-2023-v1.json`.
The local original 2023 source still lacks the service-protection page. The
bounded direct rule was checked against the unmodified text in Seattle's
adopted 2023 supplement and an original NFPA 2023-cycle development record.
Local additions and proposed changes are excluded. The full unamended section,
corrections, jurisdictional adoption and qualified review remain open.

On 2026-11-09 the official Seattle supplement was retrieved again and matched
the packaged source hash; its PDF page 72 was visually rechecked. An
[NFPA public-input agenda](https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2025_NEC_P10_FD_MeetingAgenda_0124.pdf)
for the following code cycle also reproduces the same direct sentence in a
2023-based submission (PDF pages 266–268). That submission is additional
corroboration, not the final published 2023 code or proof of adoption. The
publisher's 2023 free-access page requested sign-in in the available browser;
the original-page gap remains.

No source pages, table values or protected prose are distributed. All example
values are authored software exercises, with simulated confirmations.
