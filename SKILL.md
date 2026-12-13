---
name: insim-cli
description: >-
  CLI to control real mobile phones — send SMS, make calls, qualify leads,
  manage contacts and campaigns from the terminal. Built for AI agents and humans.
---

# insim-cli

Give your AI agent a phone. Your real phone.

## Installation

```bash
pip install insim-cli
```

## Authentication

```bash
# Interactive login (the access key is prompted, hidden)
insim login user@email.com

# Or environment variables (preferred for AI agents)
export INSIM_LOGIN="user@email.com"
export INSIM_ACCESS_KEY="your_access_key"
```

## Commands

### Contacts
| Command | Description |
|---------|-------------|
| `insim contacts list` | List contacts (--search, --limit, --cursor, --sort, --order) |
| `insim contacts add PHONE --firstname F --lastname L` | Create or update a contact by phone (--email, --address, --company; omitted options are kept, "" clears) |
| `insim contacts import FILE.csv` | Import contacts from CSV (header: phone_number or phone, firstname, lastname, email, address, company). Prints saved/rejected; exits 1 if any row is rejected (invalid number) |
| `insim contacts search NAME` | Smart search by name |
| `insim contacts find-phone PHONE` | Find contact by phone number |
| `insim contacts detail ID` | Full contact details |
| `insim contacts delete ID --confirm` | Delete a contact |
| `insim contacts tags-add ID tag1 tag2` | Add tags |
| `insim contacts tags-remove ID tag1` | Remove tags |
| `insim contacts custom-fields` | List custom fields |
| `insim contacts switch-pro ID --pro` (or `--perso`) | Share or privatize contact |

### SMS
| Command | Description |
|---------|-------------|
| `insim sms list` | List SMS (--direction, --phone, --from, --to, --status, --limit, --cursor) |
| `insim sms detail ID` | Full SMS details |
| `insim sms conversation PHONE` | Conversation thread (--limit, --cursor) |
| `insim sms send PHONE "message"` | Send an SMS (--url, --at "YYYY-MM-DD HH:MM", --priority, --id-sms-api) |
| `insim sms send-batch FILE.json --confirm` | Send several SMS in one call (JSON array of messages) |
| `insim sms delivery-status ID [ID...]` | Delivery status of sent SMS |

### Calls
| Command | Description |
|---------|-------------|
| `insim calls list` | Call log (--type, --phone, --qualified/--unqualified, --from, --to, --limit, --cursor) |
| `insim calls qualify ID --option OPT_ID` | Qualify a call |
| `insim calls clictocall PHONE` | Initiate a call |

### Qualifications
| Command | Description |
|---------|-------------|
| `insim qualifications list` | List qualified calls (--phone, --option, --from, --to, --limit, --cursor) |
| `insim qualifications options` | List categories |
| `insim qualifications options-create LABEL` | Create category |
| `insim qualifications options-update ID LABEL` | Rename category |
| `insim qualifications options-delete ID --confirm` | Delete category |
| `insim qualifications stats` | Statistics |

### Campaigns
| Command | Description |
|---------|-------------|
| `insim campaigns list` | List campaigns (--limit, --cursor) |
| `insim campaigns create --name X --message Y --list ID` | Create campaign (--url, --contacts, --phones, --priority) |
| `insim campaigns detail ID` | Campaign details |
| `insim campaigns start ID --confirm` | Launch campaign |
| `insim campaigns cancel ID --confirm` | Cancel campaign |
| `insim campaigns stats ID` | Results: delivery, clicks, replies, per recipient (--filter all/delivered/not_delivered/clicked/no_click/replied/no_reply/clicked_no_reply, --limit, --cursor) |

### Call campaigns
| Command | Description |
|---------|-------------|
| `insim call-campaigns list` | List call campaigns (--limit, --cursor) |
| `insim call-campaigns create --name X --list LIST_ID` | Create one on a contact list (--desc, --min-duration SECONDS) |
| `insim call-campaigns detail ID` | Members with called / called back / SMS sent / SMS received (--limit, --cursor); flags are null ("premium") without a premium plan |
| `insim call-campaigns update ID --name X` | Change name, --desc, --list, --min-duration (only the options given change) |
| `insim call-campaigns delete ID --confirm` | Delete a call campaign |
| `insim call-campaigns stats ID` | Counts and rates over all members |

### Lists
| Command | Description |
|---------|-------------|
| `insim lists list` | List all contact lists |
| `insim lists create NAME` | Create a list |
| `insim lists detail ID` | List details (--limit, --cursor) |
| `insim lists update ID --name X --desc Y` | Rename or describe a list (only given fields change) |
| `insim lists add-contacts ID C1 C2` | Add contacts |
| `insim lists remove-contacts ID C1` | Remove contacts |
| `insim lists add-all ID` | Add ALL contacts |
| `insim lists delete ID --confirm` | Delete a list |

### Templates
| Command | Description |
|---------|-------------|
| `insim templates list` | List templates |
| `insim templates create --name X --message Y` | Create template |
| `insim templates send ID --to PHONE [--to PHONE2] --confirm` | Send via template (--vars JSON, --recipients FILE.json) |
| `insim templates update ID --message Y` | Update template |
| `insim templates delete ID --confirm` | Delete template |

### Stats
| Command | Description |
|---------|-------------|
| `insim stats overview` | SMS, calls, clicks summary |
| `insim stats clicks` | Link click details (--limit, --cursor) |

### Account
| Command | Description |
|---------|-------------|
| `insim account info` | Account details and credits |
| `insim account webhooks-get` | Show webhook URLs |
| `insim account webhooks-set --sms URL` | Set webhook URLs; only the options given change, `""` disables one |

### Session
| Command | Description |
|---------|-------------|
| `insim whoami` | Current account |
| `insim logout` | Remove saved credentials |

## Tips for AI Agents

1. Always use `--json`, placed before the command: `insim --json contacts search "john"`. Errors are JSON too (`{"success": false, "error_code": ...}`, exit code 1)
2. Confirmation policy: destructive commands (`delete`, `cancel`, `campaigns start`) and bulk sends (`sms send-batch`, `templates send`) need `--confirm` (or `--yes`) when there is no terminal; without it they fail with `CONFIRMATION_REQUIRED` instead of waiting. Single sends (`sms send`, `calls clictocall`) run immediately, so ask the user first
3. Lists are paginated: when `has_more` is true, pass the returned `cursor` with `--cursor`
4. Check credits with `insim --json account info` before sending SMS
5. Use `contacts search` for fuzzy matching — handles typos and name inversions
6. Ask user confirmation before sending SMS or launching campaigns
7. Campaign status: 2=draft without recipients, 0=ready, 1=launched, 3=completed. Only status 0 can be started.
