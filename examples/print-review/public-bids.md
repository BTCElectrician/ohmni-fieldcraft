# What would you ask before you place the order?

We gave AI agents using Fieldcraft three public bid sets and asked them to
check specific parts of the work. You can follow each question back to the
owner's original PDF. If it opens on the cover, use the PDF page number below.

These are questions about those issues of the drawings. Later revisions
or submittals may have settled them. We didn't verify what was installed.

## Which sweeps do we order for H3?

**Lockhart maintenance facility, Texas · TxDOT rebid, Addendum 1**

The site plan and the one-line both feed H3 at the equipment shed. The two
leaders on the site plan describe the same feeder. Counting them twice
would give you the wrong quantity before you even got to the pipe size.

| Sheet | What the sheet shows |
| --- | --- |
| [Site plan E1.01, page 45](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf#page=45) | Two 2-inch runs, each with four 3/0 conductors and a #3 ground |
| [One-line E3.01, page 48](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf#page=48) | Two 3-inch runs, each with four 350 kcmil conductors and a #1 ground |
| [Panel schedule E4.03, page 51](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf#page=51) | H3 is listed at 600 A. The conductor callout matches the one-line. |

**What changed?** The [original E3.01, page 244](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/SLBC%2014-380421317-REBID%20New%20Lockhart%20MNT%20Facility/14-21317r-plans.pdf#page=244)
shows H3 at 400 A. [Addendum 1, page 3](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf#page=3)
says H3 grew for the EV chargers. The two-inch note on the
[original site plan, page 229](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/SLBC%2014-380421317-REBID%20New%20Lockhart%20MNT%20Facility/14-21317r-plans.pdf#page=229)
is still on the revised plan. That suggests a missed update. Only the
designer can confirm which feeder to use.

**What turns up at the shed?** [Section 26 05 33, 3.1.A.3, page 596](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/SLBC%2014-380421317-REBID%20New%20Lockhart%20MNT%20Facility/14-21317r-specs.pdf#page=596)
calls for an underground transition from EPC-40 PVC to rigid galvanized
steel elbows at risers, double-wrapped with 3M Scotch tape.
[Part 3.3.A.5, page 600](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/SLBC%2014-380421317-REBID%20New%20Lockhart%20MNT%20Facility/14-21317r-specs.pdf#page=600)
calls for manufactured rigid steel elbows at equipment stub-ups.
The [illustration](../../docs/assets/h3-sweeps.pdf) shows examples before
wrapping. We haven't verified a bend radius for H3 or what anyone ordered.

**Try the comparison yourself.** Open the original plans, Addendum 1 and
the specs linked above in your AI app. Ask “What changed at H3? Show me
both feeder notes and the spec for the turn up at the shed. What do I
need confirmed before I order?”

**Question for coordination**

> Which feeder detail governs H3? Please confirm the raceway and conductors
> for each run, confirm the riser elbow radius and issue matching sheets
> before we order sweeps or cover the work.

### Put the marks on the print

Get the untouched [TxDOT Addendum 1 PDF](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf).
With Fieldcraft open in an app that can mark up PDFs, give it the file and say this.

```text
Put the Fieldcraft H3 marks on a copy of this addendum.
Show me the split and the two pipe sizes.
```

**A** is the lower No. 2 pull box on the west. Follow the shared run to
the east box. H3 takes the angled leg to **B**, the H3/L9 wall note.
The upstream run to A, the exact termination and the footage are open.
This is a worked example. For your own job, have the agent [trace your
actual drawing](../../workflows/review-print-set.md#mark-a-route-on-the-print).

<details>
<summary>How the agent applies the marks</summary>

Use the [transparent marks](H3-marks.pdf) only when asked for the worked
example. They look mostly empty until placed on the matching full sheets.
The original plans are available directly from the owner, outside this kit.

1. Verify the selected Lockhart file against this SHA-256 fingerprint
   before applying anything. If it differs or you can't verify it, stop.
   Offer the sheet references above or [the sketch](../../docs/assets/h3-sweeps.pdf).
   Never transfer these marks to another file, issue or job.
   `a41e690770e2742495de0e3484e4321adb92a5276c1086e18679919211272bc2`
2. With the host's PDF tools, copy the original full sheets into a **new**
   three-page review outside Fieldcraft. Use PDF pages 45 (E1.01), 48
   (E3.01) and 51 (E4.03), in that order. Verify tags, page size of
   2448 by 1584 points and zero rotation. Preserve every original.
3. Place transparent pages 1, 2 and 3 over the corresponding full sheets,
   edge to edge at original size, with no rotation, scaling or opaque fill.
   Reopen and visually check all three before returning the copy. Show a
   readable crop of the split and each callout. If your app cannot apply
   the marks accurately, point to the original pages and say so.

</details>

## What voltage goes to the food-truck pedestal?

**Academy Complex renovations, Concord, North Carolina · Bid 2684**

Start at the [FT legend on E0.1, page 58](https://concordnc.gov/Portals/0/Concord/Departments/Finance/Documents/RFP-RFQ-Bids/Bid2684-Bid%202684%20-%20Academy%20Complex%20Renovations%20-%20Plans11111111.pdf?ver=07-QNrx-nEA1p5QtDwO9MQ%3D%3D#page=58).
It calls for a 240 V single-phase pedestal. The
[power plan E2.0, page 62](https://concordnc.gov/Portals/0/Concord/Departments/Finance/Documents/RFP-RFQ-Bids/Bid2684-Bid%202684%20-%20Academy%20Complex%20Renovations%20-%20Plans11111111.pdf?ver=07-QNrx-nEA1p5QtDwO9MQ%3D%3D#page=62) points to ARRS-24.
The [panel schedule E0.2, page 59](https://concordnc.gov/Portals/0/Concord/Departments/Finance/Documents/RFP-RFQ-Bids/Bid2684-Bid%202684%20-%20Academy%20Complex%20Renovations%20-%20Plans11111111.pdf?ver=07-QNrx-nEA1p5QtDwO9MQ%3D%3D#page=59)
shows 208 V line to line.

The panel lists two 8.3 kVA entries. Hold their combined 16.6 kVA constant
and compare the single-phase current at each voltage.

| Voltage | Calculated current at 16.6 kVA |
| --- | ---: |
| 208 V | 79.81 A |
| 240 V | 69.17 A |

Neither result tells you which voltage the trucks can use.

**Try it offline.** Have your agent run the [saved pedestal check](pedestal-check.json)
in the downloaded Fieldcraft folder. It should return two calculations
and leave the supply decision open. The saved inputs come from the May 21,
2025 drawings. To verify the readings yourself, open the three pages above.
A current set or approved equipment submittal could change the answer.

> Please confirm the required voltage and receptacles, the approved
> pedestal package and the source before the concrete goes in.

## What load belongs on PM 27/29?

**Gallman Place Community Center, South Carolina · Bid 2026-10**

The [mechanical schedule M0.02, page 44](https://www.newberrycounty.gov/sites/default/files/uploads/proposal-requests/2026-10-gallman-place-renovation-drawings-23234-b.pdf#page=44)
lists HP-4 and AHU-4 at 208 V single phase. The
[electrical equipment schedule E4.02, page 64](https://www.newberrycounty.gov/sites/default/files/uploads/proposal-requests/2026-10-gallman-place-renovation-drawings-23234-b.pdf#page=64)
lists 18 A for HP-4 and 0.34 A for AHU-4. The
[panel schedule E5.12, page 68](https://www.newberrycounty.gov/sites/default/files/uploads/proposal-requests/2026-10-gallman-place-renovation-drawings-23234-b.pdf#page=68)
shows 9,313 VA on B and 9,313 VA on C for the two-pole row.

If those two entries add together, 18,626 VA at 208 V implies **89.55 A**.
That's a reason to check the entries against the equipment. The actual
load and whether the 18 A includes the indoor unit are still open.

> Is AHU-4-01 on the panel the same unit as AHU-4 on the schedule?
> Please confirm the package input and correct the VA on each leg of PM 27/29.

A second reading caught a digit we misread on the first pass. Open page 68,
zoom in and check both cells yourself.

## What the review covered

The agents read selected sheets, traced the tags and recorded the sources.
Fieldcraft's calculators worked from those recorded inputs. Across 37 checks,
16 had enough information to run the numbers, 11 had conflicting sources and
10 needed more information. One of the 16 still needed a local code check.
The review also included two separate unit conversions.

Those counts describe what we checked. They don't tell you how many issues
we missed. These are examples for review, with no approval to order or install.

[Try the four practice drawings](README.md) · [Fieldcraft on GitHub](https://github.com/BTCElectrician/ohmni-fieldcraft)
