# insim-cli

> **Give your AI agent a phone. Your real phone.**

[![PyPI version](https://img.shields.io/pypi/v/insim-cli.svg)](https://pypi.org/project/insim-cli/)
[![Python 3.10+](https://img.shields.io/pypi/pyversions/insim-cli.svg)](https://pypi.org/project/insim-cli/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Tests](https://github.com/ReachTechnologies/insim-cli/actions/workflows/publish.yml/badge.svg)](https://github.com/ReachTechnologies/insim-cli/actions)

## The problem

Your AI agent can search the web, write code, send emails — but it can't make a real phone call or send an SMS from a real mobile number.

Meanwhile, your mobile phone is your most powerful sales tool — but everything that happens on it stays trapped in your pocket.

## The solution

```bash
pip install insim-cli
```

Now your terminal, your scripts, and your AI agents can send SMS, manage contacts, run campaigns, qualify calls, and track engagement. All from your real mobile number, using your existing phone plan.

## Quickstart

### 1. Install

```bash
pip install insim-cli
```

### 2. Login

```bash
insim login your@email.com
```

The access key is prompted without being displayed. Your access key is in your [inSIM account settings](https://www.insim.app), under API.

### 3. Send your first SMS

```bash
insim sms send "+33600000000" "Hello from the command line!"
```

That's it. You're ready.

## What you can do

| Domain | Commands | What it does |
|--------|----------|-------------|
| **Contacts** | `list`, `add`, `import`, `search`, `find-phone`, `detail`, `delete`, `tags-add`, `tags-remove`, `switch-pro`, `custom-fields` | Full CRM from the terminal |
| **SMS** | `list`, `detail`, `conversation`, `send`, `send-batch`, `delivery-status` | Send, schedule, receive, and track SMS |
| **Calls** | `list`, `qualify`, `clictocall` | Call log, qualification, click-to-call |
| **Campaigns** | `list`, `create`, `detail`, `start`, `cancel`, `stats` | Mass SMS campaigns and their results (delivery, clicks, replies) |
| **Call campaigns** | `list`, `create`, `detail`, `update`, `delete`, `stats` | Call through a contact list and track who was called, called back or texted |
| **Lists** | `list`, `create`, `detail`, `update`, `delete`, `add-contacts`, `remove-contacts`, `add-all` | Contact list management |
| **Templates** | `list`, `create`, `update`, `delete`, `send` | Reusable message templates |
| **Qualifications** | `list`, `options`, `options-create`, `options-update`, `options-delete`, `stats` | Call qualification system |
| **Stats** | `overview`, `clicks` | Analytics and link tracking |
| **Account** | `info`, `webhooks-get`, `webhooks-set` | Account info and webhook configuration |
| (top level) | `login`, `logout`, `whoami` | Session |

> Put `--json` before the command (`insim --json contacts list`) for machine-readable output; errors are then JSON too.
> AI agents should always use `--json`.
> Confirmation policy: destructive commands (`delete`, `cancel`, `campaigns start`) and bulk sends (`sms send-batch`,
> `templates send`) ask for confirmation, and need `--confirm` (or `--yes`) when not run from a terminal.
> Single sends (`sms send`, `calls clictocall`) run immediately.
> Paginated lists return a `cursor`: pass it back with `--cursor` to get the next page.

## Examples

### Send an SMS

```bash
insim sms send "+33600000000" "Meeting confirmed for tomorrow at 2pm"
```

### Add or import contacts

```bash
insim contacts add "+33600000000" --firstname Marie --lastname Dupont
insim contacts import contacts.csv   # header: phone_number (or phone), firstname, lastname, email, address, company
```

### Find a contact and read the conversation

```bash
insim contacts search "Marie Dupont"
insim sms conversation "+33612345678" --limit 20
```

### Create and launch a campaign

```bash
# Create a list and add all contacts
insim lists create "Spring Campaign"
insim lists add-all "LIST_ID"

# Create and launch the campaign
insim campaigns create --name "Spring 2026" --message "20% off this week! [link]" --url "https://example.com/promo" --list "LIST_ID"
insim campaigns start "CAMPAIGN_ID" --confirm

# Then follow up: who clicked but did not reply?
insim campaigns stats "CAMPAIGN_ID" --filter clicked_no_reply
```

### Run a call campaign on a list

```bash
insim call-campaigns create --name "Call back December leads" --list "LIST_ID" --min-duration 30
insim call-campaigns detail "CALL_CAMPAIGN_ID"   # per member: called, called back, SMS sent/received (premium plan)
insim call-campaigns stats "CALL_CAMPAIGN_ID"
```

### Check your stats

```bash
insim stats overview --from "2026-01-01" --to "2026-04-14"
```

More examples in the [`examples/`](./examples) directory.

## AI Agent Integration

insim-cli is built for AI agents. Any LLM that can run shell commands can use it.

```bash
# JSON output for reliable parsing
insim --json contacts search "john"
insim --json sms list --limit 5
insim --json account info

# Environment variables (no interactive login needed)
export INSIM_LOGIN="user@email.com"
export INSIM_ACCESS_KEY="your_access_key"
```

### Compatible with

**IDE & code agents:** Claude Code, Cursor, Windsurf, VS Code + Copilot, Cline, Kiro (AWS), Codex CLI (OpenAI), Augment Code, OpenClaw

**AI agents:** ChatGPT, Claude Desktop, Devin, Manus AI, Mistral Le Chat

**Frameworks:** LangChain, LangGraph, CrewAI, AutoGen, Pydantic AI, Vercel AI SDK, Mastra

**Automation:** n8n, Zapier, Make, Activepieces, Pipedream

> **One CLI. 20+ compatible AI clients.** Any agent that can run shell commands can send SMS from a real phone.

## Authentication

### Interactive login

```bash
insim login your@email.com
```

The access key is prompted without being displayed. Credentials are saved to `~/.insim/credentials.json`
(readable by you only). `--key KEY` also works but is discouraged: it leaves the key in your shell history.
For scripts and agents, use the environment variables below.

### Server URL and certificates

`INSIM_BASE_URL` overrides the server (default `https://www.insim.app`). TLS certificates are always verified; for a
dev server with a self-signed certificate, point `REQUESTS_CA_BUNDLE` at its CA file.

### Environment variables (recommended for AI agents)

```bash
export INSIM_LOGIN="your@email.com"
export INSIM_ACCESS_KEY="your_access_key"
```

### Check your session

```bash
insim whoami
```

## Interactive REPL

Run `insim` without arguments to start the interactive mode:

```bash
$ insim
insim> contacts search "mourad"
insim> sms send "+33600000000" "Hello!"
insim> exit
```

## Study Cases

| Sector | Use Case | Description |
|--------|----------|-------------|
| Real estate | [Open house SMS follow-up](./docs/use-cases/real-estate-open-house.md) | Import visitors, send tracked campaign, prioritize hot prospects |
| Insurance | [Quote follow-up](./docs/use-cases/insurance-broker-quote.md) | SMS follow-up after sending quotes with click tracking |
| Automotive | [Test drive follow-up](./docs/use-cases/car-dealership-test-drive.md) | Post-test-drive satisfaction survey + second visit booking |
| Travel | [Booking reminders](./docs/use-cases/travel-agent-reminders.md) | Automated departure reminders (7 days + 1 day before) |
| Recruitment | [Campus outreach](./docs/use-cases/recruitment-campus-outreach.md) | Mass SMS to event contacts with application link |
| Finance | [Invoice follow-up](./docs/use-cases/collections-invoice-followup.md) | Graduated payment reminders with tracked payment links |

> See also: [insim-mcp study cases](https://github.com/ReachTechnologies/insim-mcp#study-cases) (AI agents) and [n8n-nodes-insim study cases](https://github.com/ReachTechnologies/n8n-nodes-insim#study-cases) (no-code workflows).

## Installation from source

```bash
git clone https://github.com/ReachTechnologies/insim-cli.git
cd insim-cli
pip install -e ".[dev]"
```

## Requirements

- Python 3.10+
- An inSIM account with API access
- The [inSIM Android app](https://play.google.com/store/apps/details?id=com.wstechnologies.ardarysolo) installed on your phone

## Changelog

### 1.1.0

- **New commands:** `contacts add` and `contacts import` (CSV, reports saved and rejected numbers),
  `sms send-batch`, `sms delivery-status` documented, `account webhooks-get`, `campaigns stats` (delivery, clicks,
  replies per recipient, 8 filters), and the `call-campaigns` group (`list`, `create`, `detail`, `update`, `delete`,
  `stats`).
- **New options:** `--cursor` on every paginated list; `sms send --at/--priority/--id-sms-api`;
  `campaigns create --url`; several recipients for `templates send`; date, status and qualification filters on
  `sms list`, `calls list` and `qualifications list`.
- **Confirmation:** `delete`, `cancel`, `campaigns start`, `sms send-batch` and `templates send` ask first, and need
  `--confirm` (or `--yes`) without a terminal instead of waiting on stdin. Single sends stay immediate.
- **Security:** TLS certificates are verified; an `http://` base URL is refused (except localhost); the access key
  prompt is hidden and the credentials file is owner-only; `INSIM_BASE_URL` wins over the saved URL.
- **Behaviour changes:** `account webhooks-set` and `lists update` only change the options given (`""` clears one);
  errors are JSON with `--json`; tables show IDs and the real API fields; `--version` matches the package.
- **API notes:** `contacts add` updates an existing number without clearing omitted fields (use `+33…` numbers);
  `call-campaigns detail` shows call/SMS flags as `premium` without the campaign stats licence.
- **Tests** run offline against a mocked API.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for development setup and guidelines.

## License

Apache 2.0 — see [LICENSE](./LICENSE).

---

Built by [Reach Technologies](https://www.insim.app) — the company behind inSIM.
