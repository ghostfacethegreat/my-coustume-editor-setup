# My coustume editor setup

> A customizable terminal-first editor environment with a dark archive aesthetic, glyph-rich Fresh theme, AI CLI integration, and a careful macOS installer.

**Status:** the standalone source is built and local Python, TypeScript, Go, shell, install, and uninstall checks pass. GitHub publication and a clean install on the target Mac are still pending.

## Preview

```text
╭──────────────────────────────────────────────────────────────────╮
│  ◈ MY COUSTUME EDITOR SETUP                      PRIVATE ARCHIVE  │
│  ║▥║  ║▤║  ║▦║  ║▥║  ║▤║  ║▦║  ║▥║  ║▤║  ║▦║                       │
│  Library After Dark                                               │
│  Assistant: Mori                                                   │
├──────────────────────────────────────────────────────────────────┤
│  [A] Ask assistant     [C] Coding session    [L] Library          │
│  [T] Theme             [S] Settings           [D] Doctor           │
│  [Q] Close archive                                                │
╰──────────────────────────────────────────────────────────────────╯
```

The look is inspired by quiet libraries and old terminals: near-black surfaces, muted blue accents, warm brass details, compact glyphs, and optional Nerd Font icons. The assistant name, workspace name, accent, palette, and AI CLI provider are configurable; no fixed persona or voice is required.

## Features

- **Fresh editor profile** — generates a matching editor theme with syntax colors, line numbers, current-line highlight, indentation guides, rulers, and file glyphs.
- **Library desk** — terminal dashboard and ASCII bookshelf navigation.
- **Glyph system** — Unicode fallbacks plus Nerd Font private-use glyphs for folders, files, tabs, and status chrome.
- **AI coding providers** — OpenCode by default, with configurable presets for Claude Code, Codex, Gemini CLI, and Aider.
- **Python launcher** — first-run profile setup, theme generation, zsh integration, provider launching, and diagnostics.
- **TypeScript toolkit** — validates and safely edits configuration, lists providers, previews palettes, and orchestrates diagnostics.
- **Go diagnostics** — native checks for OS/architecture, Fresh, Python, Node, Go, fonts, speech, config, and provider availability.
- **Voice output** — macOS `say`, with selectable system voices and optional spoken AI answers (`desk ask --speak`).
- **Safe configuration** — JSON validation, timestamped backups, atomic writes, marked shell blocks, and no shell `eval` or AI auto-approval flags.
- **CI** — Python, TypeScript, Go, and shell checks on GitHub Actions.

## Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Editor | Fresh | Terminal-native editing and generated theme |
| Workspace | Python 3.10+ | Setup, dashboard, theme generation, shell integration, AI CLI adapter |
| Toolkit | TypeScript / Node.js 20+ | Config validation, provider catalogue, palette preview, diagnostics orchestration |
| Native diagnostics | Go 1.22+ | Platform and toolchain checks |
| Shell | zsh | Minimal glyph prompt and PATH integration |

## Requirements

- macOS (the interactive installer targets macOS)
- Python 3.10+
- Node.js 20+ and npm
- Go 1.22+
- Git
- [Fresh](https://getfresh.dev/)
- An AI CLI provider for AI features (OpenCode is the default)

Install the language toolchains with Homebrew when needed:

```bash
brew install git python node go
```

Install Fresh using its official instructions: <https://getfresh.dev/>.

## Install

```bash
git clone https://github.com/ghostfacethegreat/my-coustume-editor-setup.git
cd my-coustume-editor-setup
chmod +x install.sh uninstall.sh scripts/*.sh
./install.sh
```

The first-run wizard asks for a workspace name, assistant name, optional owner name, accent color, palette, and AI provider. The installer builds the TypeScript and Go tools, installs launchers under `~/.local/bin`, and applies the Fresh theme and marked zsh prompt block. It backs up any existing files it modifies.

For full private-use glyphs, install **JetBrainsMono Nerd Font** and select **JetBrainsMono Nerd Font Mono** in Terminal → Settings → Profiles → Text. Without a Nerd Font, Unicode fallback glyphs remain enabled.

Restart Terminal or run:

```bash
source ~/.zshrc
```

## Daily commands

```bash
desk                         # interactive terminal archive
desk menu                    # same interactive dashboard
desk library                 # open the ASCII bookshelf
desk code                    # open the configured interactive AI coding CLI
desk ask "Review this repo"  # one-shot AI request
desk doctor                  # quick local tool check
desk theme --list            # list palettes
desk theme --preset deep-blue
desk theme --accent '#78BFFF'
desk config --print          # print workspace config
desk voices                  # list macOS speech voices
desk voice-set Alex          # select a macOS voice
desk speak "Hello"           # test speech output
editor-tools doctor          # Go-backed system report
editor-tools config validate # validate workspace config
editor-tools config get ai.provider
editor-tools providers       # provider availability
editor-tools themes          # palette catalogue
editor-tools themes preview library-dark
fresh .                      # open Fresh in the current project
```

## AI providers

| Provider | Interactive | One-shot |
|---|---|---|
| OpenCode | `opencode` | `opencode run` |
| Claude Code | `claude` | `claude -p` |
| Codex | `codex` | `codex exec` |
| Gemini CLI | `gemini` | `gemini -p` |
| Aider | `aider` | `aider --message` |

Install and authenticate your selected provider separately. The project does not bundle credentials, collect prompts, or override a provider's permission policy. Provider commands are passed as argument arrays, not through a shell.

## Configuration

Primary configuration:

```text
~/.config/my-coustume-editor-setup/config.json
```

Fresh settings and generated theme:

```text
~/.config/fresh/config.json
~/.config/fresh/themes/<workspace-name>.json
```

Open the config with `desk config`, print it with `desk config --print`, or use the TypeScript toolkit:

```bash
editor-tools config validate
editor-tools config get appearance.preset
editor-tools config set appearance.preset '"graphite"'
```

The TypeScript setter validates the updated config, keeps a timestamped backup, and writes atomically. Only existing config keys can be modified.

## Development and tests

```bash
python3 -m unittest discover -s tests -v
(cd toolkit && npm install && npm test)
go test ./...
go vet ./...
bash -n install.sh uninstall.sh scripts/test.sh scripts/publish.sh
```

Or run all local checks:

```bash
./scripts/test.sh
```

GitHub Actions runs the Python, TypeScript, Go, and shell checks for pushes and pull requests.

## Publish

The repository includes a safe publisher for the intended public repo `ghostfacethegreat/my-coustume-editor-setup`:

```bash
gh auth login
./scripts/publish.sh
```

It runs tests before publishing. It creates the public repository if it does not exist, or pushes to it if it already exists. It refuses to replace an unrelated `origin` remote.

## Uninstall

```bash
./uninstall.sh
```

The uninstaller removes the launchers, installed app copy, diagnostic binary, and only this project's marked zsh block. It retains the workspace config, Fresh settings/themes, OpenCode instructions, and backups for manual restoration.

## License

MIT. See [LICENSE](LICENSE).
