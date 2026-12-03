# min

A minimal coding agent for the terminal on macOS and Linux (Windows under WSL2). Python 3.10+. Works best with a
frontier model.

> No sandbox: the model's commands run with your permissions and nothing asks first. Use a container or VM for code
> you do not trust ([docs/container.md](docs/container.md)), and read [docs/security.md](docs/security.md).

## Install

```sh
curl -LsSf https://raw.githubusercontent.com/sjmog/min/main/install.sh | sh
```

Installs `uv` if missing, then `min` with its own Python 3.12. With `uv` already installed:

```sh
uv tool install --python 3.12 git+https://github.com/sjmog/min
```

min keeps itself up to date with its releases: a new one installs in the background and takes over your session
once you have left it idle for a minute. `min update` installs the newest release now.

## First run

```sh
cd your/project && min
```

It opens on an empty input with no model. Send a message and it says to choose a model with `/model`. Before any
sign-in, `/model` lists a model of each service; picking one signs you in (Continue with ChatGPT in the browser, or
paste an API key: OpenAI, Anthropic, OpenRouter, Google Gemini, DeepSeek, Moonshot Kimi, Alibaba Qwen, Z.ai GLM,
MiniMax, xAI, Groq, Mistral). The model is then used and saved for new sessions.

Keys are kept in `~/.freehand/auth.json`, readable only by you. Claude subscriptions cannot be used; Claude models need
an API key. Gateways and local servers (LiteLLM, Ollama, vLLM) work through config ([docs/gateway.md](docs/gateway.md)).

## Use

```sh
min                              # interactive session here
min -c                           # continue the last session here
min --resume                     # pick a session
min -p "fix the failing test"    # headless: activity on stderr, final summary on stdout
min login                        # sign in from the shell (or: min login anthropic)
min status
min sessions
min doctor
min update                       # upgrade
```

In a session: `/model`, `/effort`, `/login`, `/new`, `/resume`, `/undo`, `/diff`, `/help`. `!cmd` runs a shell command
yourself.

## How it works

Give a frontier model a shell, its own memory and a meter, and let it decide everything else. The model gets a runtime
description of about 200 words and one tool, `bash`, whose timeout it sets. It manages its own context by editing its
transcript (`transcript.json`), and after every turn it sees its context size, tokens, cost and elapsed time. There is
no plan mode, todo tool, sub-agent tool or approval prompt, and automatic compaction is off unless you turn it on.

## Docs

- [docs/usage.md](docs/usage.md) — every command, key and slash command
- [docs/config.md](docs/config.md) — settings
- [docs/gateway.md](docs/gateway.md) — gateways and local servers (LiteLLM, Ollama, vLLM)
- [docs/security.md](docs/security.md) — security
- [docs/container.md](docs/container.md) — containers and VMs
- [CHANGELOG.md](CHANGELOG.md) — changelog

## Development

```sh
uv sync --extra dev
uv run pyflakes src tests
uv run pytest -q             # offline, about two minutes
```

Rules for coding agents are in [AGENTS.md](AGENTS.md).

## Credits and licence

Built on [Freehand](https://github.com/microsoft/FreeHand) by Microsoft (MIT licence;
[paper](https://arxiv.org/abs/2612.02442)).

MIT licence ([LICENSE](LICENSE)), with Freehand's copyright notice kept.
