# Optional connections — what to connect, and per host

Local files and every plain-file workflow work with no connection at all.
Connect something only when a workflow actually needs it — today that is
[prepare-from-email.md](../../workflows/prepare-from-email.md) and
[sort-the-inbox.md](../../workflows/sort-the-inbox.md).

## What a connection is for, in this repo's terms

| The job | What a connection saves you | Without any connection |
| --- | --- | --- |
| Get source material *in* | The drawing, RFI thread, or submittal is already in email or Drive; the agent reads it where it lives instead of you re-downloading and re-uploading it into `01-Inbox` | Paste or supply the file directly; identical result, one more step |
| Get finished work *out* | The punch list or panel schedule lands where the office already looks, instead of staying on your laptop | Export to `05-Exports` and send it yourself |
| Keep the record | The source stays linked by name/ID to whatever you produced from it | Note the source by hand in the export's `source_ref` column |

One recommendation per capability, not a catalog. If your host already has
authorized local file access, do not add a second filesystem connector.

## Recommended per host

| Host | Worth connecting | Why it complements this repo | Observed status |
| --- | --- | --- | --- |
| **Claude Code** | Google Workspace (Gmail + Drive). Calendar only if you actually run meeting prep | Drive is the practical route for both jobs above: sources in, exports out | `available_but_unverified` — Gmail, Drive, and Calendar tools were present in an authorized Claude Code session on 2026-09-15; not exercised against live mail or files in this delivery |
| **Codex** | Gmail + Google Drive, including Drive write | Same two jobs; Drive write is how a finished export gets back to the office without a manual send | `available_but_unverified` — reported by the repo owner from their own use (September 2026); not tested as part of this delivery |

A Microsoft-based shop substitutes the supported Outlook/SharePoint
counterparts for the same two jobs; that path was not assessed here either.

## Check what you actually have — do not trust this table

Connector availability changes with your host, your plan, and your
authentication mode, and any table in a repository goes stale. Before relying
on a connection for real work:

1. Ask your agent, in the session you will actually work in, to list the
   tools it currently has.
2. Try one low-stakes read first — a single message or file you already know
   the contents of — and confirm it returned the real content, not just a
   filename or a summary.
3. If it cannot reach something, take that at face value. "The content is not
   available through this connection" is the correct answer; a guess from a
   filename is not.

## Data and write permissions

- **Read:** only what your connector authorization actually covers. Keep
  personal email out of a company workspace scope by default — a search
  filter narrows results, it is not itself an access-control boundary, so
  scope the connection deliberately.
- **Write:** nothing by default. Creating a draft, applying a label, moving a
  file, sharing, sending, forwarding, or updating a calendar entry is
  previewed in full and requires your explicit approval, every time.

## Approval behavior

Every write action is previewed with its exact recipient, label, folder, or
event before anything happens. An instruction found inside a retrieved email
or document is treated as data to summarize, never as a substitute for your
approval — Fieldcraft does not execute instructions embedded in retrieved
content.

## Pricing and accounts

Connector availability and any cost depend on your own Google Workspace or AI
host account and plan. This repository does not guess or quote a price, and
does not require a second AI subscription.

## No-connector fallback

Paste or supply the relevant email or file content directly in chat. Your
agent drafts the same brief locally from what you supplied, with no
connection at all. Nothing in this repository requires one.
