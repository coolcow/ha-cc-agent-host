# CC Agent Host

Runs the official, unmodified Claude Code CLI inside Home Assistant with your own
Claude subscription: a web terminal, optional Remote Control and jobs from automations.

Claude Code works directly in your Home Assistant configuration: it sees the real files and logs, so
you no longer copy YAML into a chat window or sync your configuration to another computer. You watch
and approve every change. *Deutsch: [DOCS.de.md](DOCS.de.md)*

Not affiliated with or endorsed by Anthropic. Claude and Claude Code are trademarks
of Anthropic, PBC.

## Requirements

- Home Assistant OS, 64-bit (aarch64 or amd64): e.g. Home Assistant Green/Yellow, Raspberry Pi 4/5,
  x86-64 mini PCs and VMs. Supervised works too but is no longer supported by Home Assistant. There is
  no 32-bit build of Claude Code.
- 2 GB RAM or more (a running Claude Code process needs about 300-500 MB).
- A Claude subscription (Pro or Max).

## First start

1. Open **CC Agent Host** in the sidebar.
2. Type `/login` in Claude Code and complete the sign-in in your browser.
3. Optional: enable **Remote Control** in the configuration and restart the add-on.

The web terminal session keeps running when you close the browser. Exiting Claude Code
drops you into a shell; `exit` starts Claude Code again.

## Remote Control

With **Remote Control** enabled, the add-on runs `claude remote-control` in server mode in
`/homeassistant`. It appears as an environment in claude.ai/code and the Claude app, but no session
stays open: a new session starts only when you open one there, directly in the configuration (spawn
mode `same-dir`, no worktrees) and in permission mode `default` (Claude asks before each change). Sessions end when the add-on stops. The service waits for your sign-in and
starts by itself. The web terminal session itself is not reachable remotely.

The server runs in its own tmux session `rc`. The first time, Claude Code asks
`Enable Remote Control? (y/n)` (and, if the folder is not trusted yet, whether to trust
`/homeassistant`); the add-on log then says so. Only you answer these questions: open the web terminal,
tap **Remote Control** at the bottom right of the status bar, answer, and tap **Terminal** to return
(works on phones too; on a keyboard, `Ctrl-b s` switches as well).

## Companion integration

Jobs and sensors need the companion integration (install through HACS as a custom repository with the
URL of this add-on repository, type *Integration*, then restart Home Assistant). The add-on announces
itself, so the integration appears under Settings → Devices & services, ready to confirm; no address
or key to type in. It adds:

- the action **`cc_agent_host.run`** (`profile`, `prompt`, optional `timeout` in seconds), which returns
  `ok`, `result` and `error` to your automation (`response_variable`);
- binary sensors **Signed in**, **Job token** and **Job running**;
- sensors for plan usage (5-hour and weekly window in %, reset times, usage credit with the usage API
  option, usage source, plan);
- the update entity **CLI** for Claude Code updates (see below).

## Jobs

Jobs run Claude Code unattended (`claude -p`) with a **profile** and return the result.
They use a separate long-lived token, so they never touch your interactive login:

1. In the terminal, exit Claude Code (`/exit`), then run `claude setup-token` and complete the sign-in.
2. Run `cc-job-token` and paste the printed token (input is hidden).
3. Type `exit` to return to Claude Code.

Profiles are YAML files in the add-on configuration folder (`profiles/`). Missing default profiles are
added on start; existing files are never overwritten. Defaults:

| Profile | Tools | Context files |
|---|---|---|
| `read` | Read, Grep, Glob | none |
| `read-config` | Read, Grep, Glob | filtered copy of the HA configuration |
| `log-digest` | Read, Grep, Glob | core log since the last run and system log (errors, warnings) |

Profile keys: `description`, `model` (default `sonnet`), `max_turns`, `timeout` (seconds, max 1800),
`max_budget_usd`, `tools` (built-in Claude Code tools), `context` (`ha_log`, `ha_system_log`, `ha_states`, `ha_history`, `ha_config`),
`system_prompt`.

Context `ha_log` reads the core log from the journal (it survives restarts, unlike the system log) and
writes `ha_log.json`: the window, the restarts in it and patterns (level, logger, message with numbers
and ids replaced) with count, first, last and one example including its traceback, most frequent first.
Options: `levels` (default `[WARNING, ERROR, CRITICAL]`), `since` (`last_run`, the default: since the
last successful job of this profile, 24 h (`default_hours`) without one; or a number of hours),
`max_hours` (default 72). The stamp is stored only when the job succeeds, so a failed run is covered
by the next one. `lines: N` instead writes the raw last N lines to `ha_log.txt`.

Context `ha_history` writes the recorder history as compact timelines, one file per area
(`ha_history/<area>.txt`, overview in `ha_history/INDEX.md`, local time). Options: `hours` (default 24,
max 240), `bucket_minutes` (numbers as min–max per bucket, default 10), `min_duration_s` (drop
`unavailable`/`unknown` shorter than this), `domains`, `sensor_device_classes`,
`skip_binary_device_classes`, `include` / `exclude` (entity id globs), `steps` (rounding per unit, e.g.
`{"°C": 0.5}`; other units: two significant digits).

### How jobs are isolated

- Jobs run as the unprivileged user `cc_agent` in a temporary directory with only their context files.
- The Home Assistant configuration, the add-on data (login, tokens, options) and the Supervisor token are
  not accessible to that user at all; context files are prepared by the add-on.
- Only the tools listed in the profile are available; everything else is denied without prompting.
- One job at a time, time limit per profile, output capped, every job logged (without the prompt text)
  in the add-on data (`audit.log`).

### API

Reachable only from the internal Home Assistant network, with a bearer token that the add-on announces
to the companion integration. `GET /status`, `GET /profiles`, `GET /usage`,
`POST /run {"profile": "...", "prompt": "...", "timeout": 300}`, `POST /cli/update {"version": "..."}`.

`/usage` returns the plan usage, see the next section.

## Plan usage

Two sources, chosen with the option **Full plan usage via usage API**:

| | Status line (default) | Usage API (opt-in) |
|---|---|---|
| Data | 5-hour and weekly usage, reset times | same, plus usage credits and the weekly breakdown (Claude Code, chat, …) |
| Freshness | only while the web terminal session is used | every 5 minutes, also when idle |
| Credentials | never touched | the add-on reads the access token of your interactive sign-in |
| Stability | official Claude Code feature | undocumented endpoint, may change or disappear |

**Plan detection.** `/status` reports the plan of your sign-in (`pro`, `max_5x`, `max_20x`, …) and its
usage multiplier relative to Pro (1, 5, 20). The subscription type comes from `claude auth status`; only the
usage API option can tell Max 5x from Max 20x (otherwise the plan is reported as `max`). With it, the
add-on asks Anthropic's profile endpoint for the current rate limit tier (so a plan change shows up within
10 minutes) and falls back to the tier stored with your sign-in.

**When fetching fails.** `/usage` keeps returning the last good values with `stale: true` and an `error`
(`HTTPError 401`: the sign-in is no longer valid, sign in again with `/login` in the web terminal;
`HTTPError 429`: rate limited). The add-on logs each new error once. The integration shows the usage sensors
as unavailable once the values are more than 30 minutes old; **Usage updated** keeps the time of the last
successful fetch with the attributes `stale` and `error`.

**Why the usage API is off by default.** To query it, add-on code has to read the access token of your
Claude sign-in. Anthropic's terms say third-party software must not collect, store or intermediate
Claude.ai credentials, and the endpoint itself is not a documented public API. The add-on keeps the
risk small (the token stays inside the add-on, is only sent to `api.anthropic.com`, and refreshing is
left to Claude Code itself), but whether that is acceptable is your decision, so it is opt-in.

## Claude Code updates

The add-on brings a pinned, checksum-verified Claude Code version. Newer versions do not need a new
add-on release: the add-on checks npm every 6 hours for the latest Claude Code version, and the
companion integration offers it as an update (entity **CLI** of the CC Agent Host device, under
Settings → Updates). Nothing is installed automatically: **Install** downloads the official package for your architecture, verifies the
registry's sha512 checksum and the reported version, and keeps it in the add-on data (`/data/cli`, the
new and the previous version). Remote Control restarts with the new version (open cloud sessions are
disconnected); the web terminal session uses it after its next start (`/exit`, then `exit`). An add-on
release with the same or a newer Claude Code version replaces the installed update.

## Home Assistant in the session

The terminal and Remote Control sessions come prepared for Home Assistant; jobs do not get any of this.

- **Instructions** (`CLAUDE.md` in the Claude Code settings): where things are in the configuration,
  hands off `secrets.yaml`, `.storage/` and the database, check before every reload, reload instead of
  restart, restart only after you agree, look up entity ids instead of guessing.
- **`cc-ha`**, a small command for Home Assistant: `cc-ha check` (configuration check), `cc-ha reload
  [domain ...]` (checks first, then reloads, e.g. `automation`), `cc-ha restart` (checks first),
  `cc-ha states [glob ...]` (entity ids, states, names) and `cc-ha log` (deduplicated errors and
  warnings). It uses the add-on's Home Assistant access, which jobs cannot reach.
- **Skills** Claude Code uses when they fit, or that you call by name: `/ha-automation` (write,
  validate and reload an automation, script or scene), `/ha-troubleshoot` (narrow down errors and
  unavailable entities) and `/ha-git` (put the configuration under git with a safe `.gitignore`).
- **Tools:** `yamllint` (set up for Home Assistant's `!include`/`!secret` tags), `ripgrep`, `git`, `jq`.

The add-on replaces these instructions and skills on every start, so they stay current. To keep your
own version, edit it and delete the marker: the first line of `CLAUDE.md`, or the file `.managed` in a
skill's folder. Add your own skills next to them under `skills/`; the add-on leaves those alone.

**Home Assistant's MCP server (optional).** Home Assistant can offer Claude Code its own tools for
controlling devices ([MCP Server integration](https://home-assistant.io/integrations/mcp_server/)).
The add-on does not set this up, because those tools switch devices rather than only read, and jobs
would run them unattended. If you want it in the interactive session, add it yourself as that page
describes (`claude mcp add` and `claude mcp login` in the terminal). It applies only to your sessions,
never to jobs, and Claude Code asks before each tool call.

## Long links

Long links (for example the sign-in link) wrap over several lines, and only the first line
is clickable. Hold **Shift** and select the whole link with the mouse: the selection is copied
automatically. Paste it into a new browser tab; the line breaks are removed on paste.

## Data

- Login and Claude Code settings: add-on data, included in backups.
- Claude Code installed through the update entity: add-on data (`/data/cli`).
- Working directory of the terminal: your Home Assistant configuration (`/homeassistant`).

## Security

- The web terminal is reachable only through Home Assistant ingress (admins only).
- No ports are exposed; the job API is reachable only on the internal add-on network, with a token.
- Claude Code is the official, unmodified binary, verified by its sha512 checksum; the add-on never
  reads, copies or sends your sign-in, except with the opt-in usage API option described above.
- Jobs cannot change anything: see [How jobs are isolated](#how-jobs-are-isolated).
- In the terminal and in Remote Control sessions Claude Code works with your permissions on your
  configuration and asks before each change. Keep backups, ideally your configuration in git.
