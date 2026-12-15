# Open your drawings

## Help me get the prints

> My PM sent the prints. Help me open them here. Give me one step at a time.

Try that in the AI app your shop allows, whether you use Claude Code,
ChatGPT, Codex or Gemini. Tell it what you see. If you already have a
readable PDF in the chat, go straight to the question. You can use the
free [drawing workflow](../../workflows/receive-prints.md) without a cloud account.

| Where are they? | First move |
| --- | --- |
| In an email | Select the PDF attachment. If your agent can read work email and you want help finding it, give it the job and sender. |
| In Mail on my iPad | Hold the attachment and choose **Save to Files**. If it is already in Files, choose that PDF when attaching it in your approved app. [Apple's instructions](https://support.apple.com/guide/ipad/download-email-attachments-ipad09ffdc70/27/ipados/27) |
| In Procore | Open the right project's **Drawings** list. Select the sheets and use **Download** if permitted. Check whether you need the original or published markups. [Procore’s guide](https://v2.support.procore.com/product-manuals/drawings-project/tutorials/download-drawings) |
| In Fieldwire | On the web, open the plan and look for **Actions** and **Export as PDF**. Keep the whole sheet when the title block matters. [Fieldwire’s guide](https://help.fieldwire.com/hc/en-us/articles/204043144-How-to-Export-and-Print-Plans-as-PDFs-and-View-Markups) |
| Already in the company folder | Point your agent at the selected file. Ask it to read the job and issue off the sheet before you go further. |

Can't get in? Have your agent draft a request for the missing PDF. Nobody
needs your password in chat. Leave the original in place.

## Find it from the truck tomorrow

Try opening the same file on the other device first. If that works, you're
done. If it only shows a filename, ask your agent to check access to that
same file. No need to upload the drawing again or switch apps.

If your PM sent a new file and you want to save it, use the crew’s usual
destination. Check who can open it. If you have no agreed place yet, ask
which work location the shop approves. Use the instructions below only
when you actually need to put a new file there.

- [Google Drive on iPad](https://support.google.com/drive/answer/2424368?co=GENIE.Platform%3DiOS&hl=en-GB) — Use **Add**, choose **File upload**, then confirm the work folder.
- [OneDrive on iPad](https://support.microsoft.com/en-us/onedrive/manually-upload-files-or-photos-to-onedrive-in-ios) — Open the work folder, tap **Add** and choose the file upload option.

Then try this on the other device. “Open the one-line for North Shop.
Read back the sheet number and issue date.” Check them against the original.
Seeing a filename alone doesn't mean the agent can read the print.
You can always use an approved local copy instead.

## When to connect an account

Use a connection when it saves you work. For example, [prepare from email](../../workflows/prepare-from-email.md)
or [sort the inbox](../../workflows/sort-the-inbox.md).

Use the work system you already have. For Google shops, start with
the approved Drive folder. For Microsoft shops, try the team's OneDrive
or SharePoint location. If email is easier, let your agent read only the
work message you choose. You can always select the file yourself.
If the app can already open the file, skip the connector.

## If your app needs access to the existing folder

> Can you help me use my work OneDrive or Google Drive with this chat?
> Start with the folder for this job. Tell me what you can actually open.

Have your agent check what's available in your app. If it offers a
connection, sign in yourself with the approved work account and check the
access it requests. If the app wants more than your shop permits, cancel
and use the file picker instead. A computer agent may already have access
to your synced work folder. It can use that with your permission.

## Check access in this chat

The same app can have different tools, plans and work permissions on
different devices.

1. Say “Can you open this file here?” Give the agent one approved PDF or
   point it at the confirmed job folder.
2. Ask for the actual printed title, number and issue. Check those on
   your copy. If it sees only a filename, select the PDF directly.
3. For “save it in our job folder,” preview the folder and files first.
   Permission to read a drawing doesn't include permission to share it.
   Confirm the destination copy opens before relying on it.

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
