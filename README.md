# dotfiles

Personal macOS setup: packages, zsh/Git, portable Claude Code, Codex, Herdr and OMP preferences, and the macOS Terminal Solarized Light colors. `home/` mirrors selected paths under `~`; the agent configuration files are intentionally partial.

## Keep the setup current

Run this when you add a tool or change a preference, or set a monthly calendar reminder:

```sh
cd ~/projects/dotfiles
uv run --no-project --python 3.13 dotfiles.py status
uv run --no-project --python 3.13 dotfiles.py packages
```

`status` compares live settings with the repository. `packages` reports formulae and casks to review and checks which `Brewfile` dependencies need to be installed or updated. It doesn't install, upgrade, or remove anything. The formula suggestions are explicitly installed Homebrew leaves, not a full package inventory; curate changes to `Brewfile`, including global tools installed outside Homebrew.

Capture a change deliberately (e.g. `capture zprofile`, `capture herdr` or `capture terminal`), then review it before committing and pushing:

```sh
uv run --no-project --python 3.13 dotfiles.py capture terminal
git diff -- terminal/solarized-light.json
```

Names: `zprofile`, `zshrc`, `claude`, `claude-mcp`, `codex`, `herdr`, `omp`, `terminal`. `status` shows added or removed Claude user MCP names and transport changes; `capture claude-mcp` saves only those names and transports to `mcp/claude-user.json`. Shell files are copied as text (the Docker CLI path is normalized to `$HOME`): check the diff for secrets or machine-specific paths. Agent settings use a small field allowlist; plug-ins, tokens, MCP credentials, project trust, and session state never get copied by capture. Keep SSH keys, histories, credentials, and custom overrides outside `home/`.

For a scheduled check, run `status` and `packages` from a user LaunchAgent and write output to a local log. Use absolute paths for the checkout and `uv`, and give the job a PATH including Homebrew and `~/.local/bin`. A GUI prompt from Terminal can make `terminal` unavailable in a noninteractive check. Schedule reporting only; never schedule `capture`, `apply`, package upgrades, commits, or pushes.

The local LaunchAgent `~/Library/LaunchAgents/local.mieltn.dotfiles-check.plist`, if installed, runs on the first day of every month at 11:00 local time. It sends a macOS notification and writes its report to `~/Library/Logs/dotfiles-check.log`. To run an installed job on demand:

```sh
launchctl kickstart "gui/$(id -u)/local.mieltn.dotfiles-check"
open ~/Library/Logs/dotfiles-check.log
```

## Restore on a new Mac

1. Install [Homebrew](https://brew.sh/) and the prerequisites in [SETUP.md](SETUP.md).
2. `brew bundle --file=Brewfile` installs the declared packages. It does not remove undeclared packages.
3. `uv run --no-project --python 3.13 dotfiles.py apply` copies **missing** files only. Inspect and manually merge any reported conflicts; don't replace existing agent configuration with these partial snapshots.
4. `uv run --no-project --python 3.13 dotfiles.py terminal-apply` is optional and configures only the recorded Terminal profile colors and default/startup profile. Existing windows are not switched to that profile.
