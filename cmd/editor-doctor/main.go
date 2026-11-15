package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
)

type Check struct {
	Name   string `json:"name"`
	Status string `json:"status"`
	Detail string `json:"detail"`
}

type Report struct {
	OS     string  `json:"os"`
	Arch   string  `json:"arch"`
	Checks []Check `json:"checks"`
}

type workspaceConfig struct {
	AI struct {
		Provider  string `json:"provider"`
		Providers map[string]struct {
			Command string `json:"command"`
		} `json:"providers"`
	} `json:"ai"`
}

func commandPath(name string) string {
	if strings.TrimSpace(name) == "" {
		return ""
	}
	path, err := exec.LookPath(name)
	if err != nil {
		return ""
	}
	return path
}

func addCommandCheck(report *Report, label, command string, required bool) {
	found := commandPath(command)
	status := "ok"
	detail := found
	if found == "" {
		status = "warning"
		detail = command + " not found on PATH"
		if required {
			detail = "required tool missing: " + command
		}
	}
	report.Checks = append(report.Checks, Check{Name: label, Status: status, Detail: detail})
}

func configFile() string {
	configHome := os.Getenv("XDG_CONFIG_HOME")
	if configHome == "" {
		home, err := os.UserHomeDir()
		if err != nil {
			return ""
		}
		configHome = filepath.Join(home, ".config")
	}
	return filepath.Join(configHome, "my-coustume-editor-setup", "config.json")
}

func inspectConfig(report *Report) {
	path := configFile()
	if path == "" {
		report.Checks = append(report.Checks, Check{Name: "workspace config", Status: "warning", Detail: "could not resolve user config directory"})
		return
	}
	data, err := os.ReadFile(path)
	if err != nil {
		report.Checks = append(report.Checks, Check{Name: "workspace config", Status: "warning", Detail: path + " (not found)"})
		return
	}
	var config workspaceConfig
	if err := json.Unmarshal(data, &config); err != nil {
		report.Checks = append(report.Checks, Check{Name: "workspace config", Status: "error", Detail: "invalid JSON: " + err.Error()})
		return
	}
	report.Checks = append(report.Checks, Check{Name: "workspace config", Status: "ok", Detail: path})
	provider := config.AI.Provider
	if provider == "" {
		report.Checks = append(report.Checks, Check{Name: "AI provider", Status: "warning", Detail: "no provider selected"})
		return
	}
	command := provider
	if selected, ok := config.AI.Providers[provider]; ok && selected.Command != "" {
		command = selected.Command
	}
	addCommandCheck(report, "AI provider", command, false)
}

func buildReport() Report {
	report := Report{OS: runtime.GOOS, Arch: runtime.GOARCH, Checks: []Check{}}
	report.Checks = append(report.Checks, Check{Name: "platform", Status: "ok", Detail: runtime.GOOS + "/" + runtime.GOARCH})
	addCommandCheck(&report, "Fresh editor", "fresh", false)
	addCommandCheck(&report, "Python", "python3", true)
	addCommandCheck(&report, "Node.js", "node", false)
	addCommandCheck(&report, "Go", "go", false)
	if runtime.GOOS == "darwin" {
		fontDir, err := os.UserHomeDir()
		if err == nil {
			fontDir = filepath.Join(fontDir, "Library", "Fonts")
			matches, _ := filepath.Glob(filepath.Join(fontDir, "JetBrainsMonoNerdFont*.ttf"))
			status, detail := "warning", "JetBrainsMono Nerd Font not detected; Unicode fallback is available"
			if len(matches) > 0 {
				status, detail = "ok", matches[0]
			}
			report.Checks = append(report.Checks, Check{Name: "Nerd Font", Status: status, Detail: detail})
		}
	}
	if runtime.GOOS == "darwin" {
		addCommandCheck(&report, "macOS speech", "say", false)
	}
	inspectConfig(&report)
	return report
}

func hasError(report Report) bool {
	for _, check := range report.Checks {
		if check.Status == "error" {
			return true
		}
	}
	return false
}

func main() {
	jsonOutput := flag.Bool("json", false, "emit machine-readable JSON")
	flag.Parse()
	report := buildReport()
	if *jsonOutput {
		encoder := json.NewEncoder(os.Stdout)
		encoder.SetIndent("", "  ")
		if err := encoder.Encode(report); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(2)
		}
	} else {
		fmt.Println("MY COUSTUME EDITOR SETUP · NATIVE SYSTEM REPORT")
		for _, check := range report.Checks {
			marker := "✓"
			if check.Status == "warning" {
				marker = "!"
			} else if check.Status == "error" {
				marker = "×"
			}
			fmt.Printf("%s %-18s %s\n", marker, check.Name, check.Detail)
		}
	}
	if hasError(report) {
		os.Exit(1)
	}
}
