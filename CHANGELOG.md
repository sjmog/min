# Changelog

All notable changes to min (Freehand before 0.2.0) are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

## [0.2.7] - 2026-12-04

### Changed

- The input has a rule below it again, as well as above it.

### Fixed

- A headless run started on a session another process is already running exits without writing to it. Its crash
  handler used to save its own empty transcript and meta over the live session's.
- When a gateway rejects an edit for mismatched tool calls and results inside a successful HTTP response, the previous
  transcript is restored without retrying.
- `max_turns` limits each run or user message instead of the whole session, so a resumed headless session gets a
  fresh budget. Turn numbers and usage totals stay cumulative (upstream #37).
- Undo and rewind refuse to restore over a nested Git repository, whose files and history a checkpoint does not
  hold, instead of deleting it; nothing is changed and the checkpoints are kept (upstream #89).
- Requests to OpenAI-compatible gateways send a `min/<version>` User-Agent, so gateways that block Python's default
  one (Cloudflare error 1010) accept them (upstream #85).
- Windows image paths typed or pasted into a WSL terminal (`C:\...`, `\\wsl$\...`) are converted with `wslpath` and
  attached as images (upstream #79).
- Model discovery errors show a safe message by category (sign-in, 401, 403, timeout, network) instead of the
  service's own text, which could contain credentials; `min models` gives up after 5 seconds instead of 60
  (upstream #43).
- Images given as file paths reach Anthropic as images, and an image rejected with HTTP 400 or 422 (also from a
  Chat Completions gateway) is replaced by a note and the request retried once, instead of failing every turn
  (upstream #74, #70).
- Tests no longer inherit `MIN_SESSION`, so running them from inside a min session cannot touch that session.

## [0.2.6] - 2026-12-04

### Changed

- A command that finishes within half a second no longer flashes its row, "Running…" or an under-way summary
  ("Listing…" before "Listed").
- A run of shell commands shows a ▸ chevron; clicking it opens the commands and their output, clicking again
  folds it. On the full screen no command is shown until then: no command row or output under the activity line,
  and a failed command is counted on the summary line rather than listed under it.

## [0.2.5] - 2026-12-03

### Changed

- Everything called freehand is now called min: the package (`import min`), the data folder `~/.min` (was
  `~/.freehand`; move it with `mv ~/.freehand ~/.min`), the environment variables `MIN_*` (were `FREEHAND_*`) and
  the session folder `/min` in containers.
- The line that closes a turn drops "✓ Worked for" and shows just the time, cost and context.
- The message queue stays in sight until it is sent, also after a stopped or failed turn, instead of going back in
  the input. Enter on an empty input stops the model and sends the first queued message at once; Esc takes the
  latest one out. ↑ no longer takes a queued message back: it moves through the input's lines and your history.

## [0.2.4] - 2026-12-03

### Changed
- "Worked for …" at the end of a turn also says what the turn cost and how full the context is.
- The input is back at the bottom of the screen; the activity line still follows the transcript.
- Run from a checkout (`uv run min`, an editable install), min reloads itself into the same session when its
  source is saved and it still starts, once the model is done and the input is empty. `FREEHAND_RELOAD=0` turns
  this off.

## [0.2.3] - 2026-12-03

### Changed
- The input has a rule only above it; the one below is gone.
- Messages typed while the model works are queued and go one by one once it is done, images included; Enter on an
  empty input sends the first one into the running turn.
- The activity line and the input sit right under the transcript instead of at the bottom of the screen.
- The input shows no placeholder, except "Choose a model with /model" when there is no model.

## [0.2.2] - 2026-12-03

### Changed
- min is called min everywhere it names itself: the ChatGPT sign-in page ("sign in to min" for a first
  sign-in), messages, notifications, exports, MCP servers' client name, `min check` and the docs. `~/.freehand`,
  `FREEHAND_HOME` and the `freehand` Python package keep their names. The Harbor adapter is `MinAgent`.
- Nothing under the input: no model, context bar, cost or "? for shortcuts". A line shows there only for what is
  going on right now (a search, vim's normal mode, shell mode, something just said). `/status` says the model,
  context and cost; `?` on an empty input and `/help` list the shortcuts.
- Until a model is chosen, `/model` lists models by name only. A model more than one service serves (gpt-6.1-sol
  through a ChatGPT plan or an OpenAI key) asks which next.

## [0.2.1] - 2026-12-03

### Fixed
- `/model` lists a model of each service until one is chosen, also when an API key is already set (it
  listed the default service's models instead, and failed when that key was refused). A service with a key
  already is not signed in to again.

## [0.2.0] - 2026-12-03

min: the first release under this name, from github.com/sjmog/min.

### Changed
- The command is now `min` (was `freehand`): `min login`, `min -c`. The package, `FREEHAND_HOME` and
  `~/.freehand` keep their names. Re-run `install.sh` after upgrading; the old command is removed.
- min installs and updates from github.com/sjmog/min (`install.sh`, `min update`), as the package `min` (was
  `freehand-ai`). An install from before this needs `install.sh` once more, which replaces it.
- The terminal starts on an empty input with no model: a message says to choose one with `/model`, which lists a
  model of each service and signs in to the one picked. There is no welcome banner, and no sign-in list at the start.

### Added
- min updates itself to its releases (tags `vX.Y.Z`): a newer one is installed in the background (checked hourly),
  and the terminal goes on in it, with the same session, once it has been idle for a minute. `install.sh` and
  `min update` install the newest release. `"auto_update": false` in `config.json` turns it off.

### Removed
- The browser interface (`min web`) and the desktop app: min is the terminal agent only.
- The PyPI release workflow: min ships as tagged releases on GitHub (see docs/releasing.md).

## [0.1.0] - 2026-12-01

The first public release.

### Added
- An agent harness that leaves the decisions to the model: a runtime description of about 200 words, one `bash` tool
  whose timeout the model sets, and a transcript (`transcript.json`) the model edits to manage its own context. The
  model sees its context size, tokens, cost and elapsed time after every turn.
- Providers: ChatGPT sign-in (Plus or Pro), OpenAI, Anthropic, and OpenAI-compatible services and gateways, with
  presets for OpenRouter, Gemini, DeepSeek, Kimi, Qwen, Z.ai, MiniMax, xAI, Groq and Mistral; `freehand check` tests
  any of them.
- A terminal interface: streaming Markdown, interrupt and steering, sessions and resume, per-turn undo, model
  switching, cost and context display, and HTML export.
- Headless runs (`freehand -p`) with activity on stderr and the final summary on stdout.
- `freehand web`: the same sessions in a browser, with a workbench for files, changes, Git, worktrees, a terminal,
  bundled model brand icons, streamed reply images, and a web preview.
- A beta desktop app (Electron, identifier `com.microsoft.freehand`) around the browser interface, built from source
  (macOS Apple Silicon/Intel and Linux x64; Node 22.12 or later; native Windows coming soon).
- Skills, your own slash commands, `freehand mcp` for MCP servers reached from bash, and a `pre_bash` hook that can
  refuse a command.
- Folder trust: `AGENTS.md`, `CLAUDE.md` and project skills are loaded only in a folder you have trusted.
- Progress updates (on by default in interactive sessions, off in headless runs), optional fixed-threshold context
  compaction and optional next-question suggestions (off by default).
- Installation from GitHub source via `install.sh` and `freehand update` while PyPI publication is pending.
- English and Simplified Chinese READMEs (`README.md`, `README.zh-CN.md`) and third-party license notices
  (`THIRD_PARTY_NOTICES.md`).

### Security
- Freehand has no sandbox and no approval prompt: commands run with your permissions. See the
  [security model](docs/security.md), and [docs/container.md](docs/container.md) to run it in a container.
- Shared macOS/Linux tests, browser tests, Python 3.9 runtime checks, install checks, pinned workflow actions and
  desktop dependency audits gate PyPI and desktop releases.
