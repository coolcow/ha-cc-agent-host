# Changelog

## 0.9.4

- Claude Code 2.1.358

## 0.9.3

- Claude Code 2.1.333

## 0.9.2

- A profile with a malformed `context` entry (not a name or a one-key mapping) is ignored with a log
  line instead of stopping the job API (#19).
- `ha_history` gives every area its own file: names without Latin letters become `area`, and names
  that map to the same file name get `_2`, `_3` … instead of overwriting each other (#19).

## 0.9.1

- Usage API errors name the HTTP status (`HTTPError 401` = sign-in no longer valid, `HTTPError 429` = rate
  limited) in the `error` field of `/usage` and in the add-on log, once per change instead of on every poll.

## 0.9.0

- Context `ha_log` reads the core log from the journal, so it covers restarts that clear Home
  Assistant's own system log. By default it keeps warnings and errors (`levels`) since the last
  successful job of the same profile (stamp in `/data/last_run_<profile>.json`, written only when the
  job succeeds; 24 h without a stamp, at most `max_hours` 72) and groups them into patterns (logger +
  normalized message) with count, first, last, an example with its traceback, and the restarts in the
  window (`ha_log.json`). `since: <hours>` sets a fixed window; `lines` keeps the raw last N lines.
- The add-on asks for the Supervisor role `homeassistant`, which `ha_log` needs to read the journal.
- Profile `log-digest` adds `ha_log` next to `ha_system_log`.

## 0.8.2

- Plan detection reads the current rate limit tier from Anthropic's profile endpoint (option `usage_api`
  only). The tier stored with the sign-in stays as fallback; it goes stale after a plan change, so an
  upgrade from Max 5x to Max 20x was still reported as `max_5x`.

## 0.8.1

- First public release. Installations pull the prebuilt image for their architecture from GitHub
  Container Registry instead of building it on the device.

## 0.8.0

- The terminal and Remote Control sessions come prepared for Home Assistant: instructions (`CLAUDE.md`
  in the Claude Code settings: layout of the configuration, hands off secrets and `.storage/`, check
  before reload, restart only after consent) and the skills `ha-automation`, `ha-troubleshoot` and
  `ha-git`. The add-on refreshes them on every start unless you take one over by deleting its marker.
- New command `cc-ha` for the session: `check`, `reload [domain ...]` and `restart` (both check first),
  `states [glob ...]` and `log`. It uses the add-on's Home Assistant access; jobs cannot use it.
- `yamllint` (configured for Home Assistant's tags) and `ripgrep` in the image; Claude Code uses the
  system ripgrep (`USE_BUILTIN_RIPGREP=0`, the official setup for Alpine).
- Docs: how to add Home Assistant's own MCP server to the interactive session yourself, and why the
  add-on does not.

## 0.7.0

- Claude Code updates without an add-on release: the job API reports the latest Claude Code version
  (npm, checked every 6 hours) in `/status` and installs a version on request (`POST /cli/update`),
  downloaded from npm, sha512-verified and kept in `/data/cli`. The companion integration (0.4.0) shows
  it as an update entity; nothing is installed automatically. Remote Control restarts with the new
  version. An add-on release with the same or a newer Claude Code version replaces the installed update.

## 0.6.1

- Claude Code 2.1.291 (2.1.287 could not store a permanent folder approval for cloud sessions; only
  "allow once" worked).

## 0.6.0

- Remote Control runs in server mode (`claude remote-control`) as its own service instead of being
  attached to the web terminal session. The add-on no longer shows a permanently open, mostly empty
  session in claude.ai/code and the Claude app; a session in `/homeassistant` starts only when you open
  one there (permission mode `default`, spawn mode `same-dir`: sessions work directly in the
  configuration, also when it is a git repository) and is archived when the add-on stops. The service starts by
  itself after the sign-in, no restart needed. The web terminal session is local only now.
- The server runs in the tmux session `rc`, so its one-time questions (Remote Control consent, workspace
  trust) can be answered in the web terminal; the add-on log points to a waiting question.
- Web terminal: tappable tabs **Terminal** and **Remote Control** in the status bar (no Ctrl key needed,
  e.g. on phones).

## 0.5.0

- Context provider `ha_history`: recorder history of selected entities as compact per-area timelines
  (numbers as min–max per time bucket, brief `unavailable`/`unknown` shorter than `min_duration_s` dropped, area names via the
  template API). Selection by domain, sensor device class and include/exclude globs.
- Fix: Home Assistant API responses were cut at 4 MB (the context limit), which broke `ha_states` on
  larger installations; reads now allow up to 64 MB, the context limit still applies to the files.

## 0.4.0

- `/status` reports the plan of the sign-in (`plan`, `subscription`, `tier`, `multiplier` relative to Pro).
  The subscription type comes from `claude auth status`; Max 5x vs. Max 20x needs the opt-in `usage_api`.

## 0.3.0

- Opt-in option `usage_api`: full plan usage incl. usage credits and weekly breakdown from the usage
  API (5-minute cache, stale values kept on errors, token refresh left to Claude Code). Explained in
  the option description and in the documentation.

## 0.2.1

- Context provider `ha_system_log` (deduplicated errors/warnings via the HA websocket API); `log-digest`
  uses it. `ha_log` (raw core log) needs the Supervisor role `homeassistant`, which is not granted.

## 0.2.0

- Job API (`/run`, `/status`, `/profiles`, `/usage`) with profiles, announced to Home Assistant
- Jobs run as unprivileged user `cc_agent`; HA configuration, add-on data and Supervisor token are
  not reachable for it
- Context providers: Home Assistant log, states, filtered configuration copy
- Separate long-lived job token (`claude setup-token` + `cc-job-token`)
- Status line in the interactive session, plan usage for `/usage`

## 0.1.1

- Fix: nginx could not open the terminal socket (502 via ingress)

## 0.1.0

- Web terminal via ingress with a persistent tmux session
- Claude Code 2.1.287 (official musl build, checksum-verified)
- Optional Remote Control
