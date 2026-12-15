# How to use Fieldcraft

**Have the folder open already?** [Start with your drawings](#walk-me-through-the-service).
If you're just looking around, [try one real public drawing set](examples/print-review/before-you-order.pdf).

## Set up once on your computer

If you've never used GitHub, copy this into the AI app you're already using.

```text
I'm a commercial electrician. Help me open Ohmni Fieldcraft.
https://github.com/BTCElectrician/ohmni-fieldcraft
Walk me through it one step at a time. Can this app open the folder
and read a PDF? Help me check before we share any job files.
```

1. [Download Fieldcraft free](https://github.com/BTCElectrician/ohmni-fieldcraft/archive/refs/heads/main.zip).
   Unzip it. You don't need a GitHub account to download the public folder.
2. In an app that can work with folders, such as Codex or Claude Code, open
   **ohmni-fieldcraft-main**. Look for **START-HERE.md** inside. If you see
   another folder with the same name, open that one.
3. Ask **“Can you open the Fieldcraft instructions and read the title block
   on one of the practice prints? Show me the sheet number.”** Check the
   answer in the [practice folder](examples/print-review/Prints/).

If the app only sees the name of the ZIP, it hasn't read the drawings.
[Get help with your app](#setup-help-by-app). If it can only read individual
attachments, you can ask about a PDF there. Open the whole folder in a
compatible agent to use the Fieldcraft workflows and calculators.

## Walk me through the service

Attach the electrical PDF or point your agent to your shop's approved job
folder. Keep private drawings outside Fieldcraft. Your AI app controls
what it reads and how it handles your files. If you can't share this job,
use [the public exercise](examples/print-review/before-you-order.pdf).

```text
Use Fieldcraft. Walk me through the service on these prints.
Where's our main distribution? Follow one feed down to a panel.
Show me the sheet and page. Tell me where the drawings disagree.
```

**Check one thing you know.** Open the cited one-line and follow the
equipment tags. Then ask “What's on 2 and 12 of that panel? What's the
breaker size? Is there a note?” Look at the rows together. If you're
missing the one-line, ask what the panel schedule alone can establish.

**Waiting on your prints?** Tell your agent where they are. “My PM
emailed them to me. They're on my iPad. Help me get them open.” A single
attachment is enough to begin. Keep using the crew's Drive, OneDrive,
Procore or Fieldwire setup. [Get help with the next tap](docs/setup/connections.md#help-me-get-the-prints).

**Ready to go further?** Point out any addenda, specifications and
submittals your app can read. Ask “How many air handlers are on this job?
Which ones are new?” Pick one. “Pull up the spec sheet for that one.”
Compare the equipment tag and issue before relying on the answer.

## Check a count

> My takeoff has 24 Type A fixtures in Room 104. The estimate has 18 on
> that line. Same issue. At $85 and half an hour each, what's the difference?

That's six fixtures, $510 in material and three labor hours in this example.
Check whether the six moved to another line or came out of scope. For your
own check, give both counts, the item, area, issue and where each count
came from. Leave out the rates if you only want the quantity.

## Check the math

**Just need a number?** Ask your usual AI app with Fieldcraft open.
The calculators run without an Ohmni account or job upload. Your app may
have its own fees or sign-in.

> I have a 40 kW electrical load at 240 volts, single phase. Power factor
> is 0.8. How many amps is that? Show me the math.

**Checking a panel?** Give the agent the panel sheet and the panel feeding
it. Ask “Do the printed totals match the categories? If the same gap shows
up twice, show me both rows before anyone changes the load.” The calculator
checks the entries your agent supplies. Ask to see the original rows too.

**Before you ask for a gear quote**, give the agent your one-line and
panel schedules. Say “Tell me which breaker or feeder quotes could change.
Show me both rows, check the math and write the questions for my supplier.”
The agent drafts the questions and leaves them with you.

**Before you print circuit labels**, say “Compare the dedicated loads on
this power plan with the panel schedule. Put both rows beside any tag
that changed. Which labels should I hold?” Give your agent the current
sheets. It can also show you a practice swap without opening your job.

**Start with your prints and the next decision your crew has to make.**

> Here are my prints. Put the engineering team on this. What should I
> catch before we rough in or buy anything? Show me the math.

Attach the PDFs or point your app at the job folder. Keep that folder
separate from Fieldcraft. Add the specs, changes and equipment submittals
you have. A drawing set alone is enough to start. Tell Ohmni which floor
or release is coming first if that changes the priority.

Ohmni checks the revisions, traces the feeds, compares the other trades'
schedules and works through the calculations the records support. Confirm
the job facts when asked. It brings back one brief with the sheet and
detail for each finding, the math and the items still open. It will say
what it couldn't read or check. Your app handles the files and any
parallel workers it allows. Review what your shop permits you to share.

**Try it first.** Ask Ohmni to review the four PDFs in the
[practice Prints folder](examples/print-review/Prints/). Ask it to use only the
current printed values for this fictional study and ignore the worked answer.
Ask which order to hold and what changed on the air-handler run.
[Compare your findings](examples/print-review/README.md).

To try a real drawing, open the [Lockhart H3 bid example](examples/print-review/public-bids.md#which-sweeps-do-we-order-for-h3)
and give Ohmni the linked Addendum 1 PDF. Ask, “Trace H3 on the site plan.
Mark the route on the actual sheet and show me where the pipe sizes disagree.”

## Check an answer

Give your agent the question and the original job files it can read
with permission. Keep the proposed answer aside until the first check
is done.

> I need a second opinion. Read the current prints and show me the numbers
> before I give you the other answer. Then check both and explain what
> changes for the crew.

If the draft is already in the conversation, the agent can still check
the sources. Ask it to show what it reopened. Try the
[practice review](examples/print-review/challenge.pdf) and its
[marked answer](examples/print-review/marked-answer.pdf) with no setup.

## Running a calculator for the first time

The first time Ohmni runs a calculator, your app may ask permission to run
a local calculation. Review the request and confirm the job inputs.
The calculators need Python 3.12 or newer and uv. The first run may need
internet access to install the supporting software. Ask your agent to
check the setup with the practice job before you head out to a site.

If a step doesn't work, tell your agent what you see and ask for the next
step in plain language. You shouldn't have to learn commands.

### Setup help by app

- [Claude Code setup notes](docs/setup/claude-code.md)
- [Codex setup notes](docs/setup/codex.md)
- **Antigravity.** Add the Fieldcraft folder to your Antigravity project.
  Antigravity documents the workspace instructions and skill locations
  Fieldcraft uses. A first-time walkthrough passed in Antigravity's
  command-line version on 2026-12-08; the desktop editor is not yet checked.
  If you need help, point the agent at
  [AGENTS.md](AGENTS.md). [Antigravity workspace setup](https://antigravity.google/docs/customization-discovery)

You can start with files on your computer. If your job needs Drive or email,
see the [optional connections guide](docs/setup/connections.md).

## Get help with your shop or job folders

On a first chat, you can tell Ohmni what kind of electrical work you do and
where you usually work. Or give it a task and get right to it. You can come
back to shop setup any time. Ohmni reads your preferences back and asks before
saving them in `my-shop.md`.

For a job that needs a code check, show Ohmni the permit header if you have
it handy. It can look for who issued it and ask for any facts it still needs.
Ask it to save the code sources with that job so you can pick up where you
left off.

For help organizing a job, show Ohmni how you handle one drawing or
report today. It can use those same folders, filenames, logs and forms.
If something needs to move, it shows you the plan and waits for your OK.

## From your phone or iPad

> The prints are in OneDrive under West Wing, Issued, Electrical.
> What feeds panel L2? Show me the sheet.

Your agent can use the file there if it has access. If you can open the
drawing but your agent can't, select that PDF in the chat or ask for help
opening the same folder. You can also reach the computer session from
your phone if your app supports it.

> Our daily reports go in Google Drive. Use Friday’s form and draft
> today’s report from these notes.

Use your app’s microphone, dictation or typing. Fieldcraft doesn’t record
audio. If you have nowhere to keep a job yet, ask for help picking one
place your shop approves.

## Tell it what you need

Say it your own way. These are examples, not scripts you have to memorize.

| You say | Your agent helps you get |
| --- | --- |
| “Here's my job folder. How do I organize this?” | A plan using your existing folders, with only approved changes applied. |
| “I put some stuff in my Drive. Sort it out.” | Each file in the right job and folder, named so you can find it. |
| “I'm walking the second floor. Keep a punch list while I talk.” | A list organized by location, with missing details flagged. |
| “Let's do my daily report. Here's what happened today.” | A report drafted from your account of the work. |
| “I'm taking over this job. Help me figure out where we stand.” | A handoff brief from the notes and documents you provide. |
| “Here's the delivery ticket. Compare it with what we requested.” | A record of what's received, short, or still unclear. |
| “What am I looking at in this photo?” | An explanation tied to what can be read or verified. |
| “What does the spec say about MC cable in the offices?” | The answer, with the spec section, page and revision it came from. |
| “I ran this set through Ohmni Oracle. The export is in the job folder.” | Answers read from the export first, with the sheet each came from, and anything that drives a calculation or an RFI checked on the printed sheet. |
| “New drawings came in. What changed?” | An updated drawing log, old sheets set aside, and what changed in plain words. |

You can attach a photo, drawing, or document when it helps. You don't need to
rewrite information that is already readable in a file. If a label is blurry,
the agent should ask you to confirm it instead of guessing.

## Here's what a conversation can look like

*Illustrative conversation — these are fictional notes, not a live recording.*

**You:** “Start a punch list for the second floor. Room 214 is missing two
receptacle covers. Room 216 has a fixture that isn't working. I don't know why.”

**Agent:** “Two items: two missing receptacle covers in 214, and a fixture not
working in 216, with the cause unknown. Where in 216 is the fixture?”

**You:** “By the door. And correction—the covers are in 212, not 214.”

**Agent:** “Changed the cover location to 212. The fixture is by the door in
216; its cause is still unknown. Who's handling these, or should I leave that open?”

**You:** “Leave it open. Show me the list.”

The agent presents the list for review. You can say “change that,” “add another
item,” or “save this in my job folder.” It handles the document work when it has
file access. If it can't save, it should say so and show you the draft in chat.

## Review it and keep going

Check names, locations, quantities, and anything the agent marked as uncertain.
Correct it out loud just as you would correct a coworker. You don't have to
restart the conversation or manually edit a spreadsheet.

Tell it where to save your job records the first time; it can help you choose
a private folder. After that, ask it to save a new version or pull up an earlier
record. It should confirm what it actually saved. Sending a report or sharing
job files still requires your say-so.

Want an explanation? Say “walk me through that” or “show me where that came
from.” Already understand it? Say “just show me the result.” Learning should
fit the work you're doing.

## Try an electrical calculation

Say:

> “Walk me through Fieldcraft's sample transformer calculation. Ask me the
> questions like we're on a job, run the calculator, and explain the result.”

The transformer tool is currently a **practice and review pilot**. Use its
fictional example while technical review is pending. Your agent should collect
and confirm the numbers, run the tool, and explain what the answer covers and
what still needs to be checked. You shouldn't have to enter a command or prepare a
calculation file. The agent must tell you if it cannot run the calculator.
A capacity result alone does not approve an installation.

You can also say: “Look up Schneider EXN75T3H, show me the manufacturer's
page, and explain the current on each side.” Your agent can walk through the
[transformer example](modules/transformers/README.md), including why a printed
primary amperage does not match the 480 V calculation. Correct any number it
reads wrong, just as you would with a coworker.

You can also try: “The feeder route is 140 feet longer. Show me how the
voltage drop changes.” The agent can compare separate study results once you
confirm the load, route and conductor information. You can ask it to organize
supplied loads or work through part of a cable pull as well. These methods
await technical review and do not by themselves approve a wire or pull.
The calculator carries its own tables from the 2023 and 2017 NEC. Tell it
where the job is, and share the permit and local adoption source if you have
them. Fieldcraft has built-in checks for Chicago and DuPage. For other areas,
it can use the supplied code record to select a supported edition and keep
open local questions visible. The worksheet tells you which edition it used
and why. Every NEC table it carries has been
checked value by value against the printed 2017 and 2023 code books, and every
result names the tables it used and the date each was checked. Makers' figures,
IEEE figures and the calculator's own lines are not from the code book, and a
result that uses one says so at the top. Check the numbers against your own
code book before you rely on them. If your job is under a
different code edition, or you have a value from the maker or the engineer,
tell your agent. It will use that value, show where it came from, and keep the
code edition and any unresolved checks visible in the result.

For a picture, say: “Show me the sample conduit fill and what happens if I
add one wire,” or “Show this rolling offset from another angle.” Your agent
can use the [visual practice problems](examples/visuals/PRACTICE.md), show a
printable sheet, and hide the answer while you work it out. You can look at a
[sample cable picture](examples/visuals/data-cable.svg). These are practice
and review examples. For a real job, the agent must confirm the product,
dimensions, and applicable rule before describing an installation decision.

For more practice, say: “Make 10 new problems like that. Ask me one at a time,
give me a hint if I ask, and check each answer before you show the steps.”
You can ask for a separate answer key if you want to print them.

## Everything gets a date

Every report, photo, note and punch-list item gets the date it happened, and
those files start with their date. Drawings keep their sheet number first, so
the set still sorts by sheet, and they're tracked by revision: your agent
always tells you which sheet and revision it's reading from. Old sheets are
set aside, never thrown away.

## Keep it simple

Start with one task. Talk it through, look at the result, and correct anything
that needs changing. Your agent should guide you through the next step. You
don't need to learn how Fieldcraft is built to use it.
