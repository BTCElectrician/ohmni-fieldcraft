# Ohmni Fieldcraft

[![Download Fieldcraft free](docs/assets/download-fieldcraft.svg)](https://github.com/BTCElectrician/ohmni-fieldcraft/archive/refs/heads/main.zip)

[Get started](START-HERE.md) · No GitHub account needed.

I'm Collin Velarde. I've been in the IBEW for 20 years. I ran commercial
electrical work as a foreman and general foreman.

Give a couple of electricians a set of prints, a code book and a
calculator and we can work through the distribution on a whole job.
We've been doing it for years.

We also know how to lay two sets of prints side by side and find what
changed on the floor we just roughed in. We can check a takeoff against
an estimate and turn a day's worth of notes into a report.

**With AI, we ought to be able to get a first pass in minutes.** Then
we can spend our time on the questions that take an electrician to answer.

That's why I built **Fieldcraft**, a free toolbox for commercial electricians.

## What's in the toolbox?

To me, GitHub is a lot like Home Depot. There's a tool in here for just
about everything. If you were starting on my crew tomorrow and asked me
what to bring, I'd open my bag and show you what I carry.

I want the people who build the job to be able to work through the
engineering behind it. The [skills](skills/README.md) help your AI [trace a circuit through the prints](#try-it-on-your-prints)
and run the [calculators](tools/README.md). We [test the math against worked examples](docs/calculator-sources.md#what-was-compared).
We're responsible for the inputs we give it. If it's been a while since
you worked out [voltage drop](#the-route-got-180-feet-longer-can-we-still-pull-6)
by hand, you can ask your AI to walk you through it line by line.

If you're **running a job**, try asking, “Which rooms on the second floor
[changed in this revision](workflows/drawing-revisions.md)? Show me the old and new sheets side by side.”

If you're **estimating**, you can [compare your takeoff with the estimate](START-HERE.md#check-a-count).
In the example here we counted 24 fixtures and carried 18. At $85 and
half an hour apiece, that's $510 in material and three labor hours
to track down.

And when it's time for **paperwork**, you can talk through the day on your
way out to the truck and have it draft the [daily report](examples/warehouse/daily-report.md)
on your shop's form. I put [a blank one](templates/daily-report.md) in here too.

## How do I get started?

You can try the practice prints without sharing anything from your own
job. You can [set up the calculators](START-HERE.md#running-a-calculator-for-the-first-time) when you're ready to run the math.

On a computer, unzip the download on your desktop and [open the folder](START-HERE.md#set-up-once-on-your-computer)
in Codex or Claude Code. You can start with this.

> Hey, can you read this folder and help me get set up?
> Show me what you can do with one of the practice prints.

If you're on a [phone or iPad](START-HERE.md#from-your-phone-or-ipad)
or your app only takes attachments, try the [practice PDF](examples/print-review/fan-order.pdf)
below in an app like ChatGPT. You don't need an Ohmni account. Your AI app may charge for use.

**[New to GitHub?](START-HERE.md#new-to-github)** Your AI can walk you
through setting up a free account, saving Fieldcraft and getting updates.

## Did we buy that twice?

In this [three-page practice job](examples/print-review/fan-order.pdf),
we've already ordered disconnects for two exhaust fans. Mechanical just
sent back the fan submittal. One of those fans comes with a disconnect.

Here's what I'd ask my AI before the supplier ships.

> Which fan comes with a disconnect? Show me the order line next to the
> selected option. Who do I call before it ships?

<details>
<summary>Check your answer</summary>

**Call purchasing about line 14 for EF-1.** The returned package includes
the disconnect. Line 15 is for EF-2, which excludes it. Confirm the order
status and what the crew needs before anyone changes the order.

[Follow both lines and try the controls question](START-HERE.md#did-the-submittal-change-our-order)

</details>

[Try a real drawing](#which-sweeps-do-we-order-for-h3) ·
[Check a 40 kW load](START-HERE.md#check-the-math)

## Try it on your prints

Here's how I'd start that first pass through the distribution.

With the [folder open in your AI app](START-HERE.md#set-up-once-on-your-computer),
you can attach a print your shop allows it to read and ask out loud or in chat.

> Use Fieldcraft. Start at the service and walk me through what feeds what.
> Count the transformers by tag. Show me what each one feeds and where
> you found it on the drawings. Flag anything you can't trace.
> Let's pick one panel and double-check the loads together.

My next question would be **“What's on circuits 2 and 12 of that panel?
Show me the rows.”** Or pick a piece of equipment you know and work back
to what feeds it. If all you have is one sheet, start there. Your agent
should tell you where the trail ends and which sheet would pick it back up.

## Which sweeps do we order for H3?

The [original one-line, page 244](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/SLBC%2014-380421317-REBID%20New%20Lockhart%20MNT%20Facility/14-21317r-plans.pdf#page=244)
shows a 400 A panel at the equipment shed in Lockhart, Texas.
[Addendum 1, page 3](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf#page=3)
says TxDOT upsized H3 for EV chargers. The revised one-line shows 600 A.
Did the feeder change on both sheets?

[![H3 in Addendum 1. The site plan shows two 2-inch runs. The one-line shows two 3-inch runs. Open the comparison and sheet links.](docs/assets/h3-sweeps.png)](docs/assets/h3-sweeps.pdf)

Check the [site plan, page 45](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf#page=45)
against the [one-line, page 48](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf#page=48).
The wire changes too. The [panel schedule, page 51](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf#page=51)
agrees with the one-line on the conductors and gives no pipe size.

One more catch before you call the supply house. The [spec, page 596](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/SLBC%2014-380421317-REBID%20New%20Lockhart%20MNT%20Facility/14-21317r-specs.pdf#page=596)
calls for PVC underground and double-wrapped rigid galvanized steel elbows
where the runs turn up to the risers. The illustration shows them before
wrapping. **Hold the order.** Get the pipe and wire sizes confirmed and
check the bend radius. [See the evidence and the question to send](examples/print-review/public-bids.md#which-sweeps-do-we-order-for-h3).

**Try it without sharing your job.** Give your agent [the owner's Addendum 1](https://ftp.txdot.gov/plans/Facilities/2023/08%20August/08%20Addenda/14-21317r-addendum1.pdf)
and ask it to work from the drawings before looking at our answer.

> Trace H3 to the equipment shed. Mark the run on a copy of the site plan
> and show me where it splits from H2. What needs an answer before I order?

**Want to see our marks on the actual drawing?** Once you've tried it,
ask **“Put the Fieldcraft H3 marks on a copy of this addendum. Show me
the split and the two pipe sizes.”** The download includes the transparent
marks. The owner's PDF stays separate. Your agent needs PDF markup tools.
[See how it works](examples/print-review/public-bids.md#put-the-marks-on-the-print)
or [open the illustrated comparison](docs/assets/h3-sweeps.pdf).

## What else can I ask?

| When you're looking at | Try asking |
| --- | --- |
| [A folder from the PM](START-HERE.md#sort-the-new-files) | Which files belong on this job? Show me where they'd go before you file anything. |
| [A returned submittal](START-HERE.md#did-the-submittal-change-our-order) | Did they answer the whole question? Show me what changes for our crew. |
| [Turnover](START-HERE.md#check-the-work-across-trades) | Which data drops still need matching test reports? |
| [Mechanical equipment](workflows/job-questions.md#count-equipment-and-open-its-documents) | How many air handlers do we have? Which ones are new? Pull up the spec sheet for the first one. |
| [Gear](workflows/print-checks.md#before-the-gear-quote) | Before I get a quote, which feeders disagree with the panel schedules? Put the two readings next to each other. |
| [An upcoming pour](workflows/before-commitment.md) | What changes where my stub-ups go? Check the other trades and show me what we still need. |
| [A takeoff](START-HERE.md#check-a-count) | Did all 24 of these fixtures make it into the estimate? What would the difference cost us? |
| [A revised set](workflows/drawing-revisions.md) | Which of yesterday's questions did this issue settle? What do I still need to ask? |
| [Someone else's answer](START-HERE.md#check-an-answer) | Work it out from the prints first. Then check their answer against yours. |

## The route got 180 feet longer. Can we still pull #6?

On our [fictional practice job](examples/print-review/README.md#what-the-crew-should-catch), the new plan routes
the air handler feed around the production floor. Keep the same load and
#6 copper and we're **over the job's 3% voltage-drop limit**.

| AHU-2 feed | One-way run | Running voltage drop |
| --- | ---: | ---: |
| [Old plan](examples/print-review/Prints/E-201_rev0_2026-11-04.pdf) | 240 ft | 2.58% |
| [Current plan](examples/print-review/Prints/E-201_rev1_2026-11-18.pdf) | 420 ft | **4.51%** |

If you want to brush up on [the formula](knowledge/calculations/voltage-drop.md),
here's what I'd ask.

> Walk me through the voltage drop on AHU-2. Show me where each number
> came from on the prints. Let me check the inputs, then run both lengths
> and show me how to work it out by hand.

[![Concept illustration of MDP-1 to AHU-2. Dashed gold shows the original run. Solid cyan follows the revised overhead route.](docs/assets/ahu-2-route.jpg)](https://raw.githubusercontent.com/BTCElectrician/ohmni-fieldcraft/main/docs/assets/ahu-2-route.jpg)

Tap the illustration to enlarge it.

[Open the marked practice drawing](examples/print-review/field-brief.pdf#page=2) · [Original graphic](docs/assets/ahu-2-print-review.png)

The same review turned up a reason to hold the exhaust fan order. Electrical
shows **480 V**. Mechanical calls for a **208 V** package. You get the sheet
and note on each side and a question you can take straight to coordination.

[Try the four practice PDFs](examples/print-review/Prints/) ·
[See the numbers and marked answer](examples/print-review/marked-answer.pdf) ·
[Check a real pedestal on two different voltages](examples/print-review/public-bids.md#what-voltage-goes-to-the-food-truck-pedestal)

For a calculation, ask the agent to check your setup and show the inputs
and units alongside the result. Calculators run on your computer with
Python 3.12 or newer and [uv](https://docs.astral.sh/uv/). The first run may need internet access.
A drawing question can start as soon as your app can read the PDF.

## The calculators

[Browse calculators and checks by task](tools/README.md). Ask about a
panel, a pull, a motor, a bend or a load. Tell the agent what you know and
ask it to show you the numbers it used.

- **See a number you can check.** The [40 kW practice job](START-HERE.md#check-the-math)
  gives **208.33 A** at 240 V single phase with a power factor of 0.8.
- **See when to hold.** The [transformer example](examples/calculations/README.md#try-a-transformer-calculation)
  gives a load in kVA but leaves the size open when motor starting matters.

Use the results for practice and review. Qualified technical review is pending.
The arc flash tool gathers inputs only. It cannot give incident energy or select PPE.

## More ways to put it to work

| Ask Ohmni | See an example |
| --- | --- |
| “Walk me through the service study. Which inputs did you have to assume?” | [Bullhead City service, panel and neutral studies](examples/calculations/bullhead-city-service/) |
| “What changes if this transformer has to start a motor?” | [Transformer examples](examples/calculations/) |
| “Compare the new drawing issue with the last one.” | [Revision review](workflows/review-print-set.md) |
| “Keep a punch list while I walk the job.” | [Punch list](examples/warehouse/punch-list.csv) |
| “Here's what we got done today. Draft my report.” | [Daily report](examples/warehouse/daily-report.md) |

Already have a report form or a way of filing prints? Show Ohmni one
example. It can follow that on the spot. If you want to save preferences
for later, it asks before writing [my-shop.md](templates/my-shop.md).

## Before you use it on a job

- **Code.** Ask which code edition applies and which tables the tool used.
  A study can show numbers while the local code check is still open.
  For jobs outside Chicago and DuPage, show
  Ohmni your permit and the code sources if you have them. It can use the
  supplied local record to select a supported edition and flag open local
  checks. See [a fictional local-code example](knowledge/calculations/job-code-profile.md#worked-example-from-commerce-city-colorado).
- **Check it like any tool.** Review the cited drawings and assumptions.
  Check code values against the adopted book, equipment data against the
  manufacturer's documents and job assumptions against the actual work. A result isn't an approval or an inspection.
- **Your files.** Keep the originals where the crew uses them, outside Fieldcraft.
  Check what your AI app can access before you share.
- **Phone or iPad.** [Use your app's voice or file tools](START-HERE.md#from-your-phone-or-ipad)
  if available. A computer running the agent needs to stay awake for remote work.

## Help improve it

What I'd like to see is an electrician open this up, recognize something
they do every day and say, “Here, let me show you how we do it.”

If you've got a better way to track a delivery, check a print or run a
punch list, [here's how to share it](CONTRIBUTING.md). Your AI can help
with the GitHub part. Keep real job information private and include the
source for any technical correction.

## License

Created by Collin Velarde. Code is [Apache-2.0](LICENSE). Workflows,
templates, examples, guidance and documentation are
[CC BY 4.0](licenses/CC-BY-4.0.txt). Your filled-in job records need no
credit. The Ohmni names and artwork in the assets folder are not licensed. See
[LICENSING.md](LICENSING.md) for the exact split.

[![check](https://github.com/BTCElectrician/ohmni-fieldcraft/actions/workflows/check.yml/badge.svg)](https://github.com/BTCElectrician/ohmni-fieldcraft/actions/workflows/check.yml)
[![Code: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-blue.svg)](LICENSE)
[![Content: CC BY 4.0](https://img.shields.io/badge/content-CC%20BY%204.0-lightgrey.svg)](licenses/CC-BY-4.0.txt)
