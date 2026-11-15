# Architecture

```text
Fresh editor
    ↑ generated theme + settings
Python workspace (`desk`)
    ├── first-run profile wizard
    ├── ASCII archive dashboard and bookshelf
    ├── Fresh theme and zsh integration
    ├── AI CLI provider adapter
    └── macOS text-to-speech commands
             ↑ shared JSON config
TypeScript toolkit (`editor-tools`)
    ├── config schema validation
    ├── safe config get/set + atomic backup
    ├── AI provider and palette catalogue
    └── Go diagnostics orchestration
             ↓ JSON process boundary
Go native helper (`editor-doctor`)
    ├── OS / architecture
    ├── Fresh and language toolchains
    ├── Nerd Font availability
    ├── workspace config
    └── selected AI provider
```

## Design constraints

- `~/.config/my-coustume-editor-setup/config.json` is the source of truth.
- Python owns the interactive workspace and Fresh integration.
- TypeScript owns config validation/editing and readable diagnostics orchestration.
- Go emits stable JSON when invoked with `--json` and performs local system checks.
- The TypeScript toolkit has no runtime npm dependencies.
- AI credentials remain in each provider's own authentication store.
- Provider processes are started as argument arrays, never through `shell=True`.
- Configuration writes are validated, backed up, and atomic.
- Shell edits are isolated between explicit start/end markers so uninstall can remove only this project's block.
