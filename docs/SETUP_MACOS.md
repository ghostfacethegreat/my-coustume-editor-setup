# macOS setup notes

1. Install Python 3.10+, Node.js 20+, Go 1.22+, Git, and Fresh.
2. Run `./install.sh` from the cloned repository.
3. Complete the first-run profile wizard.
4. Install JetBrainsMono Nerd Font and choose its Mono family in Terminal if you want the full private-use glyph set.
5. Restart Terminal or run `source ~/.zshrc`.
6. Run `desk doctor`, `editor-tools doctor`, and `fresh .`.

The installer creates timestamped backups before modifying `~/.zshrc`, Fresh config/theme files, and OpenCode's marked persona block. It does not install an AI model or change provider permission settings.
