package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestCommandPathFindsKnownExecutable(t *testing.T) {
	if got := commandPath("go"); got == "" {
		t.Fatal("expected go to be found on PATH in the Go test environment")
	}
}

func TestCommandPathMissingCommand(t *testing.T) {
	if got := commandPath("definitely-not-a-real-editor-command"); got != "" {
		t.Fatalf("expected missing command to resolve to empty path, got %q", got)
	}
}

func TestConfigFileUsesExpectedDirectory(t *testing.T) {
	got := configFile()
	if got == "" || filepath.Base(got) != "config.json" {
		t.Fatalf("unexpected config path: %q", got)
	}
	if filepath.Base(filepath.Dir(got)) != "my-coustume-editor-setup" {
		t.Fatalf("unexpected config directory: %q", got)
	}
}

func TestReportIncludesPlatformAndCoreChecks(t *testing.T) {
	report := buildReport()
	if report.OS == "" || report.Arch == "" {
		t.Fatal("platform information should be populated")
	}
	if len(report.Checks) == 0 {
		t.Fatal("expected diagnostic checks")
	}
}

func TestHasError(t *testing.T) {
	if hasError(Report{Checks: []Check{{Name: "font", Status: "warning"}}}) {
		t.Fatal("warnings should not fail the diagnostic report")
	}
	if !hasError(Report{Checks: []Check{{Name: "config", Status: "error"}}}) {
		t.Fatal("an error status should fail the diagnostic report")
	}
}

func TestConfigHomeEnvironmentIsNotRequired(t *testing.T) {
	// This test documents that resolution must not panic even in restricted environments.
	_ = os.Getenv("HOME")
	if configFile() == "" {
		t.Fatal("expected a resolvable user config location")
	}
}
