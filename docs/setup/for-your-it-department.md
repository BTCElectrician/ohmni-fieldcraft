# What to tell your IT department about Ohmni Fieldcraft

**In plain English:** Fieldcraft is a free, open-source folder of instructions, field checklists and small electrical calculators. It sits on the foreman's own computer, and it has no server, account, or tracking of its own. The thing IT actually needs to decide about is the AI app the foreman uses with it (ChatGPT/Codex, Claude/Claude Code, or Gemini/Antigravity), because that app sends what it reads, including drawings and emails, to the AI company.

## What gets installed

- **The Fieldcraft folder.** Plain text instructions, templates and Python code. Downloaded once, then it runs on the computer with no internet needed.
- **uv**, a free tool from Astral that runs the calculators. It installs to the user's home folder (`~/.local/bin`) with no admin rights needed. Installer: `https://astral.sh/uv/install.sh` (Mac) or `https://astral.sh/uv/install.ps1` (Windows). You can also get it from Homebrew, WinGet, `pip`/`pipx`, or GitHub Releases.
- **Python 3.12 or newer.** If Python isn't already on the computer, uv downloads a copy automatically.
- **One small Python library** (pydantic and the packages it depends on), downloaded from PyPI the first time the calculators run.
- **The AI app** the foreman picks, from that vendor.

## Where job data goes

- **Fieldcraft itself sends nothing.** Its code has no ability to make internet connections, it has no telemetry, and it doesn't store passwords. The web links in it are source citations (for example NFPA or NIST pages). Fieldcraft never opens them on its own.
- **The AI app does send data.** Any drawing, spec, email or photo the foreman asks it to read goes to that AI company to be processed. How long the company keeps it, and whether it can train on it, depends on the account type (see next section).
- **Job files stay in the shop's own folders** (company Drive, OneDrive or SharePoint, or a local job folder). They never go in the Fieldcraft folder. Fieldcraft works with the shop's existing folders and logins. It doesn't make copies.

## Which accounts to buy

Personal plans are for individuals. Business plans fall under company terms and come with an admin console.

| Provider | Business plan | Trains on your data by default? | Keeps data | Coding agent included? | Personal plans (Plus/Pro, Pro/Max, personal Google) |
|---|---|---|---|---|---|
| OpenAI | ChatGPT Business or Enterprise | No | Business: admin sets it, deleted chats removed within 30 days. Enterprise: custom retention | Yes, Codex. Admins can control local and cloud use separately | Can train on chats and Codex tasks unless the user turns off "Improve the model for everyone" |
| Anthropic | Claude Team or Enterprise | No | 30 days by default. Enterprise adds custom retention and audit logs | Yes, Claude Code | The user chooses whether training is on. If on, data is kept 5 years; if off, 30 days |
| Google | Workspace with Gemini; Antigravity through a Gemini Team plan or Workspace pay-as-you-go | No | Gemini app: admin sets it, up to 36 months | Antigravity: yes, but it falls under its own add-on terms | Personal Gemini can train on chats, and humans review some of them, unless the user turns off the setting |

**Google caution:** Antigravity is *not* covered by Workspace HIPAA agreements, data-region settings, Vault, DLP, admin audit logs or ISO/SOC certifications. Admins can switch it off in the Gemini Admin console.

## What IT should allow

- **Internet addresses for setup:** `astral.sh`, `releases.astral.sh` and `github.com` (uv and Python downloads), plus `pypi.org` and `files.pythonhosted.org` (Python packages). Each of these can point to a company mirror instead (`UV_DEFAULT_INDEX`, `UV_PYTHON_INSTALL_MIRROR`, `UV_ASTRAL_MIRROR_URL`). For a company proxy, use `HTTPS_PROXY` and `SSL_CERT_FILE`.
- **The AI app's own sign-in, using the work account** (single sign-on where the plan has it).
- **Access to only the job folders the foreman needs.** Read access to a drawing doesn't automatically mean permission to share it.
- **Optional for Claude Code:** setting `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` turns off its usage metrics, error reports and feedback prompts.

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
- Claude plans (features only): https://claude.com/pricing
- Generative AI in Google Workspace Privacy Hub: https://knowledge.workspace.google.com/admin/generative-ai/generative-ai-in-google-workspace-privacy-hub
- Gemini Apps Privacy Hub: https://support.google.com/gemini/answer/13594961
- Set up Google Antigravity (Workspace): https://knowledge.workspace.google.com/admin/generative-ai/gemini-for-business/set-up-antigravity
- Antigravity FAQ: https://antigravity.google/docs/faq/
- uv installation: https://docs.astral.sh/uv/getting-started/installation/
- uv Python versions: https://docs.astral.sh/uv/concepts/python-versions/
- uv package indexes: https://docs.astral.sh/uv/concepts/indexes/
- uv environment variables: https://docs.astral.sh/uv/reference/environment/
- Fieldcraft network check: review of the public repository source, same date
