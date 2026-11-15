# Contributing

Thanks for helping improve My coustume editor setup.

Before opening a pull request, run:

```bash
python3 -m unittest discover -s tests -v
(cd toolkit && npm install && npm test)
go test ./...
go vet ./...
bash -n install.sh uninstall.sh scripts/test.sh scripts/publish.sh
```

Keep the boundaries clear: Python owns workspace/Fresh integration, TypeScript owns config/provider tooling, and Go owns native diagnostics. Do not add telemetry, silently collect prompts, or add provider auto-approval flags. Include reproducible steps and OS/toolchain versions when reporting bugs.
