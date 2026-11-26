# Workstation notes

- macOS, zsh, Oh My Zsh. Install Oh My Zsh before applying `.zshrc`. The login profile adds `~/.local/bin` and Docker Desktop's CLI directory to PATH. Put private environment variables in a separate untracked file, not in a captured shell profile.
- Configure Git identity in `~/.gitconfig.local`. Use Secretive or your normal SSH setup for GitHub authentication. Account login, keys, and GitHub tokens are not restored by this repository.
- Install [Claude Code](https://code.claude.com/docs/en/setup), [Codex](https://developers.openai.com/codex/cli), [Herdr](https://herdr.dev/), and [OMP](https://omp.sh/) following their installation instructions. Install Docker Desktop, Go, and VS Code separately as needed. `Brewfile` contains the other selected packages, not a full image of this machine.
- Claude Code config includes model and appearance preferences only. To add code search separately, use `semble install --agent claude --type mcp` after installing Semble. Recreate account logins, MCP credentials and private plug-ins separately. Codex's snapshot is likewise a small settings template, not a replacement for its app-managed config.
- For Herdr, use `herdr integration install claude`, `herdr integration install codex`, or `herdr integration install omp` for agents you installed; restart those agents to load integrations. Create workspaces manually; live layouts and agent sessions are intentionally excluded.
- Terminal's Solarized Light profile stores the cream background and accessible text colors. Herdr's interface selects `solarized-light` separately. OMP uses its built-in `light` theme for dark and light detection so prompt text stays readable in this setup; change that mapping if switching to a dark terminal.
- Run any local services (e.g. CLIProxyAPI) explicitly when needed. Re-create connections and secret-bearing configuration locally. Do not commit them, even to a private repository.
- `Brewfile` installs the Vault CLI only. Choose a Vault endpoint and authentication method for the current organization outside this repository.

## Claude Code MCP inventory and restore

[`mcp/claude-user.json`](mcp/claude-user.json) tracks portable user-level server names and transports only. Review changes before committing an inventory capture: `status` also reports local user-level registrations that do not belong in personal dotfiles. The scan does not include nested project registrations, and `apply` does not touch `~/.claude.json`.

- **Context7:** register the public OAuth endpoint with `claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp/oauth`, then sign in from Claude Code using `/mcp` → `context7` → **Authenticate**. OAuth state is not part of the snapshot.
- **Playwright:** register the public pinned package with `claude mcp add --transport stdio --scope user playwright -- npx -y @playwright/mcp@0.0.86`. This is the portable base; add machine-specific flags and output paths on that machine rather than copying a browser profile or session.
- **Playwright browser extension (`playwright-browser`):** the same pinned package runs with `--extension` and connects to an existing browser session. Recreate its extension setup and environment locally; do not copy browser state or connection credentials.
- **Semble:** use the install command above.
- **Gandalf and Grafana:** restore from the service owner's approved instructions and source credentials/endpoints locally. Do not store endpoints, headers, arguments, or environment values in the inventory.

## Scope agent instructions by ownership

| Scope | Where | What belongs here |
| --- | --- | --- |
| Personal, across accounts | User instructions, such as `~/.claude/CLAUDE.md` or `~/.codex/AGENTS.md` | Preferences that survive a job change. Keep personal dotfiles limited to this layer and portable tooling. |
| Employer, client, or GitHub identity | Separate checkout roots (e.g. `~/work/<profile>/`), approved policy repo or managed settings | Organization policy and tools. Keep work-only rules out of global agent instructions; link or install the approved version only for that context. For Git authorship use `includeIf gitdir:` in local Git config. For GitHub authentication choose the appropriate SSH host alias in the repository remote or switch the `gh` account explicitly; neither sets agent rules for you. |
| Project | Tracked `CLAUDE.md` for Claude Code, or `AGENTS.md` for Codex/OMP; untracked `CLAUDE.local.md` for private Claude-only overrides | How to work in this repo: the trusted target, which Playwright backend to use for which task, and when credentials or browser state are out of bounds. |

For Playwright, keeping the version pinned is portable. Prefer standalone `playwright` when no existing browser session is needed. A rule that targets an internal environment or allows `playwright-browser` to reuse a signed-in session belongs with the owning project or approved work profile. Do not share browser state across work profiles. GitHub account switching alone does not change which instructions an agent loads.
