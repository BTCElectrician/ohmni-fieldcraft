# How to use Fieldcraft

**Open Fieldcraft and tell Ohmni what you're working on.**

Start in your own words, as you would with someone helping you on the job.
You might say “Help me get ready for tomorrow's coordination meeting.” If
another AI or tool would help, Ohmni can help you connect it when your app
supports that connection.

## Set up once on your computer

Real work happens on a computer. Your phone is for quick questions and photos.

1. Open the AI app you use on your computer: Claude Code, Codex, or Google
   Antigravity.
2. Get Fieldcraft onto the computer. On GitHub, choose **Code → Download ZIP**,
   then unzip it somewhere you'll remember.
3. Open the Fieldcraft folder in your app.
4. Tell Ohmni what you need help with. Share a photo, drawing or other file
   if it helps with that task.

The first time Ohmni runs a calculator, your app may ask permission to run
a command that starts with `uv run fieldcraft`. Say yes: it runs the
calculator on your computer and sends nothing anywhere.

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

If you want help organizing a job, show Ohmni the folder you already use.
It can look through the drawings, specs and submittals, suggest where things
should go, and wait for your OK before filing them. It can set old revisions
aside, start a drawing log, and add a short folder guide. It can also help
you set up an inbox or job folders where you choose.

Use your app's microphone or your device's dictation for any of this;
Fieldcraft doesn't record audio itself.

## From your phone

Your phone is the remote control. Take a photo or open a file, tap **Share**,
pick Google Drive (or your company's storage app), and choose your `Inbox`
folder. Do that all day. Later, from the phone or the computer, say:

> “I just put some stuff in my Drive. Sort it out.”

You can also drop a whole folder from your computer. Your agent reads the
files, shows you where they would go, then files them on your OK. Anything it
isn't sure about stays in the inbox with a note. Quick questions work from
the phone too. For longer work,
pick it up on the computer; if your app lets the phone reach a session running
on your computer, leave the computer on.

## Tell it what you need

Say it your own way. These are examples, not scripts you have to memorize.

| You say | Your agent helps you get |
| --- | --- |
| “Here's my job folder. How do I organize this?” | A clear folder plan, everything filed on your OK, and a drawing log. |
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
