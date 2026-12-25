# What to tell your IT department about Ohmni Fieldcraft

**In plain English:** Fieldcraft is a free, open-source folder of instructions, field checklists and small electrical calculators. It sits on the foreman's own computer, and it has no server, account, or tracking of its own. The thing IT actually needs to decide about is the AI app the foreman uses with it (ChatGPT/Codex, Claude/Claude Code, or Gemini/Antigravity), because that app sends what it reads, including drawings and emails, to the AI company.

## What gets installed

- **The Fieldcraft folder.** Plain text instructions, templates and Python code. Downloaded once. After the first calculator run, it works with no internet needed.
- **uv**, a free tool from Astral that runs the calculators. It installs to the user's home folder (`~/.local/bin`) with no admin rights needed. Installer: `https://astral.sh/uv/install.sh` (Mac) or `https://astral.sh/uv/install.ps1` (Windows). You can also get it from Homebrew, WinGet, `pip`/`pipx`, or GitHub Releases.
- **Python 3.12 or newer.** If Python isn't already on the computer, uv downloads a copy automatically.
- **About a dozen Python packages**, downloaded from PyPI the first time a calculator runs: pydantic and the packages it depends on, plus the test tools pytest and ruff that come with the folder's developer setup.
- **The AI app** the foreman picks, from that vendor.

## Where job data goes

- **The AI app works on the computer.** Codex, Claude Code and Antigravity read files and run commands on the laptop. How often they ask permission first depends on their settings. That's how they run Fieldcraft's calculators. Each app's admin settings control what it may do.
- **Fieldcraft itself sends nothing.** Its code has no ability to make internet connections, it has no telemetry, and it doesn't store passwords. The web links in it are source citations (for example NFPA or NIST pages). Fieldcraft never opens them on its own.
- **The web spell book is a website.** The [browser version](https://btcelectrician.github.io/ohmni-fieldcraft/site/) runs the spell book cards' calculators from GitHub Pages. The first visit downloads Python (about 6.4 MB) from `cdn.jsdelivr.net`. What the foreman types stays in the browser unless they share a job link.
- **The AI app does send data.** Any drawing, spec, email or photo the foreman asks it to read goes to that AI company to be processed. How long the company keeps it, and whether it can train on it, depends on the account type (see next section).
- **Connections are the AI app's.** If the foreman links work email, Drive, OneDrive, SharePoint, Procore or Fieldwire, that goes through the AI app's own connectors or a signed-in browser, with the vendor's sign-in and admin controls. Fieldcraft has no connectors of its own. See [Open your drawings](connections.md).
- **Job files stay in the shop's own folders** (company Drive, OneDrive or SharePoint, or a local job folder). They never go in the Fieldcraft folder. Fieldcraft works with the shop's existing folders and logins. It writes its worksheets and notes into the job folder and doesn't copy job files anywhere else.

## Which accounts to buy

Personal plans are for individuals. Business plans fall under company terms and come with an admin console.

| Provider | Business plan | Trains on your data by default? | Keeps data | Coding agent included? | Personal plans (Plus/Pro, Pro/Max, personal Google) |
|---|---|---|---|---|---|
| OpenAI | ChatGPT Business or Enterprise | No | Business: admin sets it, deleted chats removed within 30 days. Enterprise: custom retention | Yes, Codex. Admins can control local and cloud use separately | Can train on chats and Codex tasks unless the user turns off "Improve the model for everyone" |
| Anthropic | Claude Team or Enterprise | No | 30 days by default. Enterprise adds custom retention and audit logs | Yes, Claude Code | The user chooses whether training is on. If on, data is kept 5 years; if off, 30 days |
| Google | Workspace with Gemini. Antigravity is on by default for eligible Workspace editions, with a starter quota | No for Workspace data. Antigravity's own terms name only Gemini team plans, so confirm other plans with Google | Gemini app: admin sets it, up to 36 months | Antigravity: yes, but it falls under its own add-on terms | Personal Gemini trains on chats unless Gemini History is off, and some chats are read by human reviewers either way. Personal Antigravity uses your interactions to improve Google's products unless you opt out in its settings |

**Google caution:** Antigravity is *not* covered by Workspace HIPAA agreements, data-region settings, Vault, DLP, admin audit logs or ISO/SOC certifications. Admins can switch it off in the Gemini Admin console.

## What IT should allow

- **Internet addresses for setup:** `astral.sh`, `releases.astral.sh`, `github.com` and the download hosts GitHub redirects to (uv and Python downloads), plus `pypi.org` and `files.pythonhosted.org` (Python packages). Each of these can point to a company mirror instead (`UV_DEFAULT_INDEX`, `UV_PYTHON_INSTALL_MIRROR`, `UV_ASTRAL_MIRROR_URL`).
- **A company proxy:** set `HTTPS_PROXY`. On Mac and Windows, uv already trusts the system's certificates, so a proxy certificate installed there works as is. On Linux, set `UV_SYSTEM_CERTS=true` or point `SSL_CERT_FILE` at the proxy's certificate bundle. Setting `SSL_CERT_FILE` replaces the default certificates rather than adding to them.
- **The AI app's own sign-in, using the work account** (single sign-on where the plan has it).
- **Access to only the job folders the foreman needs.** Read access to a drawing doesn't automatically mean permission to share it.
- **Optional for Claude Code:** `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` turns off all of its non-essential traffic, including usage metrics, error reports, feedback and feature-flag checks. That also makes Remote Control unavailable. To turn off only metrics and error reports, use `DISABLE_TELEMETRY=1` and `DISABLE_ERROR_REPORTING=1`. Claude Code's own network and proxy settings are on its [network configuration page](https://code.claude.com/docs/en/network-config).

## What stays the shop's call

- **Contract restrictions.** Read the contract before any drawings go into an AI app. Hospital, government, data-center, utility and other secure jobs often say where drawings may be stored or sent, and some ban outside cloud services outright. A business AI plan doesn't override that contract.
- **Which jobs, which people, which plan.** For example, you might allow business accounts only and keep everything on restricted jobs out of AI.
- **Final judgment.** Fieldcraft's answers are checked math plus cited sources. They're not engineering approval, and a person still signs off on the work.

---

**Sources (checked 2026-12-18)**

- OpenAI Enterprise privacy: https://openai.com/enterprise-privacy/
- OpenAI, How your data is used to improve model performance: https://help.openai.com/en/articles/5722486-how-your-data-is-used-to-improve-model-performance
- OpenAI, Using Codex with your ChatGPT plan: https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan
- OpenAI Business pricing (features only): https://openai.com/business/pricing/
- Claude Code data usage: https://code.claude.com/docs/en/data-usage
- Claude Code environment variables: https://code.claude.com/docs/en/env-vars
- Claude Code network configuration: https://code.claude.com/docs/en/network-config
- Claude plans (features only): https://claude.com/pricing
- Generative AI in Google Workspace Privacy Hub: https://knowledge.workspace.google.com/admin/generative-ai/generative-ai-in-google-workspace-privacy-hub
- Gemini Apps Privacy Hub: https://support.google.com/gemini/answer/13594961
- Set up Google Antigravity (Workspace): https://knowledge.workspace.google.com/admin/generative-ai/gemini-for-business/set-up-antigravity
- Antigravity FAQ: https://antigravity.google/docs/faq/
- Antigravity terms: https://antigravity.google/terms
- uv installation: https://docs.astral.sh/uv/getting-started/installation/
- uv Python versions: https://docs.astral.sh/uv/concepts/python-versions/
- uv package indexes: https://docs.astral.sh/uv/concepts/indexes/
- uv environment variables: https://docs.astral.sh/uv/reference/environment/
- uv certificates: https://docs.astral.sh/uv/concepts/authentication/certificates/
- Fieldcraft network check: review of the public repository source, same date
