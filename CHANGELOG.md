# Changelog

## 0.3.1 — Reliable publishing and first-run guidance

- Reworked the GitHub publisher to use existing GitHub CLI authentication, validate the account, create the repository separately, configure the remote, push safely, and verify the remote commit.
- Made publishing retryable if repository creation succeeded but a prior push failed.
- Added Homebrew-based installation of missing publisher prerequisites.
- Added safe reconciliation for an existing remote `main` branch without force-pushing.
- Made npm dependency installation bounded and more informative on network failures.
- Added exact macOS ZIP extraction and publishing instructions that work from any Terminal directory.

## 0.3.0 — Standalone multi-language editor workspace

- Added a standalone Python workspace and Fresh theme integration.
- Added the TypeScript configuration/provider toolkit and Go diagnostics.
- Added cross-language tests, documentation, glyph assets, and GitHub Actions CI.
