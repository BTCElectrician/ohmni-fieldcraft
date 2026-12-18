<img src="docs/assets/blue-hour-guide.jpg" width="540" alt="Ohmni Fieldcraft — Chicago at blue hour">

# How to use Fieldcraft

**Have the folder open already?** [Start with your drawings](#walk-me-through-the-service),
[sort a batch from the PM](#sort-the-new-files) or
[check a purchase against a submittal](#did-the-submittal-change-our-order).
You can also [find a field skill](skills/README.md), [pick a calculator](tools/README.md)
or [try one practice PDF](#try-one-practice-pdf).

**Try two separate checks.** [Read a practice print](#set-up-once-on-your-computer)
to check file access. [Run the 40 kW example](#check-the-math) to check the math
tools. You can do the first without setting up the second.

## Try one practice PDF

**Did we buy that twice?** We ordered disconnects for two roof fans.
Then the fan submittal came back.

[Download the practice PDF](https://raw.githubusercontent.com/BTCElectrician/ohmni-fieldcraft/main/examples/print-review/fan-order.pdf) · 3 pages · Fictional job

Attach the PDF in ChatGPT or another app that reads PDFs and ask:

> Which disconnect might we be buying twice? Show me both fan models,
> the order line and the pages.

[Check your answer](#did-the-submittal-change-our-order).
Already have the ZIP? The [same PDF is in your folder](examples/print-review/fan-order.pdf).

## Set up once on your computer

**Already downloaded it?** Unzip it on your desktop. In an app that can
open folders, like Codex or Claude Code, open **ohmni-fieldcraft-main**.
Choose the folder with **START-HERE.md** right inside. If you see another
folder with the same name, open that one.

Ask **“Hey, can you read this folder and help me get set up?”** Your AI
should open a [practice print](examples/print-review/Prints/) and show you
the title, sheet number and page. Check the title block yourself. You can
also jump straight to [your own question](#walk-me-through-the-service).

**Only have the link?** Copy this into your AI app.

> Help me open Ohmni Fieldcraft on my computer.
> https://github.com/BTCElectrician/ohmni-fieldcraft
> Read AGENTS.md if you can. Help me try one practice print.
> If you can't open the folder, walk me through it one step at a time.

[Download Fieldcraft free](https://github.com/BTCElectrician/ohmni-fieldcraft/archive/refs/heads/main.zip).
You can use the folder without a GitHub account. [Get help with your app](#setup-help-by-app).

## Walk me through the service

Attach the electrical PDF or point your agent to your shop's approved job
folder. Keep private drawings outside Fieldcraft. Your AI app controls
what it reads and how it handles your files. If you can't share this job,
use [the public exercise](examples/print-review/before-you-order.pdf).

> Use Fieldcraft. Walk me through the service on these prints.
> Where's our main distribution? Follow one feed down to a panel.
> Show me the sheet and page. Tell me where the drawings disagree.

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

## Sort the new files

Give your agent access to just the files your shop allows it to read.
Show it one example of how the crew files a document. If you just need an
answer, ask right there. You can leave everything where it is.

> I just took over this job. Read what the PM sent, including the attachments.
> What belongs here? What's new, what's a duplicate and what can't you place?
> Show me the old and new paths before you touch anything.

Check the job, dates and destinations. Approve the specific copies or moves
you want. Ask for a list of what actually landed and what stayed behind.
If the app can only read, use its list to file the documents yourself.
Ask it to use your existing folders and logs. If you're starting from
scratch, [set up only what you need](#get-help-with-your-shop-or-job-folders).

## Did the submittal change our order?

Try this with the [three-page fictional West Annex job](examples/print-review/fan-order.pdf).
Or use your released order, returned equipment package and written answers
from the job. Open them in your app and try this question.

> Did we buy any disconnects that already come on the fans? Check the
> options they actually selected. Show me the order line and the note side
> by side. Who do I need to call before they ship?

<details>
<summary>Check the West Annex answer</summary>

**Check EF-1 with purchasing before shipment.** Review note 3 calls for
coordination with the equipment supplier. Confirm whether the crew needs
the extra disconnect before anyone changes the order.

| Released order, page 1 | Returned submittal, page 2 | What it means |
| --- | --- | --- |
| PO-184 line 14, EF-1 | M-08 Rev 2 includes a factory disconnect | Possible duplicate purchase |
| PO-184 line 15, EF-2 | M-08 Rev 2 excludes it | No duplicate shown for EF-2 |

Both models offer that option. Only one has it selected. The order shows
a planned ship date, so check with purchasing for actual shipment status.

**Ask again** — “They closed RFI-27. Who's wiring the controls?”

Page 3 settles disconnect supply. It leaves control wiring for a separate
answer. Ask for that response before assigning the work.

</details>

On your own job, ask “Where did we leave this last week? What did the new
package change about what we ordered, laid out or already installed?”
Point the agent to the crew's record of the last decision. Ask it to show
the exact line behind each change. If the order is missing, it can still
show what comes with the equipment. It can't tell you what you bought.

## Check the work across trades

| Job | Try asking |
| --- | --- |
| Mechanical | Does the sequence call for heat that's missing from the equipment and panel schedules? |
| Generator and switchgear | Which accessories in the released package are also on our separate order? |
| Elevator | Compare the returned shop drawings with our layout and last written answer. Which floors changed? |
| Lighting | Does our fixture order include the drivers and dimming option they approved? |
| Service | Where does the utility's work stop? Show me what that leaves for our crew. |
| Hospital | Did any room numbers change after we sent the panel directories to prefab? Show the old and new rooms. |
| Industrial | Which terminals come prewired on the revised skid? What's left for our crew? |
| Controls | Who provides power to the controllers and who lands the signals? Show me the scope row. |
| Low voltage | Match test reports to the room, rack and port list. Show me missing drops and retests separately. |
| Fire alarm | Did the door hardware response settle who provides the interface and who makes the connection? |
| Residential | Did the owner's appliance change make it into the plan and our order for this unit? |
| Turnover | Compare the closeout list with what's in the folder. Which reports are missing, and which still need acceptance? |

To see a worked drawing conflict, open the [Lockhart H3 comparison](examples/print-review/public-bids.md#which-sweeps-do-we-order-for-h3):
the site plan and the one-line disagree on pipe size. For practice on your
own, try the [fictional rough-in and controls check](examples/print-review/coordination.md).
That one has no answer key. On your job, ask “Put those findings in an unsent draft for my PM. Keep the
links beside each item and say what came from me.”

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
> is 0.8. Run Fieldcraft's 40 kW practice load from the file
> [electrical-power.json](examples/calculations/electrical-power.json). How many amps is that?
> Show me the saved worksheet and the inputs you used.

Look for **50 kVA and 208.33 A** on the sheet. Compare the inputs with
[the practice load](examples/calculations/electrical-power.json). A number
in chat alone doesn't tell you the tool ran. If your app can't show the
result, [check the setup](#running-a-calculator-for-the-first-time).

Then ask why the [motor-starting example](examples/calculations/README.md#try-a-transformer-calculation)
can give a load without choosing a transformer size.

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

## New to GitHub?

GitHub is a place to find tools and save the ones you like. You can keep
using the folder you downloaded. If you want to learn GitHub, ask your AI
to walk you through these steps one at a time.

1. [Create a free account](https://github.com/signup) and verify your email
   yourself. Keep passwords and verification codes out of chat.
2. On the [Fieldcraft page](https://github.com/BTCElectrician/ohmni-fieldcraft),
   click **Star** if you want to save it under **Your stars**. This is
   a bookmark. It doesn't put files on your computer.
3. Want a copy you can update? In [GitHub Desktop](https://desktop.github.com/),
   choose **File → Clone Repository → URL**, paste the Fieldcraft page
   address and choose a new, empty folder. Click **Clone** and open that
   folder in your AI app. Keep drawings and job notes outside it.

Later, use **Fetch origin** to check for updates and **Pull origin** to
[bring them down](https://docs.github.com/en/desktop/working-with-your-remote-repository-on-github-or-github-enterprise/syncing-your-branch-in-github-desktop).
If you edited the kit or see a conflict, stop and ask for help keeping your changes.

## Setup help by app

- [Claude Code setup notes](docs/setup/claude-code.md)
- [Codex setup notes](docs/setup/codex.md)
- **Setting this up at a company?** Hand your IT department [this one-page summary](docs/setup/for-your-it-department.md). It covers what gets installed, where job data goes and which AI accounts to buy.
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

Tell the agent where the job is and share the permit and adoption record
if you have them. Ask which edition the worksheet used and what local checks
are still open. The engine has 2017 and 2023 NEC tables. Some checks instead
need values from you. A comparison under a different edition does not settle
your job's requirements.

Match the code references to your adopted book, product limits to the
maker's documents and assumptions to the actual job. Ask which values
came from you, which came from a table and which are still missing.
Checking a table against a printed book is separate from technical review
of the method or approval of the installation.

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
